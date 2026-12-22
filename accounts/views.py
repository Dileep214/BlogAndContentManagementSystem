from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from .forms import LoginForm, RegisterForm, StyledPasswordResetForm, StyledSetPasswordForm

REMEMBER_ME_EXPIRY_SECONDS = 60 * 60 * 24 * 14  # 14 days


def _is_google_oauth_enabled() -> bool:
    return bool(
        getattr(settings, 'GOOGLE_CLIENT_ID', '')
        and getattr(settings, 'GOOGLE_CLIENT_SECRET', '')
    )


class AuthLoginView(LoginView):
    """Screen 3: Tabbed Login / Register card (handles Login POST and renders both tabs)."""

    template_name = 'accounts/auth.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['login_form'] = context.get('form') or LoginForm(self.request)
        context['register_form'] = kwargs.get('register_form') or RegisterForm()
        tab = self.request.GET.get('tab', 'login').lower()
        context['active_tab'] = 'register' if tab == 'register' else 'login'
        context['google_oauth_enabled'] = _is_google_oauth_enabled()
        return context

    def form_valid(self, form):
        remember = form.cleaned_data.get('remember_me')
        response = super().form_valid(form)
        if remember:
            self.request.session.set_expiry(REMEMBER_ME_EXPIRY_SECONDS)
        else:
            self.request.session.set_expiry(0)
        messages.success(self.request, f'Welcome back, {self.request.user.first_name or self.request.user.username}!')
        return response

    def get_success_url(self):
        next_url = self.request.POST.get('next') or self.request.GET.get('next')
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={self.request.get_host()}):
            return next_url
        return reverse_lazy('blog:home')


class RegisterView(View):
    """Handles public registration POST and renders Screen 3 with Register tab active."""

    template_name = 'accounts/auth.html'

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('blog:home')
        return render(
            request,
            self.template_name,
            {
                'login_form': LoginForm(request),
                'register_form': RegisterForm(),
                'active_tab': 'register',
                'google_oauth_enabled': _is_google_oauth_enabled(),
            },
        )

    def post(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('blog:home')
        register_form = RegisterForm(request.POST)
        if register_form.is_valid():
            user = register_form.save()
            login(request, user, backend='accounts.backends.EmailOrUsernameBackend')
            messages.success(request, f'Welcome to BlogCMS, {user.first_name or user.username}!')
            return redirect('blog:home')
        return render(
            request,
            self.template_name,
            {
                'login_form': LoginForm(request),
                'register_form': register_form,
                'active_tab': 'register',
                'google_oauth_enabled': _is_google_oauth_enabled(),
            },
        )


class AuthLogoutView(LogoutView):
    next_page = reverse_lazy('blog:home')


class AuthPasswordResetView(PasswordResetView):
    template_name = 'accounts/password_reset_form.html'
    email_template_name = 'accounts/password_reset_email.txt'
    subject_template_name = 'accounts/password_reset_subject.txt'
    form_class = StyledPasswordResetForm
    success_url = reverse_lazy('accounts:password_reset_done')


class AuthPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'accounts/password_reset_done.html'


class AuthPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/password_reset_confirm.html'
    form_class = StyledSetPasswordForm
    success_url = reverse_lazy('accounts:password_reset_complete')


class AuthPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'accounts/password_reset_complete.html'
