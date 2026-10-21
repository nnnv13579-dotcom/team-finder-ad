import json
from http import HTTPStatus
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_GET, require_POST
from django.views.generic import DetailView, ListView
from django.views.generic.edit import FormView, UpdateView

from core.constants import PAGE_SIZE
from .constants import SKILL_SUGGESTIONS_LIMIT
from .forms import EmailAuthenticationForm, ProfileForm, RegistrationForm, SkillInputForm
from .models import Skill, User


class RegisterView(FormView):
    template_name = "users/register.html"
    form_class = RegistrationForm
    success_url = reverse_lazy("users:login")

    def form_valid(self, form):
        form.save()
        return redirect(self.success_url)


class UserLoginView(LoginView):
    template_name = "users/login.html"
    authentication_form = EmailAuthenticationForm
    next_page = reverse_lazy("projects:list")


class UserLogoutView(LogoutView):
    next_page = reverse_lazy("projects:list")
    redirect_field_name = None


class ProfileView(DetailView):
    model = User
    template_name = "users/user-details.html"
    context_object_name = "user"
    pk_url_kwarg = "user_id"


class ProfileEditView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = "users/edit_profile.html"
    context_object_name = "user"

    def get_object(self, queryset=None):
        return self.request.user

    def get_success_url(self):
        return reverse("users:profile", args=[self.request.user.id])


class UserListView(ListView):
    model = User
    template_name = "users/participants.html"
    context_object_name = "participants"
    paginate_by = PAGE_SIZE

    def get_queryset(self):
        self.active_skill = self.request.GET.get("skill", "").strip()
        users = User.objects.prefetch_related("skills")
        if self.active_skill:
            users = users.filter(skills__name__iexact=self.active_skill).distinct()
        return users

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            **kwargs,
            all_skills=Skill.objects.values_list("name", flat=True),
            active_skill=self.active_skill,
            query_prefix=(
                urlencode({"skill": self.active_skill}) + "&" if self.active_skill else ""
            ),
        )


class UserPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    template_name = "users/change_password.html"

    def get_success_url(self):
        return reverse("users:profile", args=[self.request.user.id])


def check_owner(request, user):
    if request.user != user:
        return JsonResponse(
            {"error": "Можно изменять только свои навыки."}, status=HTTPStatus.FORBIDDEN,
        )
    return None


@require_GET
def skill_search(request):
    query = request.GET.get("q", "").strip()
    skills = []
    if query:
        skills = list(Skill.objects.filter(name__istartswith=query).values("id", "name")[
            :SKILL_SUGGESTIONS_LIMIT
        ])
    return JsonResponse(skills, safe=False)


@require_POST
@login_required
def skill_add(request, user_id):
    user = get_object_or_404(User, id=user_id)
    error = check_owner(request, user)
    if error is not None:
        return error
    if request.content_type != "application/json":
        return JsonResponse(
            {"error": "Ожидается application/json."}, status=HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
        )
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Некорректный JSON."}, status=HTTPStatus.BAD_REQUEST)
    if not isinstance(data, dict):
        return JsonResponse({"error": "Ожидается JSON-объект."}, status=HTTPStatus.BAD_REQUEST)
    form = SkillInputForm(data)
    if not form.is_valid():
        return JsonResponse(
            {"error": "Некорректные данные навыка.", "errors": form.errors},
            status=HTTPStatus.BAD_REQUEST,
        )
    created = False
    if "skill_id" in data:
        skill = get_object_or_404(Skill, id=form.cleaned_data["skill_id"])
    else:
        name = form.cleaned_data["name"]
        skill, created = Skill.objects.get_or_create(name__iexact=name, defaults={"name": name})
    added = not user.skills.filter(id=skill.id).exists()
    user.skills.add(skill)
    return JsonResponse({
        "id": skill.id, "name": skill.name, "skill_id": skill.id,
        "created": created, "added": added,
        "remove_url": reverse("users:skill_remove", args=[user_id, skill.id]),
    })


@require_POST
@login_required
def skill_remove(request, user_id, skill_id):
    user = get_object_or_404(User, id=user_id)
    error = check_owner(request, user)
    if error is not None:
        return error
    skill = get_object_or_404(Skill, id=skill_id)
    if not user.skills.filter(id=skill.id).exists():
        return JsonResponse({"error": "Навык не добавлен в профиль."}, status=HTTPStatus.NOT_FOUND)
    user.skills.remove(skill)
    return JsonResponse({"status": "ok"})
