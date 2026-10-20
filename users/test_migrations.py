from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class SkillMoveMigrationTests(TransactionTestCase):
    old_targets = [
        ("users", "0002_user_user_phone_unique_number"),
        ("skills", "0001_initial"),
    ]

    def setUp(self):
        self.latest_targets = MigrationExecutor(connection).loader.graph.leaf_nodes()
        executor = MigrationExecutor(connection)
        executor.migrate(self.old_targets)
        self.old_apps = executor.loader.project_state(self.old_targets).apps

    def tearDown(self):
        MigrationExecutor(connection).migrate(self.latest_targets)
        super().tearDown()

    def test_skill_ids_relations_content_type_and_permissions_survive(self):
        user_model = self.old_apps.get_model("users", "User")
        skill_model = self.old_apps.get_model("skills", "Skill")
        content_type_model = self.old_apps.get_model("contenttypes", "ContentType")
        permission_model = self.old_apps.get_model("auth", "Permission")
        group_model = self.old_apps.get_model("auth", "Group")
        user = user_model.objects.create(
            email="migration@example.invalid", name="Migration", surname="Example",
            phone="", avatar="avatars/migration.png",
        )
        skill = skill_model.objects.create(name="Migration Skill")
        user.skills.add(skill)
        content_type, _ = content_type_model.objects.get_or_create(
            app_label="skills", model="skill"
        )
        permission, _ = permission_model.objects.get_or_create(
            content_type=content_type, codename="change_skill", defaults={"name": "Change skill"}
        )
        user.user_permissions.add(permission)
        group = group_model.objects.create(name="Migration group")
        group.permissions.add(permission)
        user.groups.add(group)
        executor = MigrationExecutor(connection)
        executor.migrate(self.latest_targets)
        apps = executor.loader.project_state(self.latest_targets).apps
        moved_skill = apps.get_model("users", "Skill").objects.get(id=skill.id)
        moved_user = apps.get_model("users", "User").objects.get(id=user.id)
        moved_type = apps.get_model("contenttypes", "ContentType").objects.get(
            app_label="users", model="skill"
        )
        self.assertEqual(moved_skill.name, skill.name)
        self.assertEqual(moved_type.id, content_type.id)
        self.assertEqual(list(moved_user.skills.values_list("id", flat=True)), [skill.id])
        self.assertTrue(moved_user.user_permissions.filter(id=permission.id).exists())
        self.assertTrue(moved_user.groups.get(id=group.id).permissions.filter(
            id=permission.id, content_type_id=content_type.id
        ).exists())
        self.assertEqual(moved_skill._meta.db_table, "skills_skill")
        self.assertEqual(moved_user.skills.through._meta.db_table, "users_user_skills")
        self.assertIn("skills_skill", connection.introspection.table_names())

        executor = MigrationExecutor(connection)
        executor.migrate(self.old_targets)
        apps = executor.loader.project_state(self.old_targets).apps
        self.assertEqual(apps.get_model("skills", "Skill").objects.get(
            id=skill.id).name, skill.name)
        self.assertEqual(apps.get_model("contenttypes", "ContentType").objects.get(
            app_label="skills", model="skill"
        ).id, content_type.id)
        self.assertTrue(apps.get_model("users", "User").objects.get(
            id=user.id
        ).skills.filter(id=skill.id).exists())
