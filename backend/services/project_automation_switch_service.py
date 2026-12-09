from sqlalchemy.orm import Session

from backend.db.test_cycle_model import TestCycleDB
from backend.db.cycle_test_item_model import CycleTestItemDB
from backend.db.automation_model import AutomationScriptDB
from backend.db.execution_model import ExecutionDB
from backend.db.test_case_model import TestCaseDB
from backend.db.requirement_model import RequirementDB


class ProjectAutomationSwitchError(ValueError):
    pass


ACTIVE_CYCLE_STATUSES = {
    "draft",
    "ready",
    "in_progress",
}
ACTIVE_EXECUTION_STATUSES = {
    "pending",
    "running",
}


def validate_project_automation_switch(
    db: Session,
    *,
    project_id: int,
    target_engine: str,
    target_language: str,
) -> None:

    target_engine = str(
        target_engine or ""
    ).strip().lower()

    target_language = str(
        target_language or ""
    ).strip().lower()

    allowed = {
        ("playwright", "javascript"),
        ("selenium", "java"),
    }

    if (target_engine, target_language) not in allowed:
        raise ProjectAutomationSwitchError(
            "Unsupported automation engine-language combination"
        )

    incompatible_items = (
        db.query(CycleTestItemDB.id)
        .join(
            TestCycleDB,
            CycleTestItemDB.cycle_id == TestCycleDB.id,
        )
        .join(
            AutomationScriptDB,
            CycleTestItemDB.automation_version_id
            == AutomationScriptDB.id,
        )
        .filter(
            TestCycleDB.project_id == project_id,
            TestCycleDB.status.in_(ACTIVE_CYCLE_STATUSES),
            (
                (AutomationScriptDB.engine != target_engine)
                |
                (AutomationScriptDB.language != target_language)
            ),
        )
        .first()
    )

    if incompatible_items is not None:
        raise ProjectAutomationSwitchError(
            "Cannot switch automation engine while active "
            "Test Cycles contain incompatible frozen Automation"
        )
    incompatible_execution = (
        db.query(ExecutionDB.id)
        .join(
            AutomationScriptDB,
            ExecutionDB.automation_script_id
            == AutomationScriptDB.id,
        )
        .join(
            TestCaseDB,
            AutomationScriptDB.test_case_db_id
            == TestCaseDB.id,
        )
        .join(
            RequirementDB,
            TestCaseDB.requirement_db_id
            == RequirementDB.id,
        )
        .filter(
            RequirementDB.project_id == project_id,
            ExecutionDB.status.in_(
                ACTIVE_EXECUTION_STATUSES
            ),
            (
                (AutomationScriptDB.engine != target_engine)
                |
                (AutomationScriptDB.language != target_language)
            ),
        )
        .first()
    )

    if incompatible_execution is not None:
        raise ProjectAutomationSwitchError(
            "Cannot switch automation engine while pending "
            "or running Executions use an incompatible engine"
        )