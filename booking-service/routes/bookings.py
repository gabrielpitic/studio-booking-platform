from flask import Blueprint, request, jsonify
from models import Booking, Studio, User
from extensions import db
from datetime import datetime
from decorators import login_required, role_required, get_current_user

bookings_bp = Blueprint('bookings', __name__)

@bookings_bp.route('/', methods=['GET'])
@login_required
def list_bookings():
    """List bookings - clients see their own, owners see all for their studios"""
    user, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    if current_user.role == 'client':
        # Clients see only their bookings
        bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.created_at.desc()).all()
        context = 'your_bookings'
    elif current_user.role == 'owner':
        # Owners see all bookings for their studios
        owned_studio_ids = [s.id for s in current_user.studios]
        bookings = Booking.query.filter(Booking.studio_id.in_(owned_studio_ids)).order_by(Booking.created_at.desc()).all()
        context = 'studio_bookings'
    else:
        # Admins see everything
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
    
    # Check access rights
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
    """Create new booking with availability validation"""
    user, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()

    studio_id = request.form.get('studio_id')
    start_time_str = request.form.get('start_time')
    end_time_str = request.form.get('end_time')
    
    # Validate required fields
    if not all([studio_id, start_time_str, end_time_str]):
        return jsonify({
            'success': False,
            'error': 'Missing required fields',
            'required': ['studio_id', 'start_time', 'end_time']
        }), 400
    
    # Get studio
    studio = Studio.query.get_or_404(studio_id)
    
    # Check studio is active
    if not studio.is_active:
        return jsonify({
            'success': False,
            'error': 'Studio is not available for booking'
        }), 400
    
    # Parse datetime
    try:
        start_time = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
        end_time = datetime.fromisoformat(end_time_str.replace('Z', '+00:00'))
    except (ValueError, AttributeError) as e:
        return jsonify({
            'success': False,
            'error': 'Invalid datetime format',
            'details': 'Use ISO format: YYYY-MM-DDTHH:MM:SS'
        }), 400
    
    # Validate time range
    if start_time >= end_time:
        return jsonify({
            'success': False,
            'error': 'End time must be after start time'
        }), 400
    
    if start_time < datetime.now(datetime.timezone.utc):
        return jsonify({
            'success': False,
            'error': 'Cannot book in the past'
        }), 400
    
    # Check for conflicting bookings
    conflicting_bookings = Booking.query.filter(
        Booking.studio_id == studio_id,
        Booking.status != 'cancelled',
        db.or_(
            # New booking starts during existing booking
            db.and_(Booking.start_time <= start_time, Booking.end_time > start_time),
            # New booking ends during existing booking
            db.and_(Booking.start_time < end_time, Booking.end_time >= end_time),
            # New booking completely contains existing booking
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
        status='confirmed'  # Since we're not handling payment, directly confirm
    )
    
    db.session.add(booking)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Booking created successfully',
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


@bookings_bp.route('/<int:booking_id>/update/', methods=['PUT'])
@login_required
def update_booking(booking_id):
    """Update booking - clients can modify their own bookings"""
    booking = Booking.query.get_or_404(booking_id)
    
    user, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    # Only the client who made the booking can modify it
    if booking.user_id != current_user.id and current_user.role != 'admin':
        return jsonify({
            'success': False,
            'error': 'Access denied - not your booking'
        }), 403
    
    # Cannot modify cancelled bookings
    if booking.status == 'cancelled':
        return jsonify({
            'success': False,
            'error': 'Cannot modify cancelled booking'
        }), 400
    
    data = request.get_json()
    start_time_str = data.get('start_time')
    end_time_str = data.get('end_time')
    
    if not all([start_time_str, end_time_str]):
        return jsonify({
            'success': False,
            'error': 'Missing required fields',
            'required': ['start_time', 'end_time']
        }), 400
    
    # Parse datetime
    try:
        new_start_time = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
        new_end_time = datetime.fromisoformat(end_time_str.replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        return jsonify({
            'success': False,
            'error': 'Invalid datetime format',
            'details': 'Use ISO format: YYYY-MM-DDTHH:MM:SS'
        }), 400
    
    # Validate time range
    if new_start_time >= new_end_time:
        return jsonify({
            'success': False,
            'error': 'End time must be after start time'
        }), 400
    
    if new_start_time < datetime.utcnow():
        return jsonify({
            'success': False,
            'error': 'Cannot book in the past'
        }), 400
    
    # Check for conflicting bookings (excluding current booking)
    conflicting_bookings = Booking.query.filter(
        Booking.studio_id == booking.studio_id,
        Booking.id != booking.id,
        Booking.status != 'cancelled',
        db.or_(
            db.and_(Booking.start_time <= new_start_time, Booking.end_time > new_start_time),
            db.and_(Booking.start_time < new_end_time, Booking.end_time >= new_end_time),
            db.and_(Booking.start_time >= new_start_time, Booking.end_time <= new_end_time)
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
    
    # Calculate new price
    duration_hours = (new_end_time - new_start_time).total_seconds() / 3600
    new_total_price = duration_hours * booking.studio.price_per_hour
    
    # Update booking
    booking.start_time = new_start_time
    booking.end_time = new_end_time
    booking.total_price = new_total_price
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Booking updated successfully',
        'booking': {
            'id': booking.id,
            'studio': {
                'id': booking.studio.id,
                'name': booking.studio.name
            },
            'start_time': booking.start_time.isoformat(),
            'end_time': booking.end_time.isoformat(),
            'duration_hours': round(duration_hours, 2),
            'total_price': float(booking.total_price),
            'status': booking.status,
            'updated_at': datetime.now(datetime.timezone.utc).isoformat()
        }
    })


@bookings_bp.route('/<int:booking_id>/delete/', methods=['DELETE'])
@login_required
def cancel_booking(booking_id):
    """Cancel booking - clients can cancel their own bookings"""
    booking = Booking.query.get_or_404(booking_id)
    
    user, keycloak_id = get_current_user()
    current_user = User.query.filter_by(keycloak_id=keycloak_id).first()
    
    # Only the client who made the booking or owner can cancel it
    is_client = booking.user_id == current_user.id
    is_owner = booking.studio.owner_id == current_user.id
    is_admin = current_user.role == 'admin'
    
    if not (is_client or is_owner or is_admin):
        return jsonify({
            'success': False,
            'error': 'Access denied - not authorized to cancel this booking'
        }), 403
    
    # Check if already cancelled
    if booking.status == 'cancelled':
        return jsonify({
            'success': False,
            'error': 'Booking is already cancelled'
        }), 400
    
    # Cancel booking (we keep the record but mark as cancelled)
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
            'cancelled_at': datetime.now(datetime.timezone.utc).isoformat(),
            'cancelled_by': current_user.role
        }
    })
