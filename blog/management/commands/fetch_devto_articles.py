"""Import sample articles (with real cover images and avatars) from the Dev.to API.

Usage:
    python manage.py fetch_devto_articles
    python manage.py fetch_devto_articles --url "https://dev.to/api/articles?tag=python" --limit 10
    python manage.py fetch_devto_articles --url "https://dev.to/api/articles?tag=django" --category Django --limit 5
"""
from datetime import datetime, timezone as dt_timezone
import io
import json
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from urllib.request import Request, urlopen

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.utils.text import slugify
from PIL import Image, ImageOps, UnidentifiedImageError

from blog.models import Category, Post, Tag
from blogcms.validators import MAX_IMAGE_SIZE_BYTES, validate_image_file

User = get_user_model()

DEFAULT_API_URL = 'https://dev.to/api/articles?tag=python'
ARTICLE_DETAIL_URL = 'https://dev.to/api/articles/{article_id}'
USER_AGENT = 'BlogCMS-Importer/1.0 (+https://dev.to/api)'

H1_OPEN_RE = re.compile(r'<h1(\s[^>]*)?>', re.IGNORECASE)
H1_CLOSE_RE = re.compile(r'</h1>', re.IGNORECASE)
EMPTY_ANCHOR_RE = re.compile(r'<a[^>]*class="[^"]*\banchor\b[^"]*"[^>]*>.*?</a>', re.IGNORECASE | re.DOTALL)
SVG_RE = re.compile(r'<svg\b[^>]*>.*?</svg>', re.IGNORECASE | re.DOTALL)

FORMAT_TO_EXT = {
    'JPEG': '.jpg',
    'PNG': '.png',
    'WEBP': '.webp',
    'GIF': '.gif',
}


def _build_list_url(raw_url: str, per_page: int) -> str:
    """Ensure the list endpoint requests enough articles to hit --limit with valid images."""
    parsed = urlparse(raw_url)
    params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    existing_per_page = int(params['per_page']) if params.get('per_page', '').isdigit() else 0
    if existing_per_page < per_page:
        params['per_page'] = str(min(per_page, 100))
    return urlunparse(parsed._replace(query=urlencode(params)))


def _fetch_json(url: str, timeout: int = 20):
    req = Request(url, headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'})
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode('utf-8'))


def _download_image(
    url: str,
    stem: str,
    max_width: int = 1280,
    timeout: int = 20,
) -> ContentFile | None:
    """Download a remote image, optimize/convert if needed, and return a validated ContentFile."""
    if not url or not url.startswith(('http://', 'https://')):
        return None

    req = Request(url, headers={'User-Agent': USER_AGENT, 'Accept': 'image/*,*/*;q=0.8'})
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = resp.read(MAX_IMAGE_SIZE_BYTES * 3)
    except (HTTPError, URLError, TimeoutError, OSError):
        return None

    if not raw:
        return None

    try:
        with Image.open(io.BytesIO(raw)) as img:
            fmt = (img.format or '').upper()
            # Keep small valid GIFs/WEBPs/PNGs/JPEGs as-is when dimensions & size are already reasonable.
            if (
                fmt in FORMAT_TO_EXT
                and len(raw) <= MAX_IMAGE_SIZE_BYTES
                and (fmt == 'GIF' or img.width <= max_width)
            ):
                filename = f'{stem}{FORMAT_TO_EXT[fmt]}'
                candidate = ContentFile(raw, name=filename)
                validate_image_file(candidate)
                return candidate

            # Otherwise resize/convert to an optimized JPEG that passes BlogCMS validators.
            img = ImageOps.exif_transpose(img)
            if fmt == 'GIF':
                img.seek(0)
            if img.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', img.size, (20, 20, 24))
                rgba = img.convert('RGBA')
                background.paste(rgba, mask=rgba.split()[-1])
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')

            if img.width > max_width:
                ratio = max_width / float(img.width)
                new_size = (max_width, max(1, int(img.height * ratio)))
                img = img.resize(new_size, Image.Resampling.LANCZOS)

            for quality in (85, 72, 58):
                buf = io.BytesIO()
                img.save(buf, format='JPEG', quality=quality, optimize=True)
                data = buf.getvalue()
                if len(data) <= MAX_IMAGE_SIZE_BYTES:
                    candidate = ContentFile(data, name=f'{stem}.jpg')
                    validate_image_file(candidate)
                    return candidate
    except (UnidentifiedImageError, ValidationError, OSError, ValueError):
        return None

    return None


