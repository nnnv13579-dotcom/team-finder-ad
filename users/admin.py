from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from .models import Skill, User


class AdminUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("email", "name", "surname", "phone")


@admin.register(User)
class TeamFinderUserAdmin(UserAdmin):
    add_form = AdminUserCreationForm
    form = UserChangeForm
    list_display = ("email", "name", "surname", "is_active", "is_staff")
    ordering = ("email",)
    search_fields = ("email", "name", "surname")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Профиль", {"fields": (
            "name", "surname", "phone", "avatar", "github_url", "about", "skills",
        )}),
        ("Доступ", {"fields": (
            "is_active", "is_staff", "is_superuser", "groups", "user_permissions",
        )}),
        ("Даты", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"fields": (
        "email", "name", "surname", "phone", "password1", "password2",
    )}),)
    filter_horizontal = ("groups", "user_permissions", "skills")


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    search_fields = ("name",)
    list_display = ("name",)
