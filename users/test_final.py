from tempfile import TemporaryDirectory
from urllib.parse import urlencode

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from users.models import Skill

User = get_user_model()


class FinalUserTests(TestCase):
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
            email="owner@example.com", name="Anna", surname="Example",
            password="Strong-password-482!", phone="+79991234567",
        )
        cls.skill = Skill.objects.create(name="C++ & Python")
        cls.owner.skills.add(cls.skill)

    def test_user_list_is_public_and_links_to_profiles(self):
        response = self.client.get(reverse("users:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("users:profile", args=[self.owner.pk]))
        self.assertContains(response, "C++ &amp; Python")
        self.assertEqual(list(response.context["participants"]), [self.owner])

    def test_empty_filter_reset_link_for_guest_and_user(self):
        list_url = reverse("users:list")
        for authenticated in (False, True):
            with self.subTest(authenticated=authenticated):
                client = Client()
                if authenticated:
                    client.force_login(self.owner)
                response = client.get(list_url, {"skill": "Missing skill"})
                self.assertContains(
                    response, f'<a href="{list_url}" class="black-button">Сбросить</a>',
                    html=True,
                )
                self.assertNotContains(response, "window.location.href=''")
                unfiltered = client.get(list_url)
                self.assertEqual(list(unfiltered.context["participants"]), [self.owner])

    def test_participant_name_and_contact_button_link_to_profile(self):
        profile_url = reverse("users:profile", args=[self.owner.id])
        for authenticated in (False, True):
            with self.subTest(authenticated=authenticated):
                client = Client()
                if authenticated:
                    client.force_login(self.owner)
                response = client.get(reverse("users:list"))
                self.assertContains(
                    response,
                    '<h3 class="participant-name">'
                    f'<a href="{profile_url}">{self.owner.get_full_name()}</a></h3>',
                    html=True,
                )
                self.assertContains(response, f'<a href="{profile_url}" class="white-button">')
                self.assertEqual(client.get(profile_url).status_code, 200)

    def test_filter_is_case_insensitive_exact_and_encoded(self):
        for index in range(13):
            user = User.objects.create_user(
                email=f"member{index}@example.com", name="Member", surname="Example",
            )
            user.skills.add(self.skill)
        response = self.client.get(reverse("users:list"), {"skill": "c++ & python"})
        self.assertEqual(response.context["page_obj"].paginator.count, 14)
        self.assertEqual(len(response.context["page_obj"]), 12)
        self.assertEqual(response.context["page_obj"][0].email, "member12@example.com")
        self.assertEqual(response.context["query_prefix"],
                         urlencode({"skill": "c++ & python"}) + "&")
        self.assertContains(response, 'filter-chip active')
        response = self.client.get(reverse("users:list"), {"skill": "c++ & python", "page": 2})
        self.assertEqual(len(response.context["page_obj"]), 2)
        self.assertEqual(len({user.pk for user in response.context["page_obj"]}), 2)
        self.assertEqual(
            self.client.get(
                reverse("users:list"), {
                    "skill": "Python"}).context["page_obj"].paginator.count, 0)

    def test_empty_filter_results_and_bad_page(self):
        response = self.client.get(reverse("users:list"), {"skill": "<script>invalid</script>"})
        self.assertContains(response, "Пока нет участников")
        self.assertNotContains(response, "<script>invalid</script>")
        for page in ("invalid", "0", "-1", "99999"):
            self.assertEqual(
                self.client.get(
                    reverse("users:list"), {
                        "page": page}).status_code, 404)

    def test_skill_search_uses_prefix(self):
        self.assertEqual(self.client.get(reverse("users:skill_search"), {"q": "Python"}).json(), [])
        self.assertEqual(
            len(self.client.get(reverse("users:skill_search"), {"q": "c++"}).json()), 1)

    def test_password_change_updates_hash_and_preserves_session(self):
        self.client.force_login(self.owner)
        url = reverse("users:change_password")
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(url, {
            "old_password": "Strong-password-482!", "new_password1": "New-password-832!",
            "new_password2": "New-password-832!",
        })
        self.assertRedirects(response, reverse("users:profile", args=[self.owner.pk]))
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password("New-password-832!"))
        self.assertIn("_auth_user_id", self.client.session)

    def test_password_change_rejects_wrong_old_password_and_mismatch(self):
        self.client.force_login(self.owner)
        for old, confirmation, field in (
            ("wrong", "New-password-832!", "old_password"),
            ("Strong-password-482!", "different", "new_password2"),
        ):
            response = self.client.post(reverse("users:change_password"), {
                "old_password": old, "new_password1": "New-password-832!",
                "new_password2": confirmation,
            })
            self.assertIn(field, response.context["form"].errors)
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password("Strong-password-482!"))

    def test_password_change_requires_login(self):
        response = self.client.get(reverse("users:change_password"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("users:login")))

    def test_validation_protects_phone_and_email_and_allows_empty_phones(self):
        duplicate = User(
            email="other@example.com", phone="89991234567", name="Other", surname="Example"
        )
        with self.assertRaises(ValidationError) as error:
            duplicate.full_clean(exclude=["password", "avatar"])
        self.assertIn("phone", error.exception.message_dict)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create(
                    email="OWNER@EXAMPLE.COM", name="Other", surname="Example",
                    avatar="avatars/example.png",
                )
        for index in range(2):
            User.objects.create_user(
                email=f"empty{index}@example.com",
                name="Empty",
                surname="Example")

    def test_admin_models_and_forms_work(self):
        admin = User.objects.create_superuser(
            email="admin@example.com", password="Strong-password-482!", name="Admin",
            surname="Example", phone="+79999999999",
        )
        self.client.force_login(admin)
        for name in ("users_user", "users_skill", "projects_project"):
            self.assertEqual(self.client.get(reverse(f"admin:{name}_changelist")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:users_user_add")).status_code, 200)
        self.assertEqual(
            self.client.get(
                reverse(
                    "admin:users_user_change",
                    args=[
                        self.owner.pk])).status_code,
            200)
