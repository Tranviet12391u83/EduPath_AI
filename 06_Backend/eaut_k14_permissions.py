from __future__ import annotations

import re
import sqlite3

from contextlib import closing
from pathlib import Path

from .eaut_k14_auth_core import (
    AuthIdentity,
    DATABASE_PATH,
)


def _connect(database_path=None):
    path = Path(
        database_path
        if database_path is not None
        else DATABASE_PATH
    ).resolve()

    return sqlite3.connect(
        path.as_uri() + "?mode=ro",
        uri=True,
        timeout=5,
    )


def _valid_identity(conn, identity):
    if not isinstance(identity, AuthIdentity):
        return False

    if identity.role not in ("student", "advisor"):
        return False

    account = conn.execute(
        """
        SELECT role, is_active
        FROM accounts
        WHERE user_id = ?
        """,
        (identity.user_id,),
    ).fetchone()

    if account is None:
        return False

    if account[0] != identity.role or account[1] != 1:
        return False

    if identity.role == "student":
        table = "students"
        column = "student_id"
    else:
        table = "advisors"
        column = "advisor_id"

    return conn.execute(
        f"SELECT 1 FROM {table} "
        f"WHERE {column} = ? LIMIT 1",
        (identity.user_id,),
    ).fetchone() is not None


def has_role(
    identity,
    role,
    *,
    database_path=None,
):
    if role not in ("student", "advisor"):
        return False

    if not isinstance(identity, AuthIdentity):
        return False

    if identity.role != role:
        return False

    with closing(_connect(database_path)) as conn:
        return _valid_identity(conn, identity)


def can_access_student(
    identity,
    student_id,
    *,
    operation="view",
    database_path=None,
):
    """
    Requires an identity obtained from a verified
    server-side session, not from client input.

    view:
      Student may view own record.
      Assigned advisor may view the record.

    manage:
      Only actively assigned advisor is allowed.
    """

    if not isinstance(identity, AuthIdentity):
        return False

    if not isinstance(student_id, str):
        return False

    if re.fullmatch(r"[0-9]{8}", student_id) is None:
        return False

    if operation not in ("view", "manage"):
        return False

    with closing(_connect(database_path)) as conn:
        if not _valid_identity(conn, identity):
            return False

        student_exists = conn.execute(
            """
            SELECT 1
            FROM students
            WHERE student_id = ?
            LIMIT 1
            """,
            (student_id,),
        ).fetchone()

        if student_exists is None:
            return False

        if identity.role == "student":
            return (
                operation == "view"
                and identity.user_id == student_id
            )

        if identity.role == "advisor":
            assigned = conn.execute(
                """
                SELECT 1
                FROM advisor_student_assignments
                WHERE advisor_id = ?
                  AND student_id = ?
                  AND is_active = 1
                LIMIT 1
                """,
                (identity.user_id, student_id),
            ).fetchone()

            return assigned is not None

        return False
