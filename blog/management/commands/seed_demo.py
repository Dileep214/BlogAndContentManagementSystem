"""Seed demo data for BlogCMS matching the UI reference image.

Seeds:
- 3 users: Ajay Kumar (admin), Sai Teja (author), Suresh (editor)
- 4 categories: Technology, Lifestyle, Health, Tech
- Tags: web, coding, tech, ai, productivity, travel, wellness, python
- 5 posts: 3 Published, 1 Draft, 1 Scheduled
- 3 subscribers and 3 comments

Usage:
    python manage.py seed_demo
"""
import io
import os
from datetime import datetime, timezone as dt_timezone

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw

from blog.models import Category, Comment, Post, Subscriber, Tag

User = get_user_model()


def _make_cover_image(
    filename: str,
    top_color: tuple[int, int, int],
    bottom_color: tuple[int, int, int],
    accent_a: tuple[int, int, int],
    accent_b: tuple[int, int, int],
    style: str = 'mountain',
    size: tuple[int, int] = (1200, 675),
) -> ContentFile:
    """Generate a rich dark landscape/tech cover image matching the reference cards."""
    width, height = size
    img = Image.new('RGB', size, top_color)
    draw = ImageDraw.Draw(img, 'RGBA')

    # Sky / background gradient
    for y in range(height):
        ratio = y / max(1, height - 1)
        r = int(top_color[0] + (bottom_color[0] - top_color[0]) * ratio)
        g = int(top_color[1] + (bottom_color[1] - top_color[1]) * ratio)
        b = int(top_color[2] + (bottom_color[2] - top_color[2]) * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    if style == 'mountain':
        # Glowing sunset horizon
        draw.ellipse((int(width * 0.34), int(height * 0.28), int(width * 0.66), int(height * 0.72)), fill=(*accent_a, 105))
        draw.ellipse((int(width * 0.20), int(height * 0.36), int(width * 0.80), int(height * 0.78)), fill=(*accent_b, 55))
        # Distant mountain range
        draw.polygon(
            [
                (0, int(height * 0.68)),
                (int(width * 0.16), int(height * 0.44)),
                (int(width * 0.32), int(height * 0.58)),
                (int(width * 0.50), int(height * 0.36)),
                (int(width * 0.68), int(height * 0.54)),
                (int(width * 0.84), int(height * 0.39)),
                (width, int(height * 0.60)),
                (width, height),
                (0, height),
            ],
            fill=(15, 22, 52, 235),
        )
        # Foreground ridge
        draw.polygon(
            [
                (0, int(height * 0.76)),
                (int(width * 0.22), int(height * 0.56)),
                (int(width * 0.46), int(height * 0.70)),
                (int(width * 0.75), int(height * 0.52)),
                (width, int(height * 0.72)),
                (width, height),
                (0, height),
            ],
            fill=(9, 13, 28, 245),
        )
        # Calm lake reflection band
        draw.rectangle((0, int(height * 0.70), width, height), fill=(11, 16, 36, 175))
        draw.ellipse((int(width * 0.36), int(height * 0.68), int(width * 0.64), int(height * 0.86)), fill=(*accent_a, 70))
    elif style == 'ai':
        # Glowing cyan neural rings
        cx, cy = width // 2, height // 2
        draw.ellipse((cx - 260, cy - 260, cx + 260, cy + 260), fill=(*accent_a, 35))
        draw.ellipse((cx - 170, cy - 170, cx + 170, cy + 170), outline=(*accent_a, 180), width=4)
        draw.ellipse((cx - 110, cy - 110, cx + 110, cy + 110), outline=(*accent_b, 165), width=3)
        for angle_pt in [(cx - 240, cy - 90), (cx + 220, cy - 110), (cx - 200, cy + 120), (cx + 230, cy + 90)]:
            draw.line([(cx, cy), angle_pt], fill=(*accent_a, 110), width=2)
            draw.ellipse((angle_pt[0] - 10, angle_pt[1] - 10, angle_pt[0] + 10, angle_pt[1] + 10), fill=(*accent_a, 210))
    else:
        # Clean abstract desk / code aesthetic
        draw.ellipse((int(width * 0.52), -140, int(width * 1.02), int(height * 0.78)), fill=(*accent_a, 65))
        draw.ellipse((-120, int(height * 0.35), int(width * 0.45), int(height * 1.2)), fill=(*accent_b, 52))
        draw.rounded_rectangle((110, 110, width - 110, height - 110), radius=28, outline=(255, 255, 255, 38), width=2)
        for i, bar_w in enumerate((420, 560, 340, 480)):
            y_pos = 210 + i * 58
            color = (*accent_a, 160) if i % 2 == 0 else (*accent_b, 130)
            draw.rounded_rectangle((180, y_pos, 180 + bar_w, y_pos + 20), radius=10, fill=color)

    buffer = io.BytesIO()
    img.save(buffer, format='PNG', optimize=True)
    return ContentFile(buffer.getvalue(), name=filename)


def _make_avatar(
    filename: str,
    color_a: tuple[int, int, int],
    color_b: tuple[int, int, int],
    size: int = 256,
) -> ContentFile:
    """Generate a crisp circular-friendly gradient avatar."""
    img = Image.new('RGB', (size, size), color_a)
    draw = ImageDraw.Draw(img)
    for y in range(size):
        ratio = y / max(1, size - 1)
        r = int(color_a[0] + (color_b[0] - color_a[0]) * ratio)
        g = int(color_a[1] + (color_b[1] - color_a[1]) * ratio)
        b = int(color_a[2] + (color_b[2] - color_a[2]) * ratio)
        draw.line([(0, y), (size, y)], fill=(r, g, b))
    draw.ellipse((int(size * 0.28), int(size * 0.18), int(size * 0.72), int(size * 0.62)), fill=(255, 255, 255))
    draw.pieslice((int(size * 0.12), int(size * 0.60), int(size * 0.88), int(size * 1.24)), 180, 360, fill=(255, 255, 255))

    buffer = io.BytesIO()
    img.save(buffer, format='PNG', optimize=True)
    return ContentFile(buffer.getvalue(), name=filename)


POST_BODIES = {
    'future-of-web-development': """
<p>Web development is constantly evolving, and the future looks brighter than ever. With the rise of AI, better tools and modern frameworks, developers can build more powerful, accessible, and user-friendly applications.</p>
<p>In this article, we'll explore the key trends shaping the future of web development and what you can expect in the coming years.</p>
<h2>Key Trends</h2>
<p>AI-powered development tools, server-first architectures, and edge-ready deployments are reducing boilerplate while raising the bar for polish and responsiveness.</p>
<ul>
  <li>AI-Powered Development Tools that speed up refactoring and reviews</li>
  <li>Lean server-rendered templates paired with focused client interactivity</li>
  <li>Design systems built around dark glassmorphism and high contrast</li>
</ul>
<h2>Modern Frameworks</h2>
<p>Pairing Django 5 class-based views with Tailwind CSS and Alpine.js lets teams ship cohesive dashboards and editorial platforms without maintaining bloated build pipelines.</p>
<h3>Performance &amp; Accessibility</h3>
<p>Semantic HTML, clear keyboard focus states, readable typography, and optimized image uploads ensure every reader gets a fast experience on desktop and mobile alike.</p>
<h2>Conclusion</h2>
<p>The best web stacks combine pragmatic fundamentals with modern craftsmanship. Start with solid models and clean architecture, then layer visual polish intentionally.</p>
""",
    'ai-tools-for-productivity': """
<p>Practical AI workflows can save hours every week when used thoughtfully. The goal is not replacing human judgment—it is eliminating repetitive friction so teams stay focused on deep, creative work.</p>
<h2>Structuring Your Daily Workflow</h2>
<p>Begin by automating routine summaries, outline generation, and tagging suggestions, while keeping final editorial voice and factual verification firmly in human hands.</p>
<h2>Top Tool Categories</h2>
<p>Research assistants, drafting companions, and smart search utilities deliver the biggest wins when integrated seamlessly into the tools you already open every day.</p>
<h3>Measuring Time Saved</h3>
<p>Track how long it takes to move an article from rough draft to published post, and refine prompts wherever editing still feels slow.</p>
<h2>Conclusion</h2>
<p>Adopt one focused workflow at a time, document what works, and let thoughtful tooling amplify your team's output.</p>
""",
    'travel-more-worry-less': """
<p>Taking time to explore new landscapes resets perspective and fuels creativity. With a calm packing checklist and flexible itineraries, traveling feels restorative instead of stressful.</p>
<h2>Planning Light</h2>
<p>Choose fewer destinations and linger longer in each place. Slower schedules leave room for spontaneous detours and genuine rest.</p>
<h2>Essentials Before You Go</h2>
<p>Keep travel documents backed up offline, pack versatile layers for changing mountain weather, and save offline maps before stepping away from city Wi-Fi.</p>
<h2>Bringing Stories Home</h2>
<p>Capture short field notes each evening while details are fresh—those reflections become memorable essays long after the trip ends.</p>
""",
    'healthy-lifestyle-tips': """
<p>Sustainable energy comes from small daily habits stacked consistently over months rather than dramatic overnight overhauls.</p>
<h2>Sleep &amp; Recovery</h2>
<p>Consistent sleep windows, reduced late-night screen brightness, and a calm wind-down routine pay immediate dividends in focus and mood.</p>
<h2>Movement During Workdays</h2>
<p>Short brisk walks between deep-work sessions protect posture, clear mental fog, and keep creative writing sessions sharp.</p>
<h3>Simple Nutrition Anchors</h3>
<p>Stay hydrated, prioritize whole foods, and prepare easy balanced meals ahead of busy publishing weeks.</p>
<h2>Conclusion</h2>
<p>Start with one realistic habit this week and let steady progress compound naturally.</p>
""",
    'mastering-python': """
<p>Python rewards clarity. Writing expressive data models, clean helper functions, and predictable error handling keeps growing web codebases effortless to maintain.</p>
<h2>Clean Project Structure</h2>
<p>Separate configuration from code using environment variables, group domain logic into cohesive Django apps, and validate inputs early at the form and model boundary.</p>
<h2>Testing &amp; Reliability</h2>
<p>Lean automated tests for permissions, slug collisions, and file upload validation catch regressions before they ever reach production.</p>
<h3>Idiomatic Patterns</h3>
<p>Prefer descriptive names, focused class-based views, and context-aware queries with select_related and prefetch_related to keep page renders fast.</p>
<h2>Looking Ahead</h2>
<p>Once scheduled, this guide will walk through practical refactoring patterns used in production Django applications.</p>
""",
}


class Command(BaseCommand):
    help = 'Seed BlogCMS with demo users, categories, tags, posts, subscribers, and comments matching the UI reference.'

    def handle(self, *args, **options):
        demo_password = os.environ.get('SEED_DEMO_PASSWORD') or 'ChangeMe123!'

        # 1. Users (matches Screen 7: Ajay Kumar, Sai Teja, Suresh)
        users_spec = [
            {
                'username': 'ajay',
                'email': 'ajay@gmail.com',
                'first_name': 'Ajay',
                'last_name': 'Kumar',
                'role': User.Role.ADMIN,
                'is_staff': True,
                'is_superuser': True,
                'date_joined': datetime(2026, 12, 1, 9, 0, tzinfo=dt_timezone.utc),
                'avatar_colors': ((99, 102, 241), (124, 58, 237)),
            },
            {
                'username': 'saiteja',
                'email': 'saiteja@gmail.com',
                'first_name': 'Sai',
                'last_name': 'Teja',
                'role': User.Role.AUTHOR,
                'is_staff': False,
                'is_superuser': False,
                'date_joined': datetime(2026, 11, 28, 10, 30, tzinfo=dt_timezone.utc),
                'avatar_colors': ((37, 99, 235), (34, 211, 238)),
            },
            {
                'username': 'suresh',
                'email': 'suresh@gmail.com',
                'first_name': 'Suresh',
                'last_name': '',
                'role': User.Role.EDITOR,
                'is_staff': False,
                'is_superuser': False,
                'date_joined': datetime(2026, 11, 25, 14, 15, tzinfo=dt_timezone.utc),
                'avatar_colors': ((234, 88, 12), (245, 158, 11)),
            },
        ]

        users = {}
        created_users = 0
        for spec in users_spec:
            colors = spec.pop('avatar_colors')
            user, created = User.objects.get_or_create(
                username=spec['username'],
                defaults=spec,
            )
            if created:
                user.set_password(demo_password)
                user.save()
                created_users += 1
            if not user.avatar:
                avatar_file = _make_avatar(f'{user.username}.png', colors[0], colors[1])
                user.avatar.save(f'{user.username}.png', avatar_file, save=True)
            users[user.username] = user

        # 2. Categories (matches Screen 5 pills)
        category_names = ['Technology', 'Lifestyle', 'Health', 'Tech']
        categories = {}
        created_categories = 0
        for name in category_names:
            category, created = Category.objects.get_or_create(name=name)
            if created:
                created_categories += 1
            categories[name] = category

        # 3. Tags (matches Screen 6 tag chips)
        tag_names = ['web', 'coding', 'tech', 'ai', 'productivity', 'travel', 'wellness', 'python']
        tags = {}
        for name in tag_names:
            tag, _ = Tag.objects.get_or_create(name=name)
            tags[name] = tag

        # 4. Posts (exact 5 rows matching Screen 5: 3 Published, 1 Draft, 1 Scheduled)
        posts_spec = [
            {
                'title': 'The Future of Web Development',
                'body_key': 'future-of-web-development',
                'category': 'Technology',
                'tags': ['web', 'coding', 'tech'],
                'author': users['ajay'],
                'status': Post.Status.PUBLISHED,
                'published_at': datetime(2026, 12, 20, 10, 0, tzinfo=dt_timezone.utc),
                'view_count': 12500,
                'meta_title': 'The Future of Web Development — BlogCMS',
                'meta_description': 'Explore the key trends, AI tools, and modern frameworks shaping the future of web development.',
                'cover': ('future-web-dev.png', (28, 22, 68), (11, 16, 32), (249, 115, 22), (124, 58, 237), 'mountain'),
            },
            {
                'title': 'AI Tools for Productivity',
                'body_key': 'ai-tools-for-productivity',
                'category': 'Technology',
                'tags': ['ai', 'productivity', 'tech'],
                'author': users['saiteja'],
                'status': Post.Status.PUBLISHED,
                'published_at': datetime(2026, 12, 10, 9, 0, tzinfo=dt_timezone.utc),
                'view_count': 8700,
                'meta_title': 'AI Tools for Productivity — BlogCMS',
                'meta_description': 'Practical AI workflows that help writers and engineering teams ship better work faster.',
                'cover': ('ai-tools-productivity.png', (10, 20, 52), (9, 13, 28), (34, 211, 238), (99, 102, 241), 'ai'),
            },
            {
                'title': 'Travel More, Worry Less',
                'body_key': 'travel-more-worry-less',
                'category': 'Lifestyle',
                'tags': ['travel', 'wellness'],
                'author': users['suresh'],
                'status': Post.Status.DRAFT,
                'published_at': datetime(2026, 12, 15, 11, 0, tzinfo=dt_timezone.utc),
                'view_count': 2300,
                'meta_title': 'Travel More, Worry Less — BlogCMS',
                'meta_description': 'Simple habits for lighter packing, calmer itineraries, and memorable journeys.',
                'cover': ('travel-more.png', (19, 34, 72), (11, 16, 32), (56, 189, 248), (129, 140, 248), 'mountain'),
            },
            {
                'title': 'Healthy Lifestyle Tips',
                'body_key': 'healthy-lifestyle-tips',
                'category': 'Health',
                'tags': ['wellness', 'productivity'],
                'author': users['saiteja'],
                'status': Post.Status.PUBLISHED,
                'published_at': datetime(2026, 12, 5, 8, 30, tzinfo=dt_timezone.utc),
                'view_count': 6100,
                'meta_title': 'Healthy Lifestyle Tips — BlogCMS',
                'meta_description': 'Daily sleep, movement, and nutrition habits that sustain deep creative work.',
                'cover': ('healthy-lifestyle.png', (12, 32, 54), (11, 16, 32), (34, 211, 238), (52, 211, 153), 'abstract'),
            },
            {
                'title': 'Mastering Python',
                'body_key': 'mastering-python',
                'category': 'Tech',
                'tags': ['python', 'coding', 'web'],
                'author': users['suresh'],
                'status': Post.Status.SCHEDULED,
                'published_at': datetime(2026, 12, 28, 12, 0, tzinfo=dt_timezone.utc),
                'view_count': 1200,
                'meta_title': 'Mastering Python — BlogCMS',
                'meta_description': 'Clean architecture, validation, and testing patterns for modern Django & Python apps.',
                'cover': ('mastering-python.png', (22, 18, 58), (11, 16, 32), (99, 102, 241), (192, 132, 252), 'abstract'),
            },
        ]

        posts = []
        created_posts = 0
        for spec in posts_spec:
            post, created = Post.objects.get_or_create(
                title=spec['title'],
                defaults={
                    'content': POST_BODIES[spec['body_key']].strip(),
                    'category': categories[spec['category']],
                    'author': spec['author'],
                    'status': spec['status'],
                    'published_at': spec['published_at'],
                    'view_count': spec['view_count'],
                    'meta_title': spec['meta_title'],
                    'meta_description': spec['meta_description'],
                },
            )
            if created:
                created_posts += 1
            post.tags.set([tags[name] for name in spec['tags']])
            if not post.featured_image:
                fname, c1, c2, a1, a2, style = spec['cover']
                stem = fname.rsplit('.', 1)[0]
                jpg_rel = f'posts/{stem}.jpg'
                jpg_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 'media', 'posts', f'{stem}.jpg')
                if os.path.exists(jpg_path):
                    post.featured_image.name = jpg_rel
                    post.save(update_fields=['featured_image'])
                else:
                    cover_file = _make_cover_image(fname, c1, c2, a1, a2, style=style)
                    post.featured_image.save(fname, cover_file, save=True)
            posts.append(post)

        # 5. Subscribers
        for email in ('alex@example.com', 'samira@example.com', 'jordan@example.com'):
            Subscriber.objects.get_or_create(email=email)

        # 6. Comments
        sample_comments = [
            (posts[0], users['suresh'], 'Great overview of where Django + modern CSS workflows are headed!', True),
            (posts[1], users['ajay'], 'The framing around keeping humans in the editorial loop is spot on.', True),
            (posts[3], users['saiteja'], 'Short walks between deep-work blocks made a huge difference.', False),
        ]
        for post, user, body, approved in sample_comments:
            Comment.objects.get_or_create(
                post=post,
                user=user,
                body=body,
                defaults={'approved': approved},
            )

        self.stdout.write(
            self.style.SUCCESS(
                f'Seed complete: {created_users} new users ({User.objects.count()} total), '
                f'{created_categories} new categories ({Category.objects.count()} total), '
                f'{created_posts} new posts ({Post.objects.count()} total), '
                f'{Subscriber.objects.count()} subscribers, {Comment.objects.count()} comments.'
            )
        )
        if created_users:
            self.stdout.write(
                f'Demo accounts created (ajay / saiteja / suresh) with password: {demo_password}'
            )
