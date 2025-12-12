from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from functools import wraps
from datetime import datetime, timedelta
from .models import Equipment, Studio, User, Booking
from .serializers import EquipmentSerializer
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
def studio_equipment_list(request, studio_id):
    """
    GET /studios/{id}/equipment - List all equipment in a specific studio
    Accessible by all authenticated users
    """
    studio = get_object_or_404(Studio.objects.select_related('owner'), id=studio_id)
    
    # Get all equipment for this studio
    equipment_list = Equipment.objects.filter(studio=studio).order_by('-created_at')
    
    # Check for delete success message
    deleted_equipment = request.GET.get('deleted')
    
    # Check if current user is the owner
    user_info = request.session.get('user_info')
    keycloak_id = user_info.get('sub')
    is_owner = False
    
    try:
        current_user = User.objects.get(keycloak_id=keycloak_id)
        is_owner = (studio.owner.id == current_user.id)
    except User.DoesNotExist:
        pass
    
    # Return JSON for API requests
    if request.GET.get('format') == 'json':
        serializer = EquipmentSerializer(equipment_list, many=True)
        return JsonResponse({
            'studio_id': studio.id,
            'studio_name': studio.name,
            'count': equipment_list.count(),
            'equipment': serializer.data
        }, json_dumps_params={'indent': 2})
    
    # Return HTML for browser
    return render(request, 'equipment_list.html', {
        'studio': studio,
        'equipment_list': equipment_list,
        'is_owner': is_owner,
        'deleted_equipment': deleted_equipment
    })


@login_required
def equipment_detail(request, equipment_id):
    """
    GET /equipment/{id} - Get detailed information about specific equipment
    Accessible by all authenticated users
    """
    equipment = get_object_or_404(
        Equipment.objects.select_related('studio', 'studio__owner'),
        id=equipment_id
    )
    
    # Check if current user is the owner of the studio
    user_info = request.session.get('user_info')
    keycloak_id = user_info.get('sub')
    is_owner = False
    
    try:
        current_user = User.objects.get(keycloak_id=keycloak_id)
        is_owner = (equipment.studio.owner.id == current_user.id)
    except User.DoesNotExist:
        pass
    
    # Return JSON for API requests
    if request.GET.get('format') == 'json':
        serializer = EquipmentSerializer(equipment)
        return JsonResponse(serializer.data, json_dumps_params={'indent': 2})
    
    # Return HTML for browser
    return render(request, 'equipment_detail.html', {
        'equipment': equipment,
        'is_owner': is_owner
    })


@login_required
@role_required('owner')
def create_equipment(request):
    """
    GET - Show form to add equipment to a studio
    POST - Create new equipment (owner only)
    """
    if request.method == 'GET':
        # Get studio_id from query params
        studio_id = request.GET.get('studio_id')
        
        if not studio_id:
            return render(request, 'create_equipment.html', {
                'error': 'Studio ID is required'
            })
        
        # Verify ownership
        studio = get_object_or_404(Studio, id=studio_id)
        user_info = request.session.get('user_info')
        keycloak_id = user_info.get('sub')
        
        try:
            current_user = User.objects.get(keycloak_id=keycloak_id)
            if studio.owner.id != current_user.id:
                return render(request, 'access_denied.html')
        except User.DoesNotExist:
            return render(request, 'access_denied.html')
        
        return render(request, 'create_equipment.html', {
            'studio': studio
        })
    
    elif request.method == 'POST':
        # Get current user
        user_info = request.session.get('user_info')
        keycloak_id = user_info.get('sub')
        
        try:
            current_user = User.objects.get(keycloak_id=keycloak_id)
        except User.DoesNotExist:
            return render(request, 'create_equipment.html', {
                'error': 'User profile not found'
            })
        
        # Get studio and verify ownership
        studio_id = request.POST.get('studio_id')
        studio = get_object_or_404(Studio, id=studio_id)
        
        if studio.owner.id != current_user.id:
            return render(request, 'access_denied.html')
        
        # Get form data
        name = request.POST.get('name')
        equipment_type = request.POST.get('type')
        brand = request.POST.get('brand', '')
        description = request.POST.get('description', '')
        price_per_hour = request.POST.get('price_per_hour')
        is_available = request.POST.get('is_available') == 'on'
        
        # Validate
        if not all([name, equipment_type, price_per_hour]):
            return render(request, 'create_equipment.html', {
                'studio': studio,
                'error': 'Please fill in all required fields'
            })
        
        try:
            price = float(price_per_hour)
            if price <= 0:
                raise ValueError()
        except (ValueError, TypeError):
            return render(request, 'create_equipment.html', {
                'studio': studio,
                'error': 'Price must be a positive number'
            })
        
        # Create equipment
        equipment = Equipment.objects.create(
            name=name,
            type=equipment_type,
            brand=brand,
            description=description,
            price_per_hour=price,
            studio=studio,
            is_available=is_available
        )
        
        return render(request, 'create_equipment.html', {
            'studio': studio,
            'success': f'Equipment "{equipment.name}" added successfully! ID: {equipment.id}'
        })


