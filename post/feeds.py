from django.contrib.syndication.views import Feed

from .models import Post
from .views import excerpt


class LatestPostsFeed(Feed):
    """Flux RSS des 20 derniers articles (hors archive)."""
    title = 'Opus Symmetry'
    link = '/'
    description = 'Battery storage, electricity markets and the data behind them.'

    def items(self):
        return Post.objects.filter(is_archived=False).order_by('-date_post', '-pk')[:20]

    def item_title(self, item):
        return item.title_post

    def item_description(self, item):
        return excerpt(item.content_post, words=60)

    def item_pubdate(self, item):
        return item.date_post

    def item_updateddate(self, item):
        return item.updated_at

    def item_categories(self, item):
        return [str(item.category)]