"""Protection de l'API publique : limite de débit par IP et réponses d'erreur."""
import ipaddress
from functools import wraps

from django.conf import settings
from django.core.cache import caches
from django.http import JsonResponse
from django.utils.crypto import constant_time_compare

WINDOW = 60  # secondes


def error(message, status):
    response = JsonResponse({'error': message}, status=status)
    response['Cache-Control'] = 'no-store'
    return response


def client_ip(request):
    """IP du client derrière le proxy de Railway.

    X-Real-IP est écrit par le proxy, qui écrase la valeur envoyée par le client.
    À défaut, dernière entrée de X-Forwarded-For : la première peut être
    inventée par le client si un proxy ajoute l'IP à la suite au lieu d'écraser.
    """
    candidates = [
        request.headers.get('X-Real-IP', ''),
        request.headers.get('X-Forwarded-For', '').split(',')[-1],
        request.META.get('REMOTE_ADDR', ''),
    ]
    for candidate in candidates:
        try:
            ip = ipaddress.ip_address(candidate.strip())
        except ValueError:
            continue
        if ip.version == 6:
            # Un abonné IPv6 dispose de tout un /64 : on compte par réseau.
            return str(ipaddress.ip_network((int(ip), 64), strict=False))
        return str(ip)
    return 'unknown'


def has_mcp_key(request):
    expected = settings.MCP_API_KEY
    return bool(expected) and constant_time_compare(request.headers.get('X-Api-Key', ''), expected)


def rate_limit(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if has_mcp_key(request):
            scope, limit = 'mcp', settings.API_RATE_LIMIT_MCP
        else:
            scope, limit = 'public', settings.API_RATE_LIMIT
        cache = caches['ratelimit']
        key = f'{scope}:{client_ip(request)}'
        cache.add(key, 0, timeout=WINDOW)
        try:
            count = cache.incr(key)
        except ValueError:  # le compteur vient d'expirer
            cache.set(key, 1, timeout=WINDOW)
            count = 1
        if count > limit:
            response = error('Too many requests', 429)
            response['Retry-After'] = str(WINDOW)
            return response
        return view(request, *args, **kwargs)
    return wrapper
