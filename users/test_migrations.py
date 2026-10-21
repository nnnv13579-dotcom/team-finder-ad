from importlib import import_module
from types import SimpleNamespace
from unittest.mock import patch

from django.apps import apps
from django.db.migrations.loader import MigrationLoader
from django.test import SimpleTestCase


class UserMigrationTests(SimpleTestCase):
    def test_clean_install_has_user_and_skill_without_skills_app(self):
        loader = MigrationLoader(None)
        state = loader.project_state()
        self.assertFalse(apps.is_installed("skills"))
        self.assertNotIn(("skills", "skill"), state.models)
        user = state.apps.get_model("users", "User")
        skill = state.apps.get_model("users", "Skill")
        self.assertEqual(skill._meta.db_table, "skills_skill")
        self.assertIs(user._meta.get_field("skills").remote_field.model, skill)
        self.assertEqual(user.skills.through._meta.db_table, "users_user_skills")

    def test_completed_legacy_history_has_no_schema_migrations_to_apply(self):
        module = import_module("users.migrations.0001_initial_squashed")
        empty_loader = MigrationLoader(None)
        applied = dict.fromkeys(
            set(empty_loader.disk_migrations) - {("users", "0001_initial_squashed")}
            | set(module.Migration.replaces)
        )
        recorder = SimpleNamespace(applied_migrations=lambda: applied)
        with patch("django.db.migrations.loader.MigrationRecorder", return_value=recorder):
            loader = MigrationLoader(object())
        self.assertFalse(loader.detect_conflicts())
        self.assertIn(("users", "0001_initial_squashed"), loader.applied_migrations)
        for target in loader.graph.leaf_nodes():
            self.assertTrue(all(
                node in loader.applied_migrations for node in loader.graph.forwards_plan(target)
            ))

    def test_sqlmigrate_graph_does_not_require_removed_app(self):
        loader = MigrationLoader(None, replace_migrations=False)
        state = loader.project_state([("users", "0001_initial_squashed")])
        self.assertIn(("users", "user"), state.models)
        self.assertIn(("users", "skill"), state.models)
