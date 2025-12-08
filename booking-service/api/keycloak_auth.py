import os
import jwt
import requests
from functools import wraps
from django.http import JsonResponse
from django.conf import settings

def get_public_key():
    """Fetch Keycloak public key for JWT verification"""
    try:
        url = f"{settings.KEYCLOAK_URL}/realms/{settings.KEYCLOAK_REALM}"
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        return response.json()['public_key']
    except Exception as e:
        print(f"Error fetching public key: {e}")
        return None

def verify_token(token):
    """Verify JWT token with Keycloak"""
    try:
        public_key = get_public_key()
        if not public_key:
            return None
        
        # Format public key
        public_key_formatted = f"-----BEGIN PUBLIC KEY-----\n{public_key}\n-----END PUBLIC KEY-----"
        
        # Decode and verify token
        decoded = jwt.decode(
            token,
            public_key_formatted,
            algorithms=['RS256'],
            audience=settings.KEYCLOAK_CLIENT_ID,
            options={"verify_exp": True}
        )
        return decoded
    except jwt.ExpiredSignatureError:
        print("Token expired")
        return None
    except jwt.InvalidTokenError as e:
        print(f"Invalid token: {e}")
        return None
    except Exception as e:
        print(f"Error verifying token: {e}")
        return None

def token_required(view_func):
    """Decorator to require valid JWT token"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        token = None
        
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        if auth_header:
            try:
                token = auth_header.split(" ")[1]  # Bearer <token>
            except IndexError:
                return JsonResponse({'message': 'Invalid token format'}, status=401)
        
        if not token:
            return JsonResponse({'message': 'Token is missing'}, status=401)
        
        # Verify token
        decoded_token = verify_token(token)
        if not decoded_token:
            return JsonResponse({'message': 'Token is invalid or expired'}, status=401)
        
        # Add user info to request
        request.user_data = decoded_token
        return view_func(request, *args, **kwargs)
    
    return wrapper

def role_required(required_role):
    """Decorator to require specific role"""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            token = None

            auth_header = request.headers.get('Authorization')
            if auth_header:
                try:
                    token = auth_header.split(" ")[1]
                except IndexError:
                    return JsonResponse({'message': 'Invalid token format'}, status=401)
            
            if not token:
                return JsonResponse({'message': 'Token is missing'}, status=401)
            
            decoded_token = verify_token(token)
            if not decoded_token:
                return JsonResponse({'message': 'Token is invalid or expired'}, status=401)
            
            # Check roles
            user_roles = decoded_token.get('realm_access', {}).get('roles', [])
            if required_role not in user_roles:
                return JsonResponse({'message': f'Role {required_role} required'}, status=403)
            
            request.user_data = decoded_token
            return view_func(request, *args, **kwargs)
        
        return wrapper
    return decorator


def session_role_required(required_role):
    """Decorator to require specific role (for web views using session)"""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Check if user is authenticated via session
            user_info = request.session.get('user_info')
            
            if not user_info:
                # Redirect to login for web interface
                from django.shortcuts import redirect
                return redirect('/auth/login/')
            
            # Check roles
            user_roles = user_info.get('realm_access', {}).get('roles', [])
            if required_role not in user_roles:
                return JsonResponse({
                    'message': f'Access denied. Role {required_role} required.',
                    'your_roles': user_roles
                }, status=403)
            
            # Add user_data to request for consistency
            request.user_data = user_info
            return view_func(request, *args, **kwargs)
        
        return wrapper
    return decorator

def hybrid_role_required(required_role):
    """Decorator that works with both Bearer tokens (API) and sessions (web)"""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Try Bearer token first (API calls)
            auth_header = request.headers.get('Authorization')
            if auth_header:
                try:
                    token = auth_header.split(" ")[1]
                    decoded_token = verify_token(token)
                    
                    if not decoded_token:
                        return JsonResponse({'message': 'Token is invalid or expired'}, status=401)
                    
                    # Check roles
                    user_roles = decoded_token.get('realm_access', {}).get('roles', [])
                    if required_role not in user_roles:
                        return JsonResponse({'message': f'Role {required_role} required'}, status=403)
                    
                    request.user_data = decoded_token
                    return view_func(request, *args, **kwargs)
                    
                except (IndexError, Exception) as e:
                    return JsonResponse({'message': 'Invalid token format'}, status=401)
            
            # Fall back to session (web interface)
            user_info = request.session.get('user_info')
            
            if not user_info:
                from django.shortcuts import redirect
                return redirect('/auth/login/')
            
            # Check roles
            user_roles = user_info.get('realm_access', {}).get('roles', [])
            if required_role not in user_roles:
                return JsonResponse({
                    'message': f'Access denied. Role {required_role} required.',
                    'your_roles': user_roles
                }, status=403)
            
            request.user_data = user_info
            return view_func(request, *args, **kwargs)
        
        return wrapper
    return decorator
