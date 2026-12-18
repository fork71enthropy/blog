import hashlib

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import validate_slug
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from post.models import Post
from post.views import excerpt

from .protection import error, rate_limit

CACHE_SECONDS = 300
MAX_RESULTS = 50
Q_MIN, Q_MAX = 2, 100


def _post_to_dict(post):
    url = settings.SITE_URL + post.get_absolute_url()
    image = (settings.SITE_URL + post.image.url) if post.image else None
    return {
        'title': post.title_post,
        'slug': post.slug,
        'url': url,
        'category': str(post.category),
        'published': post.date_post.isoformat(),
        'updated': post.updated_at.isoformat(),
        'excerpt': excerpt(post.content_post),
        'image': image,
    }


def _public_json(data):
    response = JsonResponse(data)
    response['Cache-Control'] = f'public, max-age={CACHE_SECONDS}'
    return response


def _is_valid_slug(slug):
    try:
        validate_slug(slug)
    except ValidationError:
        return False
    return len(slug) <= Post._meta.get_field('slug').max_length


@rate_limit
@require_GET
def post_list(request):
    q = request.GET.get('q', '').strip()
    if q and not Q_MIN <= len(q) <= Q_MAX:
        return error(f'q must be between {Q_MIN} and {Q_MAX} characters', 400)
    if '\x00' in q:  # PostgreSQL refuse ce caractère
        return error('q contains an invalid character', 400)

    key = 'api:list:' + hashlib.sha256(q.encode('utf-8', 'replace')).hexdigest()
    data = cache.get(key)
    if data is None:
        qs = Post.objects.filter(is_archived=False).select_related('category')
        if q:
            qs = qs.filter(Q(title_post__icontains=q) | Q(content_post__icontains=q))
        qs = qs.order_by('-date_post', '-pk')[:MAX_RESULTS]
        data = {'posts': [_post_to_dict(p) for p in qs]}
        cache.set(key, data, CACHE_SECONDS)
    return _public_json(data)


@rate_limit
@require_GET
def post_detail(request, slug):
    if not _is_valid_slug(slug):
        return error('Not found', 404)

    key = f'api:detail:{slug}'
    data = cache.get(key)
    if data is None:
        try:
            post = Post.objects.select_related('category').get(slug=slug, is_archived=False)
        except Post.DoesNotExist:
            return error('Not found', 404)
        data = _post_to_dict(post)
        data['takeaway'] = post.takeaway
        data['content'] = post.content_post
        cache.set(key, data, CACHE_SECONDS)
    return _public_json(data)
