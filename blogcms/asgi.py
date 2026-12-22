import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'blogcms.settings')

application = get_asgi_application()

from blogcms.bootstrap import ensure_ephemeral_db  # noqa: E402

ensure_ephemeral_db()
