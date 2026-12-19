import sys
import json
import sqlite3
import hashlib
import importlib
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(r"D:\EduPath_AI")
REPORT = Path(sys.argv[1])

DB = ROOT / "08_Database/edupath_k14.sqlite3"
BACKEND = ROOT / "06_Backend"
ROUTER = BACKEND / "eaut_simple_router.py"

TEST_DB = REPORT / "REGISTRATION_TEST.sqlite3"

MAJORS = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS", "FOOD_NUTRITION",
    "BUSINESS", "MARKETING", "BANKING",
    "ACCOUNTING", "LAW", "ENGLISH",
    "HOTEL", "TOURISM", "PHARMACY", "NURSING"
]

checks = {}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def passed(name):
    checks[name] = True
    print("PASS -", name)

def snapshot(db):
    tables = db.execute("""
        SELECT name FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """).fetchall()

    result = {}

    for (name,) in tables:
        safe = '"' + name.replace('"', '""') + '"'

        rows = db.execute(
            "SELECT * FROM " + safe
        ).fetchall()

        result[name] = sorted(
            repr(tuple(row)) for row in rows
        )

    return result

db_before = sha(DB)
router_before = sha(ROUTER)

print("=" * 65)
print("FULL AUDIT 05.B.4.B.2.D.1 FIX01")
print("ISOLATED REGISTRATION INTEGRATION")
print("=" * 65)

