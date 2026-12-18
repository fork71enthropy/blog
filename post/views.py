import html
import re

from django.shortcuts import render, get_object_or_404, redirect
from django.utils.html import strip_tags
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


def post_detail(request, pk):
    post = get_object_or_404(Post, pk=pk)
    post.content_rendered = render_markdown(post.content_post)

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



@login_required
def toggle_post_like(request, pk):
    post = get_object_or_404(Post, pk=pk)
    like, created = Like_post.objects.get_or_create(internaute=request.user, post=post)
    if not created:
        like.delete()
    return redirect('post_detail', pk=post.pk)