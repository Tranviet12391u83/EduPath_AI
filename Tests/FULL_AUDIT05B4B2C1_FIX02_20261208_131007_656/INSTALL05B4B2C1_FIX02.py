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
PREVIOUS = Path(sys.argv[3])

DB = ROOT / "08_Database/edupath_k14.sqlite3"
ROUTER = ROOT / "06_Backend/eaut_simple_router.py"

CANDIDATE = PREVIOUS / "eaut_simple_router.candidate.py"
PREVIOUS_REPORT = PREVIOUS / "REPORT.json"

MAJORS = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS", "FOOD_NUTRITION",
    "BUSINESS", "MARKETING", "BANKING",
    "ACCOUNTING", "LAW", "ENGLISH",
    "HOTEL", "TOURISM", "PHARMACY", "NURSING"
]

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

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

        result[table] = {
            "rows": len(rows),
            "sha256": hashlib.sha256(
                "\n".join(encoded).encode("utf-8")
            ).hexdigest()
        }

    return result

def schema(db):
    return {
        (kind, name): sql
        for kind, name, sql in db.execute("""
            SELECT type, name, sql
            FROM sqlite_master
            WHERE name NOT LIKE 'sqlite_%'
        """)
    }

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
print("FULL AUDIT 05.B.4.B.2.C.1 - PRODUCTION MIGRATION")
print("=" * 65)

checks = {}
db = None
router_changed = False
committed = False
original_router = None