try:
    require(
        TEST_DB.resolve() != DB.resolve(),
        "Unsafe test database path"
    )

    require(
        not TEST_DB.exists(),
        "Test database already exists"
    )

    source = sqlite3.connect(
        DB.as_uri() + "?mode=ro",
        uri=True
    )

    target = sqlite3.connect(TEST_DB)

    try:
        source.backup(target)

        require(
            target.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] == "ok",
            "Test database integrity failed"
        )

        baseline = snapshot(target)

    finally:
        target.close()
        source.close()

    passed("Isolated SQLite copy verified")

    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(BACKEND))

    module = importlib.import_module(
        "06_Backend.eaut_simple_router"
    )

    require(
        Path(module.__file__).resolve()
        == ROUTER.resolve(),
        "Unexpected router module"
    )

    require(
        hasattr(module, "DATABASE_PATH"),
        "Database path contract missing"
    )

    module.DATABASE_PATH = TEST_DB

    require(
        Path(module.DATABASE_PATH).resolve()
        == TEST_DB.resolve(),
        "Database isolation failed"
    )

    # Additional connection-level guard.
    original_connect = sqlite3.connect

    def guarded_connect(database, *args, **kwargs):

        require(
            Path(database).resolve()
            == TEST_DB.resolve(),
            "Blocked non-sandbox SQLite connection"
        )

        return original_connect(
            database, *args, **kwargs
        )

    module.sqlite3.connect = guarded_connect

    try:
        probe = module.open_db()

        try:
            actual = probe.execute(
                "PRAGMA database_list"
            ).fetchall()

            require(
                any(
                    row[1] == "main"
                    and Path(row[2]).resolve()
                    == TEST_DB.resolve()
                    for row in actual
                ),
                "Router database isolation failed"
            )

        finally:
            probe.close()

        passed("Router isolated from production SQLite")

        app = FastAPI()
        app.include_router(module.router)

        client = TestClient(app)

        endpoint = "/api/simple/students/register"

        require(
            endpoint in app.openapi()["paths"],
            "Registration endpoint missing"
        )

        passed("Registration HTTP endpoint available")

        tokens = {}
        test_ids = []

        print("\n=== REGISTER 20 MAJORS ===")

        for index, major in enumerate(MAJORS, 1):

            student_id = str(98000000 + index)

            with original_connect(TEST_DB) as db:
                exists = db.execute("""
                    SELECT 1
                    FROM simple_student_registry
                    WHERE student_id = ?
                """, (student_id,)).fetchone()

            require(
                exists is None,
                "Synthetic student ID collision"
            )

            response = client.post(
                endpoint,
                json={
                    "student_id": student_id,
                    "full_name": "Integration Test",
                    "major": major,
                    "cohort": 14,
                    "device_token": None
                }
            )

            require(
                response.status_code in (200, 201),
                f"{major}: HTTP {response.status_code}"
            )

            data = response.json()

            token = data.get("device_token")

            require(
                isinstance(token, str)
                and len(token) >= 32,
                major + ": device token missing"
            )

            with original_connect(TEST_DB) as db:
                row = db.execute("""
                    SELECT major, cohort
                    FROM simple_student_registry
                    WHERE student_id = ?
                """, (student_id,)).fetchone()

            require(
                row == (major, 14),
                major + ": SQLite record mismatch"
            )

            tokens[student_id] = token
            test_ids.append(student_id)

            passed(
                f"{index:02} {major} registration"
            )

        print("\n=== DEVICE AUTHENTICATION ===")

        student_id = test_ids[0]

        payload = {
            "student_id": student_id,
            "full_name": "Integration Test",
            "major": MAJORS[0],
            "cohort": 14,
            "device_token": tokens[student_id]
        }

        response = client.post(
            endpoint,
            json=payload
        )

        require(
            response.status_code in (200, 201),
            "Valid device token rejected"
        )

        passed("Existing student valid device accepted")

        with original_connect(TEST_DB) as db:
            before_reject = snapshot(db)

        payload["device_token"] = "X" * 48

        response = client.post(
            endpoint,
            json=payload
        )

        require(
            response.status_code == 409,
            "Invalid device token not rejected"
        )

        passed("Invalid device token rejected")

        with original_connect(TEST_DB) as db:
            require(
                snapshot(db) == before_reject,
                "Invalid token modified data"
            )

        passed("Rejected device cannot modify data")

        print("\n=== INVALID MAJOR TEST ===")

        for major in [
            "UNKNOWN", "EAUT001",
            "INVALID", "", "it"
        ]:

            response = client.post(
                endpoint,
                json={
                    "student_id": "98999999",
                    "full_name": "Integration Test",
                    "major": major,
                    "cohort": 14,
                    "device_token": None
                }
            )

            require(
                response.status_code == 422,
                "Invalid major accepted: " + repr(major)
            )

            passed("Rejected major " + repr(major))

        with original_connect(TEST_DB) as db:

            require(
                snapshot(db) == before_reject,
                "Invalid majors modified data"
            )

            db.execute("PRAGMA foreign_keys = ON")

            db.executemany("""
                DELETE FROM simple_student_registry
                WHERE student_id = ?
            """, [(sid,) for sid in test_ids])

            require(
                snapshot(db) == baseline,
                "Sandbox original data mismatch"
            )

            require(
                db.execute(
                    "PRAGMA integrity_check"
                ).fetchone()[0] == "ok",
                "Sandbox integrity failed"
            )

            require(
                not db.execute(
                    "PRAGMA foreign_key_check"
                ).fetchall(),
                "Sandbox foreign key error"
            )

        passed("Synthetic records removed")
        passed("All original sandbox records preserved")
        passed("Sandbox integrity and foreign keys verified")

    finally:
        module.sqlite3.connect = original_connect

    require(
        sha(DB) == db_before,
        "Production SQLite changed during test"
    )

    passed("Production SQLite unchanged")

    require(
        sha(ROUTER) == router_before,
        "Production Backend changed"
    )

    passed("Production Backend unchanged")

    status = "PASS"

except Exception as exc:

    status = "FAIL"
    print("\nFAIL:", str(exc))

summary = {
    "stage": "FULL_AUDIT05B4B2D1_FIX01",
    "status": status,
    "checks": checks,
    "passed": sum(checks.values()),
    "production_sqlite_unchanged":
        sha(DB) == db_before,
    "production_backend_unchanged":
        sha(ROUTER) == router_before,
    "test_database": str(TEST_DB)
}

(REPORT / "REPORT.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("\n" + "=" * 65)

print(
    f"FULL AUDIT 05.B.4.B.2.D.1 FIX01 "
    f"{status} {sum(checks.values())}/36"
)

print(
    "Production SQLite unchanged:",
    summary["production_sqlite_unchanged"]
)

print(
    "Production Backend unchanged:",
    summary["production_backend_unchanged"]
)

print("Report:", REPORT)
print("=" * 65)

sys.exit(0 if status == "PASS" else 1)
