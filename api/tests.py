from django.conf import settings
from django.core.cache import caches
from django.test import TestCase, override_settings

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


class APITestCase(TestCase):
    """Vide les caches avant chaque test, pour qu'ils ne s'influencent pas."""
    def setUp(self):
        for alias in settings.CACHES:
            caches[alias].clear()


class PostListAPITest(APITestCase):
    def setUp(self):
        super().setUp()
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


class PostDetailAPITest(APITestCase):
    def setUp(self):
        super().setUp()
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


@override_settings(MCP_API_KEY='test-key')
class RateLimitTest(APITestCase):
    def get(self, ip='203.0.113.1', **headers):
        return self.client.get('/api/posts/', HTTP_X_REAL_IP=ip, **headers)

    def use_up_public_limit(self, **headers):
        for _ in range(30):
            self.assertEqual(self.get(**headers).status_code, 200)

    def test_429_in_json_after_30_requests(self):
        self.use_up_public_limit()
        response = self.get()
        self.assertEqual(response.status_code, 429)
        self.assertIn('error', response.json())
        self.assertEqual(response['Retry-After'], '60')
        self.assertEqual(response['Cache-Control'], 'no-store')

    def test_limit_is_per_ip(self):
        self.use_up_public_limit()
        self.assertEqual(self.get(ip='203.0.113.2').status_code, 200)

    def test_limit_shared_by_list_and_detail(self):
        self.use_up_public_limit()
        response = self.client.get('/api/posts/anything/', HTTP_X_REAL_IP='203.0.113.1')
        self.assertEqual(response.status_code, 429)

    def test_forged_x_forwarded_for_does_not_bypass_limit(self):
        for i in range(30):
            self.get(HTTP_X_FORWARDED_FOR=f'198.51.100.{i}')
        self.assertEqual(self.get(HTTP_X_FORWARDED_FOR='198.51.100.99').status_code, 429)

    def test_without_x_real_ip_uses_last_forwarded_entry(self):
        for i in range(30):
            self.client.get('/api/posts/', HTTP_X_FORWARDED_FOR=f'198.51.100.{i}, 203.0.113.1')
        response = self.client.get('/api/posts/', HTTP_X_FORWARDED_FOR='198.51.100.99, 203.0.113.1')
        self.assertEqual(response.status_code, 429)

    def test_ipv6_counted_by_64_network(self):
        for i in range(30):
            self.get(ip=f'2001:db8::{i + 1:x}')
        self.assertEqual(self.get(ip='2001:db8::ffff').status_code, 429)
        self.assertEqual(self.get(ip='2001:db8:0:1::1').status_code, 200)

    def test_right_key_raises_limit_to_300(self):
        for _ in range(300):
            self.assertEqual(self.get(HTTP_X_API_KEY='test-key').status_code, 200)
        self.assertEqual(self.get(HTTP_X_API_KEY='test-key').status_code, 429)

    def test_hourly_limits(self):
        for scope, limit, headers in (
            ('public', 500, {}),
            ('mcp', 5000, {'HTTP_X_API_KEY': 'test-key'}),
        ):
            with self.subTest(scope=scope):
                caches['ratelimit'].set(f'{scope}:3600:203.0.113.1', limit - 1, timeout=3600)
                self.assertEqual(self.get(**headers).status_code, 200)
                response = self.get(**headers)
                self.assertEqual(response.status_code, 429)
                self.assertEqual(response['Retry-After'], '3600')

    def test_refused_requests_do_not_use_hourly_quota(self):
        self.use_up_public_limit()
        for _ in range(5):
            self.assertEqual(self.get().status_code, 429)
        self.assertEqual(caches['ratelimit'].get('public:3600:203.0.113.1'), 30)

    def test_wrong_key_gives_no_exception(self):
        self.use_up_public_limit(HTTP_X_API_KEY='wrong')
        self.assertEqual(self.get(HTTP_X_API_KEY='wrong').status_code, 429)

    def test_no_exception_when_key_not_configured(self):
        with override_settings(MCP_API_KEY=''):
            self.use_up_public_limit(HTTP_X_API_KEY='')
            self.assertEqual(self.get(HTTP_X_API_KEY='').status_code, 429)


class BoundsTest(APITestCase):
    def setUp(self):
        super().setUp()
        self.category = make_category(make_profile())

    def test_q_length(self):
        for q, status in (('a', 400), ('ab', 200), ('a' * 100, 200), ('a' * 101, 400)):
            with self.subTest(length=len(q)):
                response = self.client.get('/api/posts/', {'q': q})
                self.assertEqual(response.status_code, status)
                if status == 400:
                    self.assertIn('error', response.json())

    def test_q_with_null_character(self):
        self.assertEqual(self.client.get('/api/posts/', {'q': 'a\x00b'}).status_code, 400)

    def test_at_most_50_results(self):
        for i in range(51):
            make_post(self.category, title=f'Battery {i}')
        for url in ('/api/posts/', '/api/posts/?q=battery'):
            with self.subTest(url=url):
                posts = self.client.get(url).json()['posts']
                self.assertEqual(len(posts), 50)
                self.assertEqual(posts[0]['title'], 'Battery 50')

    def test_invalid_slug_404_without_query(self):
        for slug in ('not%20a%20slug', 'a.b', 'caf%C3%A9', 'a' * 121):
            with self.subTest(slug=slug), self.assertNumQueries(0):
                response = self.client.get(f'/api/posts/{slug}/')
                self.assertEqual(response.status_code, 404)
                self.assertIn('error', response.json())


class ResponseCacheTest(APITestCase):
    def setUp(self):
        super().setUp()
        self.post = make_post(make_category(make_profile()), title='Battery storage')

    def test_second_response_comes_from_cache(self):
        for url in ('/api/posts/', '/api/posts/?q=battery', f'/api/posts/{self.post.slug}/'):
            with self.subTest(url=url):
                first = self.client.get(url)
                with self.assertNumQueries(0):
                    second = self.client.get(url)
                self.assertEqual(first.json(), second.json())
                self.assertEqual(second['Cache-Control'], 'public, max-age=300')

    def test_searches_are_cached_separately(self):
        self.assertEqual(len(self.client.get('/api/posts/?q=battery').json()['posts']), 1)
        self.assertEqual(len(self.client.get('/api/posts/?q=nuclear').json()['posts']), 0)
