from django.urls import path
from . import views
from .feeds import LatestPostsFeed

urlpatterns = [
    path('', views.allposts, name='allposts'),
    path('archive/', views.archive, name='archive'),
    path('ai/', views.ai_assistants, name='ai_assistants'),
    path('feed/', LatestPostsFeed(), name='feed'),
    path('post/<int:pk>/like/', views.toggle_post_like, name='toggle_post_like'),
    # Anciennes adresses numériques, redirigées vers la nouvelle
    path('post/<int:pk>/', views.post_detail_legacy, name='post_detail_legacy'),
    path('post/<slug:slug>/', views.post_detail, name='post_detail'),
]