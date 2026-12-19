from django.test import TestCase

from ..models import Profile


class AboutPageTests(TestCase):
    def test_affiche_le_titre_about(self):
        Profile.objects.create(pk=1, bio_description='First paragraph.\n\nSecond paragraph.')
        response = self.client.get('/my_profile/')
        self.assertContains(response, '<h1>About</h1>', html=True)
        self.assertContains(response, '<title>About, Opus Symmetry</title>', html=True)
        self.assertContains(
            response,
            '<div><p>First paragraph.</p><p>Second paragraph.</p></div>',
            html=True,
        )
