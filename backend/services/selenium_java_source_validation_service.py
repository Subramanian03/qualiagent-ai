import re

from backend.automation_engines.errors import (
    AutomationEngineConfigurationError,
)


class SeleniumJavaSourceValidationError(
    AutomationEngineConfigurationError
):
    pass


REQUIRED_IMPORTS = (
    "org.openqa.selenium",
    "org.junit.jupiter.api",
)

FORBIDDEN_PATTERNS = {
    "process execution": r"\b(?:Runtime\.getRuntime|ProcessBuilder)\b",
    "system exit": r"\bSystem\.exit\s*\(",
    "filesystem access": r"\b(?:java\.io|java\.nio\.file)\b",
    "reflection": r"\b(?:java\.lang\.reflect|Class\.forName)\b",
    "arbitrary network access": r"\b(?:java\.net|HttpClient)\b",
    "native loading": r"\bSystem\.(?:load|loadLibrary)\s*\(",
}


def validate_selenium_java_source(
    source_code: str
) -> None:

    code = str(source_code or "").strip()

    if not code:
        raise SeleniumJavaSourceValidationError(
            "Selenium Java source is empty"
        )

    for required_import in REQUIRED_IMPORTS:
        if required_import not in code:
            raise SeleniumJavaSourceValidationError(
                "Missing required Java import: "
                f"{required_import}"
            )

    if not re.search(
        r"\bpublic\s+class\s+QualiAgentTest\b",
        code
    ):
        raise SeleniumJavaSourceValidationError(
            "Java source must declare "
            "public class QualiAgentTest"
        )

    if len(re.findall(r"@\s*Test\b", code)) != 1:
        raise SeleniumJavaSourceValidationError(
            "Java source must contain exactly one @Test"
        )

    if not re.search(
        r"\bSystem\.getenv\s*\(",
        code
    ):
        raise SeleniumJavaSourceValidationError(
            "Java source must use System.getenv"
        )

    for label, pattern in FORBIDDEN_PATTERNS.items():
        if re.search(pattern, code, flags=re.IGNORECASE):
            raise SeleniumJavaSourceValidationError(
                f"Forbidden Java operation: {label}"
            )