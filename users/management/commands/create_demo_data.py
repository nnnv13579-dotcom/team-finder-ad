import secrets

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from projects.models import Project
from skills.models import Skill


User = get_user_model()
DEMO_MARKER = "Демонстрационный аккаунт TeamFinder: create_demo_data."
DEMO_USERS = (
    ("demo.alex@teamfinder.invalid", "Алекс", "Демов", "Python", "Демо: Python-команда"),
    ("demo.daria@teamfinder.invalid", "Дарья", "Примерова", "Django", "Демо: Django-проект"),
    ("demo.max@teamfinder.invalid", "Макс", "Тестов", "PostgreSQL", "Демо: база знаний"),
)


class Command(BaseCommand):
    help = (
        "Создать три вымышленных демоаккаунта с навыками и проектами "
        "без изменения других данных."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        # Сначала проверяем все адреса: конфликт не должен оставлять частичные данные.
        existing = {}
        for email, *_ in DEMO_USERS:
            user = User.objects.filter(email__iexact=email).first()
            if user is not None and user.about != DEMO_MARKER:
                raise CommandError(
                    "Демоадрес уже занят другим аккаунтом. Существующие данные не изменены."
                )
            existing[email] = user

        credentials = []
        created_users = 0
        created_projects = 0
        for email, name, surname, skill_name, project_name in DEMO_USERS:
            user = existing[email]
            if user is None:
                password = secrets.token_urlsafe(24)
                user = User.objects.create_user(
                    email=email, password=password, name=name, surname=surname,
                    about=DEMO_MARKER,
                )
                created_users += 1
                credentials.append((email, password))
                skill, _ = Skill.objects.get_or_create(
                    name__iexact=skill_name, defaults={"name": skill_name}
                )
                user.skills.add(skill)

            if not user.owned_projects.exists():
                project = Project.objects.create(
                    name=project_name, description="Вымышленный проект для проверки TeamFinder.",
                    owner=user, status="open",
                )
                project.participants.add(user)
                created_projects += 1

        self.stdout.write(
            f"Создано пользователей: {created_users}; проектов: {created_projects}."
        )
        for email, password in credentials:
            self.stdout.write(f"{email}: {password}")
        if credentials:
            self.stdout.write(
                "Пароли случайные, показаны только сейчас. Не сохраняйте их в Git."
            )
        else:
            self.stdout.write("Существующие демоаккаунты и их пароли сохранены.")
