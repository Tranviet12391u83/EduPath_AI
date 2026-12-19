
import sys
from pathlib import Path
from typing import Dict, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "01_Data" / "config"

if str(CONFIG_DIR) not in sys.path:
    sys.path.insert(0, str(CONFIG_DIR))

from thermal_plan_generator import generate_thermal_plan


router = APIRouter(
    prefix="/eaut/thermal",
    tags=["EAUT - Thermal Roadmap"]
)


class ThermalRoadmapRequest(BaseModel):
    scores: Dict[str, int]

    t10: str
    t11: str
    t12: str

    weekly_hours: float = Field(
        ge=1,
        le=40,
        description="Weekly self-study hours"
    )

    duration: Literal[4, 8, 12]


@router.post("/roadmap")
def create_thermal_roadmap(
    request: ThermalRoadmapRequest
):
    try:
        result = generate_thermal_plan(
            scores=request.scores,
            t10=request.t10,
            t11=request.t11,
            t12=request.t12,
            weekly_hours=request.weekly_hours,
            duration=request.duration
        )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc
