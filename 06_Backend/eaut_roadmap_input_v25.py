import math
from copy import deepcopy

from eaut_unified_data_v25 import UnifiedDataRepository

VERSION = "25.02.B"
SCHEMA_VERSION = "1.0"

DURATIONS = (4, 8, 12)
LEGACY_MAJORS = frozenset(("IT", "THERMAL"))


class RoadmapInputError(ValueError):
    pass


class RoadmapInputValidator:

    def __init__(self, repository=None):
        self.repository = (
            repository
            if repository is not None
            else UnifiedDataRepository()
        )

    def get_contract(self, identifier):

        try:
            mid = self.repository.resolve_major(identifier)
        except ValueError as exc:
            raise RoadmapInputError(
                "Unknown major identifier"
            ) from exc

        major = self.repository.get_major(mid)
        skills = self.repository.get_skills(mid)

        return {
            "schema_version": SCHEMA_VERSION,
            "major_id": mid,
            "program_code": major["ProgramCode"],
            "engine": (
                "LEGACY"
                if mid in LEGACY_MAJORS
                else "MULTI_MAJOR"
            ),
            "required_score_ids": [
                row["question_id"] for row in skills
            ],
            "score_min": 1,
            "score_max": 5,
            "durations": list(DURATIONS),
            "weekly_hours_min": 1,
            "weekly_hours_max": 40,
            "weekly_hours_step": 0.5,
            "goal_choices_policy": (
                "LEGACY_ENGINE_VALIDATION_REQUIRED"
                if mid in LEGACY_MAJORS
                else "NO_VERIFIED_GOAL_SOURCE"
            )
        }

    def validate(
        self,
        major_id,
        scores,
        duration_weeks=8,
        weekly_hours=5,
        goal_choices=None
    ):

        contract = self.get_contract(major_id)

        if not isinstance(scores, dict):
            raise RoadmapInputError(
                "Scores must be an object"
            )

        required = set(contract["required_score_ids"])
        supplied = set(scores)

        if supplied != required:
            raise RoadmapInputError(
                "Score identifiers do not match major"
            )

        for value in scores.values():

            if type(value) is not int or not 1 <= value <= 5:
                raise RoadmapInputError(
                    "Scores must be integers from 1 to 5"
                )

        if (
            type(duration_weeks) is not int
            or duration_weeks not in DURATIONS
        ):
            raise RoadmapInputError(
                "Duration must be 4, 8 or 12 weeks"
            )

        if type(weekly_hours) not in (int, float):
            raise RoadmapInputError(
                "Weekly hours must be numeric"
            )

        if not 1 <= weekly_hours <= 40:
            raise RoadmapInputError(
                "Weekly hours must be from 1 to 40"
            )

        if (
            not math.isfinite(weekly_hours)
            or weekly_hours * 2 != int(weekly_hours * 2)
        ):
            raise RoadmapInputError(
                "Weekly hours must use half-hour increments"
            )

        if goal_choices is None:
            goal_choices = {}

        if not isinstance(goal_choices, dict):
            raise RoadmapInputError(
                "Goal choices must be an object"
            )

        if contract["engine"] == "MULTI_MAJOR":

            if goal_choices:
                raise RoadmapInputError(
                    "No verified goal choices for this major"
                )

        else:

            expected_keys = (
                {"IT10", "IT11", "IT12"}
                if contract["major_id"] == "IT"
                else {"T10", "T11", "T12"}
            )

            if set(goal_choices) != expected_keys:
                raise RoadmapInputError(
                    "Legacy goal choices are required"
                )

            if any(
                not isinstance(value, str)
                or not value.strip()
                for value in goal_choices.values()
            ):
                raise RoadmapInputError(
                    "Invalid legacy goal choice format"
                )

        return {
            "schema_version": SCHEMA_VERSION,
            "major_id": contract["major_id"],
            "program_code": contract["program_code"],
            "engine": contract["engine"],
            "scores": deepcopy(scores),
            "duration_weeks": duration_weeks,
            "weekly_hours": float(weekly_hours),
            "goal_choices": deepcopy(goal_choices),
            "legacy_goal_values_verified": False,
            "roadmap_generated": False
        }
