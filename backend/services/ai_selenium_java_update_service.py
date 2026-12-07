import json
import re

from pydantic import ValidationError

from backend.ai.errors import AIProviderResponseError
from backend.ai.factory import get_ai_provider
from backend.models.ai_automation_generation import (
    AIAutomationGeneration,
)
from backend.models.automation_ai_update import (
    AutomationAIUpdateRequest,
)
from backend.models.automation_input_schema import (
    AutomationInputSchema,
)
from backend.services.selenium_java_source_validation_service import (
    SeleniumJavaSourceValidationError,
    validate_selenium_java_source,
)


SELENIUM_JAVA_UPDATE_SYSTEM_PROMPT = """
You are QualiAgent's senior Selenium Java engineer.

Update exactly one existing Selenium Java JUnit 5
automation according to the human instruction.

Rules:
1. Preserve the original Test Case identity.
2. Return Selenium Java, never Playwright or Python.
3. Use Selenium WebDriver and JUnit 5.
4. Keep public class QualiAgentTest.
5. Include exactly one @Test method.
6. Preserve existing required runtime inputs.
7. Access runtime inputs through System.getenv("KEY").
8. Do not invent new runtime input keys.
9. Never embed credentials or secrets.
10. Do not invent selectors or application behavior.
11. Do not use process execution, filesystem access,
    reflection, or arbitrary network clients.
12. Return complete Java source, not a patch.
13. Do not execute the generated code.

Return one JSON object containing:
test_case_id, framework, language, code, used_inputs.

framework must be "selenium".
language must be "java".

Return JSON only.
"""


def update_selenium_java_with_ai(
    *,
    automation,
    test_case,
    requirement,
    scenario,
    project,
    request: AutomationAIUpdateRequest,
) -> AIAutomationGeneration:

    engine = str(
        getattr(automation, "engine", "")
    ).strip().lower()

    language = str(
        getattr(automation, "language", "")
    ).strip().lower()

    if engine != "selenium" or language != "java":
        raise AIProviderResponseError(
            "Source automation must use Selenium Java"
        )

    if not automation.input_schema:
        raise AIProviderResponseError(
            "Source automation has no persisted input schema"
        )

    input_schema = AutomationInputSchema.model_validate(
        automation.input_schema
    )

    expected_test_case_id = str(
        getattr(test_case, "test_case_id", "")
    ).strip()

    if input_schema.test_case_id != expected_test_case_id:
        raise AIProviderResponseError(
            "Input schema belongs to another Test Case"
        )

    payload = {
        "project": {
            "name": getattr(project, "name", ""),
        },
        "requirement": {
            "requirement_id": getattr(
                requirement, "requirement_id", ""
            ),
            "title": getattr(requirement, "title", ""),
            "description": getattr(
                requirement, "description", ""
            ),
        },
        "scenario": {
            "scenario_id": getattr(
                scenario, "scenario_id", ""
            ),
            "title": getattr(scenario, "title", ""),
            "description": getattr(
                scenario, "description", ""
            ),
        },
        "test_case": {
            "test_case_id": expected_test_case_id,
            "title": getattr(test_case, "title", ""),
            "preconditions": getattr(
                test_case, "preconditions", []
            ) or [],
            "test_data": getattr(
                test_case, "test_data", []
            ) or [],
            "steps": getattr(
                test_case, "steps", []
            ) or [],
        },
        "persisted_input_schema": input_schema.model_dump(),
        "existing_automation": {
            "version": automation.version,
            "engine": automation.engine,
            "language": automation.language,
            "code": automation.code,
        },
        "human_update_instruction": request.instruction,
    }

    provider = get_ai_provider()

    raw_result = provider.generate(
        system_prompt=SELENIUM_JAVA_UPDATE_SYSTEM_PROMPT,
        user_prompt=json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        ),
        task="selenium_java_update",
    )

    try:
        generated = AIAutomationGeneration.model_validate(
            raw_result
        )
    except ValidationError as exc:
        raise AIProviderResponseError(
            "Invalid Selenium Java update response: "
            f"{exc}"
        ) from exc

    if (
        generated.framework != "selenium"
        or generated.language != "java"
    ):
        raise AIProviderResponseError(
            "AI update must preserve Selenium Java"
        )

    if generated.test_case_id != expected_test_case_id:
        raise AIProviderResponseError(
            "AI update changed the Test Case identity"
        )

    allowed_keys = {
        item.key for item in input_schema.inputs
    }

    required_keys = {
        item.key
        for item in input_schema.inputs
        if item.required
    }

    used_keys = set(generated.used_inputs)

    if used_keys - allowed_keys:
        raise AIProviderResponseError(
            "AI update introduced unapproved runtime inputs"
        )

    if required_keys - used_keys:
        raise AIProviderResponseError(
            "AI update omitted required runtime inputs"
        )

    for key in used_keys:
        reference = f'System.getenv("{key}")'

        if reference not in generated.code:
            raise AIProviderResponseError(
                f"Missing Java runtime reference: {reference}"
            )

    try:
      validate_selenium_java_source(
        generated.code
    )

    except SeleniumJavaSourceValidationError as exc:
      raise AIProviderResponseError(
        "AI Selenium Java update returned "
        f"invalid source: {exc}"
    ) from exc

    return generated