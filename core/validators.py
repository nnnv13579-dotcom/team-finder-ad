from urllib.parse import urlsplit

from django.core.exceptions import ValidationError


def validate_github_url(value):
    if value:
        parsed = urlsplit(value)
        if parsed.scheme not in ("http", "https") or parsed.hostname != "github.com":
            raise ValidationError("Укажите ссылку на github.com.")
    return value
