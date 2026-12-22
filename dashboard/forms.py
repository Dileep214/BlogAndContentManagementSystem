"""Forms for creating and managing posts and users in the BlogCMS dashboard."""
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from blog.models import Category, Post, Tag

User = get_user_model()


class PostForm(forms.ModelForm):
    """Create/edit blog post form with comma-separated tag chips and SEO fields."""

    tags_input = forms.CharField(
        required=False,
        label='Tags',
        widget=forms.HiddenInput(),
    )

    class Meta:
        model = Post
        fields = (
            'title',
            'content',
            'featured_image',
            'category',
            'status',
            'published_at',
            'meta_title',
            'meta_description',
        )
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'glass-input text-sm sm:text-base',
                'placeholder': 'My Amazing Blog Title',
            }),
            'content': forms.Textarea(attrs={
                'id': 'id_content',
                'class': 'hidden',
                'rows': 12,
            }),
            'featured_image': forms.ClearableFileInput(attrs={
                'class': 'hidden',
                'accept': 'image/jpeg,image/png,image/webp,image/gif',
            }),
            'category': forms.Select(attrs={
                'class': 'glass-input text-sm',
            }),
            'status': forms.Select(attrs={
                'class': 'glass-input text-sm',
            }),
            'published_at': forms.DateTimeInput(
                attrs={
                    'type': 'datetime-local',
                    'class': 'glass-input text-sm',
                },
                format='%Y-%m-%dT%H:%M',
            ),
            'meta_title': forms.TextInput(attrs={
                'class': 'glass-input text-sm',
                'placeholder': 'SEO title (up to 70 characters)',
                'maxlength': 70,
            }),
            'meta_description': forms.Textarea(attrs={
                'class': 'glass-input text-sm',
                'placeholder': 'Brief description shown in search engine results (up to 160 characters)',
                'rows': 3,
                'maxlength': 160,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.order_by('name')
        self.fields['category'].empty_label = 'Select a category'
        self.fields['published_at'].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']
        if self.instance and self.instance.pk:
            self.fields['tags_input'].initial = ','.join(
                self.instance.tags.order_by('name').values_list('name', flat=True)
            )

    def clean_title(self) -> str:
        title = (self.cleaned_data.get('title') or '').strip()
        if not title:
            raise forms.ValidationError('Please enter a post title.')
        return title

    def clean_content(self) -> str:
        content = (self.cleaned_data.get('content') or '').strip()
        # Quill emits "<p><br></p>" for an empty editor.
        if not content or content in {'<p><br></p>', '<p></p>'}:
            raise forms.ValidationError('Please write some content for your post.')
        return content

    def save_tags(self, post: Post) -> None:
        raw = self.cleaned_data.get('tags_input') or ''
        tag_names = []
        seen = set()
        for part in raw.split(','):
            name = part.strip().lower()[:60]
            if name and name not in seen:
                seen.add(name)
                tag_names.append(name)

        tag_objs = []
        for name in tag_names:
            tag = Tag.objects.filter(name__iexact=name).first()
            if not tag:
                tag = Tag.objects.create(name=name)
            tag_objs.append(tag)
        post.tags.set(tag_objs)


class UserCreateForm(forms.ModelForm):
    """Admin-only form to invite/create a new BlogCMS user."""

    password = forms.CharField(
        label='Temporary Password',
        widget=forms.PasswordInput(attrs={
            'class': 'glass-input text-sm',
            'placeholder': 'At least 8 characters',
            'autocomplete': 'new-password',
        }),
    )

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email', 'role', 'is_active', 'avatar')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'glass-input text-sm', 'placeholder': 'First name'}),
            'last_name': forms.TextInput(attrs={'class': 'glass-input text-sm', 'placeholder': 'Last name'}),
            'username': forms.TextInput(attrs={'class': 'glass-input text-sm', 'placeholder': 'username'}),
            'email': forms.EmailInput(attrs={'class': 'glass-input text-sm', 'placeholder': 'user@example.com'}),
            'role': forms.Select(attrs={'class': 'glass-input text-sm'}),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'h-4 w-4 rounded border-white/20 bg-white/5 text-indigo-500 focus:ring-indigo-500/40',
            }),
            'avatar': forms.ClearableFileInput(attrs={
                'class': 'hidden',
                'accept': 'image/jpeg,image/png,image/webp,image/gif',
            }),
        }

    def clean_email(self) -> str:
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('A user with this email already exists.')
        return email

    def clean_password(self) -> str:
        password = self.cleaned_data.get('password') or ''
        validate_password(password)
        return password

    def save(self, commit: bool = True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.set_password(self.cleaned_data['password'])
        if user.role == User.Role.ADMIN:
            user.is_staff = True
        if commit:
            user.save()
        return user


class UserEditForm(forms.ModelForm):
    """Admin-only form to edit an existing user's profile, role, and status."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email', 'role', 'is_active', 'avatar')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'glass-input text-sm', 'placeholder': 'First name'}),
            'last_name': forms.TextInput(attrs={'class': 'glass-input text-sm', 'placeholder': 'Last name'}),
            'username': forms.TextInput(attrs={'class': 'glass-input text-sm', 'placeholder': 'username'}),
            'email': forms.EmailInput(attrs={'class': 'glass-input text-sm', 'placeholder': 'user@example.com'}),
            'role': forms.Select(attrs={'class': 'glass-input text-sm'}),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'h-4 w-4 rounded border-white/20 bg-white/5 text-indigo-500 focus:ring-indigo-500/40',
            }),
            'avatar': forms.ClearableFileInput(attrs={
                'class': 'hidden',
                'accept': 'image/jpeg,image/png,image/webp,image/gif',
            }),
        }

    def __init__(self, *args, acting_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.acting_user = acting_user

    def clean_email(self) -> str:
        email = (self.cleaned_data.get('email') or '').strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('A user with this email already exists.')
        return email

    def clean(self):
        cleaned = super().clean()
        if self.acting_user and self.instance and self.acting_user.pk == self.instance.pk:
            if not cleaned.get('is_active', True):
                self.add_error('is_active', 'You cannot deactivate your own admin account.')
            if cleaned.get('role') != User.Role.ADMIN and not self.instance.is_superuser:
                self.add_error('role', 'You cannot remove Admin role from your own account.')
        return cleaned

    def save(self, commit: bool = True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if user.role == User.Role.ADMIN:
            user.is_staff = True
        if commit:
            user.save()
        return user
