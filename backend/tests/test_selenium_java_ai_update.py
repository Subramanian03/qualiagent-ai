import unittest
from copy import deepcopy
from types import SimpleNamespace as Obj
from unittest.mock import patch

from backend.ai.errors import AIProviderResponseError
from backend.models.automation_ai_update import (
    AutomationAIUpdateRequest,
)
from backend.services.ai_selenium_java_update_service import (
    update_selenium_java_with_ai,
)


class SeleniumJavaAIUpdateTests(unittest.TestCase):

    def setUp(self):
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

        self.automation = Obj(
            version=1,
            engine="selenium",
            language="java",
            code=self.java_code,
            input_schema={
                "test_case_id": "TC-001",
                "inputs": [
                    {
                        "key": "BASE_URL",
                        "label": "Application URL",
                        "input_type": "url",
                        "required": True,
                        "secret": False,
                        "scope": "execution",
                        "description": "Application URL",
                    }
                ],
            },
        )

        self.test_case = Obj(
            test_case_id="TC-001",
            title="Valid login",
            preconditions=[],
            test_data=[],
            steps=["Open application", "Verify login"],
        )

        self.requirement = Obj(
            requirement_id="REQ-001",
            title="Login",
            description="Verify login",
        )

        self.scenario = Obj(
            scenario_id="SCN-001",
            title="Valid login",
            description="Successful login",
        )

        self.project = Obj(name="Selenium Test Project")

        self.request = AutomationAIUpdateRequest(
            instruction="Improve the login assertion"
        )

        self.response = {
            "test_case_id": "TC-001",
            "framework": "selenium",
            "language": "java",
            "code": self.java_code,
            "used_inputs": ["BASE_URL"],
        }

    def update(self, changes=None):
        response = deepcopy(self.response)

        if changes:
            response.update(changes)

        provider = Obj(
            generate=lambda **kwargs: response
        )

        with patch(
            "backend.services.ai_selenium_java_update_service.get_ai_provider",
            return_value=provider,
        ):
            return update_selenium_java_with_ai(
                automation=self.automation,
                test_case=self.test_case,
                requirement=self.requirement,
                scenario=self.scenario,
                project=self.project,
                request=self.request,
            )

    def test_valid_update(self):
        generated = self.update()

        self.assertEqual(generated.framework, "selenium")
        self.assertEqual(generated.language, "java")
        self.assertEqual(generated.test_case_id, "TC-001")
        self.assertEqual(generated.used_inputs, ["BASE_URL"])

    def test_wrong_framework_rejected(self):
        with self.assertRaises(AIProviderResponseError):
            self.update({"framework": "playwright"})

    def test_wrong_language_rejected(self):
        with self.assertRaises(AIProviderResponseError):
            self.update({"language": "javascript"})

    def test_wrong_test_case_rejected(self):
        with self.assertRaises(AIProviderResponseError):
            self.update({"test_case_id": "TC-999"})

    def test_unknown_input_rejected(self):
        with self.assertRaises(AIProviderResponseError):
            self.update({
                "used_inputs": ["BASE_URL", "UNKNOWN_KEY"],
            })

    def test_missing_required_input_rejected(self):
        with self.assertRaises(AIProviderResponseError):
            self.update({
                "used_inputs": [],
            })

    def test_unsafe_java_rejected(self):
        unsafe_code = self.java_code.replace(
            'String url = System.getenv("BASE_URL");',
            'String url = System.getenv("BASE_URL");'
            '\nRuntime.getRuntime().exec("cmd");',
        )

        with self.assertRaises(AIProviderResponseError):
            self.update({"code": unsafe_code})


if __name__ == "__main__":
    unittest.main()