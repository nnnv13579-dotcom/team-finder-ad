from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from users.models import Skill

User = get_user_model()


class UserSkillsTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        settings = override_settings(MEDIA_ROOT=media.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.owner = User.objects.create_user(
            email="owner@example.com", password="Test-password-482!",
            name="Анна", surname="Иванова",
        )
        self.other = User.objects.create_user(
            email="other@example.com", password="Test-password-482!",
            name="Иван", surname="Петров",
        )
        self.skill = Skill.objects.create(name="Python")
        self.search_url = reverse("users:skill_search")
        self.add_url = reverse("users:skill_add", args=[self.owner.pk])
        self.remove_url = reverse("users:skill_remove", args=[self.owner.pk, self.skill.pk])

    def post(self, data, url=None):
        return self.client.post(url or self.add_url, data, content_type="application/json")

    def test_search_is_public_case_insensitive_and_limited(self):
        for index in range(12):
            Skill.objects.create(name=f"Python {index:02}")
        response = self.client.get(self.search_url, {"q": " pYtH "})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 10)
        self.assertEqual(response.json()[0], {"id": self.skill.pk, "name": "Python"})
        for query in ("", "   ", "nonexistent"):
            self.assertEqual(self.client.get(self.search_url, {"q": query}).json(), [])

    def test_search_only_allows_get(self):
        response = self.client.post(self.search_url)
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response["Allow"], "GET")

    def test_add_existing_skill_and_repeat(self):
        self.client.force_login(self.owner)
        for skill_id in (self.skill.pk, str(self.skill.pk)):
            response = self.post({"skill_id": skill_id})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["skill_id"], self.skill.pk)
            self.assertEqual(response.json()["name"], "Python")
            self.assertFalse(response.json()["created"])
        self.assertEqual(self.owner.skills.count(), 1)
        self.assertEqual(Skill.objects.count(), 1)

    def test_create_skill_and_reuse_different_case(self):
        self.client.force_login(self.owner)
        first = self.post({"name": " Django "})
        second = self.post({"name": "dJANGO"})
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["id"], second.json()["id"])
        self.assertTrue(first.json()["created"])
        self.assertTrue(first.json()["added"])
        self.assertFalse(second.json()["created"])
        self.assertFalse(second.json()["added"])
        self.assertEqual(first.json()["name"], "Django")
        self.assertEqual(Skill.objects.count(), 2)
        self.assertEqual(self.owner.skills.count(), 1)
        self.assertEqual(self.post({"name": "PYTHON"}).json()["id"], self.skill.pk)

    def test_database_prevents_case_duplicates(self):
        with self.assertRaises(ValidationError):
            Skill(name="PYTHON").full_clean()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Skill.objects.create(name="Python")

    def test_remove_requires_membership_and_keeps_shared_skill(self):
        self.owner.skills.add(self.skill)
        self.other.skills.add(self.skill)
        self.client.force_login(self.owner)
        response = self.client.post(self.remove_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertEqual(self.client.post(self.remove_url).status_code, 404)
        self.assertFalse(self.owner.skills.exists())
        self.assertTrue(self.other.skills.filter(pk=self.skill.pk).exists())
        self.assertTrue(Skill.objects.filter(pk=self.skill.pk).exists())

    def test_changes_require_login(self):
        for url in (self.add_url, self.remove_url):
            response = self.post({"skill_id": self.skill.pk}, url)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith(reverse("users:login")))

    def test_changes_require_owner(self):
        self.owner.skills.add(self.skill)
        self.client.force_login(self.other)
        for url in (self.add_url, self.remove_url):
            response = self.post({"name": "Forbidden"}, url)
            self.assertEqual(response.status_code, 403)
            self.assertIn("error", response.json())
        self.assertTrue(self.owner.skills.filter(pk=self.skill.pk).exists())
        self.assertFalse(Skill.objects.filter(name="Forbidden").exists())

    def test_mutations_only_allow_post(self):
        self.client.force_login(self.owner)
        for url in (self.add_url, self.remove_url):
            for method in (self.client.get, self.client.put, self.client.delete):
                response = method(url)
                self.assertEqual(response.status_code, 405)
                self.assertEqual(response["Allow"], "POST")

    def test_invalid_json_and_content_type(self):
        self.client.force_login(self.owner)
        response = self.client.post(self.add_url, "{", content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.post(self.add_url, {"name": "Django"}).status_code, 415)
        for data in ([], None, "string", {}, {"name": "Django", "skill_id": self.skill.pk}):
            self.assertEqual(self.post(data).status_code, 400)

    def test_invalid_names_and_ids(self):
        self.client.force_login(self.owner)
        for name in (None, 123, [], "", "  ", "a" * 125):
            self.assertEqual(self.post({"name": name}).status_code, 400)
        for skill_id in (None, True, [], 1.5, "invalid", -1, 0):
            self.assertEqual(self.post({"skill_id": skill_id}).status_code, 400)
        self.assertEqual(self.post({"skill_id": "9" * 100}).status_code, 404)
        response = self.post({"name": "a" * 124})
        self.assertEqual(response.status_code, 200)

    def test_nonexistent_skill(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.post({"skill_id": 999999}).status_code, 404)
        url = reverse("users:skill_remove", args=[self.owner.pk, 999999])
        self.assertEqual(self.client.post(url).status_code, 404)

    def test_large_remove_id_and_missing_profile(self):
        self.client.force_login(self.owner)
        url = reverse("users:skill_remove", args=[self.owner.id, 10**100])
        self.assertEqual(self.client.post(url).status_code, 404)
        url = reverse("users:skill_add", args=[999999])
        self.assertEqual(self.post({"name": "Python"}, url).status_code, 404)

    def test_csrf_protection_and_valid_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        for url in (self.add_url, self.remove_url):
            self.assertEqual(client.post(url, {"name": "Django"},
                             content_type="application/json").status_code, 403)
        client.get(reverse("users:profile", args=[self.owner.pk]))
        token = client.cookies["csrftoken"].value
        response = client.post(self.add_url,
                               {"skill_id": self.skill.pk},
                               content_type="application/json",
                               HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(client.post(self.remove_url, HTTP_X_CSRFTOKEN=token).status_code, 200)

    def test_profile_displays_skills_without_edit_controls_for_visitors(self):
        self.owner.skills.add(self.skill)
        url = reverse("users:profile", args=[self.owner.pk])
        for viewer in (None, self.other):
            if viewer:
                self.client.force_login(viewer)
            response = self.client.get(url)
            self.assertContains(response, "Python")
            self.assertNotContains(response, 'id="add-skill-btn"')
            self.assertNotContains(response, 'class="remove-skill-btn"')
