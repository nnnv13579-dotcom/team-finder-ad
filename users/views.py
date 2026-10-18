from urllib.parse import urlencode

from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError, transaction
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import DetailView, ListView
from django.views.generic.edit import FormView, UpdateView

from skills.models import Skill
from .forms import EmailAuthenticationForm, ProfileForm, RegistrationForm
from .models import User


class RegisterView(FormView):
    template_name = "users/register.html"
    form_class = RegistrationForm
    success_url = reverse_lazy("users:login")

    def form_valid(self, form):
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            # Уникальный индекс защищает и от одновременных регистраций.
            if not User.objects.filter(email__iexact=form.cleaned_data["email"]).exists():
                raise
            form.add_error("email", "Пользователь с таким email уже существует.")
            return self.form_invalid(form)
        return redirect(self.success_url)


class UserLoginView(LoginView):
    template_name = "users/login.html"
    authentication_form = EmailAuthenticationForm
    next_page = "/projects/list/"


class UserLogoutView(LogoutView):
    next_page = "/projects/list/"
    # После выхода всегда возвращаемся на главную, игнорируя next.
    redirect_field_name = None


class ProfileView(DetailView):
    model = User
    template_name = "users/user-details.html"
    context_object_name = "user"


class ProfileEditView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = "users/edit_profile.html"
    context_object_name = "user"
    login_url = reverse_lazy("users:login")

    def get_object(self, queryset=None):
        # Идентификаторы из URL, GET и POST не определяют редактируемый профиль.
        return self.request.user

    def get_success_url(self):
        return reverse_lazy("users:profile", kwargs={"pk": self.request.user.pk})

    def form_valid(self, form):
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError as error:
            constraint = getattr(getattr(error.__cause__, "diag", None), "constraint_name", "")
            if constraint != "user_phone_unique_number":
                raise
            form.add_error("phone", "Этот телефон уже используется другим пользователем.")
            return self.form_invalid(form)


class UserListView(ListView):
    model = User
    template_name = "users/participants.html"
    context_object_name = "participants"
    paginate_by = 12

    def get_queryset(self):
        self.active_skill = self.request.GET.get("skill", "").strip()
        users = User.objects.prefetch_related("skills").order_by("-date_joined", "-pk")
        if self.active_skill:
            users = users.filter(skills__name__iexact=self.active_skill).distinct()
        return users

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            "all_skills": Skill.objects.values_list("name", flat=True),
            "active_skill": self.active_skill,
            "query_prefix": (
                urlencode({"skill": self.active_skill}) + "&" if self.active_skill else ""
            ),
        })
        return context


class UserPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    template_name = "users/change_password.html"
    login_url = reverse_lazy("users:login")

    def get_success_url(self):
        return reverse_lazy("users:profile", kwargs={"pk": self.request.user.pk})
