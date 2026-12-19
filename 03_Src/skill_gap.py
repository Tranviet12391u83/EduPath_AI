
import pandas as pd

from config import (
    GAP_PRIORITY_WEIGHTS
)


def classify_skill_gap(gap):

    if gap <= 0:
        return "No Gap"
    elif gap <= 10:
        return "Low"
    elif gap <= 20:
        return "Medium"
    elif gap <= 30:
        return "High"
    else:
        return "Critical"


def calculate_skill_gaps(
    student_id,
    career_goal,
    current_skills,
    career_requirements
):

    if career_goal not in career_requirements:
        raise ValueError(
            f"Unsupported career: {career_goal}"
        )

    requirements = (
        career_requirements[
            career_goal
        ]
    )

    results = []

    for skill, required in (
        requirements.items()
    ):

        if skill not in current_skills:
            raise ValueError(
                f"Missing skill: {skill}"
            )

        current = (
            current_skills[
                skill
            ]
        )

        gap = round(
            max(
                required - current,
                0
            ),
            2
        )

        priority = (
            classify_skill_gap(
                gap
            )
        )

        results.append({
            "student_id":
                student_id,

            "career_goal":
                career_goal,

            "skill":
                skill,

            "current_score":
                round(current, 2),

            "required_score":
                required,

            "gap":
                gap,

            "priority":
                priority,

            "priority_weight":
                GAP_PRIORITY_WEIGHTS[
                    priority
                ]
        })

    result = pd.DataFrame(
        results
    )

    result = (
        result
        .sort_values(
            [
                "priority_weight",
                "gap"
            ],
            ascending=[
                False,
                False
            ]
        )
        .reset_index(
            drop=True
        )
    )

    result[
        "learning_rank"
    ] = range(
        1,
        len(result) + 1
    )

    return result
