import sys
sys.path.insert(0, '/app/shared')

from shared.models import User, Studio, Equipment, Booking
from shared.extensions import db
from shared.decorators import login_required, role_required, get_current_user

from flask import Blueprint, request, jsonify
from datetime import datetime

studios_bp = Blueprint('studios', __name__)

@studios_bp.route('/', methods=['GET'])
def list_studios_all():
    """List studios owned by current user"""
    
    studios = Studio.query.all()
    
    return jsonify({
        'success': True,
        'studios': [{
            'id': studio.id,
            'name': studio.name,
            'description': studio.description,
            'address': studio.address,
            'city': studio.city,
            'price_per_hour': float(studio.price_per_hour),
            'is_active': studio.is_active,
            'created_at': studio.created_at.isoformat(),
            'equipment_count': Equipment.query.filter_by(studio_id=studio.id).count()
        } for studio in studios]
    })


@studios_bp.route('/owned/', methods=['GET'])
@login_required
@role_required('owner')
def list_studios_owned():
    """List studios owned by current user"""
    user_info, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    studios = Studio.query.filter_by(owner_id=current_user.id).all()
    
    return jsonify({
        'success': True,
        'owner': {
            'id': current_user.id,
            'username': current_user.username,
            'email': current_user.email
        },
        'studios': [{
            'id': studio.id,
            'name': studio.name,
            'description': studio.description,
            'address': studio.address,
            'city': studio.city,
            'price_per_hour': float(studio.price_per_hour),
            'is_active': studio.is_active,
            'created_at': studio.created_at.isoformat(),
            'equipment_count': Equipment.query.filter_by(studio_id=studio.id).count()
        } for studio in studios]
    })


@studios_bp.route('/<int:studio_id>/', methods=['GET'])
@login_required
def studio_detail(studio_id):
    """Get studio details"""
    studio = Studio.query.get_or_404(studio_id)
    
    user_info, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    is_owner = studio.owner_id == current_user.id
    equipment_list = Equipment.query.filter_by(studio_id=studio.id).all()
    
    return jsonify({
        'success': True,
        'studio': {
            'id': studio.id,
            'name': studio.name,
            'description': studio.description,
            'address': studio.address,
            'city': studio.city,
            'price_per_hour': float(studio.price_per_hour),
            'is_active': studio.is_active,
            'owner': {
                'id': studio.owner.id,
                'username': studio.owner.username
            },
            'created_at': studio.created_at.isoformat()
        },
        'is_owner': is_owner,
        'equipment': [{
            'id': eq.id,
            'name': eq.name,
            'type': eq.type,
            'brand': eq.brand,
            'description': eq.description,
            'price_per_hour': float(eq.price_per_hour),
            'is_available': eq.is_available
        } for eq in equipment_list]
    })

@studios_bp.route('/create/', methods=['POST'])
@login_required
@role_required('owner')
def create_studio():
    """Create new studio"""
    user_info, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
 
    name = request.form.get('name')
    description = request.form.get('description', '')
    address = request.form.get('address')
    city = request.form.get('city')
    price_per_hour = request.form.get('price_per_hour')
    is_active = request.form.get('is_active') == 'on'
    
    if not all([name, address, city, price_per_hour]):
        return jsonify({
            'success': False,
            'error': 'Missing required fields',
            'required': ['name', 'address', 'city', 'price_per_hour']
        }), 400
    
    try:
        price = float(price_per_hour)
        if price <= 0:
            raise ValueError('Price must be positive')
    except (ValueError, TypeError) as e:
        return jsonify({
            'success': False,
            'error': 'Invalid price format',
            'details': str(e)
        }), 400
    
    studio = Studio(
        name=name,
        description=description,
        address=address,
        city=city,
        price_per_hour=price,
        is_active=is_active,
        owner_id=current_user.id
    )
    
    db.session.add(studio)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'Studio "{studio.name}" created successfully',
        'studio': {
            'id': studio.id,
            'name': studio.name,
            'description': studio.description,
            'address': studio.address,
            'city': studio.city,
            'price_per_hour': float(studio.price_per_hour),
            'is_active': studio.is_active,
            'created_at': studio.created_at.isoformat()
        }
    }), 201

