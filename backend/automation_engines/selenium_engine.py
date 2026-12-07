from backend.automation_engines.base import (
    AutomationEngine,
)

from backend.automation_engines.errors import (
    AutomationEngineNotSupportedError,
    AutomationEngineConfigurationError,
)
from backend.services.selenium_java_source_validation_service import (
    validate_selenium_java_source,
)
from backend.services.ai_selenium_java_generation_service import (
    generate_selenium_java_with_ai,
)
from backend.services.ai_selenium_java_update_service import (
    update_selenium_java_with_ai,
)


class SeleniumJavaEngine(
    AutomationEngine
):

    engine_name = "selenium"

    language = "java"


    def generate(
        self,
        *,
        project,
        requirement,
        scenario,
        test_case,
        input_schema,
        runtime_inputs
    ):

      if (
        str(project.automation_engine).lower()
        != self.engine_name
        or
        str(project.automation_language).lower()
        != self.language
        ):
          
        raise AutomationEngineConfigurationError(
            "Project must use Selenium + Java"
        )

      generated = generate_selenium_java_with_ai(
        project,
        requirement,
        scenario,
        test_case,
        input_schema,
        runtime_inputs
    )

      self.validate_source(
        generated.code
    )

      return generated 


    def update_with_ai(
        self,
        *,
        automation,
        project,
        requirement,
        scenario,
        test_case,
        request
   ):

     project_engine = str(
        getattr(project, "automation_engine", "")
    ).strip().lower()

     project_language = str(
        getattr(project, "automation_language", "")
    ).strip().lower()

     if (
        project_engine != self.engine_name
        or project_language != self.language
    ):
        raise AutomationEngineConfigurationError(
            "Project must use Selenium + Java"
        )

     generated = update_selenium_java_with_ai(
        automation=automation,
        project=project,
        requirement=requirement,
        scenario=scenario,
        test_case=test_case,
        request=request,
    )

     self.validate_source(
        generated.code
    )

     return generated


    def validate_source(
       self,
       source_code: str
    ) -> None:

        validate_selenium_java_source(
        source_code
    )

    def execute(
        self,
        *,
        automation,
        execution,
        runtime_inputs
    ):

        raise AutomationEngineNotSupportedError(
            "Selenium automation execution "
            "is not implemented yet"
        )