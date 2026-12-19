
from typing import Dict

from pydantic import (
    BaseModel,
    Field
)


class StudentAnalysisRequest(BaseModel):

    student_id: str = Field(
        min_length=1
    )

    career_goal: str

    current_skills: Dict[
        str,
        float
    ]
