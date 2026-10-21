import re

from django.core.exceptions import ValidationError

from projects.constants import PHONE_DIGITS


def normalize_phone(value):
    pattern = rf"(?:8[0-9]{{{PHONE_DIGITS}}}|\+7[0-9]{{{PHONE_DIGITS}}})"
    if not re.fullmatch(pattern, value):
        raise ValidationError("Введите телефон в формате 8XXXXXXXXXX или +7XXXXXXXXXX.")
    return f"+7{value[-PHONE_DIGITS:]}"
