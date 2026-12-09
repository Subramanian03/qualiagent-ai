import unittest

from backend.services.selenium_java_source_validation_service import (
    SeleniumJavaSourceValidationError,
    validate_selenium_java_source,
)


class SeleniumJavaValidationTests(unittest.TestCase):

    def setUp(self):
        self.valid_code = """
import org.openqa.selenium.WebDriver;
import org.junit.jupiter.api.Test;

public class QualiAgentTest {
    @Test
    void sample() {
        String url = System.getenv("BASE_URL");
    }
}
"""

    def test_valid_java_accepted(self):
        validate_selenium_java_source(self.valid_code)

    def test_empty_source_rejected(self):
        with self.assertRaises(
            SeleniumJavaSourceValidationError
        ):
            validate_selenium_java_source("")

    def test_missing_selenium_import_rejected(self):
        code = self.valid_code.replace(
            "import org.openqa.selenium.WebDriver;",
            "",
        )

        with self.assertRaises(
            SeleniumJavaSourceValidationError
        ):
            validate_selenium_java_source(code)

    def test_wrong_class_name_rejected(self):
        code = self.valid_code.replace(
            "QualiAgentTest",
            "OtherTest",
        )

        with self.assertRaises(
            SeleniumJavaSourceValidationError
        ):
            validate_selenium_java_source(code)

    def test_multiple_tests_rejected(self):
        code = self.valid_code.replace(
            "@Test",
            "@Test @Test",
        )

        with self.assertRaises(
            SeleniumJavaSourceValidationError
        ):
            validate_selenium_java_source(code)

    def test_process_execution_rejected(self):
        code = self.valid_code.replace(
            'String url = System.getenv("BASE_URL");',
            'Runtime.getRuntime().exec("cmd");',
        )

        with self.assertRaises(
            SeleniumJavaSourceValidationError
        ):
            validate_selenium_java_source(code)

    def test_filesystem_access_rejected(self):
        code = (
            self.valid_code
            + "\nimport java.nio.file.Files;"
        )

        with self.assertRaises(
            SeleniumJavaSourceValidationError
        ):
            validate_selenium_java_source(code)


if __name__ == "__main__":
    unittest.main()