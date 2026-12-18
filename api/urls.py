from django.urls import path
from . import views

urlpatterns = [
    path('posts/', views.post_list, name='api_post_list'),
    # str et non slug : la vue valide le format, pour un 404 en JSON et compté dans la limite
    path('posts/<str:slug>/', views.post_detail, name='api_post_detail'),
]
