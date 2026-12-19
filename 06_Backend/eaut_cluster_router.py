import sys
from pathlib import Path
from functools import lru_cache

import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ML_PATH = PROJECT_ROOT / "03_Machine_Learning"

if str(ML_PATH) not in sys.path:
    sys.path.insert(0, str(ML_PATH))

from eaut_kmeans_v1 import EAUTKMeans


router = APIRouter(
    prefix="/eaut",
    tags=["EAUT K-Means Experimental"]
)


class EAUTClusterRequest(BaseModel):
    gpa_4: float = Field(ge=0, le=4)
    credits_earned: int = Field(ge=0, le=300)
    credits_expected: int = Field(ge=1, le=300)
    failed_courses: int = Field(ge=0, le=100)
    study_hours_per_week: float = Field(ge=0, le=168)
    attendance_rate: float = Field(ge=0, le=100)


COLUMNS = [
    "gpa_4",
    "credits_earned",
    "credits_expected",
    "failed_courses",
    "study_hours_per_week",
    "attendance_rate"
]


@lru_cache(maxsize=1)
def get_demo_model():
    data = pd.DataFrame([
        [3.8, 90, 90, 0, 24, 98],
        [3.7, 88, 90, 0, 22, 96],
        [3.9, 92, 90, 0, 25, 99],
        [2.8, 70, 90, 2, 12, 82],
        [2.7, 68, 90, 2, 11, 80],
        [2.9, 72, 90, 1, 13, 84],
        [1.8, 45, 90, 5, 5, 60],
        [1.7, 43, 90, 6, 4, 58],
        [1.9, 47, 90, 4, 6, 62]
    ], columns=COLUMNS)

    model = EAUTKMeans(n_clusters=3)
    model.fit(data)
    return model


@router.post("/cluster")
def predict_eaut_cluster(request: EAUTClusterRequest):
    try:
        row = pd.DataFrame(
            [request.model_dump()],
            columns=COLUMNS
        )

        model = get_demo_model()
        cluster_id = int(model.predict(row)[0])

        return {
            "cluster_id": cluster_id,
            "n_clusters": 3,
            "model": "EAUT_KMeans_v1",
            "mode": "synthetic_demo",
            "validated_for_real_students": False,
            "message": (
                "Ket qua thu nghiem bang du lieu gia lap. "
                "Khong su dung de ket luan rui ro hoc vu."
            )
        }

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )
