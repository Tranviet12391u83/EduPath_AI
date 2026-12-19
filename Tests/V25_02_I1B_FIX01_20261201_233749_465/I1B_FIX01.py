import sys
import json
import sqlite3
import hashlib
import re
from pathlib import Path

VERSION = "25.02.I.1.B.FIX01"

ROOT = Path(r"D:\EduPath_AI")
DB = ROOT / "08_Database" / "edupath_k14.sqlite3"
OUTPUT = Path(sys.argv[1])

MAJORS = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS", "FOOD_NUTRITION",
    "BUSINESS", "MARKETING", "BANKING",
    "ACCOUNTING", "LAW", "ENGLISH",
    "HOTEL", "TOURISM", "PHARMACY", "NURSING"
]

CODES = [
    f"EAUT{i:03d}"
    for i in range(1, 21)
]

RESULTS = []
SCHEMA = []
COLUMN_MATCHES = []
CATALOG_ROWS = []
FOREIGN_KEYS = []
FILE_MATCHES = []
ERROR = None

def check(name, ok, detail=""):

    RESULTS.append({
        "Test": name,
        "Status": "PASS" if ok else "FAIL",
        "Detail": str(detail)
    })

    print(
        f"[{'PASS' if ok else 'FAIL'}] "
        f"{name} {detail}"
    )

def digest(path):

    if not path.is_file():
        return None

    h = hashlib.sha256()

    with path.open("rb") as stream:
        for chunk in iter(
            lambda: stream.read(1048576), b""
        ):
            h.update(chunk)

    return h.hexdigest()

def db_snapshot():

    return {
        "Database": digest(DB),
        "WAL": digest(Path(str(DB) + "-wal")),
        "Journal": digest(
            Path(str(DB) + "-journal")
        )
    }

def qi(value):

    return '"' + value.replace('"', '""') + '"'

def normalize(value):

    return str(value).strip().upper()

def catalog_column(name):

    name = name.lower()

    return any(
        token in name
        for token in [
            "major", "industry", "program",
            "nganh", "department", "faculty",
            "catalog", "code", "name", "title",
            "slug", "label"
        ]
    )

def catalog_table(name):

    name = name.lower()

    allowed = any(
        token in name
        for token in [
            "major", "industry", "program",
            "nganh", "catalog", "department",
            "faculty"
        ]
    )

    excluded = any(
        token in name
        for token in [
            "student", "user", "account",
            "profile", "advisor", "teacher",
            "progress", "history", "login"
        ]
    )

    return allowed and not excluded

