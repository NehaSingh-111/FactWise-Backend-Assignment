
from django.urls import path
from . import views

urlpatterns = [
    path('users/', views.users_api, name='users_api'),
    path('teams/', views.teams_api, name='teams_api'),
    path('boards/', views.boards_api, name='boards_api'),
]
