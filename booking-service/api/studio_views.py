from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import render, redirect
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from functools import wraps
from django.db.models import Q, Avg
from datetime import datetime, timedelta
from .models import Studio, User, Booking
from .serializers import (
    StudioListSerializer, 
    StudioDetailSerializer,
    StudioCreateUpdateSerializer
)
import json

def login_required(f):
    @wraps(f)
    def decorated(request, *args, **kwargs):
        if "user_info" not in request.session:
            return redirect('/auth/login')
        return f(request, *args, **kwargs)
    return decorated

def role_required(required_role):
    """Check role from database, not Keycloak session"""
    def wrapper(f):
        @wraps(f)
        def decorated(request, *args, **kwargs):
            if "user_info" not in request.session:
                return redirect('/auth/login')
            
            # Get user from database
            user_info = request.session["user_info"]
            keycloak_id = user_info.get("sub")
            
            try:
                user = User.objects.get(keycloak_id=keycloak_id)
                # Check database role instead of Keycloak role
                if user.role == required_role or user.role == 'admin':
                    return f(request, *args, **kwargs)
            except User.DoesNotExist:
                pass
            
            return render(request, 'access_denied.html')
        return decorated
    return wrapper


@login_required
@role_required('owner')
def my_studios(request):
    """
    GET - List all studios owned by current user
    """
    # Get current user from session
    user_info = request.session.get('user_info')
    keycloak_id = user_info.get('sub')
    
    # Get user from database
    try:
        user = User.objects.get(keycloak_id=keycloak_id)
    except User.DoesNotExist:
        return render(request, 'studios_list.html', {
            'studios': [],
            'error': 'User profile not found'
        })
    
    # Get all studios owned by this user
    studios = Studio.objects.filter(owner=user).order_by('-created_at')
    
    # Check for delete success message
    deleted_studio = request.GET.get('deleted')
    
    return render(request, 'studios_list.html', {
        'studios': studios,
        'deleted_studio': deleted_studio
    })



@login_required
@role_required('owner')
def create_studio(request):
    """
    GET - Show form
    POST - Save to database
    """
    if request.method == 'GET':
        return render(request, 'create_studio.html')
    
    elif request.method == 'POST':
        # Get current user from session
        user_info = request.session.get('user_info')
        keycloak_id = user_info.get('sub')
        
        # Get user from database
        try:
            user = User.objects.get(keycloak_id=keycloak_id)
        except User.DoesNotExist:
            return render(request, 'create_studio.html', {
                'error': 'User profile not found. Please log in again.'
            })
        
        # Get form data
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        address = request.POST.get('address')
        city = request.POST.get('city')
        price_per_hour = request.POST.get('price_per_hour')
        is_active = request.POST.get('is_active') == 'on'
        
        # Create studio
        studio = Studio.objects.create(
            name=name,
            description=description,
            address=address,
            city=city,
            price_per_hour=float(price_per_hour),
            owner=user,
            is_active=is_active
        )
        
        return render(request, 'create_studio.html', {
            'success': f'Studio "{studio.name}" created successfully! ID: {studio.id}'
        })


@login_required
def studio_detail(request, studio_id):
    """
    GET - Display detailed information about a specific studio
    """
    # Get studio or 404
    studio = get_object_or_404(Studio.objects.select_related('owner').prefetch_related('equipment'), id=studio_id)
    
    # Get current user info to check if they're the owner
    user_info = request.session.get('user_info')
    keycloak_id = user_info.get('sub')
    is_owner = False
    
    try:
        current_user = User.objects.get(keycloak_id=keycloak_id)
        is_owner = (studio.owner.id == current_user.id)
    except User.DoesNotExist:
        pass
    
    # Get equipment for this studio
    equipment_list = studio.equipment.all()
    
    return render(request, 'studio_detail.html', {
        'studio': studio,
        'equipment_list': equipment_list,
        'is_owner': is_owner,
        'username': user_info.get('preferred_username', 'User')
    })


@login_required
@role_required('owner')
def update_studio(request, studio_id):
    """
    GET - Show update form with current data
    PUT - Update studio in database (RESTful)
    """
    studio = get_object_or_404(Studio, id=studio_id)
    
    user_info = request.session.get('user_info')
    keycloak_id = user_info.get('sub')
    
    try:
        current_user = User.objects.get(keycloak_id=keycloak_id)
    except User.DoesNotExist:
        return render(request, 'access_denied.html')
    
    if studio.owner.id != current_user.id:
        return render(request, 'access_denied.html')
    
    if request.method == 'GET':
        return render(request, 'update_studio.html', {
            'studio': studio
        })
    
    elif request.method == 'PUT':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        
        # Validate required fields
        if not all([data.get('name'), data.get('address'), data.get('city'), data.get('price_per_hour')]):
            return JsonResponse({'error': 'Please fill in all required fields'}, status=400)
        
        # Validate price
        try:
            price = float(data.get('price_per_hour'))
            if price <= 0:
                raise ValueError()
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Price must be a positive number'}, status=400)
        
        # Update studio
        studio.name = data.get('name')
        studio.description = data.get('description', '')
        studio.address = data.get('address')
        studio.city = data.get('city')
        studio.price_per_hour = price
        studio.is_active = data.get('is_active', False)
        studio.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Studio updated successfully',
            'studio_id': studio.id
        })


