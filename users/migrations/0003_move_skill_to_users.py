from django.db import migrations, models
from django.db.models.functions import Lower


def move_content_type(apps, schema_editor):
    content_type = apps.get_model("contenttypes", "ContentType")
    manager = content_type.objects.using(schema_editor.connection.alias)
    old = manager.filter(app_label="skills", model="skill").first()
    if old is not None:
        if manager.filter(app_label="users", model="skill").exists():
            raise RuntimeError("Обнаружены два ContentType навыка. Перенос остановлен.")
        manager.filter(id=old.id).update(app_label="users")


def restore_content_type(apps, schema_editor):
    content_type = apps.get_model("contenttypes", "ContentType")
    manager = content_type.objects.using(schema_editor.connection.alias)
    if manager.filter(app_label="skills", model="skill").exists():
        raise RuntimeError("ContentType skills.skill уже существует.")
    manager.filter(app_label="users", model="skill").update(app_label="skills")


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0002_user_user_phone_unique_number"),
        ("skills", "0001_initial"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="Skill",
                    fields=[
                        ("id", models.BigAutoField(
                            auto_created=True, primary_key=True, serialize=False,
                            verbose_name="ID",
                        )),
                        ("name", models.CharField(max_length=124, verbose_name="Название навыка")),
                    ],
                    options={
                        "db_table": "skills_skill",
                        "ordering": ["name"],
                        "constraints": [models.UniqueConstraint(
                            Lower("name"), name="skill_name_unique_lower"
                        )],
                    },
                ),
                migrations.AlterField(
                    model_name="user", name="skills",
                    field=models.ManyToManyField(
                        blank=True, related_name="users", to="users.skill", verbose_name="Навыки"
                    ),
                ),
            ],
        ),
        migrations.RunPython(move_content_type, restore_content_type),
    ]
