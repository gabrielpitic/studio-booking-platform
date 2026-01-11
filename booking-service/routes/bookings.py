from flask import Blueprint, request, jsonify
import sys
sys.path.insert(0, '/app/shared')

from shared.models import Booking, Studio, User
from shared.extensions import db
from datetime import datetime
from shared.decorators import login_required, role_required, get_current_user
from redis_lock import DistributedLock
from flask import current_app
import time

bookings_bp = Blueprint('bookings', __name__)


def get_lock_manager():
    """Get Redis lock manager instance"""
    return DistributedLock(current_app.config['REDIS_URL'])


@bookings_bp.route('/', methods=['GET'])
@login_required
def list_bookings():
    """List bookings - clients see their own, owners see all for their studios"""
    user, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    if current_user.role == 'client':
        bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.created_at.desc()).all()
        context = 'your_bookings'
    elif current_user.role == 'owner':
        owned_studio_ids = [s.id for s in current_user.studios]
        bookings = Booking.query.filter(Booking.studio_id.in_(owned_studio_ids)).order_by(Booking.created_at.desc()).all()
        context = 'studio_bookings'
    else:
        bookings = Booking.query.order_by(Booking.created_at.desc()).all()
        context = 'all_bookings'
    
    return jsonify({
        'success': True,
        'context': context,
        'user': {
            'id': current_user.id,
            'username': current_user.username,
            'role': current_user.role
        },
        'bookings': [{
            'id': booking.id,
            'studio': {
                'id': booking.studio.id,
                'name': booking.studio.name,
                'address': booking.studio.address,
                'city': booking.studio.city
            },
            'client': {
                'id': booking.user.id,
                'username': booking.user.username,
                'email': booking.user.email
            },
            'start_time': booking.start_time.isoformat(),
            'end_time': booking.end_time.isoformat(),
            'total_price': float(booking.total_price),
            'status': booking.status,
            'created_at': booking.created_at.isoformat()
        } for booking in bookings]
    })


@bookings_bp.route('/<int:booking_id>/', methods=['GET'])
@login_required
def booking_detail(booking_id):
    """Get booking details"""
    booking = Booking.query.get_or_404(booking_id)
    
    user, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    is_client = booking.user_id == current_user.id
    is_owner = booking.studio.owner_id == current_user.id
    is_admin = current_user.role == 'admin'
    
    if not (is_client or is_owner or is_admin):
        return jsonify({
            'success': False,
            'error': 'Access denied - not authorized to view this booking'
        }), 403
    
    return jsonify({
        'success': True,
        'booking': {
            'id': booking.id,
            'studio': {
                'id': booking.studio.id,
                'name': booking.studio.name,
                'description': booking.studio.description,
                'address': booking.studio.address,
                'city': booking.studio.city,
                'price_per_hour': float(booking.studio.price_per_hour)
            },
            'client': {
                'id': booking.user.id,
                'username': booking.user.username,
                'email': booking.user.email
            },
            'start_time': booking.start_time.isoformat(),
            'end_time': booking.end_time.isoformat(),
            'total_price': float(booking.total_price),
            'status': booking.status,
            'created_at': booking.created_at.isoformat()
        },
        'access': {
            'is_client': is_client,
            'is_owner': is_owner,
            'is_admin': is_admin
        }
    })