@login_required
@role_required('owner')
def delete_studio(request, studio_id):
    """
    GET - Show confirmation page
    DELETE - Delete studio from database (RESTful)
    """
    studio = get_object_or_404(Studio, id=studio_id)
    
    user_info = request.session.get('user_info')
    keycloak_id = user_info.get('sub')
    
    try:
        current_user = User.objects.get(keycloak_id=keycloak_id)
    except User.DoesNotExist:
        return render(request, 'access_denied.html')
    
    if studio.owner.id != current_user.id:
        return render(request, 'access_denied.html')
    
    if request.method == 'GET':
        equipment_count = studio.equipment.count()
        bookings_count = Booking.objects.filter(studio=studio).count()
        
        return render(request, 'delete_studio.html', {
            'studio': studio,
            'equipment_count': equipment_count,
            'bookings_count': bookings_count
        })
    
    elif request.method == 'DELETE':
        studio_name = studio.name
        studio.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Studio "{studio_name}" deleted successfully',
            'studio_name': studio_name
        })
    

@login_required
def studio_availability(request, studio_id):
    """
    GET - Check studio availability
    Query params:
    - start_date: YYYY-MM-DD (default: today)
    - end_date: YYYY-MM-DD (default: today + 7 days)
    - format: 'json' for JSON response, otherwise HTML
    """
    studio = get_object_or_404(Studio.objects.select_related('owner'), id=studio_id)
    
    # Parse date parameters
    try:
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        
        if start_date_str:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        else:
            start_date = datetime.now().date()
        
        if end_date_str:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        else:
            end_date = start_date + timedelta(days=7)
            
    except ValueError:
        if request.GET.get('format') == 'json':
            return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)
        start_date = datetime.now().date()
        end_date = start_date + timedelta(days=7)
    
    # Get bookings for this studio in the date range
    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date, datetime.max.time())
    
    bookings = Booking.objects.filter(
        studio=studio,
        start_time__lte=end_datetime,
        end_time__gte=start_datetime
    ).order_by('start_time')
    
    # Build availability data structure
    availability_data = []
    current_date = start_date
    
    while current_date <= end_date:
        # Operating hours: 9 AM to 9 PM (12 hours)
        day_bookings = []
        
        for booking in bookings:
            booking_date = booking.start_time.date()
            if booking_date == current_date:
                day_bookings.append({
                    'id': booking.id,
                    'start_time': booking.start_time.strftime('%H:%M'),
                    'end_time': booking.end_time.strftime('%H:%M'),
                    'user': booking.user.username,
                    'status': booking.status
                })
        
        availability_data.append({
            'date': current_date.strftime('%Y-%m-%d'),
            'day_name': current_date.strftime('%A'),
            'bookings': day_bookings,
            'is_available': len(day_bookings) == 0
        })
        
        current_date += timedelta(days=1)
    
    # Return JSON for CLI/API access
    if request.GET.get('format') == 'json':
        return JsonResponse({
            'studio_id': studio.id,
            'studio_name': studio.name,
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'availability': availability_data
        }, json_dumps_params={'indent': 2})
    
    # Return HTML for browser
    return render(request, 'studio_availability.html', {
        'studio': studio,
        'start_date': start_date,
        'end_date': end_date,
        'availability_data': availability_data
    })


def all_studios(request):
    """
    Main page - Display all studios from all owners
    """
    # Get all active studios
    studios = Studio.objects.filter(is_active=True).select_related('owner').order_by('-created_at')
    
    # Check if user is logged in
    is_logged_in = 'user_info' in request.session
    username = None
    user_role = None
    
    if is_logged_in:
        user_info = request.session.get('user_info')
        username = user_info.get('preferred_username', 'User')
        
        # Get role from database instead of Keycloak
        keycloak_id = user_info.get('sub')
        try:
            db_user = User.objects.get(keycloak_id=keycloak_id)
            user_role = db_user.role
            username = db_user.username  # Use database username
        except User.DoesNotExist:
            user_role = 'client'
    
    return render(request, 'all_studios.html', {
        'studios': studios,
        'is_logged_in': is_logged_in,
        'username': username,
        'user_role': user_role,
    })