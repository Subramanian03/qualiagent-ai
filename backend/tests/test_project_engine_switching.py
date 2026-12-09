import unittest
from unittest.mock import MagicMock

from pydantic import ValidationError

from backend.models.project_automation_config import (
    ProjectAutomationConfigUpdate,
)

from backend.services.project_automation_switch_service import (
    ProjectAutomationSwitchError,
    validate_project_automation_switch,
)


class ProjectEngineSwitchingTests(unittest.TestCase):

    def test_playwright_javascript_accepted(self):
        config = ProjectAutomationConfigUpdate(
            automation_engine="playwright",
            automation_language="javascript",
        )
        self.assertEqual(config.automation_engine, "playwright")

    def test_selenium_java_accepted(self):
        config = ProjectAutomationConfigUpdate(
            automation_engine="selenium",
            automation_language="java",
        )
        self.assertEqual(config.automation_language, "java")

    def test_playwright_java_rejected(self):
        with self.assertRaises(ValidationError):
            ProjectAutomationConfigUpdate(
                automation_engine="playwright",
                automation_language="java",
            )

    def test_selenium_javascript_rejected(self):
        with self.assertRaises(ValidationError):
            ProjectAutomationConfigUpdate(
                automation_engine="selenium",
                automation_language="javascript",
            )

    def test_no_incompatible_automation_allows_switch(self):
      db = MagicMock()

      db.query.return_value.join.return_value.join.return_value.filter.return_value.first.return_value = None

      db.query.return_value.join.return_value.join.return_value.join.return_value.filter.return_value.first.return_value = None

      validate_project_automation_switch(
        db,
        project_id=1,
        target_engine="selenium",
        target_language="java",
    )

    def test_incompatible_frozen_automation_blocks_switch(self):
        db = MagicMock()
        db.query.return_value.join.return_value.join.return_value.filter.return_value.first.return_value = (1,)

        with self.assertRaises(ProjectAutomationSwitchError):
            validate_project_automation_switch(
                db,
                project_id=1,
                target_engine="selenium",
                target_language="java",
            )


if __name__ == "__main__":
    unittest.main()