@bookings_bp.route('/create/', methods=['POST'])
@login_required
def create_booking():
    """Create new booking with distributed locking"""
    user, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()

    studio_id = request.form.get('studio_id')
    start_time_str = request.form.get('start_time')
    end_time_str = request.form.get('end_time')
    
    if not all([studio_id, start_time_str, end_time_str]):
        return jsonify({
            'success': False,
            'error': 'Missing required fields',
            'required': ['studio_id', 'start_time', 'end_time']
        }), 400
    
    studio = Studio.query.get_or_404(studio_id)
    
    if not studio.is_active:
        return jsonify({
            'success': False,
            'error': 'Studio is not available for booking'
        }), 400
    
    try:
        start_time = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
        end_time = datetime.fromisoformat(end_time_str.replace('Z', '+00:00'))
    except (ValueError, AttributeError) as e:
        return jsonify({
            'success': False,
            'error': 'Invalid datetime format',
            'details': 'Use ISO format: YYYY-MM-DDTHH:MM:SS'
        }), 400
    
    if start_time >= end_time:
        return jsonify({
            'success': False,
            'error': 'End time must be after start time'
        }), 400
    
    if start_time < datetime.utcnow():
        return jsonify({
            'success': False,
            'error': 'Cannot book in the past'
        }), 400
    
    # ============ DISTRIBUTED LOCKING ============
    lock_manager = get_lock_manager()
    lock_key = f"studio:{studio_id}:{start_time.isoformat()}:{end_time.isoformat()}"
    
    # Try to acquire lock
    lock_id = lock_manager.acquire_lock(lock_key, ttl=10)
    
    if not lock_id:
        return jsonify({
            'success': False,
            'error': 'Resource is locked - another booking in progress',
            'details': 'Please try again in a few seconds'
        }), 409
    
    try:
        # Simulate processing delay (for testing concurrent requests)
        time.sleep(2)
        
        # Check for conflicting bookings
        conflicting_bookings = Booking.query.filter(
            Booking.studio_id == studio_id,
            Booking.status != 'cancelled',
            db.or_(
                db.and_(Booking.start_time <= start_time, Booking.end_time > start_time),
                db.and_(Booking.start_time < end_time, Booking.end_time >= end_time),
                db.and_(Booking.start_time >= start_time, Booking.end_time <= end_time)
            )
        ).all()
        
        if conflicting_bookings:
            return jsonify({
                'success': False,
                'error': 'Studio is not available for the requested time',
                'conflicts': [{
                    'id': b.id,
                    'start_time': b.start_time.isoformat(),
                    'end_time': b.end_time.isoformat()
                } for b in conflicting_bookings]
            }), 409
        
        # Calculate total price
        duration_hours = (end_time - start_time).total_seconds() / 3600
        total_price = duration_hours * studio.price_per_hour
        
        # Create booking
        booking = Booking(
            user_id=current_user.id,
            studio_id=studio.id,
            start_time=start_time,
            end_time=end_time,
            total_price=total_price,
            status='confirmed'
        )
        
        db.session.add(booking)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Booking created successfully',
            'lock_info': {
                'lock_acquired': True,
                'lock_key': lock_key,
                'processed_by_replica': True
            },
            'booking': {
                'id': booking.id,
                'studio': {
                    'id': studio.id,
                    'name': studio.name,
                    'address': studio.address,
                    'city': studio.city,
                    'price_per_hour': float(studio.price_per_hour)
                },
                'client': {
                    'id': current_user.id,
                    'username': current_user.username
                },
                'start_time': booking.start_time.isoformat(),
                'end_time': booking.end_time.isoformat(),
                'duration_hours': round(duration_hours, 2),
                'total_price': float(booking.total_price),
                'status': booking.status,
                'created_at': booking.created_at.isoformat()
            }
        }), 201
        
    finally:
        # ALWAYS release lock
        lock_manager.release_lock(lock_key, lock_id)


@bookings_bp.route('/<int:booking_id>/delete/', methods=['DELETE'])
@login_required
def cancel_booking(booking_id):
    """Cancel booking"""
    booking = Booking.query.get_or_404(booking_id)
    
    user, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    is_client = booking.user_id == current_user.id
    is_owner = booking.studio.owner_id == current_user.id
    is_admin = current_user.role == 'admin'
    
    if not (is_client or is_owner or is_admin):
        return jsonify({
            'success': False,
            'error': 'Access denied - not authorized to cancel this booking'
        }), 403
    
    if booking.status == 'cancelled':
        return jsonify({
            'success': False,
            'error': 'Booking is already cancelled'
        }), 400
    
    booking.status = 'cancelled'
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Booking cancelled successfully',
        'booking': {
            'id': booking.id,
            'studio': {
                'id': booking.studio.id,
                'name': booking.studio.name
            },
            'client': {
                'id': booking.user.id,
                'username': booking.user.username
            },
            'start_time': booking.start_time.isoformat(),
            'end_time': booking.end_time.isoformat(),
            'total_price': float(booking.total_price),
            'status': booking.status,
            'cancelled_at': datetime.utcnow().isoformat(),
            'cancelled_by': current_user.role
        }
    })