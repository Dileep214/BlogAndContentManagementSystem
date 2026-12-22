"""Role and ownership permission mixins for the BlogCMS dashboard."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied


class DashboardLoginRequiredMixin(LoginRequiredMixin):
    """Require an authenticated user for every dashboard view."""

    login_url = '/accounts/login/'


class PostPermissionMixin(DashboardLoginRequiredMixin):
    """Allow Admin/Editor to manage any post; Author only their own posts."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        obj = self.get_object()
        if not (request.user.can_manage_all_posts or obj.author_id == request.user.id):
            raise PermissionDenied('You do not have permission to modify this post.')
        return super().dispatch(request, *args, **kwargs)


class AdminOnlyMixin(DashboardLoginRequiredMixin):
    """Restrict view strictly to Admin users (role='admin' or superuser)."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_admin:
            raise PermissionDenied('Admin privileges are required to access this page.')
        return super().dispatch(request, *args, **kwargs)
