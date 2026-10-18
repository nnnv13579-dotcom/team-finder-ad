from django.urls import path

from .views import (
    ProjectCreateView, ProjectDeleteView, ProjectDetailView,
    ProjectListView, ProjectUpdateView,
    project_action,
)


app_name = "projects"

urlpatterns = [
    path("<int:pk>/complete/", project_action, {"action": "complete"}, name="complete"),
    path("<int:pk>/complete", project_action, {"action": "complete"}),
    path(
        "<int:pk>/toggle-participate/", project_action,
        {"action": "participate"}, name="participate",
    ),
    path("<int:pk>/toggle-participate", project_action, {"action": "participate"}),
    path("list/", ProjectListView.as_view(), name="list"),
    path("list", ProjectListView.as_view()),
    path("create-project/", ProjectCreateView.as_view(), name="create"),
    path("create-project", ProjectCreateView.as_view()),
    path("<int:pk>/edit/", ProjectUpdateView.as_view(), name="edit"),
    path("<int:pk>/edit", ProjectUpdateView.as_view()),
    path("<int:pk>/delete/", ProjectDeleteView.as_view(), name="delete"),
    path("<int:pk>/delete", ProjectDeleteView.as_view()),
    path("<int:pk>", ProjectDetailView.as_view(), name="detail"),
    path("<int:pk>/", ProjectDetailView.as_view()),
]
