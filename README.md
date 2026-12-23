# BlogCMS — Blog & Content Management System

**BlogCMS** is a full-stack Blog & Content Management System built with **Django 5.2**, **SQLite locally / PostgreSQL in production**, **Tailwind CSS (CDN)**, **Alpine.js**, **Chart.js**, **Quill 2**, **Pillow**, and **django-allauth (Google OAuth)**. It uses a **Warm Minimalist Editorial** design system (`#F4F3EF` light canvas, `#2D2D2B` charcoal, `#E86C24` warm orange accent).

All 7 screens across public reading, authentication, and role-based dashboard management are implemented.

---

## Table of Contents

1. [Features Overview](#features-overview)
2. [Tech Stack — How & Where Each Technology Is Used](#tech-stack--how--where-each-technology-is-used)
3. [Project Structure & File Map](#project-structure--file-map)
4. [Data Models & Where Data Is Stored](#data-models--where-data-is-stored)
5. [Routes / URLs](#routes--urls)
6. [Design System](#design-system)
7. [Role-Based Permissions & Security](#role-based-permissions--security)
8. [Setup & Running Locally](#setup--running-locally)
9. [Optional Google OAuth Setup](#optional-google-oauth-setup)
10. [Demo Accounts & Seeded Data](#demo-accounts--seeded-data)
11. [Deploying to Vercel](#deploying-to-vercel)
12. [Environment Variables](#environment-variables)
13. [Testing & Inspecting Data](#testing--inspecting-data)

---

## Features Overview

### Public & Reader Experience
1. **Public Home (`/`)**
   - Sticky navbar with brand mark, `Home`, live database-backed **Categories dropdown**, `About`, `Contact`, search bar, and `Login` / user pill + POST `Logout`.
   - Hero banner (`Discover Ideas, Read Inspiring Blogs`) with twilight mountain-lake artwork and `Explore Blogs →` CTA.
   - **Featured Articles** 3-card grid showing cover image, category pill, title, excerpt, publish date, and calculated reading time (published posts only).
   - Filtering via `?q=` (title, content, category, tags), `?category=<slug>`, `?tag=<slug>`, and `?all=1` (`View All →`).
   - `#about` and `#contact` sections with working newsletter subscription form.
2. **Blog Detail (`/blog/<slug>/`)**
   - Full-width hero image, clickable category pill, title, author avatar & name, date, read time, and view count.
   - Atomic `view_count` increment (`F('view_count') + 1`) on every GET of a published post.
   - Draft/scheduled posts return `404` to anonymous users and other authors; Admin, Editor, and the post's author can preview them **without** incrementing views.
   - **Automatic Table of Contents** generated server-side from `<h2>`/`<h3>` headings with unique anchor IDs and decoded HTML entities (e.g., `&amp;` → `&`).
   - Server-side HTML sanitizer (strips `<script>`/`<style>` and blocks unsafe URL schemes like `javascript:`).
   - Share buttons for **X**, **Facebook**, and **Copy link** (with inline `"Copied"` confirmation).
   - Sticky **Keep Learning!** subscribe card (`POST /subscribe/`, duplicate-safe) and **More to Read** related posts.
   - **Comments** section showing approved comments and a CSRF-protected submission form for signed-in users (new comments default to `approved=False` pending moderation in `/admin/`).

### Authentication & Accounts
3. **Login / Register (`/accounts/login/` & `/accounts/register/`)**
   - Tabbed Login / Register card powered by Alpine.js.
   - Login accepts **either email address or username** via custom `EmailOrUsernameBackend`.
   - Show/hide password eye toggles on Login and Register forms.
   - **Remember me** checkbox sets a 14-day session expiry when checked (browser-session expiry when unchecked).
   - Public registration always creates an **`author`** role account (never `admin`/`editor`).
   - **Google OAuth** wired via `django-allauth` (`OAUTH_PKCE_ENABLED = True`, auto-signup & email auto-connect when configured with env keys).
   - **POST-only Logout** (`/accounts/logout/`).
   - Full **Forgot Password** flow (`/accounts/password-reset/` → done → confirm → complete) with matching styled templates.

### Role-Based Dashboard (`/dashboard/`)
4. **Dashboard Overview (`/dashboard/`)**
   - Greeting banner with user role pill and quick create button.
   - 4 KPI stat cards: **Total Blogs**, **Published**, **Drafts**, and **Total Views** (scoped to all posts for Admin/Editor, own posts for Author).
   - **7-day Website Analytics** dual-series line chart (**Chart.js** — `Views` in `#E86C24` warm orange, `Visitors` in `#2D2D2B` charcoal) proportional to real `total_views`.
   - **Recent Posts** list with thumbnails, dates, and status badges.
5. **Manage Blogs (`/dashboard/posts/`)**
   - Responsive table with thumbnail, title, category pill, status badge, views, edit button, and delete button.
   - Search (title, category, author), status filter (`draft` / `published` / `scheduled`), and **5 posts per page** pagination.
   - Delete uses a **POST confirmation** page (`dashboard/confirm_delete.html`), never a GET link.
6. **Create / Edit Blog (`/dashboard/posts/new/` & `/dashboard/posts/<id>/edit/`)**
   - **Quill 2.0.3** rich text editor syncing cleanly into the Django `ModelForm`.
   - Featured image upload with live preview and server-side validation (type, 5 MB limit, Pillow integrity check).
   - Category select, tag chips input (`form.save_tags(post)`), and collapsible SEO settings (`meta_title`, `meta_description`).
   - Action buttons for **Save Draft**, **Schedule** (when `published_at` is set), and **Publish Post**.
7. **Manage Users (`/dashboard/users/`) — Admin Only**
   - Table with avatar, name, email, role badge, active status badge, joined date, edit & POST-confirmed delete actions.
   - Search (name, username, email), role filter, pagination (10/page), plus **Create User** (`/dashboard/users/new/`) and **Edit User** (`/dashboard/users/<id>/edit/`).

### Additional Built-In Tools
- **Django Admin (`/admin/`):** Full registrations for `User`, `Category`, `Tag`, `Post`, `Subscriber`, and `Comment` (with bulk **Approve selected comments** action).
- **Idempotent Seeding (`python manage.py seed_demo`):** Populates 3 users, 4 categories, 8 tags, 5 posts (with Pillow-generated cover art & avatars), 3 subscribers, and 3 comments.

---

## Tech Stack — How & Where Each Technology Is Used

| Technology | How & Where It Is Used |
| --- | --- |
| **Python 3.13** *(compatible with 3.12+)* | Virtual environment (`.venv/`), backend logic, management command (`blog/management/commands/seed_demo.py`), validators, and HTML sanitizer. |
| **Django 5.2** | Core framework: class-based views (`ListView`, `DetailView`, `CreateView`, `UpdateView`, `DeleteView`, `TemplateView`, `View`, `LoginView`, `LogoutView`, password reset CBVs), `ModelForm`s, ORM, migrations, CSRF middleware, session auth, messages framework, and `/admin/`. |
| **SQLite** | Local development database at `db.sqlite3` (path configurable via `DJANGO_DB_PATH` in `.env`). Vercel Preview deployments may also use temporary SQLite. |
| **PostgreSQL** | Required in production through `DATABASE_URL` and `dj-database-url`. Use a managed provider such as Supabase for persistent users, stories, and sessions. |
| **django-allauth (`socialaccount`)** | Google OAuth 2.0 integration with PKCE enabled (`blogcms/settings/base.py`, mounted at `/accounts/` in `blogcms/urls.py`). Credentials read from `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` env vars. |
| **Django Templates & Partials** | Shared layouts in `templates/base.html` and `templates/dashboard_base.html`; reusable fragments in `templates/partials/` (`_brand_icon.html`, `_navbar.html`, `_footer.html`, `_messages.html`, `_sidebar.html`, `_topbar.html`); custom template tags in `dashboard/templatetags/dashboard_tags.py`. |
| **Tailwind CSS (CDN)** | Loaded in `templates/base.html` and `templates/dashboard_base.html` with inline theme configuration for responsive grids, spacing, typography, and flexbox layouts. |
| **Custom CSS Design Tokens** | `static/css/theme.css` defines the Warm Minimalist Editorial palette (`#F4F3EF`, `#2D2D2B`, `#E86C24`, `#C84E1B`, `#F4A261`, `#9C948A`), card/pill radii, button classes, status/role badges, prose styles, and Quill overrides. |
| **Google Fonts (`Inter`)** | Loaded in `templates/base.html` and `templates/dashboard_base.html` and set via `--font-body`. |
| **Alpine.js 3.14 (CDN)** | Lightweight interactions without a JS build step: navbar Categories dropdown & mobile menu, dashboard mobile sidebar drawer, Blog Detail `"Copied"` share feedback, Auth Login/Register tabs & show/hide password eye toggles. |
| **Chart.js (CDN)** | Renders the 7-day **Views** & **Visitors** dual-series smooth line chart with gradient fills and interactive tooltips inside `dashboard/templates/dashboard/overview.html`. |
| **Quill 2.0.3 (CDN)** | Rich text HTML editor on Create/Edit Blog (`dashboard/templates/dashboard/post_form.html`). |
| **Pillow** | 1) Validates uploaded avatars and featured images (`Image.verify()`, allowed formats, 5 MB limit) in `blogcms/validators.py`. 2) Generates demo cover art and avatars inside `blog/management/commands/seed_demo.py`. |
| **python-dotenv** | Loads `.env` into `os.environ` inside `blogcms/settings/__init__.py` so secrets and deployment settings stay out of source control. |
| **Python stdlib `html.parser`** | Powers `render_post_with_toc()` in `blog/utils.py` to sanitize post HTML, inject anchor IDs into `<h2>`/`<h3>`, decode HTML entities, and build the Table of Contents. |
| **Vanilla JS** | `static/js/app.js` auto-dismisses flash messages tagged with `data-auto-dismiss` after 5 seconds. |

---

## Project Structure & File Map

```text
c:\Blog&ContentManagement\
├── manage.py                           # Django CLI entry point
├── requirements.txt                    # Django, Pillow, python-dotenv, django-allauth[socialaccount]
├── .env                                # Local secrets & settings (gitignored)
├── .env.example                        # Env var template
├── .gitignore                          # Excludes .venv, .env, db.sqlite3, media/, staticfiles/
├── db.sqlite3                          # Local SQLite database (gitignored)
├── README.md                           # This file
│
├── blogcms/                            # Core project package
│   ├── settings/
│   │   ├── __init__.py                 # Loads .env & selects dev/prod via DJANGO_ENV
│   │   ├── base.py                     # Shared settings, allauth/Google OAuth, DB, static/media
│   │   ├── dev.py                      # Development overrides (DEBUG, console email backend)
│   │   └── prod.py                     # Production security overrides (SSL, HSTS, secure cookies)
│   ├── urls.py                         # Root URLs (/admin/, /accounts/, allauth, /dashboard/, /)
│   ├── utils.py                        # generate_unique_slug() collision-safe slug helper
│   ├── validators.py                   # validate_image_file() (ext, 5 MB max, Pillow verify)
│   └── asgi.py / wsgi.py               # Deployment entry points
│
├── accounts/                           # Custom User, email/username login, register, password reset
│   ├── models.py                       # User (AbstractUser + unique email, role, avatar)
│   ├── backends.py                     # EmailOrUsernameBackend
│   ├── forms.py                        # LoginForm, RegisterForm, StyledPasswordReset/SetPasswordForm
│   ├── views.py                        # AuthLoginView, RegisterView, AuthLogoutView, password reset CBVs
│   ├── urls.py                         # /accounts/login/, /register/, /logout/, /password-reset/...
│   ├── admin.py                        # UserAdmin with role & avatar
│   └── templates/accounts/             # auth.html + password_reset_*.{html,txt}
│
├── blog/                               # Public blog, models, TOC sanitizer, subscribe & comments
│   ├── models.py                       # Category, Tag, Post, Subscriber, Comment
│   ├── forms.py                        # SubscriberForm, CommentForm
│   ├── views.py                        # HomeView, PostDetailView, SubscribeView, CommentCreateView
│   ├── urls.py                         # /, /blog/<slug>/, /blog/<slug>/comment/, /subscribe/
│   ├── utils.py                        # render_post_with_toc() (HTML sanitizer + auto TOC)
│   ├── context_processors.py           # nav_categories() populates navbar dropdown
│   ├── admin.py                        # Model admins + bulk comment approval action
│   ├── management/commands/
│   │   └── seed_demo.py                # Idempotent demo data + Pillow image generator
│   └── templates/blog/                 # home.html, post_detail.html
│
├── dashboard/                          # Screens 4–7 (overview, posts CRUD, users CRUD)
│   ├── mixins.py                       # DashboardLoginRequiredMixin, PostPermissionMixin, AdminOnlyMixin
│   ├── forms.py                        # PostForm, UserCreateForm, UserEditForm
│   ├── views.py                        # Overview, PostList/Create/Update/Delete, UserList/Create/Update/Delete
│   ├── urls.py                         # /dashboard/... routes
│   ├── tests.py                        # Automated dashboard & permission tests
│   ├── templatetags/dashboard_tags.py  # Custom template tags/filters
│   └── templates/dashboard/            # overview, post_list, post_form, user_list, user_form, confirm_delete
│
├── templates/                          # Shared layouts & partials
│   ├── base.html                       # Public/auth layout
│   ├── dashboard_base.html             # Sidebar layout (collapses to mobile drawer via Alpine)
│   └── partials/                       # _brand_icon, _navbar, _footer, _messages, _sidebar, _topbar
│
├── static/                             # Project-wide static assets
│   ├── css/theme.css                   # Warm Minimalist Editorial tokens & component styles
│   ├── js/app.js                       # Auto-dismiss flash alerts
│   └── images/hero-banner.jpg          # Twilight mountain-lake hero image
│
└── media/                              # Runtime uploads (gitignored)
    ├── avatars/                        # User avatars
    └── posts/                          # Post featured cover images
```

---

## Data Models & Where Data Is Stored

Locally, structured records are stored in **`c:\Blog&ContentManagement\db.sqlite3`** and uploaded/seeded images are stored under **`c:\Blog&ContentManagement\media\`**. Production requires `DATABASE_URL` pointing to persistent PostgreSQL; local SQLite records and user accounts are not automatically copied to it. Vercel Production will fail fast if `DATABASE_URL` is missing instead of falling back to SQLite. Media files also need persistent object storage for production; setting `DJANGO_MEDIA_ROOT` to a temporary Vercel path does not make uploads durable.

| Model | DB Table | Key Fields & Notes |
| --- | --- | --- |
| `accounts.User` | `accounts_user` | `username`, `email` (unique), `first_name`, `last_name`, hashed `password`, `role` (`admin` / `editor` / `author`), `avatar` (`media/avatars/`), `is_active`, `is_staff`, `is_superuser`, `date_joined`. Properties: `display_name`, `initials`, `is_admin`, `is_editor`, `is_author`, `can_manage_all_posts`, `role_badge_class`. |
| `blog.Category` | `blog_category` | `name` (unique), `slug` (unique, auto-generated). |
| `blog.Tag` | `blog_tag` | `name` (unique), `slug` (unique, auto-generated). |
| `blog.Post` | `blog_post` | `title`, `slug` (unique, auto), `content` (HTML), `featured_image` (`media/posts/`), `category` (FK), `tags` (M2M via `blog_post_tags`), `author` (FK), `status` (`draft` / `published` / `scheduled`), `published_at`, `view_count`, `meta_title`, `meta_description`, `created_at`, `updated_at`. Properties: `read_time` (words ÷ 200, min 1), `plain_text`, `status_badge_class`. Indexed on `(status, published_at)`. |
| `blog.Subscriber` | `blog_subscriber` | `email` (unique), `created_at`. |
| `blog.Comment` | `blog_comment` | `post` (FK), `user` (FK), `body`, `approved` (default `False`), `created_at`, `updated_at`. |

*Note: 7-day dashboard analytics (`_build_weekly_analytics` in `dashboard/views.py`) computes a deterministic trend curve anchored to the real `Sum('view_count')` of scoped posts rather than adding an extra daily-views table.*

---

## Routes / URLs

| URL | Name | Method | Access | Description |
| --- | --- | --- | --- | --- |
| `/` | `blog:home` | GET | Public | Home, hero, Featured Articles, `?q=`, `?category=`, `?tag=`, `?all=1` |
| `/blog/<slug>/` | `blog:detail` | GET | Public* | Blog detail, TOC, share, views increment (*drafts/scheduled: author/editor/admin only) |
| `/blog/<slug>/comment/` | `blog:comment` | POST | Authenticated | Submit comment (`approved=False`) |
| `/subscribe/` | `blog:subscribe` | POST | Public | Newsletter subscribe (duplicate-safe) |
| `/accounts/login/` | `accounts:login` | GET/POST | Public | Tabbed Login / Register card |
| `/accounts/register/` | `accounts:register` | GET/POST | Public | Registration (always assigns `author`) |
| `/accounts/logout/` | `accounts:logout` | POST | Authenticated | Session logout |
| `/accounts/password-reset/` | `accounts:password_reset` | GET/POST | Public | Request password reset email (+ `done/`, `reset/<uidb64>/<token>/`, `reset/done/`) |
| `/accounts/google/...` | `allauth` | GET/POST | Public | Google OAuth flow (when configured via env vars) |
| `/dashboard/` | `dashboard:home` | GET | Authenticated | KPI stat cards, 7-day Chart.js analytics, recent posts |
| `/dashboard/posts/` | `dashboard:post_list` | GET | Authenticated | Manage Blogs (search, status filter, 5/page) |
| `/dashboard/posts/new/` | `dashboard:post_create` | GET/POST | Authenticated | Create Blog (Quill 2, preview, tags, SEO) |
| `/dashboard/posts/<id>/edit/` | `dashboard:post_edit` | GET/POST | Role-scoped | Edit Blog (Admin/Editor: any; Author: own only) |
| `/dashboard/posts/<id>/delete/` | `dashboard:post_delete` | GET/POST | Role-scoped | POST-confirmed Blog deletion |
| `/dashboard/users/` | `dashboard:user_list` | GET | Admin only | Manage Users (search, role filter, 10/page) |
| `/dashboard/users/new/` | `dashboard:user_create` | GET/POST | Admin only | Create User |
| `/dashboard/users/<id>/edit/` | `dashboard:user_edit` | GET/POST | Admin only | Edit User |
| `/dashboard/users/<id>/delete/` | `dashboard:user_delete` | GET/POST | Admin only | POST-confirmed User deletion |
| `/admin/` | Django Admin | GET/POST | Staff/Superuser | Built-in admin panel |

---

## Design System

Defined in [static/css/theme.css](static/css/theme.css) (**Warm Minimalist Editorial System**):

- **Light Canvas:** `#F4F3EF` with soft orange (`rgba(232, 108, 36, 0.07)`) and taupe (`rgba(156, 148, 138, 0.12)`) radial gradients
- **Surfaces:** `#FFFFFF` cards, `#F0EFEB` soft surface, `#2D2D2B` charcoal dark cards/tooltips, `#9C948A` taupe accents
- **Accents:** `#E86C24` warm orange, `#C84E1B` burnt orange, `#F4A261` amber
- **Typography:** `Inter` (`400–800`) via Google Fonts; `#1F1F1D` primary ink, `#4E4D49` secondary, `#7B7972` muted
- **Badges:** Published/Active, Draft, Scheduled status badges and Admin/Author/Editor role badges
- **Responsive Layout:** Navbar collapses to a mobile menu; dashboard sidebar collapses to an Alpine.js slide-over drawer

---

## Role-Based Permissions & Security

- **Server-side mixins (`dashboard/mixins.py`):**
  - `DashboardLoginRequiredMixin`: requires authenticated session (redirects to `/accounts/login/`).
  - `PostPermissionMixin`: allows **Admin/Editor** to edit/delete any post; **Author** can only modify their own posts (returns `403 PermissionDenied` otherwise).
  - `AdminOnlyMixin`: restricts all `/dashboard/users/...` routes strictly to **Admin** users (`role='admin'` or `is_superuser`).
- **Query scoping:** `_scoped_posts(user)` ensures Authors only see their own posts on `/dashboard/` and `/dashboard/posts/`.
- **Secret configuration:** `DJANGO_SECRET_KEY` must come from environment variables (`ImproperlyConfigured` if missing). Use private, unique secrets for all production credentials.
- **Production data:** Configure a persistent database before relying on sign-in or saved content. Local accounts, stories, and sessions belong to the local database and are not shared with Vercel automatically.
- **Split dev/prod settings:** `DJANGO_ENV=prod` enables `SECURE_SSL_REDIRECT`, secure cookies, HSTS, `SECURE_CONTENT_TYPE_NOSNIFF`, and `X_FRAME_OPTIONS = 'DENY'`.
- **CSRF & safe mutations:** Every form includes `{% csrf_token %}`; logout and deletions are strictly **POST** actions (never GET links).
- **Upload & HTML safety:** `validate_image_file` enforces extension allowlist, 5 MB limit, and Pillow `Image.verify()`; `render_post_with_toc()` strips `<script>`/`<style>` and blocks unsafe URL schemes.

---

## Setup & Running Locally

From PowerShell in `c:\Blog&ContentManagement`:

```powershell
# 1. Create virtual environment (first time only)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables (first time only)
Copy-Item .env.example .env
# Generate a secret key and set DJANGO_SECRET_KEY in .env:
python -c "import secrets; print(secrets.token_urlsafe(50))"

# 4. Run migrations & seed demo data
python manage.py migrate
python manage.py seed_demo

# 5. Start the development server
python manage.py runserver
```

Open:
- Public Home: `http://127.0.0.1:8000/`
- Blog Detail: `http://127.0.0.1:8000/blog/the-future-of-web-development/`
- Login / Register: `http://127.0.0.1:8000/accounts/login/`
- Dashboard: `http://127.0.0.1:8000/dashboard/`
- Django Admin: `http://127.0.0.1:8000/admin/`

---

## Optional Google OAuth Setup

`django-allauth` is already installed and configured with PKCE. To enable real Google sign-in locally:
1. Create an OAuth 2.0 Web Client in Google Cloud Console with redirect URI `http://127.0.0.1:8000/accounts/google/login/callback/`.
2. Add `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` to `.env`.
3. Restart the dev server.

---

## Demo Accounts & Seeded Data

Running `python manage.py seed_demo` (idempotent — safe to run multiple times) seeds:

**Local development users** *(default password: `ChangeMe123!`, overridable via `SEED_DEMO_PASSWORD`)*

| Name | Username | Email | Role |
| --- | --- | --- | --- |
| Ajay Kumar | `ajay` | `ajay@gmail.com` | **Admin** (superuser) |
| Sai Teja | `saiteja` | `saiteja@gmail.com` | **Author** |
| Suresh | `suresh` | `suresh@gmail.com` | **Editor** |

**Categories (4):** `Technology`, `Lifestyle`, `Health`, `Tech`  
**Tags (8):** `web`, `coding`, `tech`, `ai`, `productivity`, `travel`, `wellness`, `python`  
**Posts (5):**
1. *The Future of Web Development* — `Technology`, **Published**, `12,500` views
2. *AI Tools for Productivity* — `Technology`, **Published**, `8,700` views
3. *Travel More, Worry Less* — `Lifestyle`, **Draft**, `2,300` views
4. *Healthy Lifestyle Tips* — `Health`, **Published**, `6,100` views
5. *Mastering Python* — `Tech`, **Scheduled**, `1,200` views

**Subscribers (3)** and **Comments (3)** (2 approved, 1 pending moderation).

---

The demo password is for local development only. The seed command falls back to this password when `SEED_DEMO_PASSWORD` is unset, so production deployments must configure a unique secret before creating demo accounts. The command only sets a password when it creates a user, so changing this variable later does not change existing account passwords. Vercel does not automatically transfer local user accounts or local database content.

---

## Deploying to Vercel

The project is configured for Vercel's Python runtime. For durable production sign-in and content, connect a managed PostgreSQL database (for example, Supabase) to the Vercel project and make its `DATABASE_URL` available in the **Production** environment.

1. Configure `DJANGO_ENV=prod` and a strong, private `DJANGO_SECRET_KEY` in Vercel. Add `DATABASE_URL` from the managed PostgreSQL provider. Add `SEED_DEMO_PASSWORD` only if you intend to create demo accounts, and use a unique secret.
2. Run `python manage.py migrate` against that PostgreSQL database before serving the app. The production app fails fast if `DATABASE_URL` is missing; it does not migrate PostgreSQL automatically. When running migrations locally, set `DJANGO_ENV=prod` so the command uses `DATABASE_URL`.
3. If desired, run `python manage.py seed_demo` against PostgreSQL to create the demo dataset. This seeds five posts (three published); it does not copy stories or accounts from your local `db.sqlite3`.
4. To move existing content and accounts, export and import the desired local records into PostgreSQL. This is a separate data migration; deploying code does not upload `db.sqlite3`, local users, or local media.
5. Redeploy after changing Vercel environment variables. The home page shows three featured stories by default; `/?all=1` lists all published stories in the configured database.

Vercel Preview deployments without `DATABASE_URL` may use SQLite and demo seed data in temporary storage. This is for preview only; accounts and content are not durable. Vercel Production requires `DATABASE_URL`. Configure persistent object storage separately if production stories need uploaded cover images or avatars.

---

## Environment Variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `DJANGO_ENV` | `dev` | Selects `dev.py` or `prod.py` settings |
| `DJANGO_SECRET_KEY` | *(required)* | Cryptographic secret key |
| `DJANGO_DEBUG` | `True` (dev) / `False` (prod) | Debug mode |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated allowed hosts |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | *(empty)* | Comma-separated trusted HTTPS origins |
| `DATABASE_URL` | *(required in production)* | PostgreSQL connection string; used in production and when running production-mode migrations |
| `DJANGO_DB_PATH` | `db.sqlite3` | Local SQLite database file path (used in development when not using production settings) |
| `DJANGO_MEDIA_ROOT` | `media` | Directory for uploaded avatars & post covers |
| `GOOGLE_CLIENT_ID` | *(empty)* | Optional Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | *(empty)* | Optional Google OAuth client secret |
| `DJANGO_SECURE_SSL_REDIRECT` | `True` (prod) | HTTPS redirect in production |
| `DJANGO_SECURE_HSTS_SECONDS` | `31536000` (prod) | HSTS duration in production |
| `SEED_DEMO_PASSWORD` | `ChangeMe123!` *(local development only)* | Password assigned when the seed command creates demo accounts; use a unique secret in production |

---

## Testing & Inspecting Data

- **Run automated tests:** `python manage.py test`
- **System check:** `python manage.py check`
- **Local demo Admin UI:** `http://127.0.0.1:8000/admin/` (`ajay@gmail.com` / `ChangeMe123!`; local development only)
- **SQLite CLI:** `python manage.py dbshell`
- **SQLite GUI:** Open `db.sqlite3` in *DB Browser for SQLite* or a VS Code SQLite extension
- **Django Shell:** `python manage.py shell`
