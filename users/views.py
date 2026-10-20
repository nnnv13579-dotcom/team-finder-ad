from urllib.parse import urlencode

from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.db import IntegrityError, transaction
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import DetailView, ListView
from django.views.generic.edit import FormView, UpdateView

from core.constants import PAGE_SIZE

from .forms import EmailAuthenticationForm, ProfileForm, RegistrationForm
from .models import Skill, User


class RegisterView(FormView):
    template_name = "users/register.html"
    form_class = RegistrationForm
    success_url = reverse_lazy("users:login")

    def form_valid(self, form):
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            if not User.objects.filter(email__iexact=form.cleaned_data["email"]).exists():
                raise
            form.add_error("email", "Пользователь с таким email уже существует.")
            return self.form_invalid(form)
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
