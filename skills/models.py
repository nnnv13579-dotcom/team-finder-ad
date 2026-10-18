from django.db import models
from django.db.models.functions import Lower


class Skill(models.Model):
    name = models.CharField("Название навыка", max_length=124)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(Lower("name"), name="skill_name_unique_lower"),
        ]

    def __str__(self):
        return self.name
