from django.urls import path
from . import views, auth_views

urlpatterns = [
    # Landing and auth
    path('', auth_views.landing, name='landing'),
    path('auth/login/', auth_views.login, name='login'),
    path('auth/callback/', auth_views.callback, name='callback'),
    path('auth/logout/', auth_views.logout, name='logout'),
    path('dashboard/', auth_views.dashboard, name='dashboard'),
    
    # API endpoints
    path('api/', views.home, name='home'),
    path('api/health/', views.health, name='health'),
    path('api/db-test/', views.db_test, name='db_test'),
    path('api/auth/info/', views.auth_info, name='auth_info'),
    path('api/protected/', views.protected, name='protected'),
    path('api/admin-only/', views.admin_only, name='admin_only'),
    path('api/owner-only/', views.owner_only, name='owner_only'),
    path('api/client-only/', views.client_only, name='client_only'),
]