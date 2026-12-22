from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm, SetPasswordForm, UserCreationForm

User = get_user_model()


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label='Email Address',
        widget=forms.TextInput(
            attrs={
                'placeholder': 'Email Address',
                'autocomplete': 'username',
                'class': 'glass-input !rounded-full !pl-11 !pr-4 !py-3 text-sm',
            }
        ),
    )
    password = forms.CharField(
        label='Password',
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                'placeholder': 'Password',
                'autocomplete': 'current-password',
                'class': 'glass-input !rounded-full !pl-11 !pr-11 !py-3 text-sm',
            }
        ),
    )
    remember_me = forms.BooleanField(
        required=False,
        label='Remember me',
        widget=forms.CheckboxInput(
            attrs={
                'class': 'h-4 w-4 rounded border-white/20 bg-white/5 text-indigo-500 focus:ring-indigo-500/40',
            }
        ),
    )


class RegisterForm(UserCreationForm):
    full_name = forms.CharField(
        max_length=150,
        required=True,
        label='Full Name',
        widget=forms.TextInput(
            attrs={
                'placeholder': 'Full Name',
                'autocomplete': 'name',
                'class': 'glass-input !rounded-full !pl-11 !pr-4 !py-3 text-sm',
            }
        ),
    )
    email = forms.EmailField(
        required=True,
        label='Email Address',
        widget=forms.EmailInput(
            attrs={
                'placeholder': 'Email Address',
                'autocomplete': 'email',
                'class': 'glass-input !rounded-full !pl-11 !pr-4 !py-3 text-sm',
            }
        ),
    )
    username = forms.CharField(
        max_length=150,
        required=True,
        label='Username',
        widget=forms.TextInput(
            attrs={
                'placeholder': 'Username',
                'autocomplete': 'username',
                'class': 'glass-input !rounded-full !pl-11 !pr-4 !py-3 text-sm',
            }
        ),
    )
    password1 = forms.CharField(
        label='Password',
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                'placeholder': 'Create Password',
                'autocomplete': 'new-password',
                'class': 'glass-input !rounded-full !pl-11 !pr-11 !py-3 text-sm',
            }
        ),
    )
    password2 = forms.CharField(
        label='Confirm Password',
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                'placeholder': 'Confirm Password',
                'autocomplete': 'new-password',
                'class': 'glass-input !rounded-full !pl-11 !pr-11 !py-3 text-sm',
            }
        ),
    )

    class Meta:
        model = User
        fields = ('full_name', 'username', 'email')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email address already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        full_name = self.cleaned_data['full_name'].strip()
        parts = full_name.split(None, 1)
        user.first_name = parts[0] if parts else ''
        user.last_name = parts[1] if len(parts) > 1 else ''
        # Public registration always starts as Author (never admin/editor).
        user.role = User.Role.AUTHOR
        user.is_active = True
        if commit:
            user.save()
        return user


class StyledPasswordResetForm(PasswordResetForm):
    email = forms.EmailField(
        max_length=254,
        widget=forms.EmailInput(
            attrs={
                'placeholder': 'Email Address',
                'autocomplete': 'email',
                'class': 'glass-input !rounded-full !pl-11 !pr-4 !py-3 text-sm',
            }
        ),
    )


class StyledSetPasswordForm(SetPasswordForm):
    new_password1 = forms.CharField(
        label='New password',
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                'placeholder': 'New password',
                'autocomplete': 'new-password',
                'class': 'glass-input !rounded-full !pl-11 !pr-11 !py-3 text-sm',
            }
        ),
    )
    new_password2 = forms.CharField(
        label='Confirm new password',
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                'placeholder': 'Confirm new password',
                'autocomplete': 'new-password',
                'class': 'glass-input !rounded-full !pl-11 !pr-11 !py-3 text-sm',
            }
        ),
    )
