from django.urls import path
from . import skill_views

from .views import (
    ProfileEditView, ProfileView, RegisterView, UserLoginView, UserLogoutView,
    UserListView, UserPasswordChangeView,
)


app_name = "users"

urlpatterns = [
    path("list/", UserListView.as_view(), name="list"),
    path("list", UserListView.as_view()),
    path("change-password/", UserPasswordChangeView.as_view(), name="change_password"),
    path("change-password", UserPasswordChangeView.as_view()),
    path("skills/", skill_views.skill_search, name="skill_search"),
    path("<int:user_id>/skills/add/", skill_views.skill_add, name="skill_add"),
    path("<int:user_id>/skills/add", skill_views.skill_add),
    path(
        "<int:user_id>/skills/<int:skill_id>/remove/",
        skill_views.skill_remove, name="skill_remove",
    ),
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", UserLoginView.as_view(), name="login"),
    path("logout/", UserLogoutView.as_view(), name="logout"),
    path("edit-profile/", ProfileEditView.as_view(), name="edit_profile"),
    path("edit-profile", ProfileEditView.as_view()),
    path("<int:pk>", ProfileView.as_view(), name="profile"),
    path("<int:pk>/", ProfileView.as_view()),
]
