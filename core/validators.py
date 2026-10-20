import re
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError

from .constants import PHONE_DIGITS


def validate_github_url(value):
    if value:
        parsed = urlsplit(value)
        if parsed.scheme not in ("http", "https") or parsed.hostname != "github.com":
            raise ValidationError("Укажите ссылку на github.com.")


def normalize_phone(value):
    pattern = rf"(?:8[0-9]{{{PHONE_DIGITS}}}|\+7[0-9]{{{PHONE_DIGITS}}})"
    if not re.fullmatch(pattern, value):
        raise ValidationError("Введите телефон в формате 8XXXXXXXXXX или +7XXXXXXXXXX.")
    return f"+7{value[-PHONE_DIGITS:]}"
