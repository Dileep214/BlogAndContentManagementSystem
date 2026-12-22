"""Class-based views for the BlogCMS dashboard (Screens 4–7)."""
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Q, Sum
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView

from blog.models import Post

from .forms import PostForm, UserCreateForm, UserEditForm
from .mixins import AdminOnlyMixin, DashboardLoginRequiredMixin, PostPermissionMixin

User = get_user_model()


def _scoped_posts(user):
    """Return all posts for Admin/Editor, or only own posts for Author."""
    qs = Post.objects.select_related('category', 'author').prefetch_related('tags')
    if user.can_manage_all_posts:
        return qs
    return qs.filter(author=user)


def _build_weekly_analytics(total_views: int) -> dict:
    """Build a 7-day label + views/visitors series anchored to current total_views.

    Since daily view history is not stored in a separate model, this produces a
    deterministic 7-day trend curve proportional to the user's real total views.
    """
    today = timezone.localdate()
    labels = [(today - timedelta(days=offset)).strftime('%a') for offset in range(6, -1, -1)]
    weights = [0.09, 0.12, 0.14, 0.11, 0.17, 0.16, 0.21]
    visitor_ratio = [0.64, 0.68, 0.66, 0.61, 0.70, 0.67, 0.72]

    if total_views <= 0:
        views_data = [0] * 7
        visitors_data = [0] * 7
    else:
        views_data = [max(1, round(total_views * w)) for w in weights]
        visitors_data = [max(1, round(v * r)) for v, r in zip(views_data, visitor_ratio)]

    return {
        'labels': labels,
        'views': views_data,
        'visitors': visitors_data,
    }


class DashboardOverviewView(DashboardLoginRequiredMixin, TemplateView):
    """Screen 4: Admin/Author dashboard with KPI cards, 7-day chart, and recent posts."""

    template_name = 'dashboard/overview.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        posts_qs = _scoped_posts(self.request.user)

        total_blogs = posts_qs.count()
        published_count = posts_qs.filter(status=Post.Status.PUBLISHED).count()
        draft_count = posts_qs.filter(status=Post.Status.DRAFT).count()
        scheduled_count = posts_qs.filter(status=Post.Status.SCHEDULED).count()
        total_views = posts_qs.aggregate(total=Sum('view_count'))['total'] or 0

        context.update({
            'total_blogs': total_blogs,
            'published_count': published_count,
            'draft_count': draft_count,
            'scheduled_count': scheduled_count,
            'total_views': total_views,
            'analytics_data': _build_weekly_analytics(total_views),
            'recent_posts': posts_qs.order_by('-published_at', '-created_at')[:4],
        })
        return context


class PostListView(DashboardLoginRequiredMixin, ListView):
    """Screen 5: Manage Blogs table with search, status filter, and pagination (5/page)."""

    model = Post
    template_name = 'dashboard/post_list.html'
    context_object_name = 'posts'
    paginate_by = 5

    def get_queryset(self):
        qs = _scoped_posts(self.request.user).order_by('-published_at', '-created_at')
        self.search_query = self.request.GET.get('q', '').strip()
        self.status_filter = self.request.GET.get('status', '').strip()

        if self.search_query:
            qs = qs.filter(
                Q(title__icontains=self.search_query)
                | Q(category__name__icontains=self.search_query)
                | Q(author__first_name__icontains=self.search_query)
                | Q(author__last_name__icontains=self.search_query)
                | Q(author__username__icontains=self.search_query)
            )

        valid_statuses = {choice[0] for choice in Post.Status.choices}
        if self.status_filter in valid_statuses:
            qs = qs.filter(status=self.status_filter)
        else:
            self.status_filter = ''

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.search_query
        context['status_filter'] = self.status_filter
        context['status_choices'] = Post.Status.choices
        return context


class PostCreateView(DashboardLoginRequiredMixin, CreateView):
    """Screen 6: Create a new blog post with rich editor, image preview, tags, and SEO."""

    model = Post
    form_class = PostForm
    template_name = 'dashboard/post_form.html'
    success_url = reverse_lazy('dashboard:post_list')

    def get_initial(self):
        initial = super().get_initial()
        initial['status'] = Post.Status.DRAFT
        return initial

    def form_valid(self, form):
        post = form.save(commit=False)
        post.author = self.request.user

        action = self.request.POST.get('action', '')
        if action == 'draft':
            post.status = Post.Status.DRAFT
        elif action == 'publish':
            post.status = Post.Status.PUBLISHED
            if post.published_at is None:
                post.published_at = timezone.now()
        elif action == 'schedule' and post.published_at is not None:
            post.status = Post.Status.SCHEDULED

        post.save()
        form.save_tags(post)
        self.object = post

        label = dict(Post.Status.choices).get(post.status, post.status)
        messages.success(self.request, f'Post "{post.title}" saved as {label}.')
        return redirect(self.get_success_url())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_edit'] = False
        context['page_heading'] = 'Create New Blog'
        return context


