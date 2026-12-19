from typing import Dict
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from eaut_multimajor_engine import (
    get_supported_majors,
    get_major_data,
    analyze_skills,
    recommend,
    generate_roadmap,
)

router = APIRouter(
    prefix="/api/eaut/multimajor",
    tags=["EAUT Multi-Major"]
)

class AssessmentRequest(BaseModel):
    answers: Dict[str, int]

class RoadmapRequest(BaseModel):
    answers: Dict[str, int]
    duration_weeks: int = Field(default=8)

def validate_major(major_id: str):
    major_id = major_id.upper()
    if major_id not in get_supported_majors():
        raise HTTPException(
            status_code=404,
            detail="Unsupported major"
        )
    return major_id

@router.get("/majors")
def list_majors():
    majors = get_supported_majors()
    return {
        "status": "success",
        "total": len(majors),
        "analysis_method": "rule_based",
        "majors": list(majors.values())
    }

@router.get("/{major_id}/questions")
def major_questions(major_id: str):
    major_id = validate_major(major_id)
    data = get_major_data(major_id)
    return {
        "major_id": major_id,
        "questions": data["questions"],
        "total": len(data["questions"])
    }

@router.post("/{major_id}/analyze")
def analyze_major(
    major_id: str,
    request: AssessmentRequest
):
    major_id = validate_major(major_id)
    try:
        analysis = analyze_skills(
            major_id, request.answers
        )
        recommendations = recommend(
            major_id, request.answers
        )
        return {
            "status": "success",
            "analysis": analysis,
            "recommendations": recommendations
        }
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

@router.post("/{major_id}/roadmap")
def major_roadmap(
    major_id: str,
    request: RoadmapRequest
):
    major_id = validate_major(major_id)
    try:
        return generate_roadmap(
            major_id,
            request.answers,
            request.duration_weeks
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )
