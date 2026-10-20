from django.urls import path

from .views import (
    ProjectCreateView,
    ProjectDeleteView,
    ProjectDetailView,
    ProjectListView,
    ProjectUpdateView,
    project_action,
)

app_name = "projects"

urlpatterns = [
    path("<int:project_id>/complete/", project_action, {"action": "complete"}, name="complete"),
    path(
        "<int:project_id>/toggle-participate/", project_action,
        {"action": "participate"}, name="participate",
    ),
    path("list/", ProjectListView.as_view(), name="list"),
    path("create-project/", ProjectCreateView.as_view(), name="create"),
    path("<int:project_id>/edit/", ProjectUpdateView.as_view(), name="edit"),
    path("<int:project_id>/delete/", ProjectDeleteView.as_view(), name="delete"),
    path("<int:project_id>/", ProjectDetailView.as_view(), name="detail"),
]
