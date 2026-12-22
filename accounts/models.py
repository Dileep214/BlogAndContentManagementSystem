from django.contrib.auth.models import AbstractUser
from django.db import models

from blogcms.validators import validate_image_file


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        EDITOR = 'editor', 'Editor'
        AUTHOR = 'author', 'Author'

    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.AUTHOR,
        db_index=True,
    )
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        validators=[validate_image_file],
    )

    class Meta:
        ordering = ['-date_joined']

    def __str__(self) -> str:
        return self.display_name

    @property
    def display_name(self) -> str:
        full_name = self.get_full_name().strip()
        return full_name or self.username

    @property
    def initials(self) -> str:
        parts = self.display_name.split()
        if len(parts) >= 2:
            return f'{parts[0][0]}{parts[1][0]}'.upper()
        return self.display_name[:2].upper()

    @property
    def is_admin(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_editor(self) -> bool:
        return self.role == self.Role.EDITOR

    @property
    def is_author(self) -> bool:
        return self.role == self.Role.AUTHOR

    @property
    def can_manage_all_posts(self) -> bool:
        return self.is_admin or self.is_editor

    @property
    def role_badge_class(self) -> str:
        return {
            self.Role.ADMIN: 'badge-role-admin',
            self.Role.EDITOR: 'badge-role-editor',
            self.Role.AUTHOR: 'badge-role-author',
        }.get(self.role, 'badge-role-author')
