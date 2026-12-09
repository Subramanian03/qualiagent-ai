from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    model_validator,
)


class ProjectAutomationConfigUpdate(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    automation_engine: Literal[
        "playwright",
        "selenium",
    ]

    automation_language: Literal[
        "javascript",
        "java",
    ]

    @model_validator(mode="after")
    def validate_engine_language(self):

        allowed = {
            ("playwright", "javascript"),
            ("selenium", "java"),
        }

        combination = (
            self.automation_engine,
            self.automation_language,
        )

        if combination not in allowed:
            raise ValueError(
                "Unsupported automation engine-language "
                "combination"
            )

        return self