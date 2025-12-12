from django.urls import path
from . import auth_views, studio_views, equipment_views

urlpatterns = [
    # Main page - all studios
    path('', studio_views.all_studios, name='all_studios'),
    
    # Auth endpoints
    path('auth/login/', auth_views.login, name='login'),
    path('auth/register/', auth_views.register, name='register'),
    path('auth/callback/', auth_views.callback, name='callback'),
    path('auth/logout/', auth_views.logout, name='logout'),
    path('auth/profile/', auth_views.profile, name='profile'),

    # Studio management endpoints
    path('studios/', studio_views.my_studios, name='my_studios'),
    path('studios/create/', studio_views.create_studio, name='create_studio'),
    path('studios/<int:studio_id>/', studio_views.studio_detail, name='studio_detail'),
    path('studios/<int:studio_id>/update/', studio_views.update_studio, name='update_studio'),
    path('studios/<int:studio_id>/delete/', studio_views.delete_studio, name='delete_studio'),
    path('studios/<int:studio_id>/availability/', studio_views.studio_availability, name='studio_availability'),
    
    # Equipment management endpoints
    path('studios/<int:studio_id>/equipment/', equipment_views.studio_equipment_list, name='studio_equipment_list'),
    path('equipment/create/', equipment_views.create_equipment, name='create_equipment'),
    path('equipment/<int:equipment_id>/', equipment_views.equipment_detail, name='equipment_detail'),
    path('equipment/<int:equipment_id>/update/', equipment_views.update_equipment, name='update_equipment'),
    path('equipment/<int:equipment_id>/delete/', equipment_views.delete_equipment, name='delete_equipment'),
    path('equipment/<int:equipment_id>/availability/', equipment_views.equipment_availability, name='equipment_availability'),
]