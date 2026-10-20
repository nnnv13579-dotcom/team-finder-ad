from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import Project

User = get_user_model()


class ProjectActionTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        media = TemporaryDirectory()
        cls.addClassCleanup(media.cleanup)
        settings = override_settings(MEDIA_ROOT=media.name)
        settings.enable()
        cls.addClassCleanup(settings.disable)

    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            email="owner@example.com", name="Owner", surname="Example",
        )
        cls.member = User.objects.create_user(
            email="member@example.com", name="Member", surname="Example",
        )
        cls.project = Project.objects.create(name="TeamFinder", owner=cls.owner)
        cls.project.participants.add(cls.owner)

    def action_url(self, name, pk=None):
        return reverse(f"projects:{name}", args=[pk or self.project.pk])

    def test_join_and_leave_without_duplicate_members(self):
        self.client.force_login(self.member)
        url = self.action_url("participate")
        for expected, count in ((True, 2), (False, 1), (True, 2)):
            response = self.client.post(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {
                "status": "ok", "participant": expected, "participants_count": count,
            })
        self.assertEqual(self.project.participants.filter(pk=self.member.pk).count(), 1)
        response = self.client.get(self.project.get_absolute_url())
        self.assertContains(response, self.member.get_full_name())
        self.assertContains(response, "Отказаться от участия")

    def test_owner_cannot_toggle_membership(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(self.action_url("participate")).status_code, 403)
        self.assertTrue(self.project.participants.filter(pk=self.owner.pk).exists())

    def test_closed_project_membership_follows_toggle_contract(self):
        self.project.status = "closed"
        self.project.save(update_fields=["status"])
        self.client.force_login(self.member)
        self.assertTrue(self.client.post(self.action_url("participate")).json()["participant"])
        self.assertFalse(self.client.post(self.action_url("participate")).json()["participant"])

    def test_complete_only_once_and_preserve_participants(self):
        self.client.force_login(self.owner)
        response = self.client.post(self.action_url("complete"))
        self.assertEqual(response.json(), {"status": "ok", "project_status": "closed"})
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "closed")
        self.assertEqual(self.client.post(self.action_url("complete")).status_code, 409)
        self.assertTrue(self.project.participants.filter(pk=self.owner.pk).exists())
        self.assertNotContains(
            self.client.get(
                self.project.get_absolute_url()),
            'id="complete-project-btn"')

    def test_complete_forbidden_for_nonowner(self):
        self.client.force_login(self.member)
        self.assertEqual(self.client.post(self.action_url("complete")).status_code, 403)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "open")

    def test_actions_require_post_and_authentication(self):
        for name in ("complete", "participate"):
            url = self.action_url(name)
            self.assertEqual(self.client.get(url).status_code, 405)
            response = self.client.post(url)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith(reverse("users:login")))

    def test_missing_and_invalid_ids(self):
        self.client.force_login(self.owner)
        for name in ("complete", "participate"):
            self.assertEqual(self.client.post(self.action_url(name, 999999)).status_code, 404)
            self.assertEqual(self.client.post(self.action_url(name, 10**40)).status_code, 404)
        self.assertEqual(self.client.post("/projects/invalid/complete/").status_code, 404)

    def test_csrf_enforced_and_valid_ajax_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        for name in ("complete", "participate"):
            self.assertEqual(client.post(self.action_url(name)).status_code, 403)
        client.get(self.project.get_absolute_url())
        response = client.post(
            self.action_url("complete"), {}, content_type="application/json",
            HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value,
        )
        self.assertEqual(response.status_code, 200)

    def test_buttons_enabled_and_slashless_contract(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.project.get_absolute_url())
        self.assertContains(response, 'id="complete-project-btn"')
        self.assertNotContains(response, " disabled")
        self.client.force_login(self.member)
        self.assertContains(
            self.client.get(
                self.project.get_absolute_url()),
            'id="participate-btn"')
        self.assertEqual(self.client.get(self.action_url(
            "participate").rstrip("/")).status_code, 301)
        self.assertEqual(self.client.post(self.action_url("participate")).status_code, 200)
