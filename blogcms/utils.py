"""Shared utilities for slug generation."""
from django.utils.text import slugify


def generate_unique_slug(instance, source_value: str, slug_field: str = 'slug', max_length: int = 255) -> str:
    """Return a unique slug for `instance` based on `source_value`."""
    base_slug = slugify(source_value)[:max_length] or 'item'
    slug = base_slug
    model_class = instance.__class__
    queryset = model_class.objects.all()
    if instance.pk:
        queryset = queryset.exclude(pk=instance.pk)

    counter = 2
    while queryset.filter(**{slug_field: slug}).exists():
        suffix = f'-{counter}'
        trimmed = base_slug[: max_length - len(suffix)]
        slug = f'{trimmed}{suffix}'
        counter += 1

    return slug
