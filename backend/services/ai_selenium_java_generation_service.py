import json

from pydantic import ValidationError

from backend.ai.errors import AIProviderResponseError
from backend.ai.factory import get_ai_provider

from backend.models.ai_automation_generation import (
    AIAutomationGeneration,
)

from backend.services.automation_generation_context_service import (
    build_automation_generation_context,
)

from backend.services.automation_generation_validation_service import (
    validate_generation_context,
    validate_generated_input_usage,
)


SELENIUM_JAVA_SYSTEM_PROMPT = """
You are QualiAgent's senior Selenium Java automation engineer.

Generate exactly one complete Java JUnit 5 test class
for the supplied approved Test Case.

Requirements:
1. Use Selenium WebDriver and Java.
2. Use JUnit Jupiter 5 annotations.
3. Generate one public Java class named QualiAgentTest.
4. Include one @Test method.
5. Use @BeforeEach and @AfterEach for browser lifecycle.
6. Read runtime inputs only using System.getenv("KEY").
7. Never embed passwords, tokens, or credentials.
8. Use only the supplied allowed runtime input keys.
9. Do not invent selectors or application behavior.
10. Mark uncertain locators with comments for human review.
11. Do not invoke shell commands, subprocesses, or external programs.
12. Do not read or write arbitrary filesystem paths.
13. Do not use arbitrary network clients.
14. Do not add third-party libraries beyond Selenium and JUnit.
15. Use assertions to verify expected behavior.

Return exactly one JSON object with:
- test_case_id
- framework: "selenium"
- language: "java"
- code: complete Java source
- used_inputs: list of runtime input keys

Do not include Markdown or commentary outside JSON.
"""


def build_selenium_java_generation_prompt(
    project,
    requirement,
    scenario,
    test_case,
    input_schema,
    runtime_inputs,
) -> str:

    payload = build_automation_generation_context(
        project,
        requirement,
        scenario,
        test_case,
        input_schema,
        runtime_inputs,
    )

    return (
        "Generate one Selenium Java JUnit 5 test "
        "for this approved QualiAgent Test Case.\n\n"
        + json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        )
    )


def generate_selenium_java_with_ai(
    project,
    requirement,
    scenario,
    test_case,
    input_schema,
    runtime_inputs,
) -> AIAutomationGeneration:

    validate_generation_context(
        requirement,
        scenario,
        test_case,
        input_schema,
    )

    provider = get_ai_provider()

    raw_result = provider.generate(
        system_prompt=SELENIUM_JAVA_SYSTEM_PROMPT,
        user_prompt=build_selenium_java_generation_prompt(
            project,
            requirement,
            scenario,
            test_case,
            input_schema,
            runtime_inputs,
        ),
        task="selenium_java_generation",
    )

    try:
        generated = AIAutomationGeneration.model_validate(
            raw_result
        )

    except ValidationError as exc:
        raise AIProviderResponseError(
            "AI Selenium Java generation did not "
            "match the required schema: "
            f"{exc}"
        ) from exc

    if (
        generated.framework != "selenium"
        or generated.language != "java"
    ):
        raise AIProviderResponseError(
            "Generated automation must use Selenium Java"
        )

    validate_generated_input_usage(
        generated,
        test_case,
        input_schema,
        runtime_inputs,
        runtime_reference=(
            lambda key: f'System.getenv("{key}")'
        ),
    )

    return generated