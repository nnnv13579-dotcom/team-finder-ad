from http import HTTPStatus

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from core.constants import PAGE_SIZE, ProjectStatus

from .forms import ProjectForm
from .models import Project


class ProjectListView(ListView):
    model = Project
    template_name = "projects/project_list.html"
    context_object_name = "projects"
    paginate_by = PAGE_SIZE
    queryset = Project.objects.select_related("owner").prefetch_related("participants")


class ProjectDetailView(DetailView):
    pk_url_kwarg = "project_id"
    template_name = "projects/project-details.html"
    queryset = Project.objects.select_related("owner").prefetch_related("participants")


class ProjectCreateView(LoginRequiredMixin, CreateView):
    form_class = ProjectForm
    template_name = "projects/create-project.html"
    extra_context = {"is_edit": False}

    def form_valid(self, form):
        form.instance.owner = self.request.user
        with transaction.atomic():
            response = super().form_valid(form)
            self.object.participants.add(self.request.user)
        return response


class OwnerRequiredMixin(LoginRequiredMixin):
    pk_url_kwarg = "project_id"

    def get_object(self, queryset=None):
        project = super().get_object(queryset)
        if project.owner != self.request.user:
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


@require_POST
@login_required
def project_action(request, project_id, action):
    with transaction.atomic():
        project = get_object_or_404(
            Project.objects.select_related("owner").select_for_update(of=("self",)),
            id=project_id,
        )
        if action == "complete":
            if project.owner != request.user:
                return JsonResponse(
                    {"error": "Завершить проект может только автор."}, status=HTTPStatus.FORBIDDEN
                )
            if project.status != ProjectStatus.OPEN:
                return JsonResponse({"error": "Проект уже завершён."}, status=HTTPStatus.CONFLICT)
            project.status = ProjectStatus.CLOSED
            project.save(update_fields=["status"])
            return JsonResponse({"status": "ok", "project_status": project.status})
        if project.owner == request.user:
            return JsonResponse(
                {"error": "Автор остаётся участником своего проекта."}, status=HTTPStatus.FORBIDDEN
            )
        participant = not project.participants.filter(id=request.user.id).exists()
        if participant:
            project.participants.add(request.user)
        else:
            project.participants.remove(request.user)
        return JsonResponse({
            "status": "ok", "participant": participant,
            "participants_count": project.participants.count(),
        })
