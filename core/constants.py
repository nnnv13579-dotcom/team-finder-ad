from django.db import models

NAME_MAX_LENGTH = 124
PROJECT_NAME_MAX_LENGTH = 200
EMAIL_MAX_LENGTH = 254
PHONE_MAX_LENGTH = 12
ABOUT_MAX_LENGTH = 256
PHONE_DIGITS = 10
PAGE_SIZE = 12
SKILL_SUGGESTIONS_LIMIT = 10
AVATAR_SIZE = 200
AVATAR_FONT_SIZE = AVATAR_SIZE // 2
BIGINT_MAX = 9223372036854775807


class ProjectStatus(models.TextChoices):
    OPEN = "open", "Открыт"
    CLOSED = "closed", "Закрыт"


STATUS_MAX_LENGTH = max(len(value) for value in ProjectStatus.values)
