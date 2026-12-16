import unittest

from types import SimpleNamespace as Obj

from backend.services.automation_service import (
    save_real_generated_automation,
    create_ai_updated_automation_version,
    review_automation,
    AutomationReviewError,
)

from backend.models.automation_ai_update import (
    AutomationAIUpdateRequest,
)

from sqlalchemy import create_engine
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


class SeleniumJavaVersionPersistenceTests(unittest.TestCase):

    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={
                "check_same_thread": False
            },
            poolclass=StaticPool,
        )

        Base.metadata.create_all(
            bind=self.engine
        )

        self.db = Session(self.engine)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def create_test_case(self):
        project = ProjectDB(
            name="Selenium Persistence Test",
            description="Temporary test project",
            application_type="web",
            automation_engine="selenium",
            automation_language="java",
            default_browser="chromium",
        )

        self.db.add(project)
        self.db.flush()

        requirement = RequirementDB(
            project_id=project.id,
            requirement_id="REQ-TEST-001",
            title="Login requirement",
            description="Temporary requirement",
            application_type="web",
        )

        self.db.add(requirement)
        self.db.flush()

        scenario = TestScenarioDB(
            requirement_db_id=requirement.id,
            scenario_id="SCN-TEST-001",
            title="Valid login",
            description="Temporary scenario",
            scenario_type="functional",
            source="manual",
        )

        self.db.add(scenario)
        self.db.flush()

        test_case = TestCaseDB(
            requirement_db_id=requirement.id,
            requirement_id="REQ-TEST-001",
            test_scenario_db_id=scenario.id,
            test_case_id="TC-TEST-001",
            title="Valid login test",
            test_type="functional",
            priority="high",
            preconditions=["Application available"],
            test_data=["Valid test credentials"],
            steps=["Open application", "Verify login"],
            review_status="approved",
            execution_type="automation",
            automation_candidate=True,
        )

        self.db.add(test_case)
        self.db.commit()

        return test_case

    def test_generated_java_creates_draft_version(self):
        test_case = self.create_test_case()

        java_code = """
import org.openqa.selenium.WebDriver;
import org.junit.jupiter.api.Test;

public class QualiAgentTest {
    @Test
    void sample() {
        String url = System.getenv("BASE_URL");
    }
}
"""

        generated = Obj(
            framework="selenium",
            language="java",
            code=java_code,
        )

        schema = Obj(
            model_dump=lambda: {
                "test_case_id": "TC-TEST-001",
                "inputs": [],
            }
        )

        automation = save_real_generated_automation(
            db=self.db,
            test_case_db_id=test_case.id,
            generated=generated,
            input_schema=schema,
        )

        self.assertEqual(automation.version, 1)
        self.assertEqual(automation.status, "draft")
        self.assertEqual(automation.framework, "selenium")
        self.assertEqual(automation.engine, "selenium")
        self.assertEqual(automation.language, "java")
        self.assertEqual(automation.code, java_code)
        self.assertIsNone(automation.parent_version_id)
        self.assertEqual(automation.source, "ai_generated")

    def test_regeneration_preserves_previous_version(self):
        test_case = self.create_test_case()

        original_code = """
import org.openqa.selenium.WebDriver;
import org.junit.jupiter.api.Test;

public class QualiAgentTest {
    @Test
    void sample() {
        String url = System.getenv("BASE_URL");
    }
}
"""

        updated_code = original_code.replace(
            "String url",
            "String updatedUrl",
        )

        schema = Obj(
            model_dump=lambda: {
                "test_case_id": "TC-TEST-001",
                "inputs": [],
            }
        )

        first = save_real_generated_automation(
            db=self.db,
            test_case_db_id=test_case.id,
            generated=Obj(
                framework="selenium",
                language="java",
                code=original_code,
            ),
            input_schema=schema,
        )

        first_id = first.id

        second = save_real_generated_automation(
            db=self.db,
            test_case_db_id=test_case.id,
            generated=Obj(
                framework="selenium",
                language="java",
                code=updated_code,
            ),
            input_schema=schema,
        )

        versions = (
            self.db.query(AutomationScriptDB)
            .filter(
                AutomationScriptDB.test_case_db_id
                == test_case.id
            )
            .order_by(AutomationScriptDB.version)
            .all()
        )

        self.assertEqual(len(versions), 2)

        self.assertEqual(versions[0].version, 1)
        self.assertEqual(versions[1].version, 2)

        self.assertEqual(versions[0].code, original_code)
        self.assertEqual(versions[1].code, updated_code)

        self.assertEqual(versions[0].status, "draft")
        self.assertEqual(versions[1].status, "draft")

        self.assertEqual(
            versions[1].parent_version_id,
            first_id,
        )

        self.assertEqual(versions[1].framework, "selenium")
        self.assertEqual(versions[1].language, "java")

    def test_ai_update_preserves_ready_version(self):
        test_case = self.create_test_case()

        original_code = """
import org.openqa.selenium.WebDriver;
import org.junit.jupiter.api.Test;

public class QualiAgentTest {
    @Test
    void sample() {
        String url = System.getenv("BASE_URL");
    }
}
"""

        input_schema = {
            "test_case_id": "TC-TEST-001",
            "inputs": [],
        }

        source = AutomationScriptDB(
            test_case_db_id=test_case.id,
            framework="selenium",
            engine="selenium",
            language="java",
            code=original_code,
            status="ready",
            version=1,
            input_schema=input_schema,
            source="ai_generated",
        )

        self.db.add(source)
        self.db.commit()

        source_id = source.id

        updated_code = original_code.replace(
            "String url",
            "String updatedUrl",
        )

        generated = Obj(
            framework="selenium",
            language="java",
            code=updated_code,
        )

        request = AutomationAIUpdateRequest(
            instruction="Improve the login assertion"
        )

        updated = create_ai_updated_automation_version(
            db=self.db,
            source_automation=source,
            generated=generated,
            request=request,
        )

        self.db.expire_all()

        original = self.db.get(
            AutomationScriptDB,
            source_id,
        )

        self.assertEqual(original.status, "ready")
        self.assertEqual(original.version, 1)
        self.assertEqual(original.code, original_code)

        self.assertEqual(updated.version, 2)
        self.assertEqual(updated.status, "draft")
        self.assertEqual(updated.framework, "selenium")
        self.assertEqual(updated.engine, "selenium")
        self.assertEqual(updated.language, "java")
        self.assertEqual(updated.code, updated_code)

        self.assertEqual(
            updated.parent_version_id,
            source_id,
        )

        self.assertEqual(
            updated.input_schema,
            input_schema,
        )

        self.assertEqual(
            updated.change_summary,
            request.instruction,
        )

        self.assertEqual(updated.source, "ai_updated")

        versions = (
            self.db.query(AutomationScriptDB)
            .filter(
                AutomationScriptDB.test_case_db_id
                == test_case.id
            )
            .all()
        )

        self.assertEqual(len(versions), 2)

    def test_selenium_java_draft_can_be_approved(self):
        test_case = self.create_test_case()

        java_code = """
import org.openqa.selenium.WebDriver;
import org.junit.jupiter.api.Test;

public class QualiAgentTest {
    @Test
    void sample() {
        String url = System.getenv("BASE_URL");
    }
}
"""

        automation = AutomationScriptDB(
            test_case_db_id=test_case.id,
            framework="selenium",
            engine="selenium",
            language="java",
            code=java_code,
            status="draft",
            version=1,
            input_schema={
                "test_case_id": "TC-TEST-001",
                "inputs": [],
            },
            source="ai_generated",
        )

        self.db.add(automation)
        self.db.commit()

        reviewed = review_automation(
            db=self.db,
            automation=automation,
            requested_status="ready",
        )

        self.assertEqual(reviewed.status, "ready")
        self.assertIsNotNone(reviewed.reviewed_at)

        self.db.expire_all()

        persisted = self.db.get(
            AutomationScriptDB,
            automation.id,
        )

        self.assertEqual(persisted.status, "ready")
        self.assertEqual(persisted.language, "java")
        self.assertEqual(persisted.engine, "selenium")

    def test_selenium_java_draft_can_be_rejected(self):
        test_case = self.create_test_case()

        java_code = """
import org.openqa.selenium.WebDriver;
import org.junit.jupiter.api.Test;

public class QualiAgentTest {
    @Test
    void sample() {
        String url = System.getenv("BASE_URL");
    }
}
"""

        automation = AutomationScriptDB(
            test_case_db_id=test_case.id,
            framework="selenium",
            engine="selenium",
            language="java",
            code=java_code,
            status="draft",
            version=1,
            input_schema={
                "test_case_id": "TC-TEST-001",
                "inputs": [],
            },
            source="ai_generated",
        )

        self.db.add(automation)
        self.db.commit()

        reviewed = review_automation(
            db=self.db,
            automation=automation,
            requested_status="rejected",
        )

        self.assertEqual(reviewed.status, "rejected")
        self.assertIsNotNone(reviewed.reviewed_at)

        self.db.expire_all()

        persisted = self.db.get(
            AutomationScriptDB,
            automation.id,
        )

        self.assertEqual(persisted.status, "rejected")
        self.assertEqual(persisted.code, java_code)
        self.assertEqual(persisted.version, 1)
        self.assertEqual(persisted.engine, "selenium")
        self.assertEqual(persisted.language, "java")

    def test_isolated_database_created(self):
        table_names = set(
            Base.metadata.tables.keys()
        )

        self.assertIn(
            "automation_scripts",
            table_names
        )

        self.assertIn(
            "test_cases",
            table_names
        )

        self.assertIn(
            "executions",
            table_names
        )

    def test_approval_supersedes_previous_ready_version(self):
        test_case = self.create_test_case()

        original_code = """
import org.openqa.selenium.WebDriver;
import org.junit.jupiter.api.Test;

public class QualiAgentTest {
    @Test
    void sample() {
        String url = System.getenv("BASE_URL");
    }
}
"""

        updated_code = original_code.replace(
            "String url",
            "String updatedUrl",
        )

        schema = {
            "test_case_id": "TC-TEST-001",
            "inputs": [],
        }

        previous = AutomationScriptDB(
            test_case_db_id=test_case.id,
            framework="selenium",
            engine="selenium",
            language="java",
            code=original_code,
            status="ready",
            version=1,
            input_schema=schema,
            source="ai_generated",
        )

        self.db.add(previous)
        self.db.commit()

        previous_id = previous.id

        new_version = AutomationScriptDB(
            test_case_db_id=test_case.id,
            framework="selenium",
            engine="selenium",
            language="java",
            code=updated_code,
            status="draft",
            version=2,
            input_schema=schema,
            source="ai_updated",
            parent_version_id=previous_id,
        )

        self.db.add(new_version)
        self.db.commit()

        reviewed = review_automation(
            db=self.db,
            automation=new_version,
            requested_status="ready",
        )

        self.assertEqual(reviewed.status, "ready")

        self.db.expire_all()

        previous = self.db.get(
            AutomationScriptDB,
            previous_id,
        )

        latest = self.db.get(
            AutomationScriptDB,
            new_version.id,
        )

        self.assertEqual(previous.status, "superseded")
        self.assertEqual(previous.version, 1)
        self.assertEqual(previous.code, original_code)

        self.assertEqual(latest.status, "ready")
        self.assertEqual(latest.version, 2)
        self.assertEqual(latest.code, updated_code)

        self.assertEqual(
            latest.parent_version_id,
            previous_id,
        )

        self.assertEqual(latest.engine, "selenium")
        self.assertEqual(latest.language, "java")

        versions = (
            self.db.query(AutomationScriptDB)
            .filter(
                AutomationScriptDB.test_case_db_id
                == test_case.id
            )
            .all()
        )

        self.assertEqual(len(versions), 2)

    def test_ready_automation_cannot_be_reviewed_again(self):
        test_case = self.create_test_case()

        automation = AutomationScriptDB(
            test_case_db_id=test_case.id,
            framework="selenium",
            engine="selenium",
            language="java",
            code="""
import org.openqa.selenium.WebDriver;
import org.junit.jupiter.api.Test;

public class QualiAgentTest {
    @Test
    void sample() {
        String url = System.getenv("BASE_URL");
    }
}
""",
            status="ready",
            version=1,
            input_schema={
                "test_case_id": "TC-TEST-001",
                "inputs": [],
            },
            source="ai_generated",
        )

        self.db.add(automation)
        self.db.commit()

        with self.assertRaises(AutomationReviewError):
            review_automation(
                db=self.db,
                automation=automation,
                requested_status="rejected",
            )

        self.db.expire_all()

        persisted = self.db.get(
            AutomationScriptDB,
            automation.id,
        )

        self.assertEqual(persisted.status, "ready")
        self.assertEqual(persisted.version, 1)

    def test_unapproved_test_case_blocks_automation_approval(self):
        test_case = self.create_test_case()

        test_case.review_status = "draft"
        self.db.commit()

        automation = AutomationScriptDB(
            test_case_db_id=test_case.id,
            framework="selenium",
            engine="selenium",
            language="java",
            code="""
import org.openqa.selenium.WebDriver;
import org.junit.jupiter.api.Test;

public class QualiAgentTest {
    @Test
    void sample() {
        String url = System.getenv("BASE_URL");
    }
}
""",
            status="draft",
            version=1,
            input_schema={
                "test_case_id": "TC-TEST-001",
                "inputs": [],
            },
            source="ai_generated",
        )

        self.db.add(automation)
        self.db.commit()

        with self.assertRaises(AutomationReviewError):
            review_automation(
                db=self.db,
                automation=automation,
                requested_status="ready",
            )

        self.db.expire_all()

        persisted = self.db.get(
            AutomationScriptDB,
            automation.id,
        )

        self.assertEqual(persisted.status, "draft")
        self.assertIsNone(persisted.reviewed_at)

    def test_missing_code_blocks_approval(self):
        test_case = self.create_test_case()

        automation = AutomationScriptDB(
            test_case_db_id=test_case.id,
            framework="selenium",
            engine="selenium",
            language="java",
            code="",
            status="draft",
            version=1,
            input_schema={
                "test_case_id": "TC-TEST-001",
                "inputs": [],
            },
            source="ai_generated",
        )

        self.db.add(automation)
        self.db.commit()

        with self.assertRaises(AutomationReviewError):
            review_automation(
                db=self.db,
                automation=automation,
                requested_status="ready",
            )

        self.db.expire_all()

        persisted = self.db.get(
            AutomationScriptDB,
            automation.id,
        )

        self.assertEqual(persisted.status, "draft")
        self.assertIsNone(persisted.reviewed_at)

    def test_missing_input_schema_blocks_approval(self):
        test_case = self.create_test_case()

        automation = AutomationScriptDB(
            test_case_db_id=test_case.id,
            framework="selenium",
            engine="selenium",
            language="java",
            code="""
import org.openqa.selenium.WebDriver;
import org.junit.jupiter.api.Test;

public class QualiAgentTest {
    @Test
    void sample() {
        String url = System.getenv("BASE_URL");
    }
}
""",
            status="draft",
            version=1,
            input_schema=None,
            source="ai_generated",
        )

        self.db.add(automation)
        self.db.commit()

        with self.assertRaises(AutomationReviewError):
            review_automation(
                db=self.db,
                automation=automation,
                requested_status="ready",
            )

        self.db.expire_all()

        persisted = self.db.get(
            AutomationScriptDB,
            automation.id,
        )

        self.assertEqual(persisted.status, "draft")
        self.assertIsNone(persisted.reviewed_at)

if __name__ == "__main__":
    unittest.main()
