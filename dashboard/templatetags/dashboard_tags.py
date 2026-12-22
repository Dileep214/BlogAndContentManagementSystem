"""Custom template filters and tags for the BlogCMS dashboard."""
from django import template

register = template.Library()


@register.filter
def compact_number(value) -> str:
    """Format large integers compactly (e.g., 12500 -> '12.5K', 12000 -> '12K')."""
    try:
        num = int(value)
    except (TypeError, ValueError):
        return '0'

    if num >= 1_000_000:
        formatted = f'{num / 1_000_000:.1f}'.rstrip('0').rstrip('.')
        return f'{formatted}M'
    if num >= 1_000:
        formatted = f'{num / 1_000:.1f}'.rstrip('0').rstrip('.')
        return f'{formatted}K'
    return str(num)


@register.filter
def category_badge_class(category_name: str) -> str:
    """Return the theme pill CSS class for a given category name."""
    key = (category_name or '').strip().lower()
    mapping = {
        'technology': 'badge-cat-technology',
        'lifestyle': 'badge-cat-lifestyle',
        'health': 'badge-cat-health',
        'tech': 'badge-cat-tech',
    }
    return mapping.get(key, 'badge-category')


@register.simple_tag(takes_context=True)
def querystring_replace(context, **kwargs) -> str:
    """Return the current URL query string with updated parameters (for pagination)."""
    request = context.get('request')
    if not request:
        return ''
    params = request.GET.copy()
    for key, val in kwargs.items():
        if val is None or val == '':
            params.pop(key, None)
        else:
            params[key] = str(val)
    return params.urlencode()
