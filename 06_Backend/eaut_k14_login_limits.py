from __future__ import annotations

import hashlib
import ipaddress
import sqlite3
import time

from contextlib import closing
from pathlib import Path

from .eaut_k14_auth_core import DATABASE_PATH


WINDOW_SECONDS = 15 * 60
MAX_PER_ACCOUNT_IP = 5
MAX_PER_IP = 30


def _connect(
    database_path: Path | None = None,
) -> sqlite3.Connection:

    path = Path(
        database_path
        if database_path is not None
        else DATABASE_PATH
    ).resolve()

    if not path.is_file():
        raise FileNotFoundError(
            "Authentication database not found"
        )

    return sqlite3.connect(
        path.as_uri() + "?mode=rw",
        uri=True,
        timeout=10,
    )


def _keys(
    user_id: str,
    client_ip: str,
) -> tuple[str, str]:

    if not isinstance(user_id, str):
        raise TypeError("Invalid user ID")

    if not isinstance(client_ip, str):
        raise TypeError("Invalid client IP")

    user_id = user_id.strip().casefold()

    if not 1 <= len(user_id) <= 64:
        raise ValueError("Invalid user ID length")

    try:
        normalized_ip = str(
            ipaddress.ip_address(client_ip)
        )
    except ValueError:
        normalized_ip = "unknown"

    pair_data = (
        "pair\x00"
        + normalized_ip
        + "\x00"
        + user_id
    )

    ip_data = "ip\x00" + normalized_ip

    pair_key = hashlib.sha256(
        pair_data.encode("utf-8")
    ).hexdigest()

    ip_key = hashlib.sha256(
        ip_data.encode("utf-8")
    ).hexdigest()

    return pair_key, ip_key


def initialize_login_limits(
    *,
    database_path: Path | None = None,
) -> None:

    with closing(_connect(database_path)) as conn:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS
                auth_login_limits (
                    key_hash TEXT PRIMARY KEY,
                    window_start INTEGER NOT NULL,
                    attempts INTEGER NOT NULL
                        CHECK (attempts >= 0)
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                    idx_auth_login_limits_window
                ON auth_login_limits(window_start)
                """
            )


def reserve_login_attempt(
    user_id: str,
    client_ip: str,
    *,
    database_path: Path | None = None,
    now: int | None = None,
) -> int:
    """
    Reserve one login attempt atomically.

    Returns:
        0: attempt allowed
        >0: retry after this many seconds
    """

    timestamp = (
        int(time.time())
        if now is None
        else int(now)
    )

    pair_key, ip_key = _keys(
        user_id,
        client_ip,
    )

    limits = (
        (pair_key, MAX_PER_ACCOUNT_IP),
        (ip_key, MAX_PER_IP),
    )

    with closing(_connect(database_path)) as conn:
        with conn:
            conn.execute("BEGIN IMMEDIATE")

            updates = []
            blocked = []

            for key_hash, maximum in limits:
                row = conn.execute(
                    """
                    SELECT window_start, attempts
                    FROM auth_login_limits
                    WHERE key_hash = ?
                    """,
                    (key_hash,),
                ).fetchone()

                if row is None:
                    start = timestamp
                    count = 0
                else:
                    start, count = row

                    if (
                        timestamp < start
                        or timestamp - start
                            >= WINDOW_SECONDS
                    ):
                        start = timestamp
                        count = 0

                if count >= maximum:
                    remaining = max(
                        1,
                        start
                        + WINDOW_SECONDS
                        - timestamp,
                    )

                    blocked.append(remaining)

                updates.append(
                    (key_hash, start, count + 1)
                )

            if blocked:
                return max(blocked)

            for key_hash, start, count in updates:
                conn.execute(
                    """
                    INSERT INTO auth_login_limits (
                        key_hash,
                        window_start,
                        attempts
                    )
                    VALUES (?, ?, ?)
                    ON CONFLICT(key_hash)
                    DO UPDATE SET
                        window_start =
                            excluded.window_start,
                        attempts =
                            excluded.attempts
                    """,
                    (key_hash, start, count),
                )

            conn.execute(
                """
                DELETE FROM auth_login_limits
                WHERE window_start < ?
                """,
                (
                    timestamp
                    - 2 * WINDOW_SECONDS,
                ),
            )

    return 0


def reset_account_ip_limit(
    user_id: str,
    client_ip: str,
    *,
    database_path: Path | None = None,
) -> None:
    """
    Call only after successful authentication.

    Resets the account/IP pair counter.
    The global IP counter remains active.
    """

    pair_key, _ = _keys(
        user_id,
        client_ip,
    )

    with closing(_connect(database_path)) as conn:
        with conn:
            conn.execute(
                """
                DELETE FROM auth_login_limits
                WHERE key_hash = ?
                """,
                (pair_key,),
            )