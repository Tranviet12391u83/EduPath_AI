import ast
import json
import sqlite3
import hashlib
import shutil
import sys
import re
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
REPORT = Path(sys.argv[1])
BACKUP = Path(sys.argv[2])

DB = ROOT / "08_Database/edupath_k14.sqlite3"
ROUTER = ROOT / "06_Backend/eaut_simple_router.py"
CATALOG = ROOT / "07_Frontend/js/eaut_profile_catalog_v25.js"

BACKUP_DB = BACKUP / DB.name
TEST_DB = REPORT / "TEST_MIGRATION.sqlite3"
CANDIDATE = REPORT / "eaut_simple_router.candidate.py"

MAJORS = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS", "FOOD_NUTRITION",
    "BUSINESS", "MARKETING", "BANKING",
    "ACCOUNTING", "LAW", "ENGLISH",
    "HOTEL", "TOURISM", "PHARMACY", "NURSING"
]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def quote(name):
    return '"' + name.replace('"', '""') + '"'

def snapshot(db):
    tables = [
        row[0] for row in db.execute("""
            SELECT name FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """)
    ]

    result = {}

    for table in tables:
        rows = db.execute(
            "SELECT * FROM " + quote(table)
        ).fetchall()

        encoded = sorted(
            repr(tuple(row)) for row in rows
        )

        digest = hashlib.sha256(
            "\n".join(encoded).encode("utf-8")
        ).hexdigest()

        result[table] = {
            "rows": len(rows),
            "sha256": digest
        }

    return result

def integrity(db):
    return (
        db.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"
        and not db.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()
    )

print("=" * 65)
print("FULL AUDIT 05.B.4.B.2.B - SANDBOX MIGRATION")
print("=" * 65)

checks = {}
db_before = sha(DB)
router_before = sha(ROUTER)
db = None

