"""Ephemeral SQLite + demo media bootstrap for Vercel preview deployments.

Production requires `DATABASE_URL`; this bootstrap is only for non-production
Vercel deployments without an external database.
Safe to call from both `wsgi.py` and `asgi.py` (guarded by lock + marker).
"""
import os
import tempfile
import threading
from pathlib import Path

_INIT_LOCK = threading.Lock()
_INITIALIZED = False


def ensure_ephemeral_db() -> None:
    """Ensure preview deployments have demo data in temporary SQLite storage."""
    global _INITIALIZED
    if _INITIALIZED:
        return
    if not (
        os.environ.get('VERCEL')
        and os.environ.get('VERCEL_ENV', '').strip().lower() != 'production'
        and not os.environ.get('DATABASE_URL', '').strip()
    ):
        _INITIALIZED = True
        return

    with _INIT_LOCK:
        if _INITIALIZED:
            return
        from django.core.management import call_command
        from django.db import connection

        marker = Path(tempfile.gettempdir()) / '.blogcms_initialized'
        tables = set(connection.introspection.table_names())
        if not marker.exists() or 'blog_post' not in tables or 'django_site' not in tables:
            call_command('migrate', '--noinput', verbosity=0)
            call_command('seed_demo', verbosity=0)
            marker.write_text('ok', encoding='utf-8')
        _INITIALIZED = True
