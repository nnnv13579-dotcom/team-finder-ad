from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import ProjectForm
from .models import Project


class ProjectListView(ListView):
    model = Project
    template_name = "projects/project_list.html"
    context_object_name = "projects"
    paginate_by = 12
    queryset = Project.objects.select_related("owner").prefetch_related("participants")


class ProjectDetailView(DetailView):
    template_name = "projects/project-details.html"
    queryset = Project.objects.select_related("owner").prefetch_related("participants")


class ProjectCreateView(LoginRequiredMixin, CreateView):
    form_class = ProjectForm
    template_name = "projects/create-project.html"
    login_url = reverse_lazy("users:login")
    extra_context = {"is_edit": False}

    def form_valid(self, form):
        form.instance.owner = self.request.user
        with transaction.atomic():
            response = super().form_valid(form)
            self.object.participants.add(self.request.user)
        return response


class OwnerRequiredMixin(LoginRequiredMixin):
    login_url = reverse_lazy("users:login")

    def get_object(self, queryset=None):
        project = super().get_object(queryset)
        if project.owner_id != self.request.user.pk:
            raise PermissionDenied
        return project


class ProjectUpdateView(OwnerRequiredMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = "projects/create-project.html"
    extra_context = {"is_edit": True}


class ProjectDeleteView(OwnerRequiredMixin, DeleteView):
    model = Project
    template_name = "projects/confirm_delete.html"
    success_url = reverse_lazy("projects:list")
    http_method_names = ["get", "post", "head", "options"]


def project_action(request, pk, action):
    if request.method != "POST":
        response = JsonResponse({"error": "Используйте POST."}, status=405)
        response["Allow"] = "POST"
        return response
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Необходим вход в аккаунт."}, status=401)
    with transaction.atomic():
        project = Project.objects.select_for_update().filter(pk=pk).first()
        if project is None:
            return JsonResponse({"error": "Проект не найден."}, status=404)
        if action == "complete":
            if project.owner_id != request.user.pk:
                return JsonResponse({"error": "Завершить проект может только автор."}, status=403)
            if project.status != "open":
                return JsonResponse({"error": "Проект уже завершён."}, status=409)
            project.status = "closed"
            project.save(update_fields=["status"])
            return JsonResponse({"status": "ok", "project_status": "closed"})
        if project.owner_id == request.user.pk:
            return JsonResponse({"error": "Автор остаётся участником своего проекта."}, status=403)
        participant = not project.participants.filter(pk=request.user.pk).exists()
        if participant:
            project.participants.add(request.user)
        else:
            project.participants.remove(request.user)
        return JsonResponse({
            "status": "ok", "participant": participant,
            "participants_count": project.participants.count(),
        })
