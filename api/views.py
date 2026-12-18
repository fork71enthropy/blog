import json

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from post.models import Post
from post.views import excerpt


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


@require_GET
def post_list(request):
    qs = Post.objects.filter(is_archived=False).select_related('category').order_by('-date_post', '-pk')
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(title_post__icontains=q) | qs.filter(content_post__icontains=q)
        qs = qs.distinct().order_by('-date_post', '-pk')
    return JsonResponse({'posts': [_post_to_dict(p) for p in qs]})


@require_GET
def post_detail(request, slug):
    try:
        post = Post.objects.select_related('category').get(slug=slug, is_archived=False)
    except Post.DoesNotExist:
        return JsonResponse({'error': 'Not found'}, status=404)
    data = _post_to_dict(post)
    data['takeaway'] = post.takeaway
    data['content'] = post.content_post
    return JsonResponse(data)
