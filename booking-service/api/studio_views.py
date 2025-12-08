from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.db.models import Q, Avg
from datetime import datetime, timedelta
from .models import Studio, User, Booking, Review
from .serializers import (
    StudioListSerializer, 
    StudioDetailSerializer,
    StudioCreateUpdateSerializer,
    ReviewSerializer
)
from .keycloak_auth import token_required, role_required, session_role_required
import logging

logger = logging.getLogger(__name__)


@api_view(['GET'])
def list_studios(request):
    """
    GET /api/studios - List all studios with filtering and pagination
    
    Query parameters:
    - city: Filter by city
    - min_price: Minimum price per hour
    - max_price: Maximum price per hour
    - is_active: Filter active studios (true/false)
    - search: Search in name and description
    - page: Page number (default: 1)
    - page_size: Items per page (default: 10, max: 50)
    """
    queryset = Studio.objects.select_related('owner').prefetch_related('equipment')
    
    # Filtering
    city = request.GET.get('city')
    if city:
        queryset = queryset.filter(city__icontains=city)
    
    min_price = request.GET.get('min_price')
    if min_price:
        try:
            queryset = queryset.filter(price_per_hour__gte=float(min_price))
        except ValueError:
            return Response(
                {'error': 'Invalid min_price parameter'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    max_price = request.GET.get('max_price')
    if max_price:
        try:
            queryset = queryset.filter(price_per_hour__lte=float(max_price))
        except ValueError:
            return Response(
                {'error': 'Invalid max_price parameter'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    is_active = request.GET.get('is_active')
    if is_active:
        queryset = queryset.filter(is_active=is_active.lower() == 'true')
    
    search = request.GET.get('search')
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search) | Q(description__icontains=search)
        )
    
    # Pagination
    try:
        page = int(request.GET.get('page', 1))
        page_size = min(int(request.GET.get('page_size', 10)), 50)
    except ValueError:
        return Response(
            {'error': 'Invalid pagination parameters'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if page < 1 or page_size < 1:
        return Response(
            {'error': 'Page and page_size must be positive'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    start = (page - 1) * page_size
    end = start + page_size
    
    total_count = queryset.count()
    studios = queryset[start:end]
    
    serializer = StudioListSerializer(studios, many=True)
    
    return Response({
        'count': total_count,
        'page': page,
        'page_size': page_size,
        'total_pages': (total_count + page_size - 1) // page_size,
        'results': serializer.data
    })


@api_view(['GET'])
def studio_detail(request, studio_id):
    """
    GET /api/studios/{id} - Get detailed information about a specific studio
    """
    studio = get_object_or_404(
        Studio.objects.select_related('owner').prefetch_related('equipment'),
        id=studio_id
    )
    serializer = StudioDetailSerializer(studio)
    return Response(serializer.data)


@role_required('owner')
def create_studio(request):
    """
    POST /api/studios - Create a new studio (owner only)
    
    Required fields:
    - name: Studio name
    - address: Studio address
    - city: City name
    - price_per_hour: Price per hour (must be > 0)
    
    Optional fields:
    - description: Studio description
    - latitude: Geographic latitude
    - longitude: Geographic longitude
    - is_active: Is studio active (default: true)
    """
    serializer = StudioCreateUpdateSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    # Get the user from Keycloak token
    keycloak_id = request.user_data.get('sub')
    
    try:
        user = User.objects.get(keycloak_id=keycloak_id)
    except User.DoesNotExist:
        return Response(
            {'error': 'User profile not found'}, 
            status=status.HTTP_404_NOT_FOUND
        )
    
    studio = serializer.save(owner=user)
    
    logger.info(f"Studio created: {studio.id} by user {user.username}")
    
    response_serializer = StudioDetailSerializer(studio)
    return Response(response_serializer.data, status=status.HTTP_201_CREATED)


@role_required('owner')
def update_studio(request, studio_id):
    """
    PUT /api/studios/{id} - Update an existing studio (owner only)
    
    All fields from create are optional in update
    """
    studio = get_object_or_404(Studio, id=studio_id)
    
    # Check if the user owns this studio
    keycloak_id = request.user_data.get('sub')
    try:
        user = User.objects.get(keycloak_id=keycloak_id)
    except User.DoesNotExist:
        return Response(
            {'error': 'User profile not found'}, 
            status=status.HTTP_404_NOT_FOUND
        )
    
    if studio.owner_id != user.id:
        return Response(
            {'error': 'You can only update your own studios'}, 
            status=status.HTTP_403_FORBIDDEN
        )
    
    serializer = StudioCreateUpdateSerializer(
        studio, 
        data=request.data, 
        partial=True
    )
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    studio = serializer.save()
    
    logger.info(f"Studio updated: {studio.id} by user {user.username}")
    
    response_serializer = StudioDetailSerializer(studio)
    return Response(response_serializer.data)


@role_required('owner')
def delete_studio(request, studio_id):
    """
    DELETE /api/studios/{id} - Delete a studio (owner only)
    
    Note: This will also delete all associated equipment and bookings
    """
    studio = get_object_or_404(Studio, id=studio_id)
    
    # Check if the user owns this studio
    keycloak_id = request.user_data.get('sub')
    try:
        user = User.objects.get(keycloak_id=keycloak_id)
    except User.DoesNotExist:
        return Response(
            {'error': 'User profile not found'}, 
            status=status.HTTP_404_NOT_FOUND
        )
    
    if studio.owner_id != user.id:
        return Response(
            {'error': 'You can only delete your own studios'}, 
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Check for future bookings
    future_bookings = Booking.objects.filter(
        studio=studio,
        start_time__gt=datetime.now(),
        status__in=['pending', 'confirmed']
    ).count()
    
    if future_bookings > 0:
        return Response(
            {
                'error': 'Cannot delete studio with future bookings',
                'future_bookings_count': future_bookings
            }, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    studio_name = studio.name
    studio.delete()
    
    logger.info(f"Studio deleted: {studio_id} ({studio_name}) by user {user.username}")
    
    return Response(
        {'message': f'Studio "{studio_name}" deleted successfully'}, 
        status=status.HTTP_200_OK
    )


@api_view(['GET'])
def studio_availability(request, studio_id):
    """
    GET /api/studios/{id}/availability - Check studio availability
    
    Query parameters:
    - date: Date to check (YYYY-MM-DD format, default: today)
    - days: Number of days to check (default: 1, max: 30)
    
    Returns time slots and their availability status
    """
    studio = get_object_or_404(Studio, id=studio_id)
    
    # Parse date parameter
    date_str = request.GET.get('date')
    if date_str:
        try:
            start_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Use YYYY-MM-DD'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    else:
        start_date = datetime.now().date()
    
    # Parse days parameter
    try:
        days = min(int(request.GET.get('days', 1)), 30)
    except ValueError:
        return Response(
            {'error': 'Invalid days parameter'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if days < 1:
        return Response(
            {'error': 'Days must be at least 1'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Get bookings for the date range
    end_date = start_date + timedelta(days=days)
    bookings = Booking.objects.filter(
        studio=studio,
        start_time__date__gte=start_date,
        start_time__date__lt=end_date,
        status__in=['pending', 'confirmed']
    ).values('start_time', 'end_time')
    
    # Build availability response
    availability = []
    for day_offset in range(days):
        current_date = start_date + timedelta(days=day_offset)
        
        # Get bookings for this specific day
        day_bookings = [
            {
                'start': b['start_time'].strftime('%H:%M'),
                'end': b['end_time'].strftime('%H:%M')
            }
            for b in bookings 
            if b['start_time'].date() == current_date
        ]
        
        availability.append({
            'date': current_date.isoformat(),
            'is_available': len(day_bookings) < 24,  # Simplified check
            'booked_slots': day_bookings
        })
    
    return Response({
        'studio_id': studio.id,
        'studio_name': studio.name,
        'availability': availability
    })


@api_view(['GET'])
def studio_reviews(request, studio_id):
    """
    GET /api/studios/{id}/reviews - Get all reviews for a studio
    
    Query parameters:
    - page: Page number (default: 1)
    - page_size: Items per page (default: 10, max: 50)
    """
    studio = get_object_or_404(Studio, id=studio_id)
    
    reviews = Review.objects.filter(studio=studio).select_related('user').order_by('-created_at')
    
    # Pagination
    try:
        page = int(request.GET.get('page', 1))
        page_size = min(int(request.GET.get('page_size', 10)), 50)
    except ValueError:
        return Response(
            {'error': 'Invalid pagination parameters'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    start = (page - 1) * page_size
    end = start + page_size
    
    total_count = reviews.count()
    reviews_page = reviews[start:end]
    
    serializer = ReviewSerializer(reviews_page, many=True)
    
    # Calculate statistics
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg']
    
    return Response({
        'count': total_count,
        'page': page,
        'page_size': page_size,
        'total_pages': (total_count + page_size - 1) // page_size,
        'average_rating': round(avg_rating, 1) if avg_rating else None,
        'results': serializer.data
    })


@role_required('client')
def create_review(request, studio_id):
    """
    POST /api/studios/{id}/reviews - Create a review for a studio (client only)
    
    Required fields:
    - rating: Rating (1-5)
    - comment: Review comment
    
    Note: User must have a completed booking at this studio to leave a review
    """
    studio = get_object_or_404(Studio, id=studio_id)
    
    # Get the user
    keycloak_id = request.user_data.get('sub')
    try:
        user = User.objects.get(keycloak_id=keycloak_id)
    except User.DoesNotExist:
        return Response(
            {'error': 'User profile not found'}, 
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Check if user has completed bookings at this studio
    has_booking = Booking.objects.filter(
        user=user,
        studio=studio,
        status='completed',
        end_time__lt=datetime.now()
    ).exists()
    
    if not has_booking:
        return Response(
            {'error': 'You must have a completed booking to leave a review'}, 
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Check if user already reviewed this studio
    existing_review = Review.objects.filter(user=user, studio=studio).first()
    if existing_review:
        return Response(
            {'error': 'You have already reviewed this studio'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    serializer = ReviewSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    review = serializer.save(user=user, studio=studio)
    
    logger.info(f"Review created: {review.id} for studio {studio.id} by user {user.username}")
    
    return Response(
        ReviewSerializer(review).data, 
        status=status.HTTP_201_CREATED
    )