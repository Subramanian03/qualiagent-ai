import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from backend.services.test_cycle_service import (
    get_compatible_ready_automation,
)


class AutomationEngineCompatibilityTests(
    unittest.TestCase
):

    def setUp(self):
        self.test_case = SimpleNamespace(id=10)

        self.versions = [
            SimpleNamespace(
                id=1,
                version=1,
                engine="playwright",
                framework="playwright",
                language="javascript",
            ),
            SimpleNamespace(
                id=2,
                version=2,
                engine="selenium",
                framework="selenium",
                language="java",
            ),
            SimpleNamespace(
                id=3,
                version=3,
                engine="playwright",
                framework="playwright",
                language="javascript",
            ),
        ]

    def select(self, engine, language, versions):
        db = MagicMock()

        ordered = sorted(
            versions,
            key=lambda item: (item.version, item.id),
            reverse=True,
        )

        db.query.return_value.filter.return_value.order_by.return_value.all.return_value = ordered

        return get_compatible_ready_automation(
            db,
            project=SimpleNamespace(
                automation_engine=engine,
                automation_language=language,
            ),
            test_case=self.test_case,
        )

    def test_latest_playwright_selected(self):
        result = self.select(
            "playwright",
            "javascript",
            self.versions,
        )
        self.assertEqual(result.id, 3)

    def test_selenium_java_selected(self):
        result = self.select(
            "selenium",
            "java",
            self.versions,
        )
        self.assertEqual(result.id, 2)

    def test_old_engine_excluded(self):
        result = self.select(
            "selenium",
            "java",
            [self.versions[0], self.versions[2]],
        )
        self.assertIsNone(result)

    def test_no_ready_version(self):
        result = self.select(
            "selenium",
            "java",
            [],
        )
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()