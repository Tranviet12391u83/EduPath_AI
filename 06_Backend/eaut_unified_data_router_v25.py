from functools import lru_cache
from fastapi import APIRouter, HTTPException

from eaut_unified_data_v25 import (
    UnifiedDataRepository,
    RepositoryError
)

router = APIRouter(
    prefix="/api/eaut/v25",
    tags=["EduPath V25 Unified Data"]
)


@lru_cache(maxsize=1)
def repository():
    return UnifiedDataRepository()


def get_repository():

    try:
        return repository()

    except RepositoryError as exc:

        raise HTTPException(
            status_code=503,
            detail="Unified data repository unavailable"
        ) from exc


def lookup(method, identifier):

    repo = get_repository()

    try:
        return getattr(repo, method)(identifier)

    except ValueError as exc:

        raise HTTPException(
            status_code=404,
            detail="Unknown major identifier"
        ) from exc


@router.get("/status")
def get_status():
    return get_repository().get_status()


@router.get("/majors")
def get_majors():

    rows = get_repository().get_majors()

    return {
        "status": "success",
        "total": len(rows),
        "majors": rows
    }


@router.get("/majors/{identifier}")
def get_major(identifier: str):

    return {
        "status": "success",
        "major": lookup("get_major", identifier)
    }


@router.get("/majors/{identifier}/skills")
def get_skills(identifier: str):

    rows = lookup("get_skills", identifier)

    return {
        "status": "success",
        "total": len(rows),
        "skills": rows
    }


@router.get("/majors/{identifier}/careers")
def get_careers(identifier: str):

    rows = lookup(
        "get_career_options", identifier
    )

    return {
        "status": "success",
        "total": len(rows),
        "career_coverage": (
            "LEGACY_SOURCE_VERIFIED"
            if rows else "PENDING_SOURCE"
        ),
        "career_options": rows
    }


@router.get("/majors/{identifier}/bundle")
def get_bundle(identifier: str):

    return {
        "status": "success",
        **lookup("get_major_bundle", identifier)
    }
