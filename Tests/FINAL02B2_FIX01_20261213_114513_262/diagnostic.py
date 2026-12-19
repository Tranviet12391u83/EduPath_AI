import sqlite3
import json
import sys
import urllib.request
from pathlib import Path

db = Path(sys.argv[1])
report = Path(sys.argv[2])

advisor_id = "gv15082006"

result = {}
checks = []

def check(name, ok):
    checks.append({
        "Check": name,
        "Status": "PASS" if ok else "FAIL"
    })
    print(f"[{'PASS' if ok else 'FAIL'}] {name}")

conn = sqlite3.connect(
    db.resolve().as_uri() + "?mode=ro",
    uri=True
)

conn.row_factory = sqlite3.Row

try:
    conn.execute("PRAGMA query_only = ON")

    print("\n[1] DATABASE INTEGRITY")

    integrity = conn.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    check("SQLite integrity", integrity == "ok")

    print("\n[2] ACCOUNT STATUS")

    columns = {
        row[1] for row in conn.execute(
            "PRAGMA table_info(accounts)"
        )
    }

    required = {
        "user_id", "role",
        "is_active", "password_hash"
    }

    check(
        "Account schema valid",
        required.issubset(columns)
    )

    account = conn.execute(
        """
        SELECT
            role,
            is_active,
            CASE
                WHEN password_hash IS NULL THEN 0
                WHEN length(password_hash) = 0 THEN 0
                ELSE 1
            END AS has_password,
            CASE
                WHEN password_hash LIKE '$argon2id$%'
                THEN 1 ELSE 0
            END AS argon2id
        FROM accounts
        WHERE user_id = ?
        """,
        (advisor_id,)
    ).fetchone()

    check("Advisor account exists", account is not None)

    result["AccountExists"] = account is not None

    if account:
        check("Correct advisor role",
              account["role"] == "advisor")

        check("Account active",
              account["is_active"] == 1)

        check("Password hash configured",
              account["has_password"] == 1)

        check("Argon2id password format",
              account["argon2id"] == 1)

        result["Role"] = account["role"]
        result["Active"] = bool(account["is_active"])
        result["PasswordConfigured"] = bool(
            account["has_password"]
        )

    print("\n[3] ADVISOR PROFILE")

    tables = {
        row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table'"
        )
    }

    if "advisors" in tables:
        cols = [
            row[1] for row in conn.execute(
                "PRAGMA table_info(advisors)"
            )
        ]

        print("Advisor columns:", ", ".join(cols))

        id_col = next(
            (c for c in ("advisor_id", "user_id")
             if c in cols),
            None
        )

        if id_col:
            exists = conn.execute(
                f'SELECT COUNT(*) FROM advisors '
                f'WHERE "{id_col}" = ?',
                (advisor_id,)
            ).fetchone()[0]

            check("Advisor profile exists", exists > 0)
            result["AdvisorProfileExists"] = exists > 0
        else:
            print("[WARN] Advisor ID column unresolved")
    else:
        print("[WARN] Advisors table unavailable")

    print("\n[4] LOGIN LIMIT SCHEMA")

    limit_tables = sorted(
        name for name in tables
        if "login" in name.lower()
        or "limit" in name.lower()
    )

    for name in limit_tables:
        safe_name = name.replace('"', '""')

        cols = [
            row[1] for row in conn.execute(
                f'PRAGMA table_info("{safe_name}")'
            )
        ]

        print("Table:", name)
        print("Columns:", ", ".join(cols))

    result["LoginLimitTables"] = limit_tables

finally:
    conn.close()

print("\n[5] LIVE API CONTRACT")

try:
    with urllib.request.urlopen(
        "http://127.0.0.1:8000/openapi.json",
        timeout=10
    ) as response:
        spec = json.load(response)

    paths = spec.get("paths", {})

    for path in (
        "/api/k14/auth/login",
        "/api/k14/auth/me",
        "/api/k14/auth/logout"
    ):
        check("API available: " + path, path in paths)

except Exception as error:
    check("Backend API reachable", False)
    print("Error type:", type(error).__name__)

print("\n[6] DIAGNOSIS")

if not result.get("AccountExists"):
    diagnosis = "ACCOUNT_NOT_PROVISIONED"
elif result.get("Role") != "advisor":
    diagnosis = "INCORRECT_ACCOUNT_ROLE"
elif not result.get("Active"):
    diagnosis = "ACCOUNT_DISABLED"
elif not result.get("PasswordConfigured"):
    diagnosis = "PASSWORD_NOT_CONFIGURED"
elif result.get("AdvisorProfileExists") is False:
    diagnosis = "ADVISOR_PROFILE_MISSING"
else:
    diagnosis = "REQUIRE_HTTP_ERROR_DIAGNOSTIC"

passed = sum(
    c["Status"] == "PASS" for c in checks
)

failed = len(checks) - passed

result.update({
    "Stage": "FINAL02B2_FIX01",
    "Diagnosis": diagnosis,
    "Passed": passed,
    "Failed": failed,
    "Checks": checks,
    "PasswordExported": False,
    "PasswordHashExported": False,
    "LoginAttempted": False,
    "DatabaseWriteAttempted": False
})

(report / "REPORT.json").write_text(
    json.dumps(result, indent=2),
    encoding="utf-8"
)

print("=" * 65)
print("Diagnosis:", diagnosis)
print(f"PASS: {passed}/{len(checks)}")
print(f"FAIL: {failed}")
print("DIAGNOSTIC COMPLETED")
print("=" * 65)