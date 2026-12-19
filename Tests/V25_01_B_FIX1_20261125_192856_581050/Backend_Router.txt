from pathlib import Path
import sqlite3
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/eaut", tags=["EAUT Programs"])

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "08_Database" / "edupath_k14.sqlite3"


@router.get("/programs")
def get_eaut_programs():
    if not DB.is_file():
        raise HTTPException(status_code=503, detail="Catalog database unavailable")

    try:
        connection = sqlite3.connect(
            DB.resolve().as_uri() + "?mode=ro",
            uri=True,
            timeout=10
        )
        connection.row_factory = sqlite3.Row

        try:
            rows = connection.execute("""
                SELECT code, name_vi, program_type,
                       ai_module, ai_supported, source_year
                FROM eaut_program_catalog
                WHERE active = 1
                ORDER BY code
            """).fetchall()
        finally:
            connection.close()

        return {
            "status": "success",
            "total": len(rows),
            "programs": [dict(row) for row in rows]
        }

    except sqlite3.Error:
        raise HTTPException(
            status_code=503,
            detail="Catalog database query failed"
        )