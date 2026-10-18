from pathlib import Path
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .forms import RegistrationForm


User = get_user_model()


class AuthenticationTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        self.media_root = media.name
        settings = override_settings(MEDIA_ROOT=media.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.data = {
            "name": "Анна", "surname": "Иванова", "email": "Anna@EXAMPLE.COM",
            "password": "TeamFinder-strong-482!",
            "password_confirm": "TeamFinder-strong-482!",
        }

    def create_user(self, **kwargs):
        return User.objects.create_user(
            email="anna@example.com", password=self.data["password"],
            name="Анна", surname="Иванова", **kwargs,
        )

    def test_auth_pages(self):
        for name, template in (("register", "users/register.html"), ("login", "users/login.html")):
            with self.subTest(page=name):
                response = self.client.get(reverse(f"users:{name}"))
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, template)

    def test_registration_creates_user_and_avatar(self):
        response = self.client.post(reverse("users:register"), self.data)
        self.assertRedirects(response, reverse("users:login"))
        user = User.objects.get()
        self.assertEqual(user.email, "anna@example.com")
        self.assertEqual(user.phone, "")
        self.assertTrue(user.check_password(self.data["password"]))
        self.assertNotEqual(user.password, self.data["password"])
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertTrue(Path(user.avatar.path).is_file())
        with Image.open(user.avatar.path) as image:
            self.assertEqual(image.size, (200, 200))

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse("users:register"), dict(self.data, password_confirm="different")
        )
        self.assertFormError(response.context["form"], "password_confirm", "Пароли не совпадают.")
        self.assertFalse(User.objects.exists())

    def test_registration_rejects_duplicate_email(self):
        self.create_user()
        response = self.client.post(reverse("users:register"), self.data)
        self.assertFormError(
            response.context["form"],
            "email",
            "Пользователь с таким email уже существует.")
        self.assertEqual(User.objects.count(), 1)

    def test_registration_handles_duplicate_after_validation(self):
        self.create_user()
        # Имитируем появление email между проверкой формы и INSERT.
        with patch.object(RegistrationForm, "clean_email", return_value="anna@example.com"):
            response = self.client.post(reverse("users:register"), self.data)
        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["form"].errors)
        self.assertEqual(User.objects.count(), 1)

    def test_registration_rejects_invalid_fields(self):
        for field, value in (("email", "invalid"), ("name", "   "),
                             ("surname", ""), ("name", "a" * 125)):
            with self.subTest(field=field, value=value):
                response = self.client.post(reverse("users:register"),
                                            dict(self.data, **{field: value}))
                self.assertIn(field, response.context["form"].errors)
        self.assertFalse(User.objects.exists())

    @override_settings(AUTH_PASSWORD_VALIDATORS=[{
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    }])
    def test_registration_uses_password_validators(self):
        response = self.client.post(
            reverse("users:register"), dict(self.data, password="short", password_confirm="short")
        )
        self.assertIn("password", response.context["form"].errors)
        self.assertFalse(User.objects.exists())

    def test_login_by_email_ignores_case(self):
        user = self.create_user()
        response = self.client.post(reverse("users:login"), self.data)
        self.assertRedirects(response, "/projects/list/")

        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))

    def test_wrong_password_and_inactive_user(self):
        user = self.create_user()
        for password, active in (("wrong", True), (self.data["password"], False)):
            user.is_active = active
            user.save(update_fields=["is_active"])
            response = self.client.post(reverse("users:login"), {
                "email": user.email, "password": password,
            })
            self.assertFormError(response.context["form"], None, "Неверный email или пароль")
            self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_next_redirects_are_safe(self):
        self.create_user()
        for target in ("https://evil.example/", "//evil.example/", "javascript:alert(1)"):
            with self.subTest(target=target):
                response = self.client.post(reverse("users:login"), dict(self.data, next=target))
                self.assertRedirects(response, "/projects/list/")
                self.client.logout()
        response = self.client.post(
            reverse("users:login"), dict(
                self.data, next="/users/register/"))
        self.assertRedirects(response, "/users/register/")

    def test_logout_requires_post_and_clears_session(self):
        user = self.create_user()
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("users:logout")).status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)
        response = self.client.post(reverse("users:logout"), {"next": "https://evil.example/"})
        self.assertRedirects(response, "/projects/list/")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_csrf_on_registration_login_and_logout(self):
        client = Client(enforce_csrf_checks=True)
        for name in ("register", "login", "logout"):
            self.assertEqual(client.post(reverse(f"users:{name}"), self.data).status_code, 403)
        client.get(reverse("users:register"))
        token = client.cookies["csrftoken"].value
        response = client.post(
            reverse("users:register"), dict(
                self.data, csrfmiddlewaretoken=token))
        self.assertRedirects(response, reverse("users:login"))
        response = client.post(reverse("users:login"), dict(self.data, csrfmiddlewaretoken=token))
        self.assertRedirects(response, "/projects/list/")
        response = client.post(reverse("users:logout"), {
            "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
        })
        self.assertRedirects(response, "/projects/list/")


class ProfileTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        settings = override_settings(MEDIA_ROOT=media.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.owner = User.objects.create_user(
            email="owner@example.com", password="Strong-password-482!",
            name="Анна", surname="Иванова",
        )
        self.other = User.objects.create_user(
            email="other@example.com", password="Strong-password-482!",
            name="Иван", surname="Петров", phone="+79991112233",
        )
        self.url = reverse("users:edit_profile")
        self.data = {
            "name": "Мария", "surname": "Смирнова", "phone": "89991234567",
            "github_url": "https://github.com/maria", "about": "Python-разработчик",
        }

    def test_profile_is_public_and_shows_generated_avatar(self):
        response = self.client.get(reverse("users:profile", args=[self.owner.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/user-details.html")
        self.assertEqual(response.context["user"], self.owner)
        self.assertContains(response, self.owner.email)
        self.assertContains(response, self.owner.avatar.url)
        self.assertNotContains(response, 'href="' + self.url + '"')
        self.client.force_login(self.owner)
        self.assertContains(
            self.client.get(
                reverse(
                    "users:profile",
                    args=[
                        self.owner.pk])),
            self.url)

    def test_missing_profile_and_post_to_public_profile(self):
        self.assertEqual(self.client.get("/users/999999999").status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(
            self.client.post(
                reverse(
                    "users:profile",
                    args=[
                        self.other.pk]),
                self.data).status_code,
            405)
        self.other.refresh_from_db()
        self.assertEqual(self.other.name, "Иван")

    def test_anonymous_cannot_edit(self):
        for method in (self.client.get, self.client.post):
            response = method(self.url)
            self.assertRedirects(response, reverse("users:login") + "?next=" + self.url)

    def test_edit_prefills_owner_data(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"].instance, self.owner)
        self.assertEqual(response.context["form"].initial["name"], self.owner.name)
        self.assertNotIn("email", response.context["form"].fields)
        self.assertContains(response, 'enctype="multipart/form-data"')

    def test_edit_saves_only_allowed_fields_and_keeps_avatar(self):
        self.client.force_login(self.owner)
        original_avatar = self.owner.avatar.name
        response = self.client.post(self.url + f"?pk={self.other.pk}", dict(
            self.data, pk=self.other.pk, id=self.other.pk, user_id=self.other.pk,
            email="changed@example.com", is_staff="True", password="changed",
        ))
        self.assertRedirects(response, reverse("users:profile", args=[self.owner.pk]))
        self.owner.refresh_from_db()
        self.other.refresh_from_db()
        self.assertEqual(self.owner.name, self.data["name"])
        self.assertEqual(self.owner.surname, self.data["surname"])
        self.assertEqual(self.owner.phone, "+79991234567")
        self.assertEqual(self.owner.github_url, self.data["github_url"])
        self.assertEqual(self.owner.about, self.data["about"])
        self.assertEqual(self.owner.email, "owner@example.com")
        self.assertFalse(self.owner.is_staff)
        self.assertTrue(self.owner.check_password("Strong-password-482!"))
        self.assertEqual(self.owner.avatar.name, original_avatar)
        self.assertEqual(self.other.name, "Иван")
        self.assertEqual(self.client.post(
            f"/users/{self.other.pk}/edit-profile/", self.data).status_code, 404)

    def test_invalid_fields_show_errors_without_saving(self):
        self.client.force_login(self.owner)
        cases = [
            ("name", " "), ("surname", " "), ("phone", ""),
            ("name", "a" * 125), ("surname", "a" * 125),
            ("phone", "+799912345678"), ("about", "a" * 257),
            ("phone", "12345678901"), ("phone", "+7abcdefghij"),
            ("github_url", "not a URL"), ("github_url", "https://example.com/"),
            ("github_url", "https://github.com.evil.example/"),
            ("github_url", "https://github.com@evil.example/"),
        ]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                response = self.client.post(self.url, dict(self.data, **{field: value}))
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
                self.assertContains(response, 'class="form-errors"')
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.name, "Анна")

    def test_phone_uniqueness_checks_both_formats(self):
        self.client.force_login(self.owner)
        for stored in ("89991112233", "+79991112233"):
            self.other.phone = stored
            self.other.save(update_fields=["phone"])
            for submitted in ("89991112233", "+79991112233"):
                response = self.client.post(self.url, dict(self.data, phone=submitted))
                self.assertIn("phone", response.context["form"].errors)
        self.owner.phone = "+79991234567"
        self.owner.save(update_fields=["phone"])
        self.assertRedirects(
            self.client.post(
                self.url, self.data), reverse(
                "users:profile", args=[
                    self.owner.pk]))

    def test_optional_fields_and_maximum_lengths(self):
        self.client.force_login(self.owner)
        response = self.client.post(self.url, dict(
            self.data, name="a" * 124, surname="b" * 124,
            about="a" * 256, github_url="",
        ))
        self.assertRedirects(response, reverse("users:profile", args=[self.owner.pk]))
        self.assertRedirects(
            self.client.post(
                self.url, dict(
                    self.data, about="", github_url="")), reverse(
                "users:profile", args=[
                    self.owner.pk]))

    def test_avatar_upload_and_replacement(self):
        self.client.force_login(self.owner)
        old_avatar = self.owner.avatar.name
        for color in ("red", "blue"):
            buffer = BytesIO()
            Image.new("RGB", (32, 32), color=color).save(buffer, "PNG")
            upload = SimpleUploadedFile("avatar.png", buffer.getvalue(), content_type="image/png")
            response = self.client.post(self.url, dict(self.data, avatar=upload))
            self.assertRedirects(response, reverse("users:profile", args=[self.owner.pk]))
            self.owner.refresh_from_db()
            self.assertNotEqual(self.owner.avatar.name, old_avatar)
            with Image.open(self.owner.avatar.path) as image:
                self.assertEqual(image.size, (32, 32))
            old_avatar = self.owner.avatar.name

    def test_rejects_invalid_avatar_and_keeps_existing_file(self):
        self.client.force_login(self.owner)
        original = self.owner.avatar.name
        for name, content in (("avatar.png", b"not an image"),
                              ("avatar.svg", b"<svg></svg>"), ("empty.png", b"")):
            upload = SimpleUploadedFile(name, content, content_type="image/png")
            response = self.client.post(self.url, dict(self.data, avatar=upload))
            self.assertIn("avatar", response.context["form"].errors)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.avatar.name, original)

    def test_profile_edit_is_csrf_protected(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        self.assertEqual(client.post(self.url, self.data).status_code, 403)
