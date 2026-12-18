import html
import json
import re

from django.shortcuts import render, get_object_or_404, redirect
from django.conf import settings
from django.utils.html import strip_tags
from django.utils.safestring import mark_safe
from django.utils.text import Truncator
from .models import Post,Like_post
import markdown
from django.contrib.auth.decorators import login_required
from comment.forms import CommentForm

# Create your views here.


def render_markdown(content):
    return markdown.markdown(
        content,
        extensions=['fenced_code', 'codehilite','tables']
    )


def post_detail_legacy(request, pk):
    """Anciennes adresses /post/15/ : redirection permanente vers /post/<slug>/."""
    post = get_object_or_404(Post, pk=pk)
    return redirect(post, permanent=True)


def structured_data(post, description):
    """Fiche JSON-LD de l'article, lue par Google et les assistants IA."""
    url = settings.SITE_URL + post.get_absolute_url()
    data = {
        '@context': 'https://schema.org',
        '@type': 'BlogPosting',
        'headline': post.title_post,
        'description': description,
        'datePublished': post.date_post.isoformat(),
        'dateModified': post.updated_at.isoformat(),
        'url': url,
        'mainEntityOfPage': url,
        'articleSection': str(post.category),
        'author': {'@type': 'Person', 'name': settings.AUTHOR_NAME, 'url': settings.AUTHOR_URL},
        'publisher': {'@type': 'Organization', 'name': 'Opus Symmetry', 'url': settings.SITE_URL},
    }
    if post.image:
        data['image'] = settings.SITE_URL + post.image.url
    # Échapper < empêche un titre contenant "</script>" de sortir de la balise
    return mark_safe(json.dumps(data, ensure_ascii=False).replace('<', '\\u003c'))


def post_detail(request, slug):
    post = get_object_or_404(Post, slug=slug)
    post.content_rendered = render_markdown(post.content_post)
    description = excerpt(post.content_post, words=30)

    user_has_liked = (
        request.user.is_authenticated
        and post.likes_recus.filter(internaute=request.user).exists()
    )

    liked_comment_ids = set()
    if request.user.is_authenticated:
        liked_comment_ids = set(
            request.user.like_com.values_list('comment_id', flat=True)
        )

    return render(request, 'post/post_detail.html', {
        'post': post,
        'description': description,
        'structured_data': structured_data(post, description),
        'user_has_liked': user_has_liked,
        'liked_comment_ids': liked_comment_ids,
        'comment_form': CommentForm(),
    })


def excerpt(content, words=35):
    """Premier paragraphe de l'article en texte brut, pour les cartes de l'accueil.

    On ignore les titres, le code et les tableaux : seul le premier <p> compte.
    """
    match = re.search(r'<p>(.*?)</p>', render_markdown(content), re.S)
    if not match:
        return ''
    text = html.unescape(strip_tags(match.group(1)))
    return Truncator(' '.join(text.split())).words(words)


def allposts(request):
    posts = list(Post.objects.filter(is_archived=False).select_related('category').order_by('-date_post', '-pk'))
    for post in posts:
        post.excerpt = excerpt(post.content_post)
    has_archive = Post.objects.filter(is_archived=True).exists()
    return render(request, 'post/accueil.html', {
        'featured': posts[0] if posts else None,
        'others': posts[1:],
        'has_archive': has_archive,
    })


def archive(request):
    posts = Post.objects.filter(is_archived=True).order_by('-date_post', '-pk')
    return render(request, 'post/archive.html', {'posts': posts})


def ai_assistants(request):
    return render(request, 'post/ai_assistants.html')



@login_required
def toggle_post_like(request, pk):
    post = get_object_or_404(Post, pk=pk)
    like, created = Like_post.objects.get_or_create(internaute=request.user, post=post)
    if not created:
        like.delete()
    return redirect(post)