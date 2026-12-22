from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import F, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import DetailView, ListView

from .forms import CommentForm, SubscriberForm
from .models import Category, Post, Subscriber, Tag
from .utils import render_post_with_toc


class HomeView(ListView):
    """Screen 1: Public blog home page with hero banner and Featured Articles grid."""

    model = Post
    template_name = 'blog/home.html'
    context_object_name = 'posts'

    def get_queryset(self):
        qs = (
            Post.objects.filter(status=Post.Status.PUBLISHED)
            .select_related('category', 'author')
            .prefetch_related('tags')
            .order_by('-published_at', '-created_at')
        )
        self.search_query = self.request.GET.get('q', '').strip()
        self.active_category = None
        self.active_tag = None
        self.show_all = self.request.GET.get('all') == '1'

        category_slug = self.request.GET.get('category', '').strip()
        if category_slug:
            self.active_category = Category.objects.filter(slug=category_slug).first()
            if self.active_category:
                qs = qs.filter(category=self.active_category)
            else:
                qs = qs.none()

        tag_slug = self.request.GET.get('tag', '').strip()
        if tag_slug:
            self.active_tag = Tag.objects.filter(slug=tag_slug).first()
            if self.active_tag:
                qs = qs.filter(tags=self.active_tag)
            else:
                qs = qs.none()

        if self.search_query:
            qs = qs.filter(
                Q(title__icontains=self.search_query)
                | Q(content__icontains=self.search_query)
                | Q(category__name__icontains=self.search_query)
                | Q(tags__name__icontains=self.search_query)
            ).distinct()

        # Default home screen displays 3 Featured Articles matching the reference layout.
        if not (self.search_query or category_slug or tag_slug or self.show_all):
            qs = qs[:3]

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.search_query
        context['active_category'] = self.active_category
        context['active_tag'] = self.active_tag
        context['show_all'] = self.show_all
        context['categories'] = Category.objects.all()
        context['total_published'] = Post.objects.filter(status=Post.Status.PUBLISHED).count()
        context['is_filtered'] = bool(
            self.search_query
            or self.request.GET.get('category', '').strip()
            or self.request.GET.get('tag', '').strip()
        )
        return context


class PostDetailView(DetailView):
    """Screen 2: Blog detail page with auto-generated TOC, share actions, subscribe card, and view counter."""

    model = Post
    template_name = 'blog/post_detail.html'
    context_object_name = 'post'
    slug_url_kwarg = 'slug'

    def get_queryset(self):
        return (
            Post.objects.select_related('category', 'author')
            .prefetch_related('tags', 'comments__user')
        )

    def get_object(self, queryset=None):
        post = super().get_object(queryset)
        if post.status != Post.Status.PUBLISHED:
            user = self.request.user
            can_preview = user.is_authenticated and (user.can_manage_all_posts or post.author_id == user.id)
            if not can_preview:
                raise Http404('Article not found.')
        return post

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.status == Post.Status.PUBLISHED:
            Post.objects.filter(pk=self.object.pk).update(view_count=F('view_count') + 1)
            self.object.view_count += 1
        context = self.get_context_data(object=self.object)
        return self.render_to_response(context)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        rendered_content, toc_items = render_post_with_toc(self.object.content)
        context['rendered_content'] = rendered_content
        context['toc_items'] = toc_items
        context['subscribe_form'] = SubscriberForm()
        context['comment_form'] = CommentForm()
        context['approved_comments'] = self.object.comments.filter(approved=True).select_related('user')
        context['share_url'] = self.request.build_absolute_uri(self.object.get_absolute_url())
        context['related_posts'] = (
            Post.objects.filter(status=Post.Status.PUBLISHED)
            .exclude(pk=self.object.pk)
            .select_related('category')
            .order_by('-published_at')[:3]
        )
        return context


class SubscribeView(View):
    """Handle newsletter subscription POST from the Blog Detail sidebar card."""

    def post(self, request, *args, **kwargs):
        form = SubscriberForm(request.POST)
        next_url = request.POST.get('next') or reverse('blog:home')
        if not next_url.startswith('/'):
            next_url = reverse('blog:home')

        email = request.POST.get('email', '').strip().lower()
        if email and Subscriber.objects.filter(email__iexact=email).exists():
            messages.info(request, "You're already subscribed to BlogCMS updates!")
            return redirect(next_url)

        if form.is_valid():
            subscriber = form.save(commit=False)
            subscriber.email = subscriber.email.lower()
            subscriber.save()
            messages.success(request, 'Thanks for subscribing! Watch your inbox for new articles.')
        else:
            error_msg = form.errors.get('email', ['Please enter a valid email address.'])[0]
            messages.error(request, error_msg)

        return redirect(next_url)


class CommentCreateView(LoginRequiredMixin, View):
    """Handle basic comment submission on a published post."""

    def post(self, request, slug, *args, **kwargs):
        post = get_object_or_404(Post, slug=slug, status=Post.Status.PUBLISHED)
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.user = request.user
            comment.approved = False
            comment.save()
            messages.success(request, 'Comment submitted! It will appear after moderation.')
        else:
            messages.error(request, 'Please write a comment before submitting.')
        return redirect(f'{post.get_absolute_url()}#comments')
