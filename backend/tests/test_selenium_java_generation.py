import unittest
from copy import deepcopy
from types import SimpleNamespace as Obj
from unittest.mock import patch

from backend.ai.errors import AIProviderResponseError
from backend.services.ai_selenium_java_generation_service import (
    generate_selenium_java_with_ai,
)


class SeleniumJavaGenerationTests(unittest.TestCase):

    def setUp(self):
        self.project = Obj(
            id=1,
            name="Test Project",
            description="Web application",
            application_type="web",
        )

        self.requirement = Obj(
            id=5,
            requirement_id="REQ-001",
            title="Login",
            description="Verify login",
        )

        self.scenario = Obj(
            id=9,
            requirement_db_id=5,
            scenario_id="SCN-001",
            title="Valid login",
            description="Successful login",
            scenario_type="functional",
        )

        self.test_case = Obj(
            id=10,
            test_case_id="TC-001",
            requirement_db_id=5,
            test_scenario_db_id=9,
            review_status="approved",
            automation_candidate=True,
            title="Valid login",
            test_type="functional",
            priority="high",
            preconditions=[],
            test_data=[],
            steps=[],
        )

        self.schema = Obj(
            test_case_id="TC-001",
            inputs=[
                Obj(
                    key="BASE_URL",
                    label="Application URL",
                    input_type="url",
                    required=True,
                    secret=False,
                    scope="execution",
                    description="Base URL",
                ),
                Obj(
                    key="TEST_PASSWORD",
                    label="Password",
                    input_type="password",
                    required=False,
                    secret=True,
                    scope="execution",
                    description="Test password",
                ),
            ],
        )

        self.runtime = Obj(
            non_secret_values={
                "BASE_URL": "https://example.test",
            },
            secret_values={
                "TEST_PASSWORD": "SECRET_SAMPLE_123",
            },
        )

        self.java_code = """
import org.openqa.selenium.WebDriver;
import org.junit.jupiter.api.Test;

public class QualiAgentTest {
    @Test
    void sample() {
        String url = System.getenv("BASE_URL");
    }
}
"""

        self.response = {
            "test_case_id": "TC-001",
            "framework": "selenium",
            "language": "java",
            "code": self.java_code,
            "used_inputs": ["BASE_URL"],
        }

    def generate(self, changes=None):
        response = deepcopy(self.response)

        if changes:
            response.update(changes)

        provider = Obj(
            generate=lambda **kwargs: response
        )

        with patch(
            "backend.services.ai_selenium_java_generation_service.get_ai_provider",
            return_value=provider,
        ):
            return generate_selenium_java_with_ai(
                self.project,
                self.requirement,
                self.scenario,
                self.test_case,
                self.schema,
                self.runtime,
            )

    def test_valid_generation(self):
        generated = self.generate()

        self.assertEqual(generated.framework, "selenium")
        self.assertEqual(generated.language, "java")
        self.assertEqual(generated.test_case_id, "TC-001")
        self.assertEqual(generated.used_inputs, ["BASE_URL"])

    def test_wrong_framework_rejected(self):
        with self.assertRaises(AIProviderResponseError):
            self.generate({"framework": "playwright"})

    def test_wrong_language_rejected(self):
        with self.assertRaises(AIProviderResponseError):
            self.generate({"language": "javascript"})

    def test_unknown_input_rejected(self):
        with self.assertRaises(AIProviderResponseError):
            self.generate({
                "used_inputs": ["BASE_URL", "UNKNOWN_KEY"],
            })

    def test_missing_required_input_rejected(self):
        with self.assertRaises(AIProviderResponseError):
            self.generate({
                "used_inputs": [],
            })

    def test_embedded_secret_rejected(self):
        with self.assertRaises(AIProviderResponseError):
            self.generate({
                "code": (
                    self.java_code
                    + "\n// SECRET_SAMPLE_123"
                ),
            })

    def test_wrong_test_case_id_rejected(self):
        with self.assertRaises(AIProviderResponseError):
            self.generate({
                "test_case_id": "TC-999",
            })


if __name__ == "__main__":
    unittest.main()