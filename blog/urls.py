"""
URL configuration for blog project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse
from django.views.static import serve

from post.sitemaps import sitemaps


def media(request, path):
    # Django sert lui-même les images envoyées depuis l'admin :
    # suffisant pour le trafic d'un blog, sans service externe.
    return serve(request, path, document_root=settings.MEDIA_ROOT)


def robots_txt(request):
    # Tous les robots sont les bienvenus, y compris ceux des assistants IA
    # (GPTBot, ClaudeBot, PerplexityBot...) : un seul groupe "*" les couvre tous.
    lines = [
        'User-agent: *',
        'Allow: /',
        'Disallow: /internaute/',
        'Disallow: /comment/',
        '',
        f'Sitemap: {settings.SITE_URL}/sitemap.xml',
    ]
    return HttpResponse('\n'.join(lines) + '\n', content_type='text/plain')


urlpatterns = [
    path('robots.txt', robots_txt),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
    path(settings.ADMIN_URL, admin.site.urls),
    path('',include('post.urls')),
    path('my_profile/',include('my_profile.urls')),
    path('internaute/',include('internaute.urls')),
    path('comment/',include('comment.urls')),
    path('quiz/', include('quiz.urls')),
    path('api/', include('api.urls')),
    re_path(r'^media/(?P<path>.*)$', media),
]