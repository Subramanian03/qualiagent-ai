from backend.automation_engines.base import (
    AutomationEngine,
)


def get_automation_engine(project):
    from backend.automation_engines.factory import (
        get_automation_engine as factory_get_automation_engine,
    )

    return factory_get_automation_engine(project)


__all__ = [
    "AutomationEngine",
    "get_automation_engine",
]