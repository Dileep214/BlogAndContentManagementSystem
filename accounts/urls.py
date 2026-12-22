from django.urls import path

from .views import (
    AuthLoginView,
    AuthLogoutView,
    AuthPasswordResetCompleteView,
    AuthPasswordResetConfirmView,
    AuthPasswordResetDoneView,
    AuthPasswordResetView,
    RegisterView,
)

app_name = 'accounts'

urlpatterns = [
    path('login/', AuthLoginView.as_view(), name='login'),
    path('register/', RegisterView.as_view(), name='register'),
    path('logout/', AuthLogoutView.as_view(), name='logout'),
    path('password-reset/', AuthPasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', AuthPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', AuthPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', AuthPasswordResetCompleteView.as_view(), name='password_reset_complete'),
]
