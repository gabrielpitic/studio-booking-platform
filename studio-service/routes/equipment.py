import sys
sys.path.insert(0, '/app/shared')

from shared.models import User, Studio, Equipment
from shared.extensions import db
from shared.decorators import login_required, role_required, get_current_user

from flask import Blueprint, request, session, jsonify
from functools import wraps
from datetime import datetime

equipment_bp = Blueprint('equipment', __name__)

@equipment_bp.route('/create/', methods=['POST'])
@login_required
@role_required('owner')
def create_equipment():
    """Create new equipment"""
    user_info, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    studio_id = request.form.get('studio_id')
    name = request.form.get('name')
    equipment_type = request.form.get('type')
    brand = request.form.get('brand', '')
    description = request.form.get('description', '')
    price_per_hour = request.form.get('price_per_hour')
    is_available = request.form.get('is_available') == 'on'

    if not studio_id:
        return jsonify({
            'success': False,
            'error': 'Studio ID is required'
        }), 400
    
    studio = Studio.query.get_or_404(studio_id)
    
    if studio.owner_id != current_user.id:
        return jsonify({
            'success': False,
            'error': 'Access denied - not studio owner'
        }), 403
    
    if not all([name, equipment_type, price_per_hour]):
        return jsonify({
            'success': False,
            'error': 'Missing required fields',
            'required': ['name', 'type', 'price_per_hour']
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
    
    equipment = Equipment(
        name=name,
        type=equipment_type,
        brand=brand,
        description=description,
        price_per_hour=price,
        studio_id=studio.id,
        is_available=is_available
    )
    
    db.session.add(equipment)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'Equipment "{equipment.name}" added successfully',
        'equipment': {
            'id': equipment.id,
            'name': equipment.name,
            'type': equipment.type,
            'brand': equipment.brand,
            'description': equipment.description,
            'price_per_hour': float(equipment.price_per_hour),
            'is_available': equipment.is_available,
            'studio': {
                'id': studio.id,
                'name': studio.name
            },
            'created_at': equipment.created_at.isoformat()
        }
    }), 201

@equipment_bp.route('/<int:equipment_id>/')
@login_required
def equipment_detail(equipment_id):
    """Get equipment details"""
    equipment = Equipment.query.get_or_404(equipment_id)
    
    user_info, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    is_owner = equipment.studio.owner_id == current_user.id
    
    return jsonify({
        'success': True,
        'equipment': {
            'id': equipment.id,
            'name': equipment.name,
            'type': equipment.type,
            'brand': equipment.brand,
            'description': equipment.description,
            'price_per_hour': float(equipment.price_per_hour),
            'is_available': equipment.is_available,
            'created_at': equipment.created_at.isoformat()
        },
        'studio': {
            'id': equipment.studio.id,
            'name': equipment.studio.name,
            'address': equipment.studio.address,
            'city': equipment.studio.city,
            'owner': {
                'id': equipment.studio.owner.id,
                'username': equipment.studio.owner.username
            }
        },
        'is_owner': is_owner
    })

@equipment_bp.route('/<int:equipment_id>/update/', methods=['PUT'])
@login_required
@role_required('owner')
def update_equipment(equipment_id):
    """Update equipment"""
    equipment = Equipment.query.get_or_404(equipment_id)
    
    user_info, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    if equipment.studio.owner_id != current_user.id:
        return jsonify({
            'success': False,
            'error': 'Access denied - not studio owner'
        }), 403
    
    data = request.get_json()
    
    if not all([data.get('name'), data.get('type'), data.get('price_per_hour')]):
        return jsonify({
            'success': False,
            'error': 'Missing required fields',
            'required': ['name', 'type', 'price_per_hour']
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
    
    equipment.name = data.get('name')
    equipment.type = data.get('type')
    equipment.brand = data.get('brand', '')
    equipment.description = data.get('description', '')
    equipment.price_per_hour = price
    equipment.is_available = data.get('is_available', False)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Equipment updated successfully',
        'equipment': {
            'id': equipment.id,
            'name': equipment.name,
            'type': equipment.type,
            'brand': equipment.brand,
            'description': equipment.description,
            'price_per_hour': float(equipment.price_per_hour),
            'is_available': equipment.is_available,
            'studio_id': equipment.studio_id,
            'updated_at': datetime.utcnow().isoformat()
        }
    })

@equipment_bp.route('/<int:equipment_id>/delete/', methods=['DELETE'])
@login_required
@role_required('owner')
def delete_equipment(equipment_id):
    """Delete equipment"""
    equipment = Equipment.query.get_or_404(equipment_id)
    
    user_info, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    if equipment.studio.owner_id != current_user.id:
        return jsonify({
            'success': False,
            'error': 'Access denied - not studio owner'
        }), 403
    
    equipment_name = equipment.name
    equipment_type = equipment.type
    studio_id = equipment.studio_id
    studio_name = equipment.studio.name
    
    db.session.delete(equipment)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'Equipment "{equipment_name}" deleted successfully',
        'deleted': {
            'equipment_id': equipment_id,
            'equipment_name': equipment_name,
            'equipment_type': equipment_type,
            'studio_id': studio_id,
            'studio_name': studio_name
        }
    })

@equipment_bp.route('/<int:equipment_id>/availability/')
@login_required
def equipment_availability(equipment_id):
    """Check if equipment is available"""
    equipment = Equipment.query.get_or_404(equipment_id)
    
    return jsonify({
        'success': True,
        'equipment': {
            'id': equipment.id,
            'name': equipment.name,
            'is_available': equipment.is_available
        },
        'available': equipment.is_available,
        'studio_available': equipment.studio.is_active
    })