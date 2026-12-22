from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from blog.models import Category, Post, Tag

User = get_user_model()


class DashboardPermissionsAndViewsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_u',
            email='admin_u@example.com',
            password='StrongPassword!99',
            role=User.Role.ADMIN,
            first_name='Admin',
            is_staff=True,
        )
        self.editor = User.objects.create_user(
            username='editor_u',
            email='editor_u@example.com',
            password='StrongPassword!99',
            role=User.Role.EDITOR,
            first_name='Editor',
        )
        self.author = User.objects.create_user(
            username='author_u',
            email='author_u@example.com',
            password='StrongPassword!99',
            role=User.Role.AUTHOR,
            first_name='Author',
        )
        self.category = Category.objects.create(name='Technology')
        self.admin_post = Post.objects.create(
            title='Admin Post',
            content='<p>Content by admin</p>',
            category=self.category,
            author=self.admin,
            status=Post.Status.PUBLISHED,
            view_count=1200,
        )
        self.author_post = Post.objects.create(
            title='Author Post',
            content='<p>Content by author</p>',
            category=self.category,
            author=self.author,
            status=Post.Status.DRAFT,
            view_count=50,
        )

    def test_anonymous_redirects_to_login(self):
        for name, kwargs in [
            ('dashboard:home', {}),
            ('dashboard:post_list', {}),
            ('dashboard:post_create', {}),
            ('dashboard:post_edit', {'pk': self.admin_post.pk}),
            ('dashboard:post_delete', {'pk': self.admin_post.pk}),
            ('dashboard:user_list', {}),
            ('dashboard:user_create', {}),
        ]:
            response = self.client.get(reverse(name, kwargs=kwargs))
            self.assertEqual(response.status_code, 302, f'{name} should redirect anonymous users')
            self.assertIn('/accounts/login/', response['Location'])

    def test_admin_can_render_all_dashboard_screens(self):
        self.client.force_login(self.admin)
        for name, kwargs in [
            ('dashboard:home', {}),
            ('dashboard:post_list', {}),
            ('dashboard:post_create', {}),
            ('dashboard:post_edit', {'pk': self.author_post.pk}),
            ('dashboard:post_delete', {'pk': self.author_post.pk}),
            ('dashboard:user_list', {}),
            ('dashboard:user_create', {}),
            ('dashboard:user_edit', {'pk': self.author.pk}),
            ('dashboard:user_delete', {'pk': self.author.pk}),
        ]:
            response = self.client.get(reverse(name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, f'Admin failed GET {name}')

    def test_editor_can_manage_any_post_but_blocked_from_users(self):
        self.client.force_login(self.editor)
        self.assertEqual(self.client.get(reverse('dashboard:home')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard:post_list')).status_code, 200)
        self.assertContains(self.client.get(reverse('dashboard:post_list')), 'Admin Post')
        self.assertEqual(
            self.client.get(reverse('dashboard:post_edit', kwargs={'pk': self.admin_post.pk})).status_code,
            200,
        )
        # User management is admin-only
        self.assertEqual(self.client.get(reverse('dashboard:user_list')).status_code, 403)
        self.assertEqual(self.client.get(reverse('dashboard:user_create')).status_code, 403)
        self.assertEqual(
            self.client.get(reverse('dashboard:user_edit', kwargs={'pk': self.author.pk})).status_code,
            403,
        )

    def test_author_scoped_to_own_posts_and_blocked_from_users(self):
        self.client.force_login(self.author)
        list_resp = self.client.get(reverse('dashboard:post_list'))
        self.assertContains(list_resp, 'Author Post')
        self.assertNotContains(list_resp, 'Admin Post')

        # Can edit own post, 403 on admin's post
        self.assertEqual(
            self.client.get(reverse('dashboard:post_edit', kwargs={'pk': self.author_post.pk})).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('dashboard:post_edit', kwargs={'pk': self.admin_post.pk})).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse('dashboard:post_delete', kwargs={'pk': self.admin_post.pk})).status_code,
            403,
        )
        self.assertEqual(self.client.get(reverse('dashboard:user_list')).status_code, 403)

    def test_create_post_with_tags_and_action_publish(self):
        self.client.force_login(self.author)
        resp = self.client.post(
            reverse('dashboard:post_create'),
            {
                'title': 'New Django Guide',
                'content': '<h2>Intro</h2><p>Hello world</p>',
                'category': self.category.pk,
                'status': Post.Status.DRAFT,
                'tags_input': 'django, python, web',
                'meta_title': 'Django Guide',
                'meta_description': 'Learn Django fast.',
                'action': 'publish',
            },
        )
        self.assertRedirects(resp, reverse('dashboard:post_list'))
        post = Post.objects.get(title='New Django Guide')
        self.assertEqual(post.author, self.author)
        self.assertEqual(post.status, Post.Status.PUBLISHED)
        self.assertIsNotNone(post.published_at)
        self.assertEqual(
            set(post.tags.values_list('name', flat=True)),
            {'django', 'python', 'web'},
        )

    def test_post_delete_requires_post_confirmation(self):
        self.client.force_login(self.admin)
        url = reverse('dashboard:post_delete', kwargs={'pk': self.author_post.pk})
        get_resp = self.client.get(url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertTrue(Post.objects.filter(pk=self.author_post.pk).exists())

        post_resp = self.client.post(url)
        self.assertRedirects(post_resp, reverse('dashboard:post_list'))
        self.assertFalse(Post.objects.filter(pk=self.author_post.pk).exists())

    def test_invalid_image_upload_rejected(self):
        self.client.force_login(self.admin)
        fake_txt = SimpleUploadedFile('evil.png', b'not really an image', content_type='image/png')
        resp = self.client.post(
            reverse('dashboard:post_create'),
            {
                'title': 'Bad Image Post',
                'content': '<p>Testing validation</p>',
                'category': self.category.pk,
                'status': Post.Status.DRAFT,
                'featured_image': fake_txt,
                'action': 'draft',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn('featured_image', resp.context['form'].errors)
        self.assertIn('valid image', resp.context['form'].errors['featured_image'][0].lower())
        self.assertFalse(Post.objects.filter(title='Bad Image Post').exists())

    def test_pagination_five_per_page_and_filters(self):
        for i in range(6):
            Post.objects.create(
                title=f'Extra Post {i}',
                content='<p>Body</p>',
                category=self.category,
                author=self.admin,
                status=Post.Status.PUBLISHED,
            )
        self.client.force_login(self.admin)
        page1 = self.client.get(reverse('dashboard:post_list'))
        self.assertEqual(len(page1.context['posts']), 5)
        page2 = self.client.get(reverse('dashboard:post_list') + '?page=2')
        self.assertEqual(len(page2.context['posts']), 3)

        draft_only = self.client.get(reverse('dashboard:post_list') + '?status=draft')
        self.assertEqual(len(draft_only.context['posts']), 1)
        self.assertEqual(draft_only.context['posts'][0].title, 'Author Post')

    def test_admin_cannot_self_delete_or_self_deactivate(self):
        self.client.force_login(self.admin)
        del_resp = self.client.post(reverse('dashboard:user_delete', kwargs={'pk': self.admin.pk}))
        self.assertRedirects(del_resp, reverse('dashboard:user_list'))
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())

        edit_resp = self.client.post(
            reverse('dashboard:user_edit', kwargs={'pk': self.admin.pk}),
            {
                'first_name': 'Admin',
                'last_name': '',
                'username': self.admin.username,
                'email': self.admin.email,
                'role': User.Role.AUTHOR,
                'is_active': False,
            },
        )
        self.assertEqual(edit_resp.status_code, 200)
        self.assertTrue(edit_resp.context['form'].errors)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)
        self.assertEqual(self.admin.role, User.Role.ADMIN)
