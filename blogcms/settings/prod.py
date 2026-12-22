"""Production settings."""
from .base import *  # noqa: F401, F403

DEBUG = False

# Vercel terminates TLS at the edge and forwards X-Forwarded-Proto / Host.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True

# Automatically trust the active Vercel deployment URL if present.
_vercel_url = os.environ.get('VERCEL_URL', '').strip()  # noqa: F405
if _vercel_url and _vercel_url not in ALLOWED_HOSTS:  # noqa: F405
    ALLOWED_HOSTS.append(_vercel_url)  # noqa: F405
if _vercel_url and f'https://{_vercel_url}' not in CSRF_TRUSTED_ORIGINS:  # noqa: F405
    CSRF_TRUSTED_ORIGINS.append(f'https://{_vercel_url}')  # noqa: F405

_vercel_prod_url = os.environ.get('VERCEL_PROJECT_PRODUCTION_URL', '').strip()  # noqa: F405
if _vercel_prod_url and _vercel_prod_url not in ALLOWED_HOSTS:  # noqa: F405
    ALLOWED_HOSTS.append(_vercel_prod_url)  # noqa: F405
if _vercel_prod_url and f'https://{_vercel_prod_url}' not in CSRF_TRUSTED_ORIGINS:  # noqa: F405
    CSRF_TRUSTED_ORIGINS.append(f'https://{_vercel_prod_url}')  # noqa: F405

SECURE_SSL_REDIRECT = env_bool('DJANGO_SECURE_SSL_REDIRECT', True)  # noqa: F405
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = int(os.environ.get('DJANGO_SECURE_HSTS_SECONDS', '31536000'))  # noqa: F405
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
