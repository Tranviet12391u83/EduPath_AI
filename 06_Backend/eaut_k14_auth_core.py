from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from contextlib import closing
import sqlite3

from argon2 import PasswordHasher
from argon2.low_level import Type
from argon2.exceptions import (
    VerificationError,
    VerifyMismatchError,
)


DATABASE_PATH = (
    Path(__file__).resolve().parent.parent
    / "08_Database"
    / "edupath_k14.sqlite3"
)

PASSWORD_HASHER = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16,
    type=Type.ID,
)

ROLE_TABLES = {
    "student": ("students", "student_id"),
    "advisor": ("advisors", "advisor_id"),
}


@dataclass(frozen=True)
class AuthIdentity:
    user_id: str
    role: str


def hash_password(password: str) -> str:
    if not isinstance(password, str):
        raise TypeError("Password must be a string")

    if (
        len(password) < 12
        or len(password.encode("utf-8")) > 256
    ):
        raise ValueError(
            "Password must contain at least 12 characters "
            "and at most 256 UTF-8 bytes"
        )

    return PASSWORD_HASHER.hash(password)


def verify_password(
    password: str,
    stored_hash: str,
) -> bool:

    if not isinstance(password, str):
        return False

    if not isinstance(stored_hash, str):
        return False

    if len(password.encode("utf-8")) > 256:
        return False

    if not stored_hash.startswith("$argon2id$"):
        return False

    try:
        return bool(
            PASSWORD_HASHER.verify(
                stored_hash,
                password,
            )
        )
    except (
        VerifyMismatchError,
        VerificationError,
        ValueError,
    ):
        return False


def authenticate_account(
    user_id: str,
    password: str,
    *,
    database_path: Path | None = None,
) -> AuthIdentity | None:

    if not isinstance(user_id, str):
        return None

    if not isinstance(password, str):
        return None

    user_id = user_id.strip()

    if not (1 <= len(user_id) <= 64):
        return None

    if len(password.encode("utf-8")) > 256:
        return None

    path = (
        Path(database_path)
        if database_path is not None
        else DATABASE_PATH
    )

    database_uri = (
        path.resolve().as_uri() + "?mode=ro"
    )

    with closing(
        sqlite3.connect(
            database_uri,
            uri=True,
            timeout=5,
        )
    ) as connection:

        connection.row_factory = sqlite3.Row

        account = connection.execute(
            """
            SELECT
                user_id,
                role,
                password_hash,
                is_active
            FROM accounts
            WHERE user_id = ?
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()

        if account is None:
            return None

        role = account["role"]

        if role not in ROLE_TABLES:
            return None

        if account["is_active"] != 1:
            return None

        if not verify_password(
            password,
            account["password_hash"],
        ):
            return None

        table, id_column = ROLE_TABLES[role]

        profile = connection.execute(
            f"""
            SELECT 1
            FROM {table}
            WHERE {id_column} = ?
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()

        if profile is None:
            return None

        return AuthIdentity(
            user_id=account["user_id"],
            role=role,
        )