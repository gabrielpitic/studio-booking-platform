from functools import wraps, lru_cache
from flask import request, session, redirect, jsonify
from shared.models import User
import jwt
from jwt import PyJWKClient

@lru_cache(maxsize=1)
def get_jwks_client():
    """Cached JWKS client - created once and reused"""
    from flask import current_app
    jwks_url = f"{current_app.config['KEYCLOAK_URL']}/realms/{current_app.config['KEYCLOAK_REALM']}/protocol/openid-connect/certs"
    return PyJWKClient(jwks_url, cache_keys=True)

def get_current_user():
    """
    Get current user from either session or Bearer token.
    Returns (user, keycloak_id) tuple or (None, None) if not authenticated.
    """
    # Try session first (web interface)
    if 'user_info' in session:
        keycloak_id = session['user_info'].get('sub')
        user = User.query.filter_by(keycloak_id=keycloak_id).first()
        return user, keycloak_id
    
    # Try Bearer token (API calls)
    auth_header = request.headers.get('Authorization')
    if auth_header and auth_header.startswith('Bearer '):
        token = auth_header.split(' ')[1]
        
        try:
            jwks_client = get_jwks_client()
            signing_key = jwks_client.get_signing_key_from_jwt(token)
            
            # Decode and verify
            decoded = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                options={"verify_aud": False}
            )
            
            keycloak_id = decoded.get('sub')
            user = User.query.filter_by(keycloak_id=keycloak_id).first()
            return user, keycloak_id
            
        except jwt.ExpiredSignatureError:
            print("Token has expired")
            return None, None
        except jwt.InvalidTokenError as e:
            print(f"Invalid token: {e}")
            return None, None
        except Exception as e:
            print(f"Error processing token: {e}")
            return None, None
            
    return None, None


def login_required(f):
    """Require authentication via session OR Bearer token"""
    @wraps(f)
    def decorated(*args, **kwargs):
        user, keycloak_id = get_current_user()
        
        if not user:
            # Return JSON for API calls, redirect for browser
            if request.headers.get('Authorization'):
                return jsonify({'error': 'Unauthorized - login_required'}), 401
            return redirect('/auth/login')
        
        # Pass user to the function
        return f(*args, **kwargs)
    return decorated


def role_required(required_role):
    """Require specific role via session OR Bearer token"""
    def wrapper(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            user, keycloak_id = get_current_user()
            
            if not user:
                if request.headers.get('Authorization'):
                    return jsonify({'error': 'Unauthorized'}), 401
                return redirect('/auth/login')
            
            # Get roles from either session or token
            user_roles = []
            
            # Try to get roles from session first
            if 'user_info' in session:
                user_roles = session['user_info'].get('realm_access', {}).get('roles', [])
            
            # Try to get roles from Bearer token
            auth_header = request.headers.get('Authorization')
            if auth_header and auth_header.startswith('Bearer '):
                token = auth_header.split(' ')[1]
                try:
                    # Decode without verification just to get roles (already verified in get_current_user)
                    import jwt
                    decoded = jwt.decode(token, options={"verify_signature": False})
                    user_roles = decoded.get('realm_access', {}).get('roles', [])
                except:
                    pass
            
            # Check if user has required role (admin can access everything)
            # Also check database role as fallback
            has_required_role = (
                required_role in user_roles or 
                'admin' in user_roles or
                user.role == required_role or
                user.role == 'admin'
            )
            
            if not has_required_role:
                if request.headers.get('Authorization'):
                    return jsonify({
                        'error': 'Forbidden - insufficient permissions',
                        'required_role': required_role,
                        'your_roles': user_roles,
                        'db_role': user.role
                    }), 403
                return jsonify({'error': 'Access denied'}), 403
            
            return f(*args, **kwargs)
        return decorated
    return wrapper
