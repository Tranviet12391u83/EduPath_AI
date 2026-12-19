import logging

from functools import lru_cache
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from eaut_skill_task_allocation_v25 import (
    SkillTaskAllocationEngine
)

from eaut_roadmap_input_v25 import (
    RoadmapInputError
)

VERSION = "25.02.F"

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/eaut/v25/roadmap",
    tags=["EduPath V25 Unified Roadmap"]
)


class RoadmapRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    major_id: str
    scores: dict[str, Any]
    duration_weeks: int = 8
    weekly_hours: int | float = 5
    goal_choices: dict[str, str] | None = None


@lru_cache(maxsize=1)
def get_engine():

    try:
        return SkillTaskAllocationEngine()

    except Exception:
        logger.exception(
            "Roadmap engine initialization failed"
        )

        raise HTTPException(
            status_code=503,
            detail="Roadmap engine unavailable"
        )


def resolve_major(engine, identifier):

    try:
        engine.repository.resolve_major(identifier)

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Unknown major"
        )


def request_args(request):

    return {
        "major_id": request.major_id,
        "scores": request.scores,
        "duration_weeks": request.duration_weeks,
        "weekly_hours": request.weekly_hours,
        "goal_choices": request.goal_choices
    }


@router.get("/status")
def status():

    engine = get_engine()

    majors = engine.repository.get_majors()

    return {
        "status": "ready",
        "version": VERSION,
        "major_count": len(majors),
        "supported_durations": [4, 8, 12],
        "weekly_hours_min": 1,
        "weekly_hours_max": 40,
        "weekly_hours_step": 0.5,
        "assessment_type": "self_rating",
        "analysis_method": "rule_based",
        "student_data_saved": False
    }


@router.get("/majors")
def majors():

    engine = get_engine()

    items = engine.repository.get_majors()

    return {
        "status": "success",
        "total": len(items),
        "majors": items
    }


@router.get("/contract/{major_id}")
def contract(major_id: str):

    engine = get_engine()

    resolve_major(engine, major_id)

    return {
        "status": "success",
        "contract": engine.validator.get_contract(
            major_id
        )
    }


@router.get("/goals/{major_id}")
def goals(major_id: str):

    engine = get_engine()

    resolve_major(engine, major_id)

    options = engine.get_goal_options(major_id)

    return {
        "status": "success",
        "goal_options": options,
        "coverage": (
            "LEGACY_SOURCE_VERIFIED"
            if options
            else "NO_VERIFIED_GOAL_SOURCE"
        )
    }


@router.post("/validate")
def validate(request: RoadmapRequest):

    engine = get_engine()

    resolve_major(engine, request.major_id)

    try:

        normalized = engine.validator.validate(
            **request_args(request)
        )

        options = engine.get_goal_options(
            request.major_id
        )

        choices = normalized.get(
            "goal_choices", {}
        )

        if options:

            for key, values in options.items():

                if choices.get(key) not in values:
                    raise RoadmapInputError(
                        f"Invalid goal choice: {key}"
                    )

            normalized[
                "legacy_goal_values_verified"
            ] = True

        return {
            "status": "valid",
            "input": normalized,
            "student_data_saved": False
        }

    except (RoadmapInputError, ValueError) as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )


@router.post("/generate")
def generate(request: RoadmapRequest):

    engine = get_engine()

    resolve_major(engine, request.major_id)

    try:

        roadmap = engine.generate(
            **request_args(request)
        )

        return {
            "status": "success",
            "api_version": VERSION,
            "roadmap": roadmap,
            "student_data_saved": False
        }

    except (RoadmapInputError, ValueError) as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:

        logger.exception(
            "Roadmap generation failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Roadmap generation failed"
        )