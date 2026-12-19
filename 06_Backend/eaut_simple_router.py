"""EduPath local prototype: self-declared student registry and advisor roadmap alerts.

Student IDs are not identity-verified. Advisor access uses existing K14 server sessions.
No K14 tables are modified. Progress is opt-in and is NOT an academic grade.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timedelta, timezone
# SIMPLIFY A1.4: accurate 30-day freshness and non-judgmental guidance
import hashlib
import hmac
from pathlib import Path
import secrets
import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator

from .eaut_k14_auth_core import DATABASE_PATH
from .eaut_k14_sessions import get_session_identity

router = APIRouter(prefix="/api/simple", tags=["Simple Student & Advisor"])
bearer = HTTPBearer(auto_error=False)


class Registration(BaseModel):
    student_id: str = Field(pattern=r"^\d{8}$")
    full_name: str = Field(min_length=2, max_length=100)
    major: Literal["IT", "MECH", "AUTO", "THERMAL", "CONTROL", "ELECTRIC", "CIVIL", "FOOD", "FOOD_BUSINESS", "FOOD_NUTRITION", "BUSINESS", "MARKETING", "BANKING", "ACCOUNTING", "LAW", "ENGLISH", "HOTEL", "TOURISM", "PHARMACY", "NURSING"]
    cohort: int = Field(ge=13, le=50)
    device_token: str | None = Field(default=None, min_length=32, max_length=256)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Họ tên phải có ít nhất 2 ký tự")
        if not any(character.isalpha() for character in value):
            raise ValueError("Họ tên phải có chữ cái, không phải mã sinh viên")
        return value


class ProgressUpdate(BaseModel):
    student_id: str = Field(pattern=r"^\d{8}$")
    device_token: str = Field(min_length=32, max_length=256)
    plan_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    total_tasks: int = Field(ge=1, le=10000)
    completed_tasks: int = Field(ge=0, le=10000)


class ProgressStop(BaseModel):
    student_id: str = Field(pattern=r"^\d{8}$")
    device_token: str = Field(min_length=32, max_length=256)


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def open_db() -> sqlite3.Connection:
    db_path = Path(DATABASE_PATH)
    if not db_path.is_file():
        raise HTTPException(status_code=503, detail="Database unavailable")
    conn = sqlite3.connect(str(db_path), timeout=5)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def ensure_schema(db: sqlite3.Connection) -> None:
    db.execute("""
        CREATE TABLE IF NOT EXISTS simple_student_registry (
            student_id TEXT PRIMARY KEY CHECK(length(student_id) = 8),
            full_name TEXT NOT NULL,
            major TEXT NOT NULL CHECK(major IN ('IT', 'MECH', 'AUTO', 'THERMAL', 'CONTROL', 'ELECTRIC', 'CIVIL', 'FOOD', 'FOOD_BUSINESS', 'FOOD_NUTRITION', 'BUSINESS', 'MARKETING', 'BANKING', 'ACCOUNTING', 'LAW', 'ENGLISH', 'HOTEL', 'TOURISM', 'PHARMACY', 'NURSING')),
            cohort INTEGER NOT NULL CHECK(cohort BETWEEN 13 AND 50),
            device_token_hash TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS simple_student_progress (
            student_id TEXT PRIMARY KEY REFERENCES
                simple_student_registry(student_id) ON DELETE CASCADE,
            plan_id TEXT NOT NULL,
            total_tasks INTEGER NOT NULL CHECK(total_tasks > 0),
            completed_tasks INTEGER NOT NULL CHECK(
                completed_tasks >= 0 AND completed_tasks <= total_tasks
            ),
            progress_percent REAL NOT NULL CHECK(
                progress_percent >= 0 AND progress_percent <= 100
            ),
            updated_at TEXT NOT NULL
        )
    """)


def verify_device(db: sqlite3.Connection, student_id: str, token: str) -> bool:
    row = db.execute(
        "SELECT device_token_hash FROM simple_student_registry WHERE student_id = ?",
        (student_id,),
    ).fetchone()
    return bool(row and hmac.compare_digest(row["device_token_hash"], token_hash(token)))


def require_advisor(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required")
    identity = get_session_identity(credentials.credentials)
    if identity is None or identity.role != "advisor":
        raise HTTPException(status_code=403, detail="Advisor access only")
    with closing(open_db()) as db:
        active = db.execute(
            "SELECT 1 FROM accounts WHERE user_id = ? AND role = 'advisor' AND is_active = 1",
            (identity.user_id,),
        ).fetchone()
    if active is None:
        raise HTTPException(status_code=403, detail="Advisor inactive")
    return identity.user_id


@router.post("/students/register")
def register_student(payload: Registration, response: Response):
    response.headers["Cache-Control"] = "no-store"
    with closing(open_db()) as db:
        with db:
            ensure_schema(db)
            row = db.execute(
                "SELECT device_token_hash FROM simple_student_registry WHERE student_id = ?",
                (payload.student_id,),
            ).fetchone()
            if row:
                if not payload.device_token or not hmac.compare_digest(
                    row["device_token_hash"], token_hash(payload.device_token)
                ):
                    raise HTTPException(
                        status_code=409,
                        detail="Mã sinh viên đã đăng ký trên thiết bị khác; cần xác minh để chuyển thiết bị.",
                    )
                db.execute(
                    """UPDATE simple_student_registry
                       SET full_name = ?, major = ?, cohort = ?, updated_at = ?
                       WHERE student_id = ?""",
                    (payload.full_name, payload.major, payload.cohort, now_utc(), payload.student_id),
                )
                return {"status": "existing", "student_id": payload.student_id, "device_token": None}
            token = secrets.token_urlsafe(32)
            stamp = now_utc()
            db.execute(
                """INSERT INTO simple_student_registry
                   (student_id, full_name, major, cohort, device_token_hash, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (payload.student_id, payload.full_name, payload.major, payload.cohort,
                 token_hash(token), stamp, stamp),
            )
            return {"status": "created", "student_id": payload.student_id, "device_token": token}


@router.post("/students/progress")
def share_progress(payload: ProgressUpdate, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if payload.completed_tasks > payload.total_tasks:
        raise HTTPException(status_code=422, detail="Completed tasks exceed total")
    with closing(open_db()) as db:
        with db:
            ensure_schema(db)
            if not verify_device(db, payload.student_id, payload.device_token):
                raise HTTPException(status_code=403, detail="Invalid student device")
            percent = round(100.0 * payload.completed_tasks / payload.total_tasks, 1)
            db.execute(
                """INSERT INTO simple_student_progress
                   (student_id, plan_id, total_tasks, completed_tasks, progress_percent, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(student_id) DO UPDATE SET
                       plan_id = excluded.plan_id,
                       total_tasks = excluded.total_tasks,
                       completed_tasks = excluded.completed_tasks,
                       progress_percent = excluded.progress_percent,
                       updated_at = excluded.updated_at""",
                (payload.student_id, payload.plan_id, payload.total_tasks,
                 payload.completed_tasks, percent, now_utc()),
            )
    return {"status": "shared", "progress_percent": percent, "source": "roadmap_tasks"}


# SIMPLIFY A4.4: device-authenticated sharing status
@router.post("/students/progress/status")
def student_progress_status(payload: ProgressStop, response: Response):
    response.headers["Cache-Control"] = "no-store"

    with closing(open_db()) as db:
        if not verify_device(
            db, payload.student_id, payload.device_token
        ):
            raise HTTPException(
                status_code=403,
                detail="Invalid student device"
            )

        row = db.execute(
            """SELECT progress_percent, updated_at
               FROM simple_student_progress
               WHERE student_id = ?""",
            (payload.student_id,),
        ).fetchone()

    return {
        "sharing": row is not None,
        "progress_percent": (
            row["progress_percent"] if row else None
        ),
        "updated_at": (
            row["updated_at"] if row else None
        ),
    }


@router.post("/students/progress/stop")
def stop_sharing(payload: ProgressStop, response: Response):
    response.headers["Cache-Control"] = "no-store"
    with closing(open_db()) as db:
        with db:
            ensure_schema(db)
            if not verify_device(db, payload.student_id, payload.device_token):
                raise HTTPException(status_code=403, detail="Invalid student device")
            db.execute(
                "DELETE FROM simple_student_progress WHERE student_id = ?",
                (payload.student_id,),
            )
    return {"status": "sharing_stopped"}


def classify(row: sqlite3.Row) -> tuple[str, str]:
    if row["progress_percent"] is None:
        return "no_data", "Chưa đủ dữ liệu"
    try:
        updated = datetime.fromisoformat(row["progress_updated_at"])
        if updated.tzinfo is None:
            return "stale", "Cần cập nhật tiến độ"
        age = datetime.now(timezone.utc) - updated.astimezone(timezone.utc)
        if age > timedelta(days=30) or age < -timedelta(minutes=5):
            return "stale", "Cần cập nhật tiến độ"
        value = float(row["progress_percent"])
        if not 0 <= value <= 100:
            return "stale", "Dữ liệu tiến độ không hợp lệ"
    except (TypeError, ValueError, OverflowError):
        return "stale", "Cần cập nhật tiến độ"
    # Without a deadline, percentage alone cannot establish lateness.
    if value < 40:
        return "high", "Gợi ý trao đổi về mục tiêu"
    if value < 60:
        return "medium", "Nên xem lại kế hoạch"
    return "normal", "Đã cập nhật tiến độ"


@router.get("/advisors/students")
def advisor_students(response: Response, advisor_id: str = Depends(require_advisor)):
    response.headers["Cache-Control"] = "no-store"
    with closing(open_db()) as db:
        with db:
            ensure_schema(db)
            rows = db.execute("""
                SELECT s.student_id, s.full_name, s.major, s.cohort, s.created_at,
                       p.plan_id, p.total_tasks, p.completed_tasks,
                       p.progress_percent, p.updated_at AS progress_updated_at
                FROM simple_student_registry s
                JOIN simple_student_progress p ON p.student_id = s.student_id
                JOIN advisor_student_assignments a
                  ON a.student_id = s.student_id
                 AND a.advisor_id = ?
                 AND a.is_active = 1
                ORDER BY s.created_at DESC, s.student_id
                LIMIT 5000
            """, (advisor_id,)).fetchall()
    students = []
    counts = {"high": 0, "medium": 0, "normal": 0, "no_data": 0, "stale": 0}
    for row in rows:
        code, label = classify(row)
        counts[code] += 1
        students.append({
            "student_id": row["student_id"],
            "full_name": row["full_name"],
            "major": row["major"],
            "cohort": row["cohort"],
            "registered_at": row["created_at"],
            "plan_id": row["plan_id"],
            "total_tasks": row["total_tasks"],
            "completed_tasks": row["completed_tasks"],
            "progress_percent": row["progress_percent"],
            "progress_updated_at": row["progress_updated_at"],
            "risk_code": code,
            "risk_label": label,
            "data_source": "roadmap_tasks" if row["progress_percent"] is not None else None,
        })
    return {
        "advisor_id": advisor_id,
        "verified_student_identity": False,
        "warning_basis": "Tiến độ nhiệm vụ trong lộ trình, không phải điểm số hay cảnh báo học vụ chính thức",
        "total": len(students),
        "counts": counts,
        "students": students,
    }