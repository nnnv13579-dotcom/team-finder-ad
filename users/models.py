from io import BytesIO
from uuid import uuid4

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.files.base import ContentFile
from django.db import models
from django.db.models.functions import Lower, Right
from PIL import Image, ImageDraw, ImageFont

from .managers import UserManager


class User(AbstractUser):
    username = None
    first_name = None
    last_name = None

    email = models.EmailField("Email", unique=True)
    name = models.CharField("Имя", max_length=124)
    surname = models.CharField("Фамилия", max_length=124)
    avatar = models.ImageField("Аватар", upload_to="avatars/")
    phone = models.CharField("Телефон", max_length=12)
    github_url = models.URLField("Ссылка на GitHub", blank=True)
    about = models.TextField("О себе", max_length=256, blank=True)
    skills = models.ManyToManyField(
        "skills.Skill", verbose_name="Навыки", related_name="users", blank=True
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname", "phone"]

    objects = UserManager()

    class Meta(AbstractUser.Meta):
        constraints = [
            models.UniqueConstraint(Lower("email"), name="user_email_unique_lower"),
            models.UniqueConstraint(
                Right("phone", 10), condition=~models.Q(phone=""),
                name="user_phone_unique_number",
            ),
        ]

    def __str__(self):
        return self.email

    def get_full_name(self):
        return f"{self.name} {self.surname}".strip()

    def get_short_name(self):
        return self.name

    def save(self, *args, **kwargs):
        self.email = type(self).objects.normalize_email(self.email)
        if not self.avatar:
            image = Image.new("RGB", (200, 200), color="#DCE6F1")
            draw = ImageDraw.Draw(image)
            font_path = (
                settings.BASE_DIR / "static" / "fonts"
                / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
            )
            font = ImageFont.truetype(str(font_path), size=100)
            draw.text(
                (100, 100), self.name[:1].upper(), font=font,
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
