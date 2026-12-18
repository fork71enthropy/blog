from django.conf import settings


def site(request):
    """Rend SITE_URL disponible dans tous les templates (liens canoniques, partage)."""
    return {'SITE_URL': settings.SITE_URL, 'AUTHOR_NAME': settings.AUTHOR_NAME}