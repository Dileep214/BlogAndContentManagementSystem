"""Ephemeral SQLite + demo media bootstrap for Vercel serverless cold starts.

Only runs when `VERCEL` is set and no external `DATABASE_URL` is configured.
Safe to call from both `wsgi.py` and `asgi.py` (guarded by lock + marker).
"""
import os
import tempfile
import threading
from pathlib import Path

_INIT_LOCK = threading.Lock()
_INITIALIZED = False


def ensure_ephemeral_db() -> None:
    """Ensure SQLite tables and demo data exist in /tmp when running on Vercel."""
    global _INITIALIZED
    if _INITIALIZED:
        return
    if not (os.environ.get('VERCEL') and not os.environ.get('DATABASE_URL', '').strip()):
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