def _parse_published_at(value: str | None) -> datetime:
    if value:
        try:
            normalized = value.replace('Z', '+00:00')
            dt = datetime.fromisoformat(normalized)
            if timezone.is_naive(dt):
                dt = dt.replace(tzinfo=dt_timezone.utc)
            return dt
        except ValueError:
            pass
    return timezone.now()


def _clean_body_html(html: str) -> str:
    """Normalize Dev.to article HTML for BlogCMS rendering and automatic TOC extraction."""
    if not html:
        return ''
    cleaned = SVG_RE.sub('', html)
    cleaned = EMPTY_ANCHOR_RE.sub('', cleaned)
    cleaned = H1_OPEN_RE.sub('<h2\\1>', cleaned)
    cleaned = H1_CLOSE_RE.sub('</h2>', cleaned)
    return cleaned.strip()


def _split_name(full_name: str) -> tuple[str, str]:
    parts = (full_name or '').strip().split(None, 1)
    if not parts:
        return '', ''
    if len(parts) == 1:
        return parts[0][:150], ''
    return parts[0][:150], parts[1][:150]


def _get_or_create_author(user_data: dict, download_avatars: bool = True) -> User:
    raw_username = (user_data.get('username') or 'devto-author').strip()
    base_username = slugify(raw_username).replace('-', '_')[:120] or 'devto_author'
    email = f'{base_username}@devto.example.com'

    user = User.objects.filter(email=email).first()
    if not user:
        username = base_username
        suffix = 2
        while User.objects.filter(username=username).exists():
            username = f'{base_username}_{suffix}'[:150]
            suffix += 1
        first_name, last_name = _split_name(user_data.get('name') or raw_username)
        user = User(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
            role=User.Role.AUTHOR,
        )
        user.set_unusable_password()
        user.save()

    if download_avatars and not user.avatar:
        avatar_url = user_data.get('profile_image_90') or user_data.get('profile_image')
        avatar_file = _download_image(avatar_url, stem=f'devto-{slugify(user.username)[:40]}', max_width=256)
        if avatar_file is not None:
            user.avatar.save(avatar_file.name, avatar_file, save=True)

    return user


def _truncate(text: str | None, max_length: int) -> str:
    value = ' '.join((text or '').split()).strip()
    if len(value) <= max_length:
        return value
    if max_length <= 3:
        return value[:max_length]
    return value[: max_length - 3].rstrip() + '...'


