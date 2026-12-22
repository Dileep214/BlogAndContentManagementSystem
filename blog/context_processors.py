"""Template context processors for the blog app."""
from .models import Category


def nav_categories(request):
    """Provide blog categories to the shared navbar dropdown."""
    return {
        'nav_categories': Category.objects.all(),
    }
