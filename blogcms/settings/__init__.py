"""Select settings module based on DJANGO_ENV (default: dev)."""
import os

from dotenv import load_dotenv

load_dotenv()

DJANGO_ENV = os.environ.get('DJANGO_ENV', 'dev').lower()

if DJANGO_ENV == 'prod':
    from .prod import *  # noqa: F401, F403
else:
    from .dev import *  # noqa: F401, F403
