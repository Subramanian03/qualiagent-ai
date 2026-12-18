import unittest
from types import SimpleNamespace
from unittest.mock import patch

from backend.models.automation_input_schema import AutomationInputSchema
from backend.models.automation_runtime_input import AutomationRuntimeInputSubmission
from backend.services import ai_automation_input_service as service
from backend.services.automation_runtime_input_service import validate_runtime_inputs
from fastapi import HTTPException
from backend.routers import automation as automation_router


class AutomationRuntimeInputTests(unittest.TestCase):

    def setUp(self):
        self.project = SimpleNamespace(
            id=1,
            name="Public Website",
            description="Web automation",
            application_type="web",
        )
        self.requirement = SimpleNamespace(
            id=10,
            requirement_id="REQ-001",
            title="Website search",
            description="Search without authentication",
            application_type="web",
        )
        self.scenario = SimpleNamespace(
            id=20,
            requirement_db_id=10,
            scenario_id="SC-001",
            title="Public search",
            description="Search without login",
        )
        self.test_case = SimpleNamespace(
            id=30,
            requirement_db_id=10,
            test_scenario_db_id=20,
            test_case_id="TC-001",
            title="Search without login",
            steps=["Open website", "Perform search"],
            automation_candidate=True,
            review_status="approved",
        )

    def field(self, key, input_type, required=True, secret=False):
        return {
            "key": key,
            "label": key,
            "input_type": input_type,
            "required": required,
            "secret": secret,
            "scope": "execution" if secret else "project",
            "description": f"Test input {key}",
        }

    def analyse(self, inputs):
        class MockProvider:
            def generate(self, **kwargs):
                return {
                    "test_case_id": "TC-001",
                    "inputs": inputs,
                }

        with patch.object(
            service,
            "get_ai_provider",
            return_value=MockProvider(),
        ):
            return service.analyse_automation_inputs_with_ai(
                self.project,
                self.requirement,
                self.scenario,
                self.test_case,
            )

    def test_empty_ai_inputs_add_base_url(self):
        result = self.analyse([])
        self.assertEqual(
            [item.key for item in result.inputs],
            ["BASE_URL"],
        )

    def test_existing_base_url_not_duplicated(self):
        result = self.analyse([
            self.field("BASE_URL", "url"),
        ])
        self.assertEqual(
            [item.key for item in result.inputs],
            ["BASE_URL"],
        )

    def test_public_website_has_no_credentials(self):
        result = self.analyse([])
        keys = [item.key for item in result.inputs]

        self.assertNotIn("TEST_USERNAME", keys)
        self.assertNotIn("TEST_PASSWORD", keys)
        self.assertNotIn("TEST_EMAIL", keys)
        self.assertNotIn("LOGIN_IDENTIFIER", keys)

    def test_required_credentials_preserved(self):
        self.requirement.title = (
            "Login using username and password"
        )
        self.requirement.description = (
            "The user must enter a valid username "
            "and password to authenticate."
        )

        self.scenario.title = (
            "Username-based authentication"
        )

        self.test_case.title = (
            "Login with valid username and password"
        )
        self.test_case.steps = [
            "Open the application login page",
            "Enter a valid username",
            "Enter a valid password",
            "Submit the login form",
            "Verify successful authentication",
        ]

        result = self.analyse([
            self.field("TEST_USERNAME", "text"),
            self.field(
                "TEST_PASSWORD",
                "password",
                secret=True,
            ),
        ])

        keys = [item.key for item in result.inputs]

        self.assertEqual(
            keys,
            [
                "BASE_URL",
                "TEST_USERNAME",
                "TEST_PASSWORD",
            ],
        )

        username = next(
            item for item in result.inputs
            if item.key == "TEST_USERNAME"
        )

        password = next(
            item for item in result.inputs
            if item.key == "TEST_PASSWORD"
        )

        self.assertTrue(username.required)
        self.assertTrue(password.required)
        self.assertTrue(password.secret)
        self.assertEqual(
            password.scope,
            "execution",
        )

    def test_non_secret_password_rejected(self):
        with self.assertRaises(service.AIProviderResponseError):
            self.analyse([
                self.field("TEST_PASSWORD", "password", secret=False),
            ])

    def test_secret_wrong_scope_rejected(self):
        item = self.field("TEST_PASSWORD", "password", secret=True)
        item["scope"] = "project"

        with self.assertRaises(service.AIProviderResponseError):
            self.analyse([item])

    def test_every_sensitive_input_validated(self):
        with self.assertRaises(service.AIProviderResponseError):
            self.analyse([
                self.field("TEST_PASSWORD", "password", secret=False),
                self.field("BASE_URL", "url"),
            ])

    def test_url_only_runtime_accepted(self):
        schema = AutomationInputSchema(
            test_case_id="TC-001",
            inputs=[self.field("BASE_URL", "url")],
        )

        result = validate_runtime_inputs(
            schema,
            AutomationRuntimeInputSubmission(
                values={"BASE_URL": "https://example.test"},
            ),
        )

        self.assertEqual(
            result.non_secret_values["BASE_URL"],
            "https://example.test",
        )

    def test_missing_required_url_rejected(self):
        schema = AutomationInputSchema(
            test_case_id="TC-001",
            inputs=[self.field("BASE_URL", "url")],
        )

        with self.assertRaises(ValueError):
            validate_runtime_inputs(
                schema,
                AutomationRuntimeInputSubmission(values={}),
            )

class AutomationInputPreparationRouteTests(unittest.TestCase):

    def check_engine(self, engine, language, expected_status):
        project = SimpleNamespace(
            automation_engine=engine,
            automation_language=language,
        )

        requirement = SimpleNamespace()
        scenario = SimpleNamespace()

        test_case = SimpleNamespace(
            review_status="approved",
            execution_type="automation",
        )

        expected_schema = SimpleNamespace(
            test_case_id="TC-001",
            inputs=[],
        )

        with (
            patch.object(
                automation_router,
                "require_test_case_in_project",
            ),
            patch.object(
                automation_router,
                "resolve_automation_context",
                return_value=(
                    project,
                    requirement,
                    scenario,
                    test_case,
                ),
            ),
            patch.object(
                automation_router,
                "analyse_automation_inputs_with_ai",
                return_value=expected_schema,
            ) as mocked_analysis,
        ):
            try:
                result = (
                    automation_router
                    .analyse_test_case_automation_inputs(
                        project_id=1,
                        test_case_db_id=30,
                        db=SimpleNamespace(),
                    )
                )

                status = (
                    200
                    if result is expected_schema
                    else 500
                )

            except HTTPException as exc:
                status = exc.status_code

            self.assertEqual(status, expected_status)

            if expected_status == 200:
                mocked_analysis.assert_called_once()
            else:
                mocked_analysis.assert_not_called()

    def test_playwright_javascript_allowed(self):
        self.check_engine(
            "playwright",
            "javascript",
            200,
        )

    def test_selenium_java_allowed(self):
        self.check_engine(
            "selenium",
            "java",
            200,
        )

    def test_playwright_java_rejected(self):
        self.check_engine(
            "playwright",
            "java",
            409,
        )

    def test_selenium_javascript_rejected(self):
        self.check_engine(
            "selenium",
            "javascript",
            409,
        )

if __name__ == "__main__":
    unittest.main()
