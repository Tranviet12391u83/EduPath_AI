from __future__ import annotations

import hashlib
import secrets
import sqlite3
import time

from contextlib import closing
from pathlib import Path

from .eaut_k14_auth_core import (
    AuthIdentity,
    DATABASE_PATH,
    ROLE_TABLES,
)


SESSION_TTL_SECONDS = 30 * 60


def _connect(
    database_path: Path | None = None,
    *,
    writable: bool = False,
):
    path = Path(
        database_path
        if database_path is not None
        else DATABASE_PATH
    ).resolve()

    if not path.is_file():
        raise FileNotFoundError(
            "Authentication database not found"
        )

    mode = "rw" if writable else "ro"

    return sqlite3.connect(
        path.as_uri() + f"?mode={mode}",
        uri=True,
        timeout=5,
    )


def _token_hash(token: str) -> str:
    return hashlib.sha256(
        token.encode("ascii")
    ).hexdigest()


def _valid_token(token: object) -> bool:
    return (
        isinstance(token, str)
        and 32 <= len(token) <= 128
        and token.isascii()
    )


def initialize_session_store(
    *,
    database_path: Path | None = None,
) -> None:
    with closing(
        _connect(database_path, writable=True)
    ) as conn:

        conn.execute("PRAGMA foreign_keys = ON")

        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS auth_sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    created_at INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL,
                    revoked_at INTEGER,
                    FOREIGN KEY (user_id)
                        REFERENCES accounts(user_id)
                        ON DELETE CASCADE,
                    CHECK (expires_at > created_at)
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                    idx_auth_sessions_user
                ON auth_sessions(user_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                    idx_auth_sessions_expiry
                ON auth_sessions(expires_at)
                """
            )


def _account_is_valid(
    conn: sqlite3.Connection,
    identity: AuthIdentity,
) -> bool:

    if identity.role not in ROLE_TABLES:
        return False

    account = conn.execute(
        """
        SELECT role, is_active
        FROM accounts
        WHERE user_id = ?
        LIMIT 1
        """,
        (identity.user_id,),
    ).fetchone()

    if account is None:
        return False

    if (
        account[0] != identity.role
        or account[1] != 1
    ):
        return False

    table, column = ROLE_TABLES[identity.role]

    profile = conn.execute(
        f"""
        SELECT 1
        FROM {table}
        WHERE {column} = ?
        LIMIT 1
        """,
        (identity.user_id,),
    ).fetchone()

    return profile is not None


def issue_session(
    identity: AuthIdentity,
    *,
    database_path: Path | None = None,
    now: int | None = None,
) -> str:

    if not isinstance(identity, AuthIdentity):
        raise TypeError(
            "Authenticated identity required"
        )

    timestamp = (
        int(time.time())
        if now is None
        else int(now)
    )

    token = secrets.token_urlsafe(32)
    digest = _token_hash(token)

    with closing(
        _connect(database_path, writable=True)
    ) as conn:

        conn.execute("PRAGMA foreign_keys = ON")

        with conn:
            if not _account_is_valid(
                conn, identity
            ):
                raise ValueError(
                    "Account is not eligible for a session"
                )

            conn.execute(
                """
                INSERT INTO auth_sessions (
                    token_hash,
                    user_id,
                    created_at,
                    expires_at,
                    revoked_at
                )
                VALUES (?, ?, ?, ?, NULL)
                """,
                (
                    digest,
                    identity.user_id,
                    timestamp,
                    timestamp + SESSION_TTL_SECONDS,
                ),
            )

    return token


def get_session_identity(
    token: str,
    *,
    database_path: Path | None = None,
    now: int | None = None,
) -> AuthIdentity | None:

    if not _valid_token(token):
        return None

    timestamp = (
        int(time.time())
        if now is None
        else int(now)
    )

    digest = _token_hash(token)

    with closing(
        _connect(database_path)
    ) as conn:

        row = conn.execute(
            """
            SELECT
                sessions.user_id,
                accounts.role
            FROM auth_sessions AS sessions
            JOIN accounts
              ON accounts.user_id = sessions.user_id
            WHERE sessions.token_hash = ?
              AND sessions.revoked_at IS NULL
              AND sessions.expires_at > ?
              AND accounts.is_active = 1
            LIMIT 1
            """,
            (digest, timestamp),
        ).fetchone()

        if row is None:
            return None

        identity = AuthIdentity(
            user_id=row[0],
            role=row[1],
        )

        if not _account_is_valid(
            conn, identity
        ):
            return None

        return identity


def revoke_session(
    token: str,
    *,
    database_path: Path | None = None,
    now: int | None = None,
) -> bool:

    if not _valid_token(token):
        return False

    timestamp = (
        int(time.time())
        if now is None
        else int(now)
    )

    digest = _token_hash(token)

    with closing(
        _connect(database_path, writable=True)
    ) as conn:

        with conn:
            cursor = conn.execute(
                """
                UPDATE auth_sessions
                SET revoked_at = ?
                WHERE token_hash = ?
                  AND revoked_at IS NULL
                  AND expires_at > ?
                """,
                (
                    timestamp,
                    digest,
                    timestamp,
                ),
            )

            return cursor.rowcount == 1