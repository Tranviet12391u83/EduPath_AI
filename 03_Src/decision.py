
def determine_skill_urgency(
    skill_gap_df
):

    critical = (
        skill_gap_df[
            "priority"
        ] == "Critical"
    ).sum()

    high = (
        skill_gap_df[
            "priority"
        ] == "High"
    ).sum()

    medium = (
        skill_gap_df[
            "priority"
        ] == "Medium"
    ).sum()

    if critical >= 1:
        return "Urgent"

    if high >= 2:
        return "High"

    if (
        high == 1
        or medium >= 2
    ):
        return "Moderate"

    return "Normal"


def create_decision(
    student_id,
    career_goal,
    skill_gap_df,
    learning_path
):

    urgency = (
        determine_skill_urgency(
            skill_gap_df
        )
    )

    top_gaps = (
        skill_gap_df[
            skill_gap_df[
                "gap"
            ] > 0
        ]
        .sort_values(
            "learning_rank"
        )
        .head(3)
    )

    top_skills = (
        top_gaps[
            "skill"
        ].tolist()
    )

    if learning_path.empty:

        first_skill = None
        first_recommendation = (
            "Maintain current competencies."
        )

    else:

        first = (
            learning_path.iloc[0]
        )

        first_skill = (
            first["skill"]
        )

        first_recommendation = (
            first["recommendation"]
        )

    return {
        "student_id":
            student_id,

        "career_goal":
            career_goal,

        "decision_mode":
            "Skill-only",

        "risk_status":
            "Not Available",

        "cluster":
            "Not Available",

        "skill_urgency":
            urgency,

        "top_skill_gaps":
            top_skills,

        "first_priority_skill":
            first_skill,

        "first_recommendation":
            first_recommendation
    }
