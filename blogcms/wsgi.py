import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'blogcms.settings')

application = get_wsgi_application()

from blogcms.bootstrap import ensure_ephemeral_db  # noqa: E402

ensure_ephemeral_db()
