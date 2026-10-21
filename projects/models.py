from django.conf import settings
from django.db import models
from django.urls import reverse

from .constants import PROJECT_NAME_MAX_LENGTH, ProjectStatus


class Project(models.Model):
    name = models.CharField("Название", max_length=PROJECT_NAME_MAX_LENGTH)
    description = models.TextField("Описание", blank=True)
    github_url = models.URLField("Ссылка на GitHub", blank=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    status = models.CharField(
        "Статус", max_length=max(len(value) for value in ProjectStatus.values),
        choices=ProjectStatus.choices,
        default=ProjectStatus.OPEN,
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_projects",
        verbose_name="Автор",
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="participated_projects",
        verbose_name="Участники", blank=True,
    )

    class Meta:
        ordering = ["-created_at", "name"]
        verbose_name = "проект"
        verbose_name_plural = "проекты"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("projects:detail", args=[self.id])

    @property
    def is_open(self):
        return self.status == ProjectStatus.OPEN
