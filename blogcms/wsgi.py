import os
import tempfile
from pathlib import Path

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'blogcms.settings')

application = get_wsgi_application()

# On Vercel without an external Postgres DATABASE_URL, bootstrap an ephemeral
# SQLite database + demo media in /tmp once per cold start so the live site works.
if os.environ.get('VERCEL') and not os.environ.get('DATABASE_URL', '').strip():
    _marker = Path(tempfile.gettempdir()) / '.blogcms_initialized'
    if not _marker.exists():
        from django.core.management import call_command

        call_command('migrate', '--noinput', verbosity=0)
        call_command('seed_demo', verbosity=0)
        _marker.write_text('ok', encoding='utf-8')