@login_required
@role_required('owner')
def update_equipment(request, equipment_id):
    """
    GET - Show update form
    PUT - Update equipment (owner only, with ownership validation)
    """
    equipment = get_object_or_404(Equipment.objects.select_related('studio', 'studio__owner'), id=equipment_id)
    
    # Verify ownership
    user_info = request.session.get('user_info')
    keycloak_id = user_info.get('sub')
    
    try:
        current_user = User.objects.get(keycloak_id=keycloak_id)
    except User.DoesNotExist:
        return render(request, 'access_denied.html')
    
    if equipment.studio.owner.id != current_user.id:
        return render(request, 'access_denied.html')
    
    if request.method == 'GET':
        return render(request, 'update_equipment.html', {
            'equipment': equipment
        })
    
    elif request.method == 'PUT':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        
        # Validate required fields
        if not all([data.get('name'), data.get('type'), data.get('price_per_hour')]):
            return JsonResponse({'error': 'Please fill in all required fields'}, status=400)
        
        # Validate price
        try:
            price = float(data.get('price_per_hour'))
            if price <= 0:
                raise ValueError()
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Price must be a positive number'}, status=400)
        
        # Update equipment
        equipment.name = data.get('name')
        equipment.type = data.get('type')
        equipment.brand = data.get('brand', '')
        equipment.description = data.get('description', '')
        equipment.price_per_hour = price
        equipment.is_available = data.get('is_available', False)
        equipment.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Equipment updated successfully',
            'equipment_id': equipment.id
        })


@login_required
@role_required('owner')
def delete_equipment(request, equipment_id):
    """
    GET - Show confirmation page
    DELETE - Delete equipment (owner only, with ownership validation)
    """
    equipment = get_object_or_404(Equipment.objects.select_related('studio', 'studio__owner'), id=equipment_id)
    
    # Verify ownership
    user_info = request.session.get('user_info')
    keycloak_id = user_info.get('sub')
    
    try:
        current_user = User.objects.get(keycloak_id=keycloak_id)
    except User.DoesNotExist:
        return render(request, 'access_denied.html')
    
    if equipment.studio.owner.id != current_user.id:
        return render(request, 'access_denied.html')
    
    if request.method == 'GET':
        # Check if equipment is referenced in any bookings
        # Note: In the current model, bookings are linked to studios, not equipment
        # If you add equipment booking functionality, check here
        
        return render(request, 'delete_equipment.html', {
            'equipment': equipment
        })
    
    elif request.method == 'DELETE':
        equipment_name = equipment.name
        studio_id = equipment.studio.id
        equipment.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Equipment "{equipment_name}" deleted successfully',
            'equipment_name': equipment_name,
            'studio_id': studio_id
        })


@login_required
def equipment_availability(request, equipment_id):
    """
    GET /equipment/{id}/availability - Check equipment availability
    Query params:
    - start_date: YYYY-MM-DD (default: today)
    - end_date: YYYY-MM-DD (default: today + 7 days)
    - format: 'json' for JSON response, otherwise HTML
    """
    equipment = get_object_or_404(
        Equipment.objects.select_related('studio', 'studio__owner'),
        id=equipment_id
    )
    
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
    
    # Build availability response
    availability_data = {
        'equipment_id': equipment.id,
        'equipment_name': equipment.name,
        'equipment_type': equipment.type,
        'brand': equipment.brand,
        'studio_name': equipment.studio.name,
        'is_available': equipment.is_available,
        'price_per_hour': float(equipment.price_per_hour),
        'start_date': start_date.strftime('%Y-%m-%d'),
        'end_date': end_date.strftime('%Y-%m-%d')
    }
    
    # Return JSON for API requests
    if request.GET.get('format') == 'json':
        return JsonResponse(availability_data, json_dumps_params={'indent': 2})
    
    # Return HTML for browser
    return render(request, 'equipment_availability.html', {
        'equipment': equipment,
        'start_date': start_date,
        'end_date': end_date,
        'availability_data': availability_data
    })