try:
    require(
        len(MAJORS) == 20 and len(set(MAJORS)) == 20,
        "Invalid major identifiers"
    )

    raw = CATALOG.read_text(encoding="utf-8-sig")

    match = re.search(
        r"const DATA\s*=\s*(\[.*?\]);",
        raw,
        re.S
    )

    require(match is not None, "Catalog not found")

    catalog = json.loads(match.group(1))

    require(
        {m["id"] for m in catalog} == set(MAJORS),
        "Catalog major mismatch"
    )

    checks["Catalog identifiers verified"] = True

    # Create a consistent SQLite backup.
    source = sqlite3.connect(
        DB.as_uri() + "?mode=ro",
        uri=True
    )

    backup_conn = sqlite3.connect(BACKUP_DB)

    try:
        source.backup(backup_conn)

        require(
            integrity(backup_conn),
            "Backup integrity failed"
        )

        original_data = snapshot(backup_conn)

        require(
            snapshot(source) == original_data,
            "Backup data mismatch"
        )

    finally:
        backup_conn.close()
        source.close()

    shutil.copy2(
        ROUTER,
        BACKUP / ROUTER.name
    )

    require(
        sha(BACKUP / ROUTER.name) == router_before,
        "Router backup mismatch"
    )

    checks["Backup verified"] = True

    shutil.copy2(BACKUP_DB, TEST_DB)

    db = sqlite3.connect(TEST_DB)

    require(integrity(db), "Test database invalid")

    checks["Test database integrity"] = True

    old_sql = db.execute("""
        SELECT sql FROM sqlite_master
        WHERE type = 'table'
        AND name = 'simple_student_registry'
    """).fetchone()[0]

    old_constraint = "CHECK(major IN ('IT', 'THERMAL'))"

    require(
        old_sql.count(old_constraint) == 1,
        "Original constraint not unique"
    )

    sql_values = ", ".join(
        "'" + m + "'" for m in MAJORS
    )

    new_constraint = (
        "CHECK(major IN (" + sql_values + "))"
    )

    new_sql = old_sql.replace(
        old_constraint,
        new_constraint,
        1
    )

    new_sql, count = re.subn(
        r"^CREATE TABLE\s+simple_student_registry\b",
        "CREATE TABLE simple_student_registry_new",
        new_sql,
        count=1,
        flags=re.I
    )

    require(count == 1, "Table anchor not found")

    # Preserve indexes and triggers.
    objects = db.execute("""
        SELECT type, name, sql
        FROM sqlite_master
        WHERE tbl_name = 'simple_student_registry'
        AND type IN ('index', 'trigger')
        AND sql IS NOT NULL
    """).fetchall()

    db.execute("PRAGMA foreign_keys = OFF")

    try:
        db.execute("BEGIN IMMEDIATE")

        db.execute(new_sql)

        db.execute("""
            INSERT INTO simple_student_registry_new
            SELECT * FROM simple_student_registry
        """)

        db.execute(
            "DROP TABLE simple_student_registry"
        )

        db.execute("""
            ALTER TABLE simple_student_registry_new
            RENAME TO simple_student_registry
        """)

        for object_type, name, sql in objects:
            db.execute(sql)

        require(
            snapshot(db) == original_data,
            "Existing records changed"
        )

        require(
            integrity(db),
            "Migration integrity failed"
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.execute("PRAGMA foreign_keys = ON")

    checks["Sandbox migration completed"] = True
    checks["All original records preserved"] = True
    checks["Foreign key integrity preserved"] = integrity(db)

    print("\n=== ORIGINAL TABLE DATA VERIFICATION ===")

    after_data = snapshot(db)

    for name, item in original_data.items():
        require(
            item == after_data[name],
            "Data changed: " + name
        )

        print(
            "PASS -",
            name,
            "| Rows:",
            item["rows"]
        )

    # Prepare backend candidate without installing it.
    router = ROUTER.read_text(encoding="utf-8-sig")

    old_literal = 'Literal["IT", "THERMAL"]'

    new_literal = (
        "Literal[" +
        ", ".join(json.dumps(m) for m in MAJORS) +
        "]"
    )

    require(
        router.count(old_literal) == 1,
        "Registration type anchor not unique"
    )

    require(
        router.count(old_constraint) == 1,
        "Router schema anchor not unique"
    )

    candidate = router.replace(
        old_literal, new_literal, 1
    ).replace(
        old_constraint, new_constraint, 1
    )

    ast.parse(candidate)

    CANDIDATE.write_text(
        candidate,
        encoding="utf-8"
    )

    checks["Backend candidate syntax valid"] = True

    # Execute only the Registration model in isolation.
    tree = ast.parse(candidate)

    registration = [
        node for node in tree.body
        if isinstance(node, ast.ClassDef)
        and node.name == "Registration"
    ]

    require(
        len(registration) == 1,
        "Registration model missing"
    )

    from typing import Literal
    from pydantic import BaseModel, Field, field_validator

    namespace = {
        "Literal": Literal,
        "BaseModel": BaseModel,
        "Field": Field,
        "field_validator": field_validator,
        "__name__": "__sandbox__"
    }

    model_tree = ast.Module(
        body=registration,
        type_ignores=[]
    )

    exec(
        compile(model_tree, "<registration>", "exec"),
        namespace
    )

    Registration = namespace["Registration"]

    print("\n=== REGISTRATION MODEL AND SQLITE TEST ===")

    tested = 0

    # All synthetic registrations are rolled back.
    db.execute("BEGIN")

    try:
        for index, major in enumerate(MAJORS, 1):

            student_id = str(99000000 + index)

            payload = Registration(
                student_id=student_id,
                full_name="Sandbox Test",
                major=major,
                cohort=14
            )

            db.execute("""
                INSERT INTO simple_student_registry
                (
                    student_id, full_name, major,
                    cohort, device_token_hash,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                payload.student_id,
                payload.full_name,
                payload.major,
                payload.cohort,
                "SANDBOX_ONLY",
                "2026-01-01T00:00:00+00:00",
                "2026-01-01T00:00:00+00:00"
            ))

            tested += 1

            print(
                f"PASS - {index:02} {major:18}"
                " | Model + SQLite"
            )

    finally:
        db.rollback()

    checks["Valid majors accepted 20/20"] = tested == 20

    print("\n=== INVALID MAJOR REJECTION ===")

    invalid_values = [
        "UNKNOWN",
        "EAUT001",
        "INVALID",
        "",
        "it"
    ]

    rejected = 0

    for index, value in enumerate(invalid_values, 1):

        model_rejected = False
        sqlite_rejected = False

        try:
            Registration(
                student_id="99999999",
                full_name="Sandbox Test",
                major=value,
                cohort=14
            )
        except ValueError:
            model_rejected = True

        db.execute("SAVEPOINT invalid_major")

        try:
            db.execute("""
                INSERT INTO simple_student_registry
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                str(98000000 + index),
                "Sandbox Test",
                value,
                14,
                "SANDBOX_ONLY",
                "2026-01-01",
                "2026-01-01"
            ))

        except sqlite3.IntegrityError:
            sqlite_rejected = True

        finally:
            db.execute(
                "ROLLBACK TO invalid_major"
            )
            db.execute(
                "RELEASE invalid_major"
            )

        require(
            model_rejected and sqlite_rejected,
            "Invalid major accepted: " + repr(value)
        )

        rejected += 1

        print("PASS - Rejected:", repr(value))

    checks["Invalid majors rejected 5/5"] = rejected == 5

    require(
        snapshot(db) == original_data,
        "Synthetic records were retained"
    )

    checks["Synthetic records removed"] = True

    require(
        integrity(db),
        "Final test database integrity failed"
    )

    checks["Final sandbox integrity"] = True

    checks["Production SQLite unchanged"] = (
        sha(DB) == db_before
    )

    checks["Production Backend unchanged"] = (
        sha(ROUTER) == router_before
    )

    status = "PASS" if all(checks.values()) else "FAIL"

except Exception as exc:

    status = "FAIL"
    print("\nFAIL:", str(exc))

finally:

    if db is not None:
        db.close()

summary = {
    "stage": "FULL_AUDIT05B4B2B",
    "status": status,
    "checks": checks,
    "production_sqlite_unchanged": sha(DB) == db_before,
    "production_backend_unchanged": sha(ROUTER) == router_before,
    "production_migration_applied": False,
    "runtime_verified": False,
    "backup": str(BACKUP),
    "test_database": str(TEST_DB),
    "backend_candidate": str(CANDIDATE)
}

(REPORT / "REPORT.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("\n=== VERIFICATION ===")

for name, ok in checks.items():
    print("PASS" if ok else "FAIL", "-", name)

print("\n" + "=" * 65)
print(
    f"FULL AUDIT 05.B.4.B.2.B {status} "
    f"{sum(checks.values())}/13"
)
print(
    "Production SQLite unchanged:",
    summary["production_sqlite_unchanged"]
)
print(
    "Production Backend unchanged:",
    summary["production_backend_unchanged"]
)
print("Production migration applied: False")
print("Runtime verified: False")
print("Backup:", BACKUP)
print("Report:", REPORT)
print("=" * 65)

sys.exit(0 if status == "PASS" else 1)
