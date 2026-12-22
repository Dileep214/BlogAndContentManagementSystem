from django import forms

from .models import Comment, Subscriber


class SubscriberForm(forms.ModelForm):
    class Meta:
        model = Subscriber
        fields = ('email',)
        widgets = {
            'email': forms.EmailInput(
                attrs={
                    'placeholder': 'Enter your email address',
                    'class': 'glass-input text-sm',
                    'autocomplete': 'email',
                }
            )
        }


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ('body',)
        widgets = {
            'body': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'Share your thoughts on this article...',
                    'class': 'glass-input text-sm resize-none',
                }
            )
        }
