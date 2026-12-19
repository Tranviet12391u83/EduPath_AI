
def validate_pipeline_input(
    student_id,
    career_goal,
    current_skills,
    career_requirements
):

    if not isinstance(student_id, str):
        raise ValueError(
            "student_id must be a string."
        )

    if not student_id.strip():
        raise ValueError(
            "student_id cannot be empty."
        )

    if career_goal not in career_requirements:
        raise ValueError(
            f"Unsupported career: {career_goal}"
        )

    if not isinstance(
        current_skills,
        dict
    ):
        raise ValueError(
            "current_skills must be a dictionary."
        )

    required_skills = set(
        career_requirements[
            career_goal
        ].keys()
    )

    supplied_skills = set(
        current_skills.keys()
    )

    missing_skills = (
        required_skills
        - supplied_skills
    )

    if missing_skills:
        raise ValueError(
            "Missing skills: "
            + ", ".join(
                sorted(missing_skills)
            )
        )

    for skill in required_skills:

        value = current_skills[
            skill
        ]

        if not isinstance(
            value,
            (int, float)
        ):
            raise ValueError(
                f"{skill} score must "
                f"be numeric."
            )

        if not 0 <= value <= 100:
            raise ValueError(
                f"{skill} score must "
                f"be between 0 and 100."
            )

    return True
