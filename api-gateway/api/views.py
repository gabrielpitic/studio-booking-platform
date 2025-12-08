from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.conf import settings
from django.http import JsonResponse
from .models import User, Studio, Equipment, Booking
from .keycloak_auth import token_required, role_required

@api_view(['GET'])
def home(request):
    return Response({
        'message': 'Music Booking Platform API',
        'status': 'running',
        'version': '1.0.0',
        'framework': 'Django'
    })

@api_view(['GET'])
def health(request):
    return Response({'status': 'healthy'})

@api_view(['GET'])
def db_test(request):
    try:
        user_count = User.objects.count()
        studio_count = Studio.objects.count()
        
        return Response({
            'database': 'connected',
            'users': user_count,
            'studios': studio_count
        })
    except Exception as e:
        return Response({
            'database': 'error',
            'message': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def auth_info(request):
    keycloak_url = settings.KEYCLOAK_URL.replace('keycloak', 'localhost')
    realm = settings.KEYCLOAK_REALM
    
    return Response({
        'keycloak_url': keycloak_url,
        'realm': realm,
        'auth_endpoint': f"{keycloak_url}/realms/{realm}/protocol/openid-connect/auth",
        'token_endpoint': f"{keycloak_url}/realms/{realm}/protocol/openid-connect/token",
        'admin_console': f"{keycloak_url}/admin"
    })

@token_required
def protected(request):
    """Protected route - requires valid token"""
    return JsonResponse({
        'message': 'This is a protected route',
        'user': request.user_data
    })

@role_required('admin')
def admin_only(request):
    """Admin only route"""
    return JsonResponse({
        'message': 'Welcome admin!',
        'user': request.user_data
    })

@role_required('owner')
def owner_only(request):
    """owner only route"""
    return JsonResponse({
        'message': 'Welcome owner!',
        'user': request.user_data
    })

@role_required('client')
def client_only(request):
    """Client only route"""
    return JsonResponse({
        'message': 'Welcome client!',
        'user': request.user_data
    })