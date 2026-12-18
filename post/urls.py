from django.urls import path
from . import views

urlpatterns = [
    path('', views.allposts, name='allposts'),
    path('archive/', views.archive, name='archive'),
    path('post/<int:pk>/', views.post_detail, name='post_detail'),
    path('post/<int:pk>/like/', views.toggle_post_like, name='toggle_post_like'),
]