class PostUpdateView(PostPermissionMixin, UpdateView):
    """Screen 6: Edit an existing blog post (Admin/Editor: any, Author: own only)."""

    model = Post
    form_class = PostForm
    template_name = 'dashboard/post_form.html'
    success_url = reverse_lazy('dashboard:post_list')

    def get_queryset(self):
        return Post.objects.select_related('category', 'author').prefetch_related('tags')

    def form_valid(self, form):
        post = form.save(commit=False)

        action = self.request.POST.get('action', '')
        if action == 'draft':
            post.status = Post.Status.DRAFT
        elif action == 'publish':
            post.status = Post.Status.PUBLISHED
            if post.published_at is None:
                post.published_at = timezone.now()
        elif action == 'schedule' and post.published_at is not None:
            post.status = Post.Status.SCHEDULED

        post.save()
        form.save_tags(post)
        self.object = post

        messages.success(self.request, f'Post "{post.title}" updated successfully.')
        return redirect(self.get_success_url())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_edit'] = True
        context['page_heading'] = 'Edit Blog'
        return context


class PostDeleteView(PostPermissionMixin, DeleteView):
    """POST-confirmed post deletion (never deletes on GET)."""

    model = Post
    template_name = 'dashboard/confirm_delete.html'
    success_url = reverse_lazy('dashboard:post_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'item_type': 'Blog Post',
            'item_name': self.object.title,
            'item_meta': f'Status: {self.object.get_status_display()} · {self.object.view_count} views',
            'cancel_url': reverse('dashboard:post_list'),
            'page_heading': 'Delete Post',
        })
        return context

    def form_valid(self, form):
        title = self.object.title
        response = super().form_valid(form)
        messages.success(self.request, f'Post "{title}" was deleted.')
        return response


class UserListView(AdminOnlyMixin, ListView):
    """Screen 7: Admin-only Manage Users table with search and role filter."""

    model = User
    template_name = 'dashboard/user_list.html'
    context_object_name = 'users'
    paginate_by = 10

    def get_queryset(self):
        qs = User.objects.order_by('-date_joined')
        self.search_query = self.request.GET.get('q', '').strip()
        self.role_filter = self.request.GET.get('role', '').strip()

        if self.search_query:
            qs = qs.filter(
                Q(username__icontains=self.search_query)
                | Q(first_name__icontains=self.search_query)
                | Q(last_name__icontains=self.search_query)
                | Q(email__icontains=self.search_query)
            )

        valid_roles = {choice[0] for choice in User.Role.choices}
        if self.role_filter in valid_roles:
            qs = qs.filter(role=self.role_filter)
        else:
            self.role_filter = ''

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.search_query
        context['role_filter'] = self.role_filter
        context['role_choices'] = User.Role.choices
        return context


class UserCreateView(AdminOnlyMixin, CreateView):
    """Admin-only user creation / invite form."""

    model = User
    form_class = UserCreateForm
    template_name = 'dashboard/user_form.html'
    success_url = reverse_lazy('dashboard:user_list')

    def form_valid(self, form):
        user = form.save()
        self.object = user
        messages.success(self.request, f'User "{user.display_name}" was created.')
        return redirect(self.get_success_url())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_edit'] = False
        context['page_heading'] = 'Invite User'
        return context


class UserUpdateView(AdminOnlyMixin, UpdateView):
    """Admin-only edit user form (role, active status, profile, avatar)."""

    model = User
    form_class = UserEditForm
    template_name = 'dashboard/user_form.html'
    success_url = reverse_lazy('dashboard:user_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['acting_user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        user = form.save()
        self.object = user
        messages.success(self.request, f'User "{user.display_name}" updated successfully.')
        return redirect(self.get_success_url())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_edit'] = True
        context['page_heading'] = 'Edit User'
        return context


class UserDeleteView(AdminOnlyMixin, DeleteView):
    """Admin-only POST-confirmed user deletion (blocks self-deletion)."""

    model = User
    template_name = 'dashboard/confirm_delete.html'
    success_url = reverse_lazy('dashboard:user_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'item_type': 'User Account',
            'item_name': self.object.display_name,
            'item_meta': f'{self.object.email} · {self.object.get_role_display()}',
            'cancel_url': reverse('dashboard:user_list'),
            'page_heading': 'Delete User',
        })
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.pk == request.user.pk:
            messages.error(request, 'You cannot delete your own account.')
            return redirect('dashboard:user_list')
        display_name = self.object.display_name
        self.object.delete()
        messages.success(request, f'User "{display_name}" was deleted.')
        return redirect(self.get_success_url())
