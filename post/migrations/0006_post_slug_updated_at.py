from django.db import migrations, models
from django.utils import timezone
from django.utils.text import slugify


def fill_slugs(apps, schema_editor):
    """Donne une adresse lisible à chaque article existant, à partir de son titre."""
    Post = apps.get_model('post', 'Post')
    used = set()
    for post in Post.objects.order_by('pk'):
        base = slugify(post.title_post)[:100] or 'post'
        slug, n = base, 2
        while slug in used:
            slug, n = f'{base}-{n}', n + 1
        used.add(slug)
        post.slug = slug
        post.save(update_fields=['slug'])


class Migration(migrations.Migration):

    dependencies = [
        ('post', '0005_post_image'),
    ]

    operations = [
        migrations.AddField(
            model_name='post',
            name='slug',
            field=models.SlugField(blank=True, max_length=120, db_index=False),
        ),
        migrations.AddField(
            model_name='post',
            name='updated_at',
            field=models.DateTimeField(auto_now=True, default=timezone.now),
            preserve_default=False,
        ),
        migrations.RunPython(fill_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='post',
            name='slug',
            field=models.SlugField(
                blank=True, max_length=120, unique=True,
                help_text="Fin de l'adresse de l'article. Laisser vide : rempli à partir du titre. Ne plus le changer une fois publié.",
            ),
        ),
    ]