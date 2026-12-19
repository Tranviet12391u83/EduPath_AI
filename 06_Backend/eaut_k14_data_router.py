from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
)
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)

from .eaut_k14_auth_core import (
    AuthIdentity,
    DATABASE_PATH,
)
from .eaut_k14_sessions import get_session_identity
from .eaut_k14_permissions import (
    has_role,
    can_access_student,
)


def create_data_router(
    *,
    database_path: Path | None = None,
) -> APIRouter:

    router = APIRouter(
        prefix="/api/k14/data",
        tags=["K14 Protected Student Data"],
    )

    bearer = HTTPBearer(auto_error=False)

    def fail(status: int):
        headers = {"Cache-Control": "no-store"}
        if status == 401:
            headers["WWW-Authenticate"] = "Bearer"

        return HTTPException(
            status_code=status,
            detail={
                401: "Unauthorized",
                403: "Forbidden",
                404: "Not found",
            }[status],
            headers=headers,
        )

    def identity_from_session(
        credentials: (
            HTTPAuthorizationCredentials | None
        ) = Depends(bearer),
    ) -> AuthIdentity:

        if credentials is None:
            raise fail(401)

        identity = get_session_identity(
            credentials.credentials,
            database_path=database_path,
        )

        if identity is None:
            raise fail(401)

        return identity

    def connect():
        path = Path(
            database_path
            if database_path is not None
            else DATABASE_PATH
        ).resolve()

        conn = sqlite3.connect(
            path.as_uri() + "?mode=ro",
            uri=True,
            timeout=5,
        )
        conn.row_factory = sqlite3.Row
        return conn

    def student_record(student_id: str):
        with closing(connect()) as conn:
            row = conn.execute(
                """
                SELECT
                    s.student_id,
                    s.full_name,
                    s.major,
                    s.cohort,
                    p.progress_percent
                FROM students AS s
                JOIN accounts AS a
                  ON a.user_id = s.student_id
                 AND a.role = 'student'
                 AND a.is_active = 1
                LEFT JOIN student_progress AS p
                  ON p.student_id = s.student_id
                WHERE s.student_id = ?
                LIMIT 1
                """,
                (student_id,),
            ).fetchone()

            return dict(row) if row else None

    @router.get("/students/me")
    def my_student_profile(
        response: Response,
        identity: AuthIdentity = Depends(
            identity_from_session
        ),
    ):
        if not has_role(
            identity,
            "student",
            database_path=database_path,
        ):
            raise fail(403)

        if not can_access_student(
            identity,
            identity.user_id,
            database_path=database_path,
        ):
            raise fail(404)

        record = student_record(identity.user_id)

        if record is None:
            raise fail(404)

        response.headers["Cache-Control"] = "no-store"
        return record

    @router.get("/students/{student_id}")
    def get_student(
        student_id: str,
        response: Response,
        identity: AuthIdentity = Depends(
            identity_from_session
        ),
    ):
        if not can_access_student(
            identity,
            student_id,
            database_path=database_path,
        ):
            raise fail(404)

        record = student_record(student_id)

        if record is None:
            raise fail(404)

        response.headers["Cache-Control"] = "no-store"
        return record

    @router.get("/advisors/me/students")
    def assigned_students(
        response: Response,
        identity: AuthIdentity = Depends(
            identity_from_session
        ),
    ):
        if not has_role(
            identity,
            "advisor",
            database_path=database_path,
        ):
            raise fail(403)

        with closing(connect()) as conn:
            rows = conn.execute(
                """
                SELECT
                    s.student_id,
                    s.full_name,
                    s.major,
                    s.cohort,
                    p.progress_percent
                FROM advisor_student_assignments AS x
                JOIN students AS s
                  ON s.student_id = x.student_id
                JOIN accounts AS a
                  ON a.user_id = s.student_id
                 AND a.role = 'student'
                 AND a.is_active = 1
                LEFT JOIN student_progress AS p
                  ON p.student_id = s.student_id
                WHERE x.advisor_id = ?
                  AND x.is_active = 1
                ORDER BY s.cohort, s.student_id
                """,
                (identity.user_id,),
            ).fetchall()

        response.headers["Cache-Control"] = "no-store"
        return {
            "advisor_id": identity.user_id,
            "students": [dict(row) for row in rows],
        }

    @router.get(
        "/advisors/me/students/{student_id}/history"
    )
    def advisor_student_history(
        student_id: str,
        response: Response,
        identity: AuthIdentity = Depends(
            identity_from_session
        ),
    ):
        if not has_role(
            identity,
            "advisor",
            database_path=database_path,
        ):
            raise fail(403)

        if not can_access_student(
            identity,
            student_id,
            database_path=database_path,
        ):
            raise fail(404)

        if student_record(student_id) is None:
            raise fail(404)

        with closing(connect()) as conn:
            rows = conn.execute(
                """
                SELECT note_id, note, created_at
                FROM consultation_history
                WHERE advisor_id = ?
                  AND student_id = ?
                ORDER BY created_at DESC, note_id DESC
                """,
                (identity.user_id, student_id),
            ).fetchall()

        response.headers["Cache-Control"] = "no-store"

        return {
            "student_id": student_id,
            "advisor_id": identity.user_id,
            "notes": [dict(row) for row in rows],
        }

    return router


router = create_data_router()
