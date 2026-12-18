import shutil
import tempfile
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from django.test import TestCase
from django.urls import reverse

from my_profile.models import Profile
from post.models import Category, Post

PAGES = ['allposts', 'all_quizzes', 'allprojects', 'allbooks', 'my_profile', 'login', 'inscription']


class LayoutTests(TestCase):
    def setUp(self):
        Profile.objects.create(pk=1, bio_description='Hello')

    def test_chaque_page_affiche_le_nouveau_nom(self):
        for name in PAGES:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'Opus Symmetry')
                self.assertNotContains(response, 'devlog')

    def test_visiteur_voit_subscribe_et_sign_in(self):
        response = self.client.get(reverse('allposts'))
        self.assertContains(response, 'Subscribe')
        self.assertContains(response, 'Sign in')

    def test_membre_connecte_voit_sign_out(self):
        user = get_user_model().objects.create_user(
            username='lecteur', email='lecteur@example.com', password='mot-de-passe-test'
        )
        self.client.force_login(user)
        response = self.client.get(reverse('allposts'))
        self.assertContains(response, 'Sign out')
        self.assertNotContains(response, 'Sign in')


class ArchiveTests(TestCase):
    def setUp(self):
        profile = Profile.objects.create(pk=1, bio_description='Hello')
        category = Category.objects.create(category_name='Energy', profile=profile)
        self.current = Post.objects.create(
            title_post='Why French Electricity Prices Go Negative', category=category, content_post='x'
        )
        self.old = Post.objects.create(
            title_post='Deploying Django on Railway', category=category, content_post='x', is_archived=True
        )

    def test_accueil_cache_les_articles_archives(self):
        response = self.client.get(reverse('allposts'))
        self.assertContains(response, self.current.title_post)
        self.assertNotContains(response, self.old.title_post)
        self.assertContains(response, reverse('archive'))

    def test_archive_montre_seulement_les_articles_archives(self):
        response = self.client.get(reverse('archive'))
        self.assertContains(response, self.old.title_post)
        self.assertNotContains(response, self.current.title_post)

    def test_un_article_archive_reste_lisible(self):
        response = self.client.get(reverse('post_detail', args=[self.old.pk]))
        self.assertEqual(response.status_code, 200)

    def test_sans_archive_pas_de_lien(self):
        self.old.delete()
        response = self.client.get(reverse('allposts'))
        self.assertNotContains(response, reverse('archive'))


class HomeTests(TestCase):
    def setUp(self):
        profile = Profile.objects.create(pk=1, bio_description='Hello')
        self.category = Category.objects.create(category_name='Energy', profile=profile)

    def test_dernier_article_en_avant_avec_resume(self):
        Post.objects.create(title_post='Older post', category=self.category, content_post='Old text.')
        Post.objects.create(
            title_post='Newest post', category=self.category,
            content_post='## Intro\n\nBatteries **buy low** and sell high.',
        )
        response = self.client.get(reverse('allposts'))
        self.assertEqual(response.context['featured'].title_post, 'Newest post')
        self.assertEqual([p.title_post for p in response.context['others']], ['Older post'])
        self.assertContains(response, 'Batteries buy low and sell high.')
        self.assertNotContains(response, '**buy low**')

    def test_accueil_vide_ne_plante_pas(self):
        response = self.client.get(reverse('allposts'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No articles yet.')

    def test_resume_ignore_code_et_titres(self):
        Post.objects.create(
            title_post='Code post', category=self.category,
            content_post='## Title\n\nPrices "went" negative.\n\n```python\nprint("x")\n```',
        )
        response = self.client.get(reverse('allposts'))
        self.assertEqual(response.context['featured'].excerpt, 'Prices "went" negative.')


def make_png():
    buffer = BytesIO()
    Image.new('RGB', (40, 25), '#FFD23F').save(buffer, 'PNG')
    return SimpleUploadedFile('chart.png', buffer.getvalue(), content_type='image/png')


MEDIA_TMP = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA_TMP)
class ImageTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_TMP, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        profile = Profile.objects.create(pk=1, bio_description='Hello')
        category = Category.objects.create(category_name='Energy', profile=profile)
        self.post = Post.objects.create(
            title_post='Battery revenue', category=category, content_post='Text.',
            image=make_png(), image_alt='Revenue per MW by month', image_caption='Data: Energy-Charts',
            takeaway='A better forecast is worth money.',
        )

    def test_article_affiche_image_legende_et_encart(self):
        response = self.client.get(reverse('post_detail', args=[self.post.pk]))
        self.assertContains(response, self.post.image.url)
        self.assertContains(response, 'alt="Revenue per MW by month"')
        self.assertContains(response, 'Data: Energy-Charts')
        self.assertContains(response, 'What to remember')

    def test_accueil_affiche_l_image(self):
        response = self.client.get(reverse('allposts'))
        self.assertContains(response, self.post.image.url)

    def test_image_servie_par_django(self):
        response = self.client.get(self.post.image.url)
        self.assertEqual(response.status_code, 200)

    def test_article_sans_image_ni_encart(self):
        self.post.image = ''
        self.post.takeaway = ''
        self.post.save()
        response = self.client.get(reverse('post_detail', args=[self.post.pk]))
        self.assertNotContains(response, '<figure')
        self.assertNotContains(response, 'What to remember')