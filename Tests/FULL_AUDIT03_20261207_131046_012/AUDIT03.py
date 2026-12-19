import sqlite3
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
REPORT = Path(sys.argv[1])

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

BASELINE = (
    ROOT / "99_Backups"
    / "V25_02_I1_STABLE_20261202_233859_090"
    / "PROJECT_SNAPSHOT"
    / "08_Database"
    / "edupath_k14.sqlite3"
)

checks = []
warnings = []

def check(name, ok, detail=""):
    status = "PASS" if ok else "FAIL"

    checks.append({
        "check": name,
        "status": status,
        "detail": detail
    })

    print(f"{status} - {name} {detail}")

def sha256(path):
    if not path.exists():
        return None

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def quote(name):
    return '"' + name.replace('"', '""') + '"'

def connect_readonly(path):
    conn = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=10
    )

    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only=ON")

    return conn

def inspect_database(conn):
    tables = conn.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """).fetchall()

    inventory = []

    for row in tables:
        name = row["name"]
        ident = quote(name)

        columns = [
            dict(r) for r in conn.execute(
                f"PRAGMA table_info({ident})"
            )
        ]

        foreign_keys = [
            dict(r) for r in conn.execute(
                f"PRAGMA foreign_key_list({ident})"
            )
        ]

        indexes = [
            dict(r) for r in conn.execute(
                f"PRAGMA index_list({ident})"
            )
        ]

        count = conn.execute(
            f"SELECT COUNT(*) FROM {ident}"
        ).fetchone()[0]

        inventory.append({
            "table": name,
            "rows": count,
            "columns": columns,
            "foreign_keys": foreign_keys,
            "indexes": indexes
        })

    return inventory

def save(name, data):
    (REPORT / name).write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

print("=" * 65)
print("FULL AUDIT 03 - SQLITE AND STORAGE INTEGRITY")
print("=" * 65)

check("Database exists", DB.is_file())

if not DB.is_file():
    sys.exit(1)

before = sha256(DB)

print("Database:", DB)
print("Size:", DB.stat().st_size)
print("SHA256:", before)

conn = connect_readonly(DB)

try:
    conn.execute("BEGIN")

    query_only = conn.execute(
        "PRAGMA query_only"
    ).fetchone()[0]

    check("Read-only connection", query_only == 1)

    integrity = [
        row[0] for row in conn.execute(
            "PRAGMA integrity_check"
        )
    ]

    check(
        "SQLite integrity",
        integrity == ["ok"],
        str(integrity)
    )

    quick = [
        row[0] for row in conn.execute(
            "PRAGMA quick_check"
        )
    ]

    check(
        "SQLite quick check",
        quick == ["ok"]
    )

    fk_errors = [
        dict(row) for row in conn.execute(
            "PRAGMA foreign_key_check"
        )
    ]

    check(
        "Foreign key integrity",
        len(fk_errors) == 0,
        f"Violations={len(fk_errors)}"
    )

    inventory = inspect_database(conn)

    check(
        "Table inventory",
        len(inventory) > 0,
        f"Tables={len(inventory)}"
    )

    print("\n=== DATABASE TABLES ===")

    for item in inventory:
        print(
            f'{item["table"]:35}'
            f' rows={item["rows"]:6}'
            f' columns={len(item["columns"]):3}'
            f' FK={len(item["foreign_keys"]):3}'
            f' indexes={len(item["indexes"]):3}'
        )

    print("\n=== DATABASE COLUMNS ===")

    for item in inventory:
        print("\nTABLE:", item["table"])

        for column in item["columns"]:
            print(
                f'  {column["name"]:30}'
                f' {column["type"]:15}'
                f' PK={column["pk"]}'
                f' NOTNULL={column["notnull"]}'
            )

    groups = {
        "account": [
            "account", "user", "auth", "session"
        ],
        "student": [
            "student", "profile"
        ],
        "advisor": [
            "advisor", "teacher"
        ],
        "major": [
            "major", "industry", "program"
        ],
        "academic": [
            "academic", "grade", "score"
        ],
        "roadmap": [
            "roadmap", "plan", "task"
        ],
        "progress": [
            "progress", "completion", "history"
        ]
    }

    storage_map = {}

    print("\n=== STORAGE RESPONSIBILITY MAP ===")

    for group, words in groups.items():
        matched = []

        for item in inventory:
            table = item["table"]

            columns = [
                col["name"]
                for col in item["columns"]
            ]

            matching_columns = [
                col for col in columns
                if any(
                    word in col.lower()
                    for word in words
                )
            ]

            if (
                any(
                    word in table.lower()
                    for word in words
                )
                or matching_columns
            ):
                matched.append({
                    "table": table,
                    "rows": item["rows"],
                    "matching_columns":
                        matching_columns
                })

        storage_map[group] = matched

        print(
            f"{group.upper():15}: "
            f"{len(matched)} candidate tables"
        )

        for item in matched:
            print("  -", item["table"])

    print("\n=== BASELINE COMPARISON ===")

    differences = []
    baseline_status = "NOT_FOUND"

    if BASELINE.is_file():
        old_conn = connect_readonly(BASELINE)

        try:
            old_conn.execute("BEGIN")
            old_inventory = inspect_database(
                old_conn
            )
        finally:
            old_conn.close()

        baseline_status = "LOADED"

        old_map = {
            item["table"]: item
            for item in old_inventory
        }

        new_map = {
            item["table"]: item
            for item in inventory
        }

        for name in sorted(
            set(old_map) | set(new_map)
        ):
            old = old_map.get(name)
            new = new_map.get(name)

            if old is None:
                differences.append({
                    "table": name,
                    "type": "TABLE_ADDED"
                })

                print("TABLE_ADDED:", name)
                continue

            if new is None:
                differences.append({
                    "table": name,
                    "type": "TABLE_MISSING"
                })

                print("TABLE_MISSING:", name)
                continue

            schema_changed = any(
                old[field] != new[field]
                for field in [
                    "columns",
                    "foreign_keys",
                    "indexes"
                ]
            )

            row_delta = (
                new["rows"] - old["rows"]
            )

            differences.append({
                "table": name,
                "type": "COMPARISON",
                "old_rows": old["rows"],
                "new_rows": new["rows"],
                "row_delta": row_delta,
                "schema_changed": schema_changed
            })

            print(
                f"{name:30}"
                f' {old["rows"]:5}'
                f' -> {new["rows"]:5}'
                f" delta={row_delta:+5}"
                f" schema_changed={schema_changed}"
            )

        schema_changes = [
            item for item in differences
            if (
                item["type"] != "COMPARISON"
                or item.get("schema_changed")
            )
        ]

        if schema_changes:
            warnings.append(
                "Database schema differs from baseline"
            )

        save(
            "BASELINE_SCHEMA.json",
            old_inventory
        )

    else:
        warnings.append(
            "Baseline database not found"
        )

    print("\n=== SQLITE JOURNAL OBSERVATION ===")

    journal_mode = conn.execute(
        "PRAGMA journal_mode"
    ).fetchone()[0]

    print("Journal mode:", journal_mode)

    sidecars = []

    for suffix in [
        "-wal", "-shm", "-journal"
    ]:
        path = Path(str(DB) + suffix)

        exists = path.exists()

        sidecars.append({
            "suffix": suffix,
            "exists": exists,
            "size": (
                path.stat().st_size
                if exists else 0
            )
        })

        print(
            suffix,
            "exists=",
            exists
        )

finally:
    conn.close()

after = sha256(DB)

print("\n=== DATABASE SAFETY ===")
print("SHA256 BEFORE:", before)
print("SHA256 AFTER :", after)

if before != after:
    warnings.append(
        "Database hash changed during audit; "
        "concurrent application activity possible"
    )

passed = sum(
    item["status"] == "PASS"
    for item in checks
)

total = len(checks)

status = (
    "FAIL" if passed != total
    else "WARN" if warnings
    else "PASS"
)

report = {
    "stage": "FULL_AUDIT03",
    "status": status,
    "passed": passed,
    "total": total,
    "checks": checks,
    "warnings": warnings,
    "tables": len(inventory),
    "columns": sum(
        len(item["columns"])
        for item in inventory
    ),
    "foreign_key_violations": len(fk_errors),
    "baseline_status": baseline_status,
    "baseline_differences": differences,
    "journal_mode": journal_mode,
    "sidecars": sidecars,
    "sqlite_before": before,
    "sqlite_after": after,
    "sqlite_hash_unchanged": before == after,
    "source_modified": False,
    "database_write_commands_sent": False,
    "student_records_exported": False,
    "browser_storage_tested": False
}

save("REPORT.json", report)
save("DATABASE_SCHEMA.json", inventory)
save("STORAGE_MAP.json", storage_map)
save("BASELINE_COMPARISON.json", differences)

save(
    "FOREIGN_KEY_ERRORS.json",
    {
        "count": len(fk_errors),
        "tables": sorted({
            item["table"]
            for item in fk_errors
        })
    }
)

for warning in warnings:
    print("WARN -", warning)

print("\n" + "=" * 65)
print(f"FULL AUDIT 03 {status} {passed}/{total}")
print("Tables:", len(inventory))
print("Columns:", report["columns"])
print("Foreign key errors:", len(fk_errors))
print("Baseline:", baseline_status)
print("SQLite hash unchanged:", before == after)
print("Database write commands: False")
print("Source modified: False")
print("Student records exported: False")
print("Report:", REPORT)
print("=" * 65)
