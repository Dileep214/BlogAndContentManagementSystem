"""Base settings shared across all environments."""
import os
import tempfile
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env_bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {'1', 'true', 'yes', 'on'}


def env_list(name: str, default: str = '') -> list[str]:
    raw = os.environ.get(name, default)
    return [item.strip() for item in raw.split(',') if item.strip()]


SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    raise ImproperlyConfigured(
        'DJANGO_SECRET_KEY environment variable is not set. '
        'Copy .env.example to .env and set a strong secret key.'
    )

DEBUG = env_bool('DJANGO_DEBUG', False)

ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1')
CSRF_TRUSTED_ORIGINS = env_list('DJANGO_CSRF_TRUSTED_ORIGINS', '')

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',
    # Third-party auth (Google OAuth)
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    # Local apps
    'accounts',
    'blog',
    'dashboard',
]

SITE_ID = 1

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'blogcms.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'blog.context_processors.nav_categories',
            ],
        },
    },
]

WSGI_APPLICATION = 'blogcms.wsgi.application'
ASGI_APPLICATION = 'blogcms.asgi.application'

# Production requires PostgreSQL. Local development and Vercel previews use SQLite.
_database_url = os.environ.get('DATABASE_URL', '').strip()
_django_env = os.environ.get('DJANGO_ENV', 'dev').strip().lower()
_vercel_env = os.environ.get('VERCEL_ENV', '').strip().lower()
_is_production = _vercel_env == 'production' or (
    _django_env == 'prod' and _vercel_env != 'preview'
)

if _database_url and (_is_production or _django_env == 'prod'):
    _database_config = dj_database_url.parse(
        _database_url,
        conn_max_age=600,
        ssl_require=not DEBUG,
    )
    if _is_production and _database_config['ENGINE'] != 'django.db.backends.postgresql':
        raise ImproperlyConfigured('Production DATABASE_URL must use PostgreSQL.')
    DATABASES = {
        'default': _database_config,
    }
elif _is_production:
    raise ImproperlyConfigured(
        'DATABASE_URL must be set to a persistent PostgreSQL database in production.'
    )
else:
    _db_path = Path(os.environ.get('DJANGO_DB_PATH', 'db.sqlite3'))
    if not _db_path.is_absolute():
        _db_path = BASE_DIR / _db_path

    if os.environ.get('VERCEL'):
        _db_path = Path(tempfile.gettempdir()) / 'db.sqlite3'

    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': _db_path,
        }
    }

# Custom user & authentication
AUTH_USER_MODEL = 'accounts.User'
AUTHENTICATION_BACKENDS = [
    'accounts.backends.EmailOrUsernameBackend',
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

# django-allauth / Google OAuth configuration (credentials read from env)
GOOGLE_CLIENT_ID = os.environ.get('GOOGLE_CLIENT_ID', '').strip()
GOOGLE_CLIENT_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET', '').strip()

ACCOUNT_EMAIL_VERIFICATION = 'none'
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True
SOCIALACCOUNT_ADAPTER = 'allauth.socialaccount.adapter.DefaultSocialAccountAdapter'

SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': ['profile', 'email'],
        'AUTH_PARAMS': {'access_type': 'online'},
        'OAUTH_PKCE_ENABLED': True,
        **(
            {
                'APP': {
                    'client_id': GOOGLE_CLIENT_ID,
                    'secret': GOOGLE_CLIENT_SECRET,
                    'key': '',
                }
            }
            if GOOGLE_CLIENT_ID
            else {}
        ),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/dashboard/'
LOGOUT_REDIRECT_URL = '/'

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (WhiteNoise serves static assets efficiently on Vercel)
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
WHITENOISE_USE_FINDERS = True

# Media uploads (use temp storage on Vercel when running without cloud object storage)
MEDIA_URL = '/media/'
if os.environ.get('VERCEL') and not os.environ.get('DJANGO_MEDIA_ROOT'):
    MEDIA_ROOT = Path(tempfile.gettempdir()) / 'media'
    MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
else:
    _media_root = Path(os.environ.get('DJANGO_MEDIA_ROOT', 'media'))
    if not _media_root.is_absolute():
        _media_root = BASE_DIR / _media_root
    MEDIA_ROOT = _media_root

# Upload limits (matches 5 MB image validator + small form overhead)
DATA_UPLOAD_MAX_MEMORY_SIZE = 6 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 6 * 1024 * 1024

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
