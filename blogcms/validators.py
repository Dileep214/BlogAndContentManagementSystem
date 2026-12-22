"""Shared validators for uploaded image files."""
from pathlib import Path

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG', 'WEBP', 'GIF'}
MAX_IMAGE_SIZE_MB = 5
MAX_IMAGE_SIZE_BYTES = MAX_IMAGE_SIZE_MB * 1024 * 1024


def validate_image_file(file_obj) -> None:
    """Validate uploaded image extension, file size, and actual image integrity."""
    if not file_obj:
        return

    ext = Path(file_obj.name).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        allowed = ', '.join(sorted(ALLOWED_IMAGE_EXTENSIONS))
        raise ValidationError(f'Unsupported image format ({ext or "unknown"}). Allowed: {allowed}.')

    if file_obj.size and file_obj.size > MAX_IMAGE_SIZE_BYTES:
        raise ValidationError(f'Image file size must not exceed {MAX_IMAGE_SIZE_MB} MB.')

    # Verify the bytes actually represent a valid image (defends against spoofed extensions).
    current_pos = None
    try:
        current_pos = file_obj.tell()
    except (AttributeError, OSError):
        pass

    try:
        with Image.open(file_obj) as img:
            img.verify()
            if img.format not in ALLOWED_IMAGE_FORMATS:
                raise ValidationError(f'Unsupported image content type: {img.format}.')
    except (UnidentifiedImageError, OSError) as exc:
        raise ValidationError('Uploaded file is not a valid image.') from exc
    finally:
        if current_pos is not None:
            try:
                file_obj.seek(current_pos)
            except (AttributeError, OSError):
                pass
