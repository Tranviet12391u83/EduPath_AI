import sqlite3
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
REPORT = Path(sys.argv[1])
DB = ROOT / "08_Database/edupath_k14.sqlite3"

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

before = sha(DB)

print("=" * 65)
print("FULL AUDIT 05.B.4.B.2.A - SQLITE CONSTRAINT AUDIT")
print("=" * 65)

checks = {}
result = {}

db = sqlite3.connect(
    DB.as_uri() + "?mode=ro",
    uri=True
)

db.row_factory = sqlite3.Row
db.execute("PRAGMA query_only = ON")

try:
    integrity = db.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    checks["SQLite integrity"] = integrity == "ok"

    fk_errors = db.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    checks["Foreign key integrity"] = not fk_errors

    objects = [
        dict(row) for row in db.execute("""
            SELECT type, name, tbl_name, sql
            FROM sqlite_master
            WHERE name NOT LIKE 'sqlite_%'
            ORDER BY type, name
        """)
    ]

    result["schema_objects"] = objects

    tables = [
        obj["name"] for obj in objects
        if obj["type"] == "table"
    ]

    required = [
        "simple_student_registry",
        "simple_student_progress",
        "eaut_program_catalog"
    ]

    checks["Required tables found"] = all(
        name in tables for name in required
    )

    print("\n=== CURRENT TABLE SCHEMA ===")

    for obj in objects:
        if obj["tbl_name"] in required:
            print("\nOBJECT:", obj["name"])
            print(obj["sql"])

    print("\n=== FOREIGN KEY DEPENDENCIES ===")

    dependencies = []

    for table in tables:
        quoted = '"' + table.replace('"', '""') + '"'

        rows = db.execute(
            f"PRAGMA foreign_key_list({quoted})"
        ).fetchall()

        for row in rows:
            item = dict(row)
            item["source_table"] = table
            dependencies.append(item)

            print(
                table,
                "->",
                item["table"],
                "| ON DELETE:",
                item["on_delete"]
            )

    result["foreign_keys"] = dependencies

    print("\n=== EXISTING ROW COUNTS ===")

    counts = {}

    for table in tables:
        quoted = '"' + table.replace('"', '""') + '"'

        count = db.execute(
            f"SELECT COUNT(*) FROM {quoted}"
        ).fetchone()[0]

        counts[table] = count
        print(table, ":", count)

    result["row_counts"] = counts

    print("\n=== REGISTERED MAJOR DISTRIBUTION ===")

    distribution = [
        dict(row) for row in db.execute("""
            SELECT major, COUNT(*) AS total
            FROM simple_student_registry
            GROUP BY major
            ORDER BY major
        """)
    ]

    for row in distribution:
        print(row["major"], ":", row["total"])

    result["major_distribution"] = distribution

    checks["Existing major identifiers valid"] = all(
        row["major"] in MAJORS
        for row in distribution
    )

    print("\n=== CATALOG VALIDATION ===")

    catalog = [
        dict(row) for row in db.execute("""
            SELECT code, active, ai_supported
            FROM eaut_program_catalog
            ORDER BY code
        """)
    ]

    expected = {
        f"EAUT{i:03d}" for i in range(1, 21)
    }

    checks["Catalog 20/20"] = (
        len(catalog) == 20 and
        {row["code"] for row in catalog} == expected
    )

    checks["All catalog programs active"] = all(
        row["active"] == 1 for row in catalog
    )

    for row in catalog:
        print(
            row["code"],
            "| Active:", row["active"],
            "| Legacy AI:", row["ai_supported"]
        )

    result["catalog"] = catalog

    print("\n=== DATABASE SETTINGS ===")

    for pragma in [
        "journal_mode",
        "user_version",
        "schema_version",
        "page_count",
        "foreign_keys"
    ]:
        value = db.execute(
            f"PRAGMA {pragma}"
        ).fetchone()[0]

        result[pragma] = value
        print(pragma, ":", value)

finally:
    db.close()

checks["SQLite unchanged"] = before == sha(DB)

result["checks"] = checks
result["database_written"] = False
result["sha256_before"] = before
result["sha256_after"] = sha(DB)

status = "PASS" if all(checks.values()) else "FAIL"

result["status"] = status

(REPORT / "REPORT.json").write_text(
    json.dumps(result, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n=== VERIFICATION ===")

for name, ok in checks.items():
    print("PASS" if ok else "FAIL", "-", name)

print("\n" + "=" * 65)
print(
    f"FULL AUDIT 05.B.4.B.2.A {status} "
    f"{sum(checks.values())}/{len(checks)}"
)
print("Database written: False")
print("Source modified: False")
print("SQLite unchanged:", checks["SQLite unchanged"])
print("Report:", REPORT)
print("=" * 65)
