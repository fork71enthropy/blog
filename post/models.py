from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from my_profile.models import Profile
from internaute.models import Internaute


# Create your models here.
# We are waiting for 3 models, Category_Subject, Post, Like_post

class Category(models.Model):
    category_name = models.CharField(unique=True,null=False,max_length=100)
    profile = models.ForeignKey(Profile,on_delete=models.CASCADE,related_name='category')
    class Meta:
        verbose_name_plural = 'Categories'
    def __str__(self):
        return self.category_name

class Post(models.Model):
    title_post = models.CharField(unique=True,null=False,max_length=100)
    slug = models.SlugField(
        max_length=120, unique=True, blank=True,
        help_text="Fin de l'adresse de l'article. Laisser vide : rempli à partir du titre. Ne plus le changer une fois publié.",
    )
    date_post = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    category = models.ForeignKey(Category,on_delete=models.CASCADE,related_name='post')
    content_post = models.TextField()
    nb_like_post = models.IntegerField(default=0)
    nb_dislike_post = models.IntegerField(default=0)
    is_archived = models.BooleanField(
        default=False,
        help_text="Cocher pour retirer l'article de l'accueil et le ranger dans les archives.",
    )
    image = models.ImageField(
        upload_to='posts/', blank=True,
        help_text="Graphique principal : couverture sur l'accueil et en tête de l'article.",
    )
    image_alt = models.CharField(
        max_length=200, blank=True,
        help_text="Ce que montre l'image, en une phrase, pour les lecteurs d'écran et les moteurs.",
    )
    image_caption = models.CharField(
        max_length=200, blank=True,
        help_text="Légende sous l'image, par exemple la source des données.",
    )
    takeaway = models.TextField(
        blank=True,
        help_text="Encart « What to remember » : l'essentiel en deux ou trois phrases.",
    )
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self.title_post, Post.objects.exclude(pk=self.pk))
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('post_detail', kwargs={'slug': self.slug})

    def __str__(self):
        return f"post {self.id}: {self.title_post} --- {self.date_post}"


def unique_slug(title, queryset):
    """slugify(titre), avec -2, -3... si l'adresse est déjà prise."""
    base = slugify(title)[:100] or 'post'
    slug, n = base, 2
    while queryset.filter(slug=slug).exists():
        slug, n = f'{base}-{n}', n + 1
    return slug


#Un internaute peut liker(resp disliker) un post max 1 fois, donc pas besoin d'avoir les deux attributs 
#nb_like_post et nb_dislike_post, il faut les mettre directement dans post. Update : Pourquoi ? 
# Je dois quand même savoir qui a liké quoi, c'est pourquoi je garde Like_post avec les deux ids
class Like_post(models.Model):
    internaute = models.ForeignKey(Internaute,on_delete=models.CASCADE,related_name='likes_donnes')
    post = models.ForeignKey(Post,on_delete=models.CASCADE,related_name='likes_recus')
    # related_name est le nom que j'utilise depuis la classe parente (classe entre parenthèse pour accéder)
    # aux objets enfants (attributs)
    '''
    mon_post.likes_recus.all()  # tous les likes de ce post
    mon_internaute.likes_donnes.all()  # tous les posts likés par cet internaute
    '''

    class Meta:
        unique_together = ('internaute', 'post')