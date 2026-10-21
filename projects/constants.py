from django.db import models

PROJECT_NAME_MAX_LENGTH = 200
EMAIL_MAX_LENGTH = 254
PHONE_MAX_LENGTH = 12
ABOUT_MAX_LENGTH = 256
PHONE_DIGITS = 10


class ProjectStatus(models.TextChoices):
    OPEN = "open", "Открыт"
    CLOSED = "closed", "Закрыт"