try:
    require(
        DB.is_file() and ROUTER.is_file()
        and CANDIDATE.is_file()
        and PREVIOUS_REPORT.is_file(),
        "Required files missing"
    )

    previous = json.loads(
        PREVIOUS_REPORT.read_text(encoding="utf-8-sig")
    )

    require(
        previous["status"] == "PASS"
        and len(previous["checks"]) == 13
        and all(previous["checks"].values()),
        "Sandbox acceptance missing"
    )

    checks["Sandbox acceptance verified"] = True

    for suffix in ["-wal", "-shm", "-journal"]:
        require(
            not Path(str(DB) + suffix).exists(),
            "Active SQLite sidecar: " + suffix
        )

    checks["SQLite sidecar preflight"] = True

    original_router = ROUTER.read_bytes()
    source = original_router.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")

    old_constraint = "CHECK(major IN ('IT', 'THERMAL'))"

    new_constraint = (
        "CHECK(major IN (" +
        ", ".join("'" + m + "'" for m in MAJORS) +
        "))"
    )

    old_literal = 'Literal["IT", "THERMAL"]'

    new_literal = (
        "Literal[" +
        ", ".join(json.dumps(m) for m in MAJORS) +
        "]"
    )

    require(
        source.count(old_literal) == 1
        and source.count(old_constraint) == 1,
        "Production source anchors changed"
    )

    expected = source.replace(
        old_literal, new_literal, 1
    ).replace(
        old_constraint, new_constraint, 1
    )

    candidate = CANDIDATE.read_text(
        encoding="utf-8-sig"
    )

    require(
        expected == candidate,
        "Candidate differs from current source"
    )

    ast.parse(candidate)

    checks["Backend candidate verified"] = True

    db = sqlite3.connect(
        DB,
        timeout=3,
        isolation_level=None
    )

    db.execute("PRAGMA foreign_keys = OFF")
    db.execute("BEGIN EXCLUSIVE")

    require(integrity(db), "Original SQLite invalid")

    original_data = snapshot(db)
    original_schema = schema(db)

    require(
        len(original_data) == 11,
        "Unexpected database table count"
    )

    checks["Original SQLite verified"] = True

    # Backup using a separate read connection.
    # Release the exclusive transaction first.
    db.rollback()
    db.close()
    db = None

    source_db = sqlite3.connect(
        DB.as_uri() + "?mode=ro",
        uri=True
    )

    backup_db = sqlite3.connect(
        BACKUP / DB.name
    )

    try:
        source_db.backup(backup_db)

        require(
            integrity(backup_db)
            and snapshot(backup_db) == original_data,
            "Backup data mismatch"
        )
    finally:
        backup_db.close()
        source_db.close()

    shutil.copy2(
        ROUTER,
        BACKUP / ROUTER.name
    )

    require(
        sha(ROUTER) == sha(BACKUP / ROUTER.name),
        "Backend backup mismatch"
    )

    checks["Fresh backup verified"] = True

    db = sqlite3.connect(
        DB,
        timeout=3,
        isolation_level=None
    )

    db.execute("PRAGMA foreign_keys = OFF")
    db.execute("BEGIN EXCLUSIVE")

    require(
        snapshot(db) == original_data
        and schema(db) == original_schema,
        "Database changed after backup"
    )

    checks["Backup baseline reverified"] = True

    old_sql = original_schema[
        ("table", "simple_student_registry")
    ]

    require(
        old_sql.count(old_constraint) == 1,
        "SQLite constraint anchor changed"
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

    require(count == 1, "Table anchor invalid")

    objects = db.execute("""
        SELECT sql
        FROM sqlite_master
        WHERE tbl_name = 'simple_student_registry'
        AND type IN ('index', 'trigger')
        AND sql IS NOT NULL
    """).fetchall()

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

    for (sql,) in objects:
        db.execute(sql)

    checks["Registry migration prepared"] = True

    require(
        snapshot(db) == original_data,
        "Existing records changed"
    )

    checks["All 11 table records preserved"] = True

    after_schema = schema(db)

    target = ("table", "simple_student_registry")

    require(
        set(after_schema) == set(original_schema),
        "Schema object list changed"
    )

    require(
        all(
            after_schema[key] == value
            for key, value in original_schema.items()
            if key != target
        ),
        "Unrelated schema changed"
    )

    require(
        new_constraint in after_schema[target],
        "New constraint missing"
    )

    checks["Only target schema changed"] = True

    require(
        integrity(db),
        "SQLite or foreign key integrity failed"
    )

    checks["SQLite and foreign keys verified"] = True

    # Test all 20 majors without retaining test records.
    db.execute("SAVEPOINT major_tests")

    try:
        for index, major in enumerate(MAJORS, 1):

            student_id = str(97000000 + index)

            require(
                db.execute("""
                    SELECT 1
                    FROM simple_student_registry
                    WHERE student_id = ?
                """, (student_id,)).fetchone() is None,
                "Synthetic student ID collision"
            )

            db.execute("""
                INSERT INTO simple_student_registry
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                student_id,
                "Migration Test",
                major,
                14,
                "TEST_ONLY",
                "2026-01-01",
                "2026-01-01"
            ))

            print("PASS - SQLite major:", major)

    finally:
        db.execute("ROLLBACK TO major_tests")
        db.execute("RELEASE major_tests")

    require(
        snapshot(db) == original_data,
        "Synthetic records retained"
    )

    checks["Major acceptance 20/20"] = True

    rejected = False

    db.execute("SAVEPOINT invalid_test")

    try:
        db.execute("""
            INSERT INTO simple_student_registry
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            "96999999",
            "Migration Test",
            "INVALID",
            14,
            "TEST_ONLY",
            "2026-01-01",
            "2026-01-01"
        ))
    except sqlite3.IntegrityError as exc:
        rejected = "CHECK constraint failed" in str(exc)
    finally:
        db.execute("ROLLBACK TO invalid_test")
        db.execute("RELEASE invalid_test")

    require(rejected, "Invalid major not rejected")

    checks["Invalid major rejected"] = True

    require(
        ROUTER.read_bytes() == original_router,
        "Backend changed during migration"
    )

    router_changed = True

    ROUTER.write_text(candidate, encoding="utf-8")

    require(
        ROUTER.read_text(encoding="utf-8") == candidate,
        "Backend installation failed"
    )

    ast.parse(ROUTER.read_text(encoding="utf-8"))

    checks["Backend installed"] = True

    require(
        snapshot(db) == original_data
        and integrity(db),
        "Final precommit verification failed"
    )

    db.commit()
    committed = True

    db.execute("PRAGMA foreign_keys = ON")

    require(
        integrity(db)
        and snapshot(db) == original_data,
        "Postcommit verification failed"
    )

    checks["Production migration verified"] = True

    status = "PASS"

except Exception as exc:

    status = "FAIL"

    print("\nFAIL:", str(exc))

    if db is not None and db.in_transaction:
        db.rollback()
        print("SQLite transaction rolled back")

    if router_changed and not committed:
        ROUTER.write_bytes(original_router)
        print("Backend restored")

    if committed:
        print("STOP - Postcommit review required")
        print("Do not restart Backend")
        print("Verified backup:", BACKUP)

finally:
    if db is not None:
        db.close()

summary = {
    "stage": "FULL_AUDIT05B4B2C1",
    "status": status,
    "checks": checks,
    "production_migration_applied": committed,
    "portal_modified": False,
    "runtime_verified": False,
    "backup": str(BACKUP)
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
    f"FULL AUDIT 05.B.4.B.2.C.1 {status} "
    f"{sum(checks.values())}/14"
)
print("Production migration applied:", committed)
print("Portal modified: False")
print("Runtime verified: False")
print("Backup:", BACKUP)
print("Report:", REPORT)
print("=" * 65)

sys.exit(0 if status == "PASS" else 1)
