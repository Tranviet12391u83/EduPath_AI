"""K14.5: database health only; no student data exposed."""

from fastapi import APIRouter, HTTPException
from .eaut_k14_database import inspect_database

router = APIRouter(
    prefix="/api/k14",
    tags=["K14 Database"]
)


@router.get("/health")
def k14_health():
    if not inspect_database():
        raise HTTPException(
            status_code=503,
            detail="K14 database not ready"
        )

    return {
        "status": "ready",
        "module": "K14.5",
        "database": "sqlite"
    }