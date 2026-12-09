import unittest

from sqlalchemy import create_engine, insert
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.db.database import Base
from backend.db.project_model import ProjectDB
from backend.db.requirement_model import RequirementDB
from backend.db.test_scenario_model import TestScenarioDB
from backend.db.test_case_model import TestCaseDB
from backend.db.automation_model import AutomationScriptDB
from backend.db.execution_model import ExecutionDB
from backend.db.test_cycle_model import TestCycleDB
from backend.db.cycle_test_item_model import CycleTestItemDB
from backend.db.execution_config_model import ExecutionConfigDB

from backend.services.project_automation_switch_service import (
    ProjectAutomationSwitchError,
    validate_project_automation_switch,
)


class ProjectSwitchExecutionSafetyTests(unittest.TestCase):

    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)

        self.db.execute(insert(ProjectDB).values(
            id=1,
            name="Project One",
            description="Temporary test project",
            application_type="web",
            automation_engine="playwright",
            automation_language="javascript",
            default_browser="chromium",
        ))

        self.db.execute(insert(ProjectDB).values(
            id=6,
            name="Project Six",
            description="Temporary test project",
            application_type="web",
            automation_engine="selenium",
            automation_language="java",
            default_browser="chromium",
        ))

        self.db.execute(insert(RequirementDB).values(
            id=1,
            project_id=1,
            requirement_id="REQ-001",
            title="Login",
            description="Test requirement",
            application_type="web",
        ))

        self.db.execute(insert(TestCaseDB).values(
            id=1,
            requirement_db_id=1,
            requirement_id="REQ-001",
            test_case_id="TC-001",
            title="Login test",
            test_type="functional",
            priority="high",
            preconditions=[],
            test_data=[],
            steps=[],
            review_status="approved",
            execution_type="automation",
            automation_candidate=True,
        ))

        self.db.execute(insert(AutomationScriptDB).values(
            id=1,
            test_case_db_id=1,
            framework="playwright",
            engine="playwright",
            language="javascript",
            code="sample code",
            status="ready",
            version=1,
        ))

        self.db.execute(insert(ExecutionDB).values(
            id=1,
            automation_script_id=1,
            status="pending",
        ))

        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def switch(self, project_id=1):
        validate_project_automation_switch(
            self.db,
            project_id=project_id,
            target_engine="selenium",
            target_language="java",
        )

    def set_execution_status(self, status):
        self.db.query(ExecutionDB).filter_by(id=1).update(
            {"status": status}
        )
        self.db.commit()

    def test_pending_execution_blocks_switch(self):
        with self.assertRaises(ProjectAutomationSwitchError):
            self.switch()

    def test_running_execution_blocks_switch(self):
        self.set_execution_status("running")

        with self.assertRaises(ProjectAutomationSwitchError):
            self.switch()

    def test_passed_execution_allows_switch(self):
        self.set_execution_status("passed")
        self.switch()

    def test_failed_execution_allows_switch(self):
        self.set_execution_status("failed")
        self.switch()

    def test_error_execution_allows_switch(self):
        self.set_execution_status("error")
        self.switch()

    def test_other_project_unaffected(self):
        self.switch(project_id=6)

    def test_compatible_execution_allows_switch(self):
        self.set_execution_status("running")

        validate_project_automation_switch(
            self.db,
            project_id=1,
            target_engine="playwright",
            target_language="javascript",
        )


if __name__ == "__main__":
    unittest.main()