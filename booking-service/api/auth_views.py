import requests
from django.shortcuts import render, redirect
from django.conf import settings
from django.http import JsonResponse
import secrets
import jwt
from jwt import PyJWKClient
import json
   

def login(request):
    """Redirect to Keycloak login"""
    state = secrets.token_urlsafe(32)
    request.session['oauth_state'] = state
    request.session.save()

    auth_url = (
        f"{settings.KEYCLOAK_URL}/realms/{settings.KEYCLOAK_REALM}"
        f"/protocol/openid-connect/auth"
        f"?client_id={settings.KEYCLOAK_CLIENT_ID}"
        f"&redirect_uri=http://localhost:8000/auth/callback/"
        f"&response_type=code"
        f"&scope=openid profile email"
        f"&state={state}"
    )
    
    return redirect(auth_url)


def register(request):
    """Redirect to Keycloak registration"""
    state = secrets.token_urlsafe(32)
    request.session['oauth_state'] = state
    request.session.save()
    
    register_url = (
        f"{settings.KEYCLOAK_URL}/realms/{settings.KEYCLOAK_REALM}"
        f"/protocol/openid-connect/registrations"
        f"?client_id={settings.KEYCLOAK_CLIENT_ID}"
        f"&redirect_uri=http://localhost:8000/auth/callback/"
        f"&response_type=code"
        f"&scope=openid profile email"
        f"&state={state}"
    )
    return redirect(register_url)


def callback(request):
    """Handle Keycloak callback"""
    state = request.GET.get('state')
    if state != request.session.get('oauth_state'):
        return JsonResponse({'error': 'Invalid state'}, status=400)
    
    code = request.GET.get('code')
    if not code:
        return JsonResponse({'error': 'No code provided'}, status=400)
    
    token_url = (
        f"http://keycloak:8080/realms/{settings.KEYCLOAK_REALM}"
        f"/protocol/openid-connect/token"
    )
    
    data = {
        'grant_type': 'authorization_code',
        'code': code,
        'client_id': settings.KEYCLOAK_CLIENT_ID,
        'client_secret': settings.KEYCLOAK_CLIENT_SECRET,
        'redirect_uri': 'http://localhost:8000/auth/callback/'
    }

    response = requests.post(url=token_url, data=data)
    
    if response.status_code != 200:
        return JsonResponse({'error': 'Token exchange failed', 'status': response.status_code}, status=400)
    
    tokens = response.json()
    access_token = tokens.get("access_token")
    id_token = tokens.get("id_token")
    refresh_token = tokens.get("refresh_token")
    
    if not access_token:
        return redirect('/')

    jwks_client = PyJWKClient(f"http://keycloak:8080/realms/{settings.KEYCLOAK_REALM}/protocol/openid-connect/certs")
    signing_key = jwks_client.get_signing_key_from_jwt(access_token)

    decoded_token = jwt.decode(
        access_token,
        signing_key.key,
        algorithms=["RS256"],
        options={"verify_aud": False}
    )

    # Create or update Django User
    keycloak_id = decoded_token.get('sub')
    email = decoded_token.get('email', '')
    username = decoded_token.get('preferred_username', '')
    
    # Determine role from Keycloak (only for NEW users)
    keycloak_roles = decoded_token.get('realm_access', {}).get('roles', [])
    keycloak_role = 'client'  # default
    if 'admin' in keycloak_roles:
        keycloak_role = 'admin'
    elif 'owner' in keycloak_roles:
        keycloak_role = 'owner'
    
    # Create or get user
    from .models import User
    user, created = User.objects.get_or_create(
        keycloak_id=keycloak_id,
        defaults={
            'email': email,
            'username': username,
            'role': keycloak_role  # Only set on creation
        }
    )
    
    # On subsequent logins: DON'T update username or role
    # Database is the source of truth for these fields
    # Only update email if it changed in Keycloak (for login purposes)
    if not created and user.email != email:
        user.email = email
        user.save()

    request.session['access_token'] = access_token
    request.session['id_token'] = id_token
    request.session['refresh_token'] = refresh_token
    request.session['user_info'] = decoded_token
    request.session.save()
    
    return redirect('/')



def logout(request):
    """Logout and clear session"""
    id_token = request.session.get('id_token', '')
    request.session.flush()
    
    logout_url = (
        f"http://localhost:8080/realms/{settings.KEYCLOAK_REALM}"
        f"/protocol/openid-connect/logout"
        f"?id_token_hint={id_token}"
        f"&post_logout_redirect_uri=http://localhost:8000/"
    )
    
    return redirect(logout_url)


def profile(request):
    """User profile page - GET to view, PUT to update"""
    if 'user_info' not in request.session:
        return redirect('/auth/login')
    
    user_info = request.session['user_info']
    keycloak_id = user_info.get('sub')
    
    # Get user from database
    try:
        from .models import User
        db_user = User.objects.get(keycloak_id=keycloak_id)
    except User.DoesNotExist:
        db_user = None
    
    # Determine role from database (not from Keycloak)
    user_role = db_user.role if db_user else 'client'
    
    if request.method == 'GET':
        # Use database values for display, fallback to Keycloak if not set
        display_username = db_user.username if db_user else user_info.get('preferred_username', 'User')
        display_email = db_user.email if db_user else user_info.get('email', '')
        
        context = {
            'user_info': user_info,
            'user_role': user_role,
            'username': display_username,
            'email': display_email,
            'db_user': db_user,
        }
        return render(request, 'profile.html', context)
    
    elif request.method == 'PUT':
        try:
            data = json.loads(request.body)
            
            if not db_user:
                return JsonResponse({'error': 'User not found'}, status=404)
            
            update_type = data.get('update_type')
            
            if update_type == 'role':
                # Change role from client to owner
                if db_user.role != 'client':
                    return JsonResponse({'error': 'Only clients can upgrade to owner'}, status=400)
                
                new_role = data.get('new_role')
                if new_role != 'owner':
                    return JsonResponse({'error': 'Invalid role'}, status=400)
                
                # Simply update role in database
                db_user.role = 'owner'
                db_user.save()
                
                return JsonResponse({
                    'success': True,
                    'message': 'Role updated successfully to owner',
                    'new_role': 'owner'
                })
            
            elif update_type == 'profile':
                # Update profile information in database
                username = data.get('username', '').strip()
                email = data.get('email', '').strip()
                
                if username:
                    db_user.username = username
                if email:
                    db_user.email = email
                
                db_user.save()
                
                return JsonResponse({
                    'success': True,
                    'message': 'Profile updated successfully',
                    'username': db_user.username,
                    'email': db_user.email
                })
            
            else:
                return JsonResponse({'error': 'Invalid update type'}, status=400)
                
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)