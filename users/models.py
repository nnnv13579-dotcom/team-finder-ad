from io import BytesIO
from uuid import uuid4

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import models
from PIL import Image, ImageDraw, ImageFont

from core.constants import (
    ABOUT_MAX_LENGTH,
    AVATAR_FONT_SIZE,
    AVATAR_SIZE,
    EMAIL_MAX_LENGTH,
    NAME_MAX_LENGTH,
    PHONE_MAX_LENGTH,
)
from core.validators import normalize_phone

from .managers import UserManager


class User(AbstractUser):
    username = None
    first_name = None
    last_name = None

    email = models.EmailField("Электронная почта", max_length=EMAIL_MAX_LENGTH, unique=True)
    name = models.CharField("Имя", max_length=NAME_MAX_LENGTH)
    surname = models.CharField("Фамилия", max_length=NAME_MAX_LENGTH)
    avatar = models.ImageField("Аватар", upload_to="avatars/")
    phone = models.CharField("Телефон", max_length=PHONE_MAX_LENGTH)
    github_url = models.URLField("Ссылка на GitHub", blank=True)
    about = models.TextField("О себе", max_length=ABOUT_MAX_LENGTH, blank=True)
    skills = models.ManyToManyField(
        "users.Skill", verbose_name="Навыки", related_name="users", blank=True
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname", "phone"]

    objects = UserManager()

    class Meta(AbstractUser.Meta):
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"
        ordering = ["-date_joined", "email"]

    def clean(self):
        super().clean()
        others = type(self).objects.exclude(pk=self.pk)
        if others.filter(email__iexact=self.email).exists():
            raise ValidationError({"email": "Пользователь с таким email уже существует."})
        if self.phone:
            self.phone = normalize_phone(self.phone)
            aliases = [self.phone, "8" + self.phone[2:]]
            if others.filter(phone__in=aliases).exists():
                raise ValidationError(
                    {"phone": "Этот телефон уже используется другим пользователем."})

    def __str__(self):
        return self.email

    def get_full_name(self):
        return f"{self.name} {self.surname}".strip()

    def get_short_name(self):
        return self.name

    def save(self, *args, **kwargs):
        self.email = type(self).objects.normalize_email(self.email)
        if not self.avatar:
            image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), color="#DCE6F1")
            draw = ImageDraw.Draw(image)
            font_path = (
                settings.BASE_DIR / "static" / "fonts"
                / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
            )
            font = ImageFont.truetype(str(font_path), size=AVATAR_FONT_SIZE)
            draw.text(
                (AVATAR_SIZE // 2, AVATAR_SIZE // 2), self.name[:1].upper(), font=font,
                fill="#243447", anchor="mm",
            )
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            self.avatar.save(
                f"avatar_{uuid4()}.png", ContentFile(buffer.getvalue()), save=False
            )
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"avatar"}
        super().save(*args, **kwargs)


class Skill(models.Model):
    name = models.CharField("Название навыка", max_length=NAME_MAX_LENGTH, unique=True)

    class Meta:
        db_table = "skills_skill"
        ordering = ["name"]
        verbose_name = "навык"
        verbose_name_plural = "навыки"

    def clean(self):
        super().clean()
        self.name = self.name.strip()
        if type(self).objects.exclude(pk=self.pk).filter(name__iexact=self.name).exists():
            raise ValidationError({"name": "Навык с таким названием уже существует."})

    def __str__(self):
        return self.name