class Command(BaseCommand):
    help = 'Fetch sample articles and images from the Dev.to public API into BlogCMS.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--url',
            default=DEFAULT_API_URL,
            help=f'Dev.to API articles list URL (default: {DEFAULT_API_URL})',
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=10,
            help='Maximum number of articles with images to import (default: 10).',
        )
        parser.add_argument(
            '--category',
            default='Python',
            help='Category name to assign imported articles to (default: Python).',
        )
        parser.add_argument(
            '--update',
            action='store_true',
            help='Update existing imported posts matching by slug instead of skipping them.',
        )
        parser.add_argument(
            '--no-avatars',
            action='store_true',
            help='Skip downloading author profile avatars.',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Fetch and inspect articles without saving anything to the database or media folder.',
        )

    def handle(self, *args, **options):
        raw_url = options['url'].strip()
        limit = max(1, options['limit'])
        category_name = options['category'].strip() or 'Python'
        update_existing = options['update']
        download_avatars = not options['no_avatars']
        dry_run = options['dry_run']

        parsed = urlparse(raw_url)
        if parsed.scheme not in ('http', 'https') or not parsed.netloc:
            raise CommandError(f'Invalid URL: {raw_url}')

        list_url = _build_list_url(raw_url, per_page=max(limit * 3, 25))
        self.stdout.write(f'Fetching article list from {list_url} ...')

        try:
            items = _fetch_json(list_url)
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            raise CommandError(f'Failed to fetch articles from {list_url}: {exc}') from exc

        if not isinstance(items, list):
            raise CommandError('Expected a JSON array of articles from the API endpoint.')

        if not dry_run:
            category, _ = Category.objects.get_or_create(name=category_name)
        else:
            category = None

        created_count = 0
        updated_count = 0
        skipped_count = 0
        imported_count = 0
        image_count = 0

        for summary in items:
            if imported_count >= limit:
                break

            article_id = summary.get('id')
            title = _truncate(summary.get('title'), 255)
            if not article_id or not title:
                continue

            base_slug = slugify(summary.get('slug') or title)[:280] or f'devto-{article_id}'
            existing = Post.objects.filter(slug=base_slug).first()
            if existing and not update_existing:
                skipped_count += 1
                self.stdout.write(f'  [skip] Already exists: {title}')
                continue

            cover_candidates = [summary.get('cover_image'), summary.get('social_image')]
            if not any(cover_candidates):
                self.stdout.write(f'  [skip] No image URL on: {title}')
                continue

            if dry_run:
                self.stdout.write(f'  [dry-run] Would import #{article_id}: {title}')
                imported_count += 1
                continue

            # Download a real cover image (fall back to social_image if cover_image fails).
            cover_stem = f'devto-{article_id}-{slugify(title)[:40] or "post"}'
            cover_file = None
            for img_url in cover_candidates:
                if not img_url:
                    continue
                cover_file = _download_image(img_url, stem=cover_stem, max_width=1280)
                if cover_file is not None:
                    break

            if cover_file is None:
                self.stdout.write(f'  [skip] Could not download valid image for: {title}')
                continue

            # Fetch full article detail for rich body_html.
            detail_url = ARTICLE_DETAIL_URL.format(article_id=article_id)
            try:
                detail = _fetch_json(detail_url)
            except (HTTPError, URLError, TimeoutError, ValueError) as exc:
                self.stdout.write(self.style.WARNING(f'  [warn] Detail fetch failed for {article_id}: {exc}'))
                detail = {}

            body_html = _clean_body_html(detail.get('body_html') or '')
            if not body_html:
                desc = _truncate(summary.get('description'), 500)
                article_url = summary.get('url', '')
                body_html = f'<p>{desc}</p>'
                if article_url:
                    body_html += f'<p><a href="{article_url}">Read original article on DEV Community</a></p>'

            user_data = detail.get('user') or summary.get('user') or {}
            author = _get_or_create_author(user_data, download_avatars=download_avatars)

            published_at = _parse_published_at(detail.get('published_at') or summary.get('published_at'))
            reactions = int(summary.get('public_reactions_count') or 0)
            comments = int(summary.get('comments_count') or 0)
            view_count = max(120, reactions * 18 + comments * 35 + 150)
            description = summary.get('description') or ''
            meta_title = _truncate(f'{title} — BlogCMS', 70)
            meta_description = _truncate(description, 160)

            defaults = {
                'title': title,
                'content': body_html,
                'category': category,
                'author': author,
                'status': Post.Status.PUBLISHED,
                'published_at': published_at,
                'view_count': view_count,
                'meta_title': meta_title,
                'meta_description': meta_description,
            }

            if existing:
                for field, value in defaults.items():
                    setattr(existing, field, value)
                existing.save()
                post = existing
                updated_count += 1
                action_label = 'updated'
            else:
                post = Post.objects.create(slug=base_slug, **defaults)
                created_count += 1
                action_label = 'created'

            post.featured_image.save(cover_file.name, cover_file, save=True)
            image_count += 1

            raw_tags = detail.get('tags') or summary.get('tag_list') or []
            if isinstance(raw_tags, str):
                raw_tags = [t.strip() for t in raw_tags.split(',') if t.strip()]
            tag_objs = []
            for raw_tag in raw_tags:
                tag_name = str(raw_tag).strip().lower()[:60]
                if not tag_name:
                    continue
                tag_obj, _ = Tag.objects.get_or_create(name=tag_name)
                tag_objs.append(tag_obj)
            if tag_objs:
                post.tags.set(tag_objs)

            imported_count += 1
            self.stdout.write(
                self.style.SUCCESS(f'  [{action_label}] {post.title} (image: {post.featured_image.name}, author: {author.display_name})')
            )
            # Gentle pacing against the public API.
            time.sleep(0.25)

        summary_msg = (
            f'Dev.to import finished: {created_count} created, {updated_count} updated, '
            f'{skipped_count} skipped, {image_count} images saved. '
            f'Total posts in DB: {Post.objects.count()}.'
        )
        self.stdout.write(self.style.SUCCESS(summary_msg))
