from urllib.parse import urlparse

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Post


class SiteSitemap(Sitemap):
    """Toujours https://www.opus-symmetry.fr, quelle que soit l'adresse utilisée pour venir."""
    protocol = urlparse(settings.SITE_URL).scheme

    def get_domain(self, site=None):
        return urlparse(settings.SITE_URL).netloc


class PostSitemap(SiteSitemap):
    def items(self):
        return Post.objects.order_by('-date_post', '-pk')

    def lastmod(self, post):
        return post.updated_at

    def priority(self, post):
        return 0.4 if post.is_archived else 0.8


class StaticSitemap(SiteSitemap):
    priority = 0.5

    def items(self):
        return ['allposts', 'archive', 'my_profile', 'allprojects', 'ai_assistants']

    def location(self, name):
        return reverse(name)


sitemaps = {'posts': PostSitemap, 'pages': StaticSitemap}