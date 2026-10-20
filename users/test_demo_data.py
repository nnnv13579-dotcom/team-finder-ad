from io import StringIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from projects.models import Project
from users.models import Skill

from .management.commands.create_demo_data import DEMO_USERS

User = get_user_model()


class DemoDataTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        settings = override_settings(MEDIA_ROOT=media.name)
        settings.enable()
        self.addCleanup(settings.disable)

    def test_creates_fictional_users_with_projects_and_random_passwords(self):
        output = StringIO()
        call_command("create_demo_data", stdout=output)
        credentials = {}
        for line in output.getvalue().splitlines():
            if "@teamfinder.invalid: " in line:
                email, password = line.split(": ", 1)
                credentials[email] = password
        self.assertEqual(len(credentials), 3)
        self.assertEqual(len(set(credentials.values())), 3)
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(Project.objects.count(), 3)
        self.assertEqual(Skill.objects.count(), 3)
        for user in User.objects.all():
            self.assertTrue(user.check_password(credentials[user.email]))
            self.assertFalse(user.is_staff)
            self.assertFalse(user.is_superuser)
            self.assertTrue(user.avatar.storage.exists(user.avatar.name))
            self.assertEqual(user.skills.count(), 1)
            self.assertTrue(user.owned_projects.get().participants.filter(pk=user.pk).exists())

    def test_repeated_command_keeps_accounts_passwords_and_projects(self):
        call_command("create_demo_data", stdout=StringIO())
        users = list(User.objects.order_by("email").values())
        projects = list(Project.objects.order_by("name").values())
        output = StringIO()
        call_command("create_demo_data", stdout=output)
        self.assertEqual(users, list(User.objects.order_by("email").values()))
        self.assertEqual(projects, list(Project.objects.order_by("name").values()))
        self.assertNotIn("@teamfinder.invalid: ", output.getvalue())

    def test_email_collision_leaves_all_existing_data_untouched(self):
        user = User.objects.create_user(
            email=DEMO_USERS[-1][0], name="Existing", surname="User",
            password="Existing-password-482!", about="Existing account",
        )
        before = list(User.objects.values())
        with self.assertRaises(CommandError):
            call_command("create_demo_data", stdout=StringIO())
        self.assertEqual(before, list(User.objects.values()))
        self.assertFalse(Project.objects.exists())
        self.assertFalse(Skill.objects.exists())
        user.refresh_from_db()
        self.assertTrue(user.check_password("Existing-password-482!"))

    def test_unrelated_users_and_projects_are_not_modified(self):
        user = User.objects.create_user(
            email="existing@example.invalid", name="Existing", surname="User",
        )
        project = Project.objects.create(name="Existing project", owner=user)
        user_before = list(User.objects.filter(pk=user.pk).values())
        project_before = list(Project.objects.filter(pk=project.pk).values())
        call_command("create_demo_data", stdout=StringIO())
        self.assertEqual(user_before, list(User.objects.filter(pk=user.pk).values()))
        self.assertEqual(project_before, list(Project.objects.filter(pk=project.pk).values()))
