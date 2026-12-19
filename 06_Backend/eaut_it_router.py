import sys
from pathlib import Path
from typing import Dict, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "01_Data" / "config"

if str(CONFIG_DIR) not in sys.path:
    sys.path.insert(0, str(CONFIG_DIR))

from it_plan_generator import generate_it_plan


router = APIRouter(
    prefix="/eaut/it",
    tags=["EAUT IT"]
)


class ITRoadmapRequest(BaseModel):
    scores: Dict[str, int]
    it10: str
    it11: str
    it12: str
    weekly_hours: float = Field(
        ge=1,
        le=40
    )
    duration: Literal[4, 8, 12]


@router.post("/roadmap")
def create_it_roadmap(request: ITRoadmapRequest):
    try:
        result = generate_it_plan(
            scores=request.scores,
            it10=request.it10,
            it11=request.it11,
            it12=request.it12,
            weekly_hours=request.weekly_hours,
            duration=request.duration
        )
        return result
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc
