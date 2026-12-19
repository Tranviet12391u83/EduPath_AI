import sqlite3
import json
import sys
from pathlib import Path

db = Path(sys.argv[1]).resolve()
report = Path(sys.argv[2])

conn = sqlite3.connect(
    db.as_uri() + "?mode=ro",
    uri=True
)

try:
    conn.execute("PRAGMA query_only = ON")

    integrity = conn.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    tables = conn.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type='table' ORDER BY name"
    ).fetchall()

    matrix = []

    for (name,) in tables:

        quoted = '"' + name.replace('"', '""') + '"'

        columns = conn.execute(
            f"PRAGMA table_info({quoted})"
        ).fetchall()

        count = conn.execute(
            f"SELECT COUNT(*) FROM {quoted}"
        ).fetchone()[0]

        matrix.append({
            "Table": name,
            "Records": count,
            "Columns": [
                {
                    "Name": col[1],
                    "Type": col[2],
                    "NotNull": bool(col[3]),
                    "PrimaryKey": bool(col[5])
                }
                for col in columns
            ]
        })

        print(
            f"{name}: {count} records, "
            f"{len(columns)} columns"
        )

    ok = integrity == [("ok",)]

    result = {
        "IntegrityOK": ok,
        "TableCount": len(tables),
        "ReadOnly": True,
        "Tables": matrix
    }

    (report / "DATABASE_SCHEMA.json").write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    print("SQLite integrity:", "PASS" if ok else "FAIL")

finally:
    conn.close()

sys.exit(0 if ok else 1)