from django import forms
from .models import Comment

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['text']
        labels = {'text': 'Your comment'}
        widgets = {'text': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Share a question or a correction...'})}