@studios_bp.route('/<int:studio_id>/update/', methods=['PUT'])
@login_required
@role_required('owner')
def update_studio(studio_id):
    """Update studio"""
    studio = Studio.query.get_or_404(studio_id)
    
    user_info, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    if studio.owner_id != current_user.id:
        return jsonify({
            'success': False,
            'error': 'Access denied - not studio owner'
        }), 403
    
    data = request.get_json()
    
    if not all([data.get('name'), data.get('address'), data.get('city'), data.get('price_per_hour')]):
        return jsonify({
            'success': False,
            'error': 'Missing required fields',
            'required': ['name', 'address', 'city', 'price_per_hour']
        }), 400
    
    try:
        price = float(data.get('price_per_hour'))
        if price <= 0:
            raise ValueError('Price must be positive')
    except (ValueError, TypeError) as e:
        return jsonify({
            'success': False,
            'error': 'Invalid price format',
            'details': str(e)
        }), 400
    
    studio.name = data.get('name')
    studio.description = data.get('description', '')
    studio.address = data.get('address')
    studio.city = data.get('city')
    studio.price_per_hour = price
    studio.is_active = data.get('is_active', False)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Studio updated successfully',
        'studio': {
            'id': studio.id,
            'name': studio.name,
            'description': studio.description,
            'address': studio.address,
            'city': studio.city,
            'price_per_hour': float(studio.price_per_hour),
            'is_active': studio.is_active,
            'updated_at': datetime.utcnow().isoformat()
        }
    })

@studios_bp.route('/<int:studio_id>/delete/', methods=['DELETE'])
@login_required
@role_required('owner')
def delete_studio(studio_id):
    """Delete studio"""
    studio = Studio.query.get_or_404(studio_id)
    
    user_info, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    if studio.owner_id != current_user.id:
        return jsonify({
            'success': False,
            'error': 'Access denied - not studio owner'
        }), 403
    
    studio_name = studio.name
    equipment_count = Equipment.query.filter_by(studio_id=studio.id).count()
    bookings_count = Booking.query.filter_by(studio_id=studio.id).count()
    
    db.session.delete(studio)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'Studio "{studio_name}" deleted successfully',
        'deleted': {
            'studio_name': studio_name,
            'studio_id': studio_id,
            'equipment_deleted': equipment_count,
            'bookings_deleted': bookings_count
        }
    })

@studios_bp.route('/<int:studio_id>/equipment/', methods=['GET'])
@login_required
def studio_equipment_list(studio_id):
    """List equipment in studio"""
    studio = Studio.query.get_or_404(studio_id)
    
    equipment_list = Equipment.query.filter_by(studio_id=studio.id).order_by(Equipment.created_at.desc()).all()
    
    user_info, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    is_owner = studio.owner_id == current_user.id
    
    return jsonify({
        'success': True,
        'studio': {
            'id': studio.id,
            'name': studio.name
        },
        'is_owner': is_owner,
        'equipment': [{
            'id': eq.id,
            'name': eq.name,
            'type': eq.type,
            'brand': eq.brand,
            'description': eq.description,
            'price_per_hour': float(eq.price_per_hour),
            'is_available': eq.is_available,
            'created_at': eq.created_at.isoformat()
        } for eq in equipment_list]
    })


@studios_bp.route('/<int:studio_id>/availability/', methods=['GET'])
@login_required
def studio_availability(studio_id):
    """Check if studio is available (simple status check)"""
    studio = Studio.query.get_or_404(studio_id)
    
    return jsonify({
        'success': True,
        'studio': {
            'id': studio.id,
            'name': studio.name,
            'is_active': studio.is_active,
            'price_per_hour': float(studio.price_per_hour)
        },
        'available': studio.is_active,
        'message': 'Studio is available for booking' if studio.is_active else 'Studio is currently unavailable'
    })
