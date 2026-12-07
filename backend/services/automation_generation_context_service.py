def build_automation_generation_context(
    project,
    requirement,
    scenario,
    test_case,
    input_schema,
    runtime_inputs
) -> dict:

    project_payload = {
        "project_db_id": getattr(project, "id", None),
        "name": getattr(project, "name", ""),
        "description": getattr(project, "description", ""),
        "application_type": getattr(
            project,
            "application_type",
            "other"
        ),
    }

    requirement_payload = {
        "requirement_db_id": getattr(
            requirement,
            "id",
            None
        ),
        "requirement_id": getattr(
            requirement,
            "requirement_id",
            ""
        ),
        "title": getattr(requirement, "title", ""),
        "description": getattr(
            requirement,
            "description",
            ""
        ),
    }

    scenario_payload = {
        "scenario_db_id": getattr(
            scenario,
            "id",
            None
        ),
        "scenario_id": getattr(
            scenario,
            "scenario_id",
            ""
        ),
        "title": getattr(scenario, "title", ""),
        "description": getattr(
            scenario,
            "description",
            ""
        ),
        "scenario_type": getattr(
            scenario,
            "scenario_type",
            "functional"
        ),
    }

    test_case_payload = {
        "test_case_db_id": getattr(
            test_case,
            "id",
            None
        ),
        "test_case_id": getattr(
            test_case,
            "test_case_id",
            ""
        ),
        "title": getattr(test_case, "title", ""),
        "test_type": getattr(
            test_case,
            "test_type",
            "functional"
        ),
        "priority": getattr(
            test_case,
            "priority",
            "medium"
        ),
        "preconditions": getattr(
            test_case,
            "preconditions",
            []
        ) or [],
        "test_data": getattr(
            test_case,
            "test_data",
            []
        ) or [],
        "steps": getattr(
            test_case,
            "steps",
            []
        ) or [],
    }

    input_definitions = [
        {
            "key": item.key,
            "label": item.label,
            "input_type": item.input_type,
            "required": item.required,
            "secret": item.secret,
            "scope": item.scope,
            "description": item.description,
        }
        for item in input_schema.inputs
    ]

    return {
        "project": project_payload,
        "requirement": requirement_payload,
        "selected_scenario": scenario_payload,
        "approved_test_case": test_case_payload,
        "allowed_input_definitions": input_definitions,
        "non_secret_runtime_values": (
            runtime_inputs.non_secret_values
        ),
        "secret_input_keys": list(
            runtime_inputs.secret_values.keys()
        ),
    }