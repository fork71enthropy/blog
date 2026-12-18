from django.contrib import admin
from .models import Category,Post,Like_post


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ['title_post', 'category', 'date_post', 'is_archived']
    list_editable = ['is_archived']
    list_filter = ['is_archived', 'category']


admin.site.register(Category)
admin.site.register(Like_post)