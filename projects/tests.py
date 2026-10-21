from datetime import timedelta
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Project

User = get_user_model()


class ProjectTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        settings = override_settings(MEDIA_ROOT=media.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.owner = User.objects.create_user(
            email="owner@example.com", name="Анна", surname="Иванова", password="Test-482!",
        )
        self.other = User.objects.create_user(
            email="other@example.com", name="Иван", surname="Петров", password="Test-482!",
        )
        self.project = Project.objects.create(name="TeamFinder", owner=self.owner)
        self.data = {
            "name": "Новый проект", "description": "Описание",
            "github_url": "https://github.com/example/project", "status": "open",
        }
        self.create_url = reverse("projects:create")
        self.detail_url = self.project.get_absolute_url()
        self.edit_url = reverse("projects:edit", args=[self.project.pk])
        self.delete_url = reverse("projects:delete", args=[self.project.pk])

    def test_public_list_and_detail(self):
        response = self.client.get(reverse("projects:list"))
        self.assertContains(response, self.project.name)
        self.assertTemplateUsed(response, "projects/project_list.html")
        response = self.client.get(self.detail_url)
        self.assertContains(response, self.project.name)
        self.assertContains(response, self.owner.get_full_name())
        self.assertTemplateUsed(response, "projects/project-details.html")
        self.assertNotContains(response, self.delete_url)

    def test_empty_list_creation_link_for_guest_and_user(self):
        self.project.delete()
        for authenticated in (False, True):
            with self.subTest(authenticated=authenticated):
                client = Client()
                if authenticated:
                    client.force_login(self.owner)
                response = client.get(reverse("projects:list"))
                self.assertContains(
                    response,
                    f'<a href="{self.create_url}" class="black-button">+ Создать проект</a>',
                    html=True,
                )
                self.assertNotContains(response, "window.location.href=''")
                target = client.get(self.create_url)
                if authenticated:
                    self.assertEqual(target.status_code, 200)
                else:
                    self.assertRedirects(
                        target, reverse("users:login") + "?next=" + self.create_url,
                    )

    def test_author_avatar_and_name_link_to_profile(self):
        profile_url = reverse("users:profile", args=[self.owner.id])
        for authenticated in (False, True):
            with self.subTest(authenticated=authenticated):
                client = Client()
                if authenticated:
                    client.force_login(self.other)
                response = client.get(reverse("projects:list"))
                self.assertContains(
                    response,
                    f'<a href="{profile_url}"><img src="{self.owner.avatar.url}" '
                    'alt="Аватар" class="avatar"></a>',
                    html=True,
                )
                self.assertContains(
                    response,
                    f'<a href="{profile_url}">{self.owner.get_full_name()}</a>',
                    html=True,
                )
                self.assertEqual(client.get(profile_url).status_code, 200)

    def test_list_pagination_and_order(self):
        created_at = timezone.now()
        for index in range(12):
            project = Project.objects.create(name=f"Проект {index}", owner=self.owner)
            Project.objects.filter(id=project.id).update(
                created_at=created_at + timedelta(seconds=index + 1),
            )
        response = self.client.get(reverse("projects:list"))
        self.assertEqual(len(response.context["page_obj"]), 12)
        self.assertEqual(response.context["page_obj"][0].name, "Проект 11")
        response = self.client.get(reverse("projects:list"), {"page": 2})
        self.assertEqual(list(response.context["page_obj"]), [self.project])

    def test_anonymous_cannot_modify(self):
        for url in (self.create_url, self.edit_url, self.delete_url):
            for method in (self.client.get, self.client.post):
                response = method(url)
                self.assertRedirects(response, reverse("users:login") + "?next=" + url)
        self.assertEqual(Project.objects.count(), 1)

    def test_create_assigns_owner_and_initial_participant(self):
        self.client.force_login(self.owner)
        response = self.client.post(self.create_url, dict(
            self.data, owner=self.other.pk, participants=[self.other.pk],
        ))
        project = Project.objects.exclude(pk=self.project.pk).get()
        self.assertRedirects(response, project.get_absolute_url())
        self.assertEqual(project.owner, self.owner)
        self.assertEqual(list(project.participants.all()), [self.owner])
        self.assertIsNotNone(project.created_at)
        self.assertIn(project, self.owner.owned_projects.all())
        self.assertIn(project, self.owner.participated_projects.all())

    def test_edit_prefills_form_and_preserves_owner(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.edit_url)
        self.assertTrue(response.context["is_edit"])
        self.assertEqual(response.context["form"].initial["name"], self.project.name)
        self.project.participants.add(self.owner)
        created_at = self.project.created_at
        response = self.client.post(
            self.edit_url,
            dict(
                self.data,
                status="closed",
                owner=self.other.pk))
        self.assertRedirects(response, self.detail_url)
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, self.data["name"])
        self.assertEqual(self.project.status, "closed")
        self.assertEqual(self.project.github_url, self.data["github_url"])
        self.assertEqual(self.project.owner, self.owner)
        self.assertEqual(self.project.created_at, created_at)
        self.assertEqual(list(self.project.participants.all()), [self.owner])

    def test_other_user_cannot_edit_or_delete(self):
        self.client.force_login(self.other)
        for url in (self.edit_url, self.delete_url):
            for method in (self.client.get, self.client.post):
                self.assertEqual(method(url, self.data).status_code, 403)
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "TeamFinder")

    def test_invalid_fields_on_create_and_edit(self):
        self.client.force_login(self.owner)
        for field, value in (
            ("name", " "), ("name", "a" * 201), ("status", "invalid"), ("status", ""),
            ("github_url", "invalid"), ("github_url", "https://example.com"),
            ("github_url", "https://github.com.evil.example"),
        ):
            for url in (self.create_url, self.edit_url):
                with self.subTest(field=field, url=url):
                    response = self.client.post(url, dict(self.data, **{field: value}))
                    self.assertEqual(response.status_code, 200)
                    self.assertIn(field, response.context["form"].errors)
                    self.assertContains(response, 'class="form-errors"')
        self.assertEqual(Project.objects.count(), 1)
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "TeamFinder")

    def test_optional_fields_and_name_limit(self):
        self.client.force_login(self.owner)
        response = self.client.post(self.create_url, {
            "name": "a" * 200, "status": "closed", "description": "", "github_url": "",
        })
        project = Project.objects.exclude(pk=self.project.pk).get()
        self.assertRedirects(response, project.get_absolute_url())

    def test_delete_requires_confirmation_and_post(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.delete_url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Project.objects.filter(pk=self.project.pk).exists())
        self.assertEqual(self.client.delete(self.delete_url).status_code, 405)
        response = self.client.post(self.delete_url)
        self.assertRedirects(response, reverse("projects:list"))
        self.assertFalse(Project.objects.filter(pk=self.project.pk).exists())
        self.assertEqual(User.objects.count(), 2)

    def test_missing_projects(self):
        self.client.force_login(self.owner)
        for url in ("/projects/999999/", "/projects/999999/edit/", "/projects/999999/delete/"):
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_csrf_protection(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        for url in (self.create_url, self.edit_url, self.delete_url):
            self.assertEqual(client.post(url, self.data).status_code, 403)

    def test_owner_profile_displays_project(self):
        response = self.client.get(reverse("users:profile", args=[self.owner.pk]))
        self.assertContains(response, self.project.name)
        self.assertContains(response, self.detail_url)
