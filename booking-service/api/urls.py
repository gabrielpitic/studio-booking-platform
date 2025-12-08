from django.urls import path
from . import auth_views, studio_views

urlpatterns = [
    # Landing and auth
    path('', auth_views.landing, name='landing'),
    path('auth/login/', auth_views.login, name='login'),
    path('auth/register/', auth_views.register, name='register'),
    path('auth/callback/', auth_views.callback, name='callback'),
    path('auth/logout/', auth_views.logout, name='logout'),
    path('dashboard/', auth_views.dashboard, name='dashboard'),

    # Studio management endpoints
    path('studios/', studio_views.list_studios, name='list_studios'),
    path('studios/create/', studio_views.create_studio, name='create_studio'),
    path('studios/<int:studio_id>/', studio_views.studio_detail, name='studio_detail'),
    path('studios/<int:studio_id>/update/', studio_views.update_studio, name='update_studio'),
    path('studios/<int:studio_id>/delete/', studio_views.delete_studio, name='delete_studio'),
    path('studios/<int:studio_id>/availability/', studio_views.studio_availability, name='studio_availability'),
    path('studios/<int:studio_id>/reviews/', studio_views.studio_reviews, name='studio_reviews'),
    path('studios/<int:studio_id>/reviews/create/', studio_views.create_review, name='create_review'),
]