from http import HTTPStatus

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.urls import Resolver404, resolve, reverse

from core.validators import validate_github_url
from projects.constants import ProjectStatus
from projects.forms import ProjectForm
from projects.models import Project
from users.forms import ProfileForm
from users.models import Skill, User


class ReviewRegressionTests(SimpleTestCase):
    def test_root_redirects_to_named_project_list(self):
        self.assertRedirects(
            self.client.get("/"), reverse("projects:list"), fetch_redirect_response=False,
        )

    def test_routes_use_explicit_object_parameters(self):
        self.assertEqual(reverse("users:profile", kwargs={"user_id": 4}), "/users/4/")
        self.assertEqual(reverse("projects:detail", kwargs={"project_id": 5}), "/projects/5/")
        for url in ("/project/list/", "/projects/5", "/users/4"):
            with self.subTest(url=url), self.assertRaises(Resolver404):
                resolve(url)

    def test_status_choices_and_field_sizes_use_constants(self):
        field = Project._meta.get_field("status")
        self.assertEqual(field.default, ProjectStatus.OPEN)
        self.assertEqual(field.max_length, max(len(value) for value in ProjectStatus.values))
        self.assertEqual(field.choices, ProjectStatus.choices)
        self.assertEqual(Project(status=ProjectStatus.CLOSED).get_status_display(), "Закрыт")

    def test_models_do_not_have_extra_constraints(self):
        for model in (User, Skill, Project):
            with self.subTest(model=model):
                self.assertEqual(model._meta.constraints, [])
        self.assertEqual(Skill._meta.app_label, "users")
        self.assertTrue(User._meta.get_field("email").unique)
        self.assertTrue(Skill._meta.get_field("name").unique)

    def test_github_validator_is_shared_and_rejects_lookalike_hosts(self):
        for url in ("https://github.com/example", "http://github.com/example/repo", ""):
            self.assertEqual(validate_github_url(url), url)
            for form_class in (ProfileForm, ProjectForm):
                form = form_class()
                form.cleaned_data = {"github_url": url}
                self.assertEqual(form.clean_github_url(), url)
        for url in ("https://github.com.example.org/repo", "https://example.org/github.com"):
            with self.subTest(url=url), self.assertRaises(ValidationError):
                validate_github_url(url)

    def test_ajax_guest_redirects_without_executing_mutation(self):
        for url in (
            reverse("users:skill_add", args=[1]),
            reverse("projects:complete", args=[1]),
        ):
            response = self.client.post(url)
            self.assertEqual(response.status_code, HTTPStatus.FOUND)
            self.assertTrue(response.url.startswith(reverse("users:login") + "?next="))