def write_json(name, value):

    (OUTPUT / name).write_text(
        json.dumps(
            value,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

BEFORE = db_snapshot()

connection = None
integrity = []
quick = []

try:

    print()
    print(VERSION)
    print("SQLITE SCHEMA DIAGNOSTIC")
    print()

    check("01 Database exists", DB.is_file())

    connection = sqlite3.connect(
        DB.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=10
    )

    connection.execute("PRAGMA query_only = ON")

    check(
        "02 SQLite query-only mode",
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0] == 1
    )

    integrity = [
        r[0] for r in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    check(
        "03 Integrity check",
        integrity == ["ok"]
    )

    quick = [
        r[0] for r in connection.execute(
            "PRAGMA quick_check"
        )
    ]

    check(
        "04 Quick check",
        quick == ["ok"]
    )

    connection.execute("BEGIN")

    tables = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """
    ).fetchall()

    check(
        "05 Table inventory",
        len(tables) > 0,
        f"Tables={len(tables)}"
    )

    scanned_columns = 0

    for (table,) in tables:

        qt = qi(table)

        columns = connection.execute(
            f"PRAGMA table_info({qt})"
        ).fetchall()

        row_count = connection.execute(
            f"SELECT COUNT(*) FROM {qt}"
        ).fetchone()[0]

        SCHEMA.append({
            "Table": table,
            "RowCount": row_count,
            "Columns": [
                {
                    "Name": c[1],
                    "Type": c[2],
                    "PrimaryKey": bool(c[5])
                }
                for c in columns
            ]
        })

        print()
        print(f"TABLE: {table}")
        print(f"ROWS: {row_count}")
        print(
            "COLUMNS:",
            ", ".join(c[1] for c in columns)
        )

        foreign_keys = connection.execute(
            f"PRAGMA foreign_key_list({qt})"
        ).fetchall()

        for fk in foreign_keys:

            FOREIGN_KEYS.append({
                "Table": table,
                "FromColumn": fk[3],
                "TargetTable": fk[2],
                "TargetColumn": fk[4]
            })

        # Only export recognized catalog tokens.
        # Do not export arbitrary student values.

        for column in columns:

            name = column[1]
            qc = qi(name)

            scanned_columns += 1

            values = connection.execute(
                f"""
                SELECT DISTINCT {qc}
                FROM {qt}
                WHERE typeof({qc}) = 'text'
                """
            ).fetchall()

            normalized = {
                normalize(row[0])
                for row in values
            }

            major_matches = sorted(
                normalized.intersection(MAJORS)
            )

            code_matches = sorted(
                normalized.intersection(CODES)
            )

            embedded_codes = sorted({
                code
                for value in normalized
                for code in re.findall(
                    r"\bEAUT\d{3}\b", value
                )
                if code in CODES
            })

            if (
                major_matches
                or code_matches
                or embedded_codes
            ):

                COLUMN_MATCHES.append({
                    "Table": table,
                    "Column": name,
                    "DistinctTextCount": len(values),
                    "MajorCount": len(major_matches),
                    "CodeCount": len(code_matches),
                    "EmbeddedCodeCount": len(
                        embedded_codes
                    ),
                    "Majors": major_matches,
                    "Codes": code_matches,
                    "EmbeddedCodes": embedded_codes
                })

        # Export only recognized IDs and codes
        # from candidate catalog tables.

        if catalog_table(table):

            selected = [
                c[1] for c in columns
                if catalog_column(c[1])
            ]

            if selected:

                sql_columns = ", ".join(
                    qi(c) for c in selected
                )

                rows = connection.execute(
                    f"""
                    SELECT {sql_columns}
                    FROM {qt}
                    LIMIT 200
                    """
                ).fetchall()

                for row in rows:

                    item = {}

                    for key, value in zip(
                        selected, row
                    ):

                        token = normalize(value)

                        if (
                            token in MAJORS
                            or token in CODES
                        ):
                            item[key] = token

                    if item:

                        CATALOG_ROWS.append({
                            "Table": table,
                            "Values": item
                        })

    check(
        "06 Schema inspection completed",
        len(SCHEMA) == len(tables)
    )

    check(
        "07 Column inspection completed",
        scanned_columns == sum(
            len(t["Columns"])
            for t in SCHEMA
        ),
        f"Columns={scanned_columns}"
    )

    check(
        "08 Foreign key inspection completed",
        True,
        f"Relations={len(FOREIGN_KEYS)}"
    )

    connection.rollback()
    connection.close()
    connection = None

    # Search project catalog files.
    # Output only file paths and recognized tokens.

    scanned_files = 0
    skipped_files = 0

    for folder in [
        ROOT / "01_Data",
        ROOT / "06_Backend"
    ]:

        if not folder.is_dir():
            continue

        for path in folder.rglob("*"):

            if not path.is_file():
                continue

            if "__pycache__" in path.parts:
                continue

            if path.suffix.lower() not in {
                ".json", ".csv", ".py",
                ".yaml", ".yml", ".txt"
            }:
                continue

            if path.stat().st_size > 5_000_000:
                skipped_files += 1
                continue

            try:

                content = path.read_text(
                    encoding="utf-8-sig"
                )

            except (UnicodeError, OSError):

                skipped_files += 1
                continue

            scanned_files += 1

            found_codes = sorted(
                set(
                    re.findall(
                        r"\bEAUT\d{3}\b",
                        content.upper()
                    )
                ).intersection(CODES)
            )

            found_majors = [
                major for major in MAJORS
                if re.search(
                    r"(?<![A-Z0-9_])"
                    + re.escape(major)
                    + r"(?![A-Z0-9_])",
                    content
                )
            ]

            if len(found_codes) >= 5:

                FILE_MATCHES.append({
                    "Path": str(
                        path.relative_to(ROOT)
                    ),
                    "ProgramCodes": len(found_codes),
                    "MajorIDs": len(found_majors),
                    "Codes": found_codes,
                    "Majors": found_majors
                })

    FILE_MATCHES.sort(
        key=lambda x: (
            -x["ProgramCodes"],
            -x["MajorIDs"],
            x["Path"]
        )
    )

    check(
        "09 Project catalog file scan",
        scanned_files > 0,
        f"Files={scanned_files}"
    )

    check(
        "10 Diagnostic artifacts prepared",
        len(SCHEMA) > 0
    )

except Exception as exc:

    ERROR = str(exc)

finally:

    if connection is not None:
        connection.close()

AFTER = db_snapshot()

check(
    "11 Database SHA256 unchanged",
    BEFORE["Database"] == AFTER["Database"]
)

check(
    "12 WAL and journal unchanged",
    BEFORE["WAL"] == AFTER["WAL"]
    and BEFORE["Journal"] == AFTER["Journal"]
)

DB_CODES = sorted({
    code
    for item in COLUMN_MATCHES
    for code in item["Codes"]
})

DB_MAJORS = sorted({
    major
    for item in COLUMN_MATCHES
    for major in item["Majors"]
})

FULL_CODE_COLUMNS = [
    {
        "Table": item["Table"],
        "Column": item["Column"]
    }
    for item in COLUMN_MATCHES
    if item["CodeCount"] == 20
]

FULL_MAJOR_COLUMNS = [
    {
        "Table": item["Table"],
        "Column": item["Column"]
    }
    for item in COLUMN_MATCHES
    if item["MajorCount"] == 20
]

FULL_CATALOG_FILES = [
    item
    for item in FILE_MATCHES
    if item["ProgramCodes"] == 20
]

if FULL_CODE_COLUMNS and FULL_MAJOR_COLUMNS:

    DIAGNOSIS = (
        "FULL_CODE_AND_MAJOR_COLUMNS_FOUND"
    )

elif FULL_CODE_COLUMNS:

    DIAGNOSIS = (
        "FULL_PROGRAM_CODES_FOUND_MAJOR_MAPPING_REQUIRED"
    )

elif len(DB_CODES) == 20:

    DIAGNOSIS = (
        "PROGRAM_CODES_DISTRIBUTED_ACROSS_COLUMNS"
    )

elif FULL_CATALOG_FILES:

    DIAGNOSIS = (
        "FULL_CATALOG_FILE_CANDIDATES_FOUND"
    )

else:

    DIAGNOSIS = (
        "CATALOG_SOURCE_UNRESOLVED"
    )

PASSED = sum(
    r["Status"] == "PASS"
    for r in RESULTS
)

FAILED = sum(
    r["Status"] == "FAIL"
    for r in RESULTS
)

OK = (
    PASSED == 12
    and FAILED == 0
    and ERROR is None
)

REPORT = {
    "Version": VERSION,

    "Status": "PASS" if OK else "FAIL",

    "Pass": PASSED,
    "Fail": FAILED,
    "Skipped": 12 - len(RESULTS),
    "Total": 12,

    "DatabaseTables": len(SCHEMA),

    "DatabaseDistinctProgramCodes": len(DB_CODES),

    "DatabaseDistinctMajorIDs": len(DB_MAJORS),

    "DatabaseProgramCodes": DB_CODES,

    "DatabaseMajorIDs": DB_MAJORS,

    "FullProgramCodeColumns": FULL_CODE_COLUMNS,

    "FullMajorIDColumns": FULL_MAJOR_COLUMNS,

    "ColumnMatches": COLUMN_MATCHES,

    "ForeignKeyRelations": FOREIGN_KEYS,

    "FullCatalogFileCandidates": FULL_CATALOG_FILES,

    "Diagnosis": DIAGNOSIS,

    "DatabaseUnchanged": BEFORE == AFTER,

    "DatabaseWriteRequested": False,

    "ProductionSourceWriteRequested": False,

    "DatabaseMappingVerified": False,

    "Error": ERROR,

    "ReadyForI1BFix02": OK,

    "ReadyForI1C": False
}

write_json("REPORT.json", REPORT)
write_json("SCHEMA.json", SCHEMA)
write_json("COLUMN_MATCHES.json", COLUMN_MATCHES)
write_json("CATALOG_ROWS.json", CATALOG_ROWS)
write_json("FOREIGN_KEYS.json", FOREIGN_KEYS)
write_json("FILE_MATCHES.json", FILE_MATCHES)
write_json("TEST_RESULTS.json", RESULTS)

print()
print("========== DATABASE SCHEMA ==========")

for table in SCHEMA:

    print(
        table["Table"],
        "| Rows:", table["RowCount"],
        "| Columns:",
        ", ".join(
            c["Name"] for c in table["Columns"]
        )
    )

print()
print("========== FINAL REPORT ==========")

print(json.dumps(
    REPORT,
    ensure_ascii=True,
    indent=2
))

print()

if OK:
    print("I.1.B FIX01 DIAGNOSTIC PASS 12/12")
else:
    print("I.1.B FIX01 DIAGNOSTIC FAIL")

sys.exit(0 if OK else 1)