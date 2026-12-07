from backend.ai.errors import AIProviderResponseError


def validate_generation_context(
    requirement,
    scenario,
    test_case,
    input_schema,
):
    if str(
        getattr(test_case, "review_status", "")
    ).strip().lower() != "approved":
        raise AIProviderResponseError(
            "Test Case must be approved before automation generation"
        )

    if not bool(
        getattr(test_case, "automation_candidate", False)
    ):
        raise AIProviderResponseError(
            "Test Case is not an automation candidate"
        )

    requirement_id = getattr(requirement, "id", None)

    if getattr(scenario, "requirement_db_id", None) != requirement_id:
        raise AIProviderResponseError(
            "Scenario does not belong to the supplied Requirement"
        )

    if getattr(test_case, "requirement_db_id", None) != requirement_id:
        raise AIProviderResponseError(
            "Test Case does not belong to the supplied Requirement"
        )

    if getattr(test_case, "test_scenario_db_id", None) != getattr(
        scenario, "id", None
    ):
        raise AIProviderResponseError(
            "Test Case does not belong to the supplied Scenario"
        )

    expected_id = str(
        getattr(test_case, "test_case_id", "")
    ).strip()

    if input_schema.test_case_id != expected_id:
        raise AIProviderResponseError(
            "Automation input schema belongs to a different Test Case"
        )


def validate_generated_input_usage(
    generated,
    test_case,
    input_schema,
    runtime_inputs,
    *,
    runtime_reference,
):
    expected_id = str(
        getattr(test_case, "test_case_id", "")
    ).strip()

    if generated.test_case_id != expected_id:
        raise AIProviderResponseError(
            "AI generation returned a different test_case_id"
        )

    allowed = {item.key for item in input_schema.inputs}
    used = set(generated.used_inputs)

    unexpected = used - allowed

    if unexpected:
        raise AIProviderResponseError(
            "Unapproved runtime input keys: "
            + ", ".join(sorted(unexpected))
        )

    submitted = (
        set(runtime_inputs.non_secret_values)
        | set(runtime_inputs.secret_values)
    )

    missing = used - submitted

    if missing:
        raise AIProviderResponseError(
            "Runtime inputs were not submitted: "
            + ", ".join(sorted(missing))
        )

    required = {
        item.key
        for item in input_schema.inputs
        if item.required
    }

    missing_required = required - used

    if missing_required:
        raise AIProviderResponseError(
            "Required inputs not used: "
            + ", ".join(sorted(missing_required))
        )

    for key in used:
        expected_reference = runtime_reference(key)

        if expected_reference not in generated.code:
            raise AIProviderResponseError(
                f"Input '{key}' must be referenced as "
                f"'{expected_reference}'"
            )

    for key, value in runtime_inputs.secret_values.items():
        if value and value in generated.code:
            raise AIProviderResponseError(
                f"Generated code contains secret value for '{key}'"
            )