
import pandas as pd

from config import (
    LEARNING_RESOURCE_MAP
)


def determine_learning_level(
    current_score
):

    if current_score < 40:
        return "Foundation"

    elif current_score < 70:
        return "Intermediate"

    return "Advanced"


def create_learning_path(
    skill_gap_df
):

    results = []

    gap_data = (
        skill_gap_df[
            skill_gap_df[
                "gap"
            ] > 0
        ]
        .sort_values(
            "learning_rank"
        )
    )

    for _, row in (
        gap_data.iterrows()
    ):

        skill = row["skill"]

        level = (
            determine_learning_level(
                row[
                    "current_score"
                ]
            )
        )

        recommendation = (
            LEARNING_RESOURCE_MAP[
                skill
            ][
                level
            ]
        )

        results.append({
            "student_id":
                row["student_id"],

            "career_goal":
                row["career_goal"],

            "skill":
                skill,

            "current_score":
                row["current_score"],

            "required_score":
                row["required_score"],

            "gap":
                row["gap"],

            "priority":
                row["priority"],

            "learning_level":
                level,

            "recommendation":
                recommendation
        })

    result = pd.DataFrame(
        results
    )

    if not result.empty:

        result[
            "learning_step"
        ] = range(
            1,
            len(result) + 1
        )

    return result
