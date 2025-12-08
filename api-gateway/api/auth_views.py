import requests
from django.shortcuts import render, redirect
from django.conf import settings
from django.http import JsonResponse
import secrets
import jwt
from jwt import PyJWKClient

def landing(request):
    """Landing page"""
    return render(request, 'landing.html')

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

    request.session['access_token'] = access_token
    request.session['id_token'] = id_token
    request.session['refresh_token'] = refresh_token
    request.session['user_info'] = decoded_token
    request.session.save()
    
    return redirect('/dashboard/')


def dashboard(request):
    """Dashboard - shows different view based on role"""
    if 'user_info' not in request.session:
        return redirect('/')
    
    user_info = request.session['user_info']
    roles = user_info.get('realm_access', {}).get('roles', [])
    
    user_role = None
    if 'admin' in roles:
        user_role = 'admin'
    elif 'owner' in roles:
        user_role = 'owner'
    elif 'client' in roles:
        user_role = 'client'
    
    context = {
        'user_info': user_info,
        'user_role': user_role,
        'username': user_info.get('preferred_username', 'User'),
        'email': user_info.get('email', ''),
        'name': user_info.get('name', ''),
    }
    
    if user_role == 'owner':
        return render(request, 'dashboard_owner.html', context)
    elif user_role == 'client':
        return render(request, 'dashboard_client.html', context)
    else:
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