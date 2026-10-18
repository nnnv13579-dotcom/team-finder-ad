from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("project/list/", RedirectView.as_view(url="/projects/list/", permanent=False)),
    path("project/list", RedirectView.as_view(url="/projects/list/", permanent=False)),
    path("", RedirectView.as_view(url="/projects/list/", permanent=False)),
    path("users/", include("users.urls")),
    path("projects/", include("projects.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
