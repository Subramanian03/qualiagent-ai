from sqlalchemy.orm import Session

from backend.db.project_model import ProjectDB
from backend.models.project import ProjectCreate
from backend.models.project_automation_config import (
    ProjectAutomationConfigUpdate,
)

from backend.services.project_automation_switch_service import (
    validate_project_automation_switch,
)

def create_project(
    db: Session,
    project: ProjectCreate
):

    db_project = ProjectDB(
        name=project.name,

        description=(
            project.description
        ),

        application_type=(
            project.application_type
        ),

        automation_engine=(
            project.automation_engine
        ),

        automation_language=(
            project.automation_language
        ),

        default_browser=(
            project.default_browser
        ),
    )


    try:

        db.add(
            db_project
        )

        db.commit()

        db.refresh(
            db_project
        )

        return db_project


    except Exception:

        db.rollback()

        raise
def get_projects(
    db: Session
):

    return (
        db.query(ProjectDB)
        .order_by(ProjectDB.id.desc())
        .all()
    )


def get_project(
    db: Session,
    project_id: int
):

    return (
        db.query(ProjectDB)
        .filter(
            ProjectDB.id == project_id
        )
        .first()
    )
def update_project_automation_config(
    db: Session,
    *,
    project_id: int,
    request: ProjectAutomationConfigUpdate,
):
    project = get_project(
        db,
        project_id
    )

    if project is None:
        return None

    current_engine = str(
        project.automation_engine or ""
    ).strip().lower()

    current_language = str(
        project.automation_language or ""
    ).strip().lower()

    target_engine = request.automation_engine
    target_language = request.automation_language

    if (
        current_engine == target_engine
        and current_language == target_language
    ):
        return project

    validate_project_automation_switch(
        db,
        project_id=project_id,
        target_engine=target_engine,
        target_language=target_language,
    )

    try:
        project.automation_engine = target_engine
        project.automation_language = target_language

        db.commit()
        db.refresh(project)

        return project

    except Exception:
        db.rollback()
        raise