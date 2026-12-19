
import sys
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ML_DIR = PROJECT_ROOT / "03_Machine_Learning"

if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from academic_service import analyze_academic_profile


router = APIRouter(
    prefix="/academic",
    tags=["Academic Intelligence"]
)


class AcademicRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_data: dict[str, float | int | str] | None = None
    cluster_data: dict[str, float | int | str] | None = None


@router.post("/analyze")
def academic_analyze(request: AcademicRequest):
    try:
        return analyze_academic_profile(
            risk_data=request.risk_data,
            cluster_data=request.cluster_data
        )
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )
