
from config import (
    CAREER_SKILL_REQUIREMENTS
)

from validation import (
    validate_pipeline_input
)

from skill_gap import (
    calculate_skill_gaps
)

from recommendation import (
    create_learning_path
)

from decision import (
    create_decision
)


def run_edupath_pipeline(
    student_id,
    career_goal,
    current_skills
):

    validate_pipeline_input(
        student_id,
        career_goal,
        current_skills,
        CAREER_SKILL_REQUIREMENTS
    )

    skill_gaps = (
        calculate_skill_gaps(
            student_id,
            career_goal,
            current_skills,
            CAREER_SKILL_REQUIREMENTS
        )
    )

    learning_path = (
        create_learning_path(
            skill_gaps
        )
    )

    decision = (
        create_decision(
            student_id,
            career_goal,
            skill_gaps,
            learning_path
        )
    )

    return {
        "skill_gaps":
            skill_gaps,

        "learning_path":
            learning_path,

        "decision":
            decision
    }
