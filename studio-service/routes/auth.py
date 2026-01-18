import sys
sys.path.insert(0, '/app/shared')
from shared.models import User
from shared.extensions import db
from shared.decorators import get_current_user, login_required
from flask import Blueprint, redirect, request, session, jsonify, current_app
import requests
import jwt
from jwt import PyJWKClient

auth_bp = Blueprint('auth', __name__)

def get_keycloak_config():
    """Get Keycloak configuration"""
    return {
        'client_id': current_app.config['KEYCLOAK_CLIENT_ID'],
        'client_secret': current_app.config['KEYCLOAK_CLIENT_SECRET'],
        'authorization_endpoint': f"{current_app.config['KEYCLOAK_URL_EXTERNAL']}/realms/{current_app.config['KEYCLOAK_REALM']}/protocol/openid-connect/auth",
        'token_endpoint': f"{current_app.config['KEYCLOAK_URL']}/realms/{current_app.config['KEYCLOAK_REALM']}/protocol/openid-connect/token",
        'userinfo_endpoint': f"{current_app.config['KEYCLOAK_URL']}/realms/{current_app.config['KEYCLOAK_REALM']}/protocol/openid-connect/certs",
        'logout_endpoint': f"{current_app.config['KEYCLOAK_URL_EXTERNAL']}/realms/{current_app.config['KEYCLOAK_REALM']}/protocol/openid-connect/logout",
        'register_endpoint': f"{current_app.config['KEYCLOAK_URL_EXTERNAL']}/realms/{current_app.config['KEYCLOAK_REALM']}/protocol/openid-connect/registrations",
        'redirect_uri': f"{current_app.config['STUDIO_SERVICE_URL']}/auth/callback",
        'post_logout_redirect_uri': f"{current_app.config['STUDIO_SERVICE_URL']}/",
        'base_url': current_app.config['KEYCLOAK_URL'],
        'realm': current_app.config['KEYCLOAK_REALM']
    }

@auth_bp.route('/login/')
def login():
    """Initiate OAuth login flow"""
    config = get_keycloak_config()
    
    params = {
        'client_id': config['client_id'],
        'redirect_uri': config['redirect_uri'],
        'response_type': 'code',
        'scope': 'openid profile email'
    }
    
    auth_url = config['authorization_endpoint'] + '?' + '&'.join(
        f"{k}={v}" for k, v in params.items()
    )
    
    return redirect(auth_url)


@auth_bp.route('/callback/')
def callback():
    """Handle OAuth callback with JWT verification"""
    config = get_keycloak_config()
    
    code = request.args.get('code')
    if not code:
        return jsonify({'error': 'No authorization code provided'}), 400

    token_data = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': config['redirect_uri'],
        'client_id': config['client_id'],
        'client_secret': config['client_secret']
    }
    
    try:
        token_response = requests.post(
            config['token_endpoint'],
            data=token_data
        )
        token_response.raise_for_status()
        tokens = token_response.json()
        
        access_token = tokens.get('access_token')
        id_token = tokens.get('id_token')
        refresh_token = tokens.get('refresh_token')
        
        if not access_token:
            return jsonify({'error': 'No access token received'}), 400
        
        jwks_url = f"{config['base_url']}/realms/{config['realm']}/protocol/openid-connect/certs"
        jwks_client = PyJWKClient(jwks_url)
        signing_key = jwks_client.get_signing_key_from_jwt(access_token)
        
        decoded_token = jwt.decode(
            access_token,
            signing_key.key,
            algorithms=["RS256"],
            options={"verify_aud": False}
        )
        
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
        
        # Create or get user from database
        user = User.query.filter_by(keycloak_id=keycloak_id).first()
        
        if not user:
            # New user - create with role from Keycloak
            user = User(
                keycloak_id=keycloak_id,
                username=username,
                email=email,
                role=keycloak_role
            )
            db.session.add(user)
            db.session.commit()
        else:
            # Existing user - only update email if changed
            # Database is source of truth for username and role
            if user.email != email:
                user.email = email
                db.session.commit()
        
        # Store tokens and user info in session
        session['access_token'] = access_token
        session['id_token'] = id_token
        session['refresh_token'] = refresh_token
        session['user_info'] = decoded_token
        session['user_role'] = user.role
        session['db_user_id'] = user.id
        session.permanent = True
        
        return redirect('/')
        
    except jwt.exceptions.InvalidTokenError as e:
        current_app.logger.error(f"JWT verification failed: {e}")
        return jsonify({'error': 'Invalid token'}), 400
    except requests.exceptions.RequestException as e:
        current_app.logger.error(f"OAuth callback error: {e}")
        if hasattr(e.response, 'text'):
            current_app.logger.error(f"Response: {e.response.text}")
        return jsonify({'error': f'Authentication failed: {str(e)}'}), 500
    except Exception as e:
        current_app.logger.error(f"Unexpected error in callback: {e}")
        db.session.rollback()
        return jsonify({'error': 'Authentication failed'}), 500

@auth_bp.route('/logout/')
def logout():
    """Logout user"""
    id_token = session.get('id_token', '')
    session.clear()
    config = get_keycloak_config()
    
    return redirect(f"{config['logout_endpoint']}?id_token_hint={id_token}&post_logout_redirect_uri={config['post_logout_redirect_uri']}")

@auth_bp.route('/register/')
def register():
    """Redirect to Keycloak registration"""
    config = get_keycloak_config()
    
    params = {
        'client_id': config['client_id'],
        'redirect_uri': config['redirect_uri'],
        'response_type': 'code',
        'scope': 'openid profile email'
    }

    full_register_url = config['register_endpoint'] + '?' + '&'.join(
        f"{k}={v}" for k, v in params.items()
    )
    
    return redirect(full_register_url)


@auth_bp.route('/profile/', methods=['GET', 'PUT'])
@login_required
def profile():
    """Get or update user profile"""
    user_info, keycloak_id = get_current_user()
    user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    if request.method == 'GET':
        return jsonify({
            'username': user.username,
            'email': user.email,
            'role': user.role
        })
        
    data = request.get_json()
    update_type = data.get('update_type')
    
    if update_type == 'profile':
        new_email = data.get('email')
        new_username = data.get('username')
        
        if new_email and new_email != user.email:
            existing_user = User.query.filter_by(email=new_email).first()
            if existing_user:
                return jsonify({
                    'success': False,
                    'error': 'Email already in use by another user'
                }), 400
            user.email = new_email
        
        if new_username and new_username != user.username:
            existing_user = User.query.filter_by(username=new_username).first()
            if existing_user:
                return jsonify({
                    'success': False,
                    'error': 'Username already taken'
                }), 400
            user.username = new_username
        
        try:
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Profile updated successfully',
                'username': user.username,
                'email': user.email
            })
        except Exception as e:
            db.session.rollback()
            return jsonify({
                'success': False,
                'error': 'Failed to update profile',
                'details': str(e)
            }), 500
    
    elif update_type == 'role' and data.get('new_role') == 'owner':
        user.role = 'owner'
        db.session.commit()
        session['user_role'] = 'owner'
        
        return jsonify({
            'success': True,
            'message': 'Role upgraded to owner'
        })
    
    return jsonify({'error': 'Invalid request'}), 400