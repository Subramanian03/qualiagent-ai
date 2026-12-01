from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.ai.errors import (
    AIProviderError,
)

from backend.db.database import get_db

from backend.models.test_case import (
    TestCaseGenerationRequest,
    TestCaseGenerationResponse,
    PersistedTestCaseResponse,
    TestCaseStatusUpdate,
    TestCaseExecutionTypeUpdate,
)

from backend.services.requirement_service import (
    get_requirement,
)

from backend.services.test_case_persistence_service import (
    delete_requirement_test_cases,
    get_requirement_test_cases,
    get_scenario_test_cases,
    save_test_cases,
    update_test_case_status,
)

from backend.services.test_case_service import (
    generate_test_cases,
    generate_test_cases_for_saved_requirement,
    get_test_scenario,
    update_test_case_execution_type,
)

from backend.services.test_case_generation_service import (
    generate_and_save_ai_test_cases,
)
from backend.db.test_case_model import (
    TestCaseDB,
)
from backend.services.project_isolation_service import (
    ProjectIsolationError,
    require_requirement_in_project,
    require_test_scenario_in_project,
    require_test_case_in_project,
)




router = APIRouter(
    prefix="/api/test-cases",
    tags=["Test Cases"],
)


@router.post(
    "/generate",
    response_model=TestCaseGenerationResponse,
)
def generate_test_cases_endpoint(
    request: TestCaseGenerationRequest,
):

    return generate_test_cases(
        request.requirement
    )


@router.post(
    (
        "/project/{project_id}/requirement/"
        "{requirement_db_id}/generate"
    ),
    response_model=list[
        PersistedTestCaseResponse
    ],
    status_code=201,
)
def generate_and_save_test_cases(
    project_id: int,
    requirement_db_id: int,
    db: Session = Depends(get_db),
):

    try:

        requirement = require_requirement_in_project(
            db,
            project_id=project_id,
            requirement_db_id=requirement_db_id
        )

    except ProjectIsolationError as exc:

        raise HTTPException(
            status_code=404,
            detail="Requirement not found",
        ) from exc


    existing_test_cases = (
        get_requirement_test_cases(
            db,
            requirement_db_id,
        )
    )

    if existing_test_cases:
        raise HTTPException(
            status_code=409,
            detail=(
                "Test cases already exist for "
                "this requirement"
            ),
        )

    generated = (
        generate_test_cases_for_saved_requirement(
            db,
            requirement,
        )
    )

    return save_test_cases(
        db,
        requirement_db_id,
        generated.test_cases,
    )


@router.get(
    (
        "/project/{project_id}/requirement/"
        "{requirement_db_id}"
    ),
    response_model=list[
        PersistedTestCaseResponse
    ],
)
def list_requirement_test_cases(
    project_id: int,
    requirement_db_id: int,
    db: Session = Depends(get_db),
):

    try:

        require_requirement_in_project(
            db,
            project_id=project_id,
            requirement_db_id=requirement_db_id
        )

    except ProjectIsolationError as exc:

        raise HTTPException(
            status_code=404,
            detail="Requirement not found",
        ) from exc


    return get_requirement_test_cases(
        db,
        requirement_db_id,
    )


# NEW: Scenario -> Test Cases
@router.get(
    (
        "/project/{project_id}/scenario/"
        "{scenario_db_id}"
    ),
    response_model=list[
        PersistedTestCaseResponse
    ],
)
def list_scenario_test_cases(
    project_id: int,
    scenario_db_id: int,
    db: Session = Depends(get_db),
):

    try:

        require_test_scenario_in_project(
            db,
            project_id=project_id,
            test_scenario_db_id=scenario_db_id
        )

    except ProjectIsolationError as exc:

        raise HTTPException(
            status_code=404,
            detail="Test scenario not found",
        ) from exc


    return get_scenario_test_cases(
        db,
        scenario_db_id,
    )

@router.post(
    (
        "/project/{project_id}/scenario/"
        "{scenario_db_id}/generate"
    ),
    response_model=list[
        PersistedTestCaseResponse
    ],
    status_code=201,
)
def generate_scenario_test_cases(
    project_id: int,
    scenario_db_id: int,
    db: Session = Depends(get_db),
):

    try:

        scenario = require_test_scenario_in_project(
            db,
            project_id=project_id,
            test_scenario_db_id=scenario_db_id
        )

    except ProjectIsolationError as exc:

        raise HTTPException(
            status_code=404,
            detail="Test scenario not found",
        ) from exc


    requirement = get_requirement(
        db,
        scenario.requirement_db_id,
    )

    if requirement is None:
        raise HTTPException(
            status_code=404,
            detail=(
                "Parent requirement "
                "not found"
            ),
        )


    existing_test_cases = (
        get_scenario_test_cases(
            db,
            scenario_db_id,
        )
    )


    if existing_test_cases:
        raise HTTPException(
            status_code=409,
            detail=(
                "Test Cases already exist "
                "for this Scenario"
            ),
        )


    try:

        return (
            generate_and_save_ai_test_cases(
                db=db,
                requirement=requirement,
                scenario=scenario,
            )
        )


    except AIProviderError as exc:

        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


    except ValueError as exc:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc


    except IntegrityError as exc:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                "Test Case persistence "
                "conflict occurred"
            ),
        ) from exc

@router.post(
    (
        "/project/{project_id}/requirement/"
        "{requirement_db_id}/regenerate"
    ),
    response_model=list[
        PersistedTestCaseResponse
    ],
)
def regenerate_test_cases(
    project_id: int,
    requirement_db_id: int,
    db: Session = Depends(get_db),
):

    try:

        requirement = require_requirement_in_project(
            db,
            project_id=project_id,
            requirement_db_id=requirement_db_id
        )

    except ProjectIsolationError as exc:

        raise HTTPException(
            status_code=404,
            detail="Requirement not found",
        ) from exc

    generated = (
        generate_test_cases_for_saved_requirement(
            db,
            requirement,
        )
    )

    delete_requirement_test_cases(
        db,
        requirement_db_id,
    )

    return save_test_cases(
        db,
        requirement_db_id,
        generated.test_cases,
    )


@router.patch(
    (
        "/project/{project_id}/"
        "{test_case_db_id}/status"
    ),
    response_model=PersistedTestCaseResponse,
)
def update_test_case_status_endpoint(
    project_id: int,
    test_case_db_id: int,
    update: TestCaseStatusUpdate,
    db: Session = Depends(get_db),
):

    try:

        require_test_case_in_project(
            db,
            project_id=project_id,
            test_case_db_id=test_case_db_id
        )

    except ProjectIsolationError as exc:

        raise HTTPException(
            status_code=404,
            detail="Test case not found",
        ) from exc

    test_case = update_test_case_status(
        db,
        test_case_db_id,
        update.review_status,
    )

    if test_case is None:
        raise HTTPException(
            status_code=404,
            detail="Test case not found",
        )

    return test_case

@router.patch(
    (
        "/project/{project_id}/"
        "{test_case_db_id}/execution-type"
    ),
    response_model=PersistedTestCaseResponse,
)
def update_test_case_execution_type_endpoint(
    project_id: int,
    test_case_db_id: int,
    update: TestCaseExecutionTypeUpdate,
    db: Session = Depends(get_db),
):

    try:

        test_case = require_test_case_in_project(
            db,
            project_id=project_id,
            test_case_db_id=test_case_db_id
        )

    except ProjectIsolationError as exc:

        raise HTTPException(
            status_code=404,
            detail="Test case not found",
        ) from exc


    try:

        return (
            update_test_case_execution_type(
                db=db,
                test_case=test_case,
                execution_type=(
                    update.execution_type
                ),
            )
        )


    except ValueError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc