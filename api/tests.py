import json

from django.test import TestCase
from django.conf import settings

from my_profile.models import Profile
from post.models import Category, Post


def make_profile():
    return Profile.objects.create(bio_description='Test profile')


def make_category(profile):
    return Category.objects.create(category_name='Energy', profile=profile)


def make_post(category, title='Test post', archived=False, content='Hello world. Second sentence.'):
    return Post.objects.create(
        title_post=title,
        category=category,
        content_post=content,
        is_archived=archived,
    )


class PostListAPITest(TestCase):
    def setUp(self):
        profile = make_profile()
        self.category = make_category(profile)
        self.post1 = make_post(self.category, title='Batteries in France')
        self.post2 = make_post(self.category, title='Negative prices explained')
        self.archived = make_post(self.category, title='Old article', archived=True)

    def test_list_excludes_archived(self):
        response = self.client.get('/api/posts/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        slugs = [p['slug'] for p in data['posts']]
        self.assertNotIn(self.archived.slug, slugs)
        self.assertIn(self.post1.slug, slugs)
        self.assertIn(self.post2.slug, slugs)

    def test_list_ordered_most_recent_first(self):
        response = self.client.get('/api/posts/')
        data = response.json()
        dates = [p['published'] for p in data['posts']]
        self.assertEqual(dates, sorted(dates, reverse=True))

    def test_list_fields_present(self):
        response = self.client.get('/api/posts/')
        post = response.json()['posts'][0]
        for field in ('title', 'slug', 'url', 'category', 'published', 'updated', 'excerpt', 'image'):
            self.assertIn(field, post)

    def test_url_is_absolute(self):
        response = self.client.get('/api/posts/')
        post = response.json()['posts'][0]
        self.assertTrue(post['url'].startswith(settings.SITE_URL))

    def test_image_null_when_no_image(self):
        response = self.client.get('/api/posts/')
        post = response.json()['posts'][0]
        self.assertIsNone(post['image'])

    def test_search_q_filters_by_title(self):
        response = self.client.get('/api/posts/?q=Batteries')
        data = response.json()
        self.assertEqual(len(data['posts']), 1)
        self.assertEqual(data['posts'][0]['slug'], self.post1.slug)

    def test_search_q_case_insensitive(self):
        response = self.client.get('/api/posts/?q=batteries')
        data = response.json()
        self.assertEqual(len(data['posts']), 1)

    def test_search_q_filters_by_content(self):
        Post.objects.create(
            title_post='Grid article',
            category=self.category,
            content_post='The grid frequency matters a lot.',
            is_archived=False,
        )
        response = self.client.get('/api/posts/?q=frequency')
        data = response.json()
        self.assertEqual(len(data['posts']), 1)
        self.assertEqual(data['posts'][0]['title'], 'Grid article')

    def test_search_q_excludes_archived(self):
        response = self.client.get('/api/posts/?q=Old')
        data = response.json()
        slugs = [p['slug'] for p in data['posts']]
        self.assertNotIn(self.archived.slug, slugs)

    def test_empty_q_returns_all(self):
        response = self.client.get('/api/posts/?q=')
        data = response.json()
        self.assertEqual(len(data['posts']), 2)


class PostDetailAPITest(TestCase):
    def setUp(self):
        profile = make_profile()
        category = make_category(profile)
        self.post = make_post(category, title='Battery storage', content='Storage is key. Batteries store energy.')
        self.archived = make_post(category, title='Old post', archived=True)

    def test_detail_returns_correct_post(self):
        response = self.client.get(f'/api/posts/{self.post.slug}/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['slug'], self.post.slug)

    def test_detail_has_extra_fields(self):
        response = self.client.get(f'/api/posts/{self.post.slug}/')
        data = response.json()
        self.assertIn('takeaway', data)
        self.assertIn('content', data)

    def test_detail_content_is_raw_markdown(self):
        response = self.client.get(f'/api/posts/{self.post.slug}/')
        data = response.json()
        self.assertEqual(data['content'], self.post.content_post)

    def test_detail_url_is_absolute(self):
        response = self.client.get(f'/api/posts/{self.post.slug}/')
        data = response.json()
        self.assertTrue(data['url'].startswith(settings.SITE_URL))

    def test_detail_404_unknown_slug(self):
        response = self.client.get('/api/posts/does-not-exist/')
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertIn('error', data)

    def test_detail_404_archived_post(self):
        response = self.client.get(f'/api/posts/{self.archived.slug}/')
        self.assertEqual(response.status_code, 404)
