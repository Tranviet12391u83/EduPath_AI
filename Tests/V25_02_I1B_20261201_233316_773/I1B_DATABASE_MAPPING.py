import sys
import json
import sqlite3
import hashlib
import urllib.request
from pathlib import Path

VERSION = "25.02.I.1.B"

ROOT = Path(r"D:\EduPath_AI")
DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

OUTPUT = Path(sys.argv[1])

EXPECTED = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS", "FOOD_NUTRITION",
    "BUSINESS", "MARKETING", "BANKING",
    "ACCOUNTING", "LAW", "ENGLISH",
    "HOTEL", "TOURISM", "PHARMACY", "NURSING"
]

MAPPING = {
    major: f"EAUT{i:03d}"
    for i, major in enumerate(EXPECTED, 1)
}

RESULTS = []
ERROR = None

DB_SCHEMA = []
DB_CANDIDATES = []
API_CANDIDATES = []

DB_MATRIX = []
API_MATRIX = []

DB_SELECTED = None
API_SELECTED = None

DB_BEFORE = None
SOURCE_BEFORE = None

def check(name, ok, detail=""):
    RESULTS.append({
        "No": len(RESULTS) + 1,
        "Test": name,
        "Status": "PASS" if ok else "FAIL",
        "Detail": str(detail)
    })

    print(
        f"[{'PASS' if ok else 'FAIL'}] "
        f"{name} {detail}",
        flush=True
    )

def sha256(path):
    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for chunk in iter(
            lambda: stream.read(1024 * 1024), b""
        ):
            digest.update(chunk)

    return digest.hexdigest()

def database_snapshot():
    paths = [
        DB,
        Path(str(DB) + "-wal"),
        Path(str(DB) + "-shm"),
        Path(str(DB) + "-journal")
    ]

    return {
        p.name: sha256(p) if p.is_file() else None
        for p in paths
    }

def source_snapshot():
    files = []

    for folder in [
        ROOT / "06_Backend",
        ROOT / "07_Frontend"
    ]:
        for path in folder.rglob("*"):
            if not path.is_file():
                continue

            if "__pycache__" in path.parts:
                continue

            if path.suffix.lower() not in {
                ".py", ".js", ".css",
                ".html", ".json"
            }:
                continue

            files.append(path)

    launcher = ROOT / "Start_EduPath_AI_EAUT.bat"

    if launcher.is_file():
        files.append(launcher)

    return {
        str(p.relative_to(ROOT)): sha256(p)
        for p in sorted(set(files))
    }

def quote_identifier(value):
    return '"' + value.replace('"', '""') + '"'

def exact_set(values, expected):
    return (
        len(values) == len(expected)
        and len(set(values)) == len(expected)
        and set(values) == set(expected)
    )

def valid_mapping(mapping):
    return (
        set(mapping) == set(MAPPING)
        and all(
            mapping[k] == MAPPING[k]
            for k in MAPPING
        )
    )

def inspect_database(connection):

    tables = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """
    ).fetchall()

    candidates = []

    for (table,) in tables:

        quoted_table = quote_identifier(table)

        columns = connection.execute(
            f"PRAGMA table_info({quoted_table})"
        ).fetchall()

        names = [row[1] for row in columns]

        DB_SCHEMA.append({
            "Table": table,
            "Columns": names
        })

        major_columns = []
        code_columns = []

        for column in names:

            quoted_column = quote_identifier(column)

            values = connection.execute(
                f"""
                SELECT DISTINCT {quoted_column}
                FROM {quoted_table}
                WHERE {quoted_column} IS NOT NULL
                LIMIT 1001
                """
            ).fetchall()

            values = [
                row[0]
                for row in values
                if isinstance(row[0], str)
            ]

            if set(EXPECTED).issubset(set(values)):
                major_columns.append(column)

            if set(MAPPING.values()).issubset(set(values)):
                code_columns.append(column)

        for major_col in major_columns:
            for code_col in code_columns:

                m = quote_identifier(major_col)
                c = quote_identifier(code_col)

                rows = connection.execute(
                    f"""
                    SELECT DISTINCT {m}, {c}
                    FROM {quoted_table}
                    WHERE {m} IS NOT NULL
                      AND {c} IS NOT NULL
                    LIMIT 1001
                    """
                ).fetchall()

                mapping = {}
                conflicts = []

                for major, code in rows:

                    if major not in MAPPING:
                        continue

                    if (
                        major in mapping
                        and mapping[major] != code
                    ):
                        conflicts.append(major)

                    mapping[major] = code

                candidates.append({
                    "Table": table,
                    "MajorColumn": major_col,
                    "CodeColumn": code_col,
                    "Mapping": mapping,
                    "Conflicts": conflicts,
                    "ExactMapping": (
                        not conflicts
                        and valid_mapping(mapping)
                    )
                })

    return candidates

def find_arrays(value, path="$", depth=0):

    if depth > 8:
        return []

    if isinstance(value, list):
        return [(path, value)]

    if isinstance(value, dict):
        output = []

        for key, item in value.items():
            output.extend(
                find_arrays(
                    item,
                    f"{path}.{key}",
                    depth + 1
                )
            )

        return output

    return []

def flatten(value, path="", depth=0):

    if depth > 8:
        return {}

    if isinstance(value, dict):

        output = {}

        for key, item in value.items():
            field = f"{path}.{key}" if path else key

            output.update(
                flatten(item, field, depth + 1)
            )

        return output

    if isinstance(value, list):
        return {}

    return {path or "$value": value}

def inspect_api(payload):

    candidates = []

    for path, items in find_arrays(payload):

        if len(items) != 20:
            continue

        rows = [flatten(item) for item in items]

        fields = sorted({
            field
            for row in rows
            for field in row
        })

        major_fields = []
        code_fields = []

        for field in fields:

            values = [
                row.get(field)
                for row in rows
            ]

            if exact_set(values, EXPECTED):
                major_fields.append(field)

            if exact_set(values, list(MAPPING.values())):
                code_fields.append(field)

        for major_field in major_fields:

            for code_field in code_fields:

                mapping = {
                    row[major_field]: row[code_field]
                    for row in rows
                }

                candidates.append({
                    "ArrayPath": path,
                    "MajorField": major_field,
                    "CodeField": code_field,
                    "Mapping": mapping,
                    "ExactMapping": valid_mapping(mapping)
                })

    return candidates

def get_catalog():

    url = (
        "http://127.0.0.1:5501"
        "/api/eaut/v25/roadmap/majors"
    )

    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "Cache-Control": "no-cache"
        },
        method="GET"
    )

    with urllib.request.urlopen(
        request,
        timeout=30
    ) as response:

        return json.loads(
            response.read().decode("utf-8")
        )

connection = None

try:

    # A. ENVIRONMENT - 5

    check(
        "01 Project root",
        ROOT.is_dir()
    )

    check(
        "02 Python environment",
        sys.version_info >= (3, 10),
        sys.version.split()[0]
    )

    check(
        "03 SQLite database exists",
        DB.is_file()
    )

    check(
        "04 Expected major catalog",
        len(EXPECTED) == 20
        and len(set(EXPECTED)) == 20
    )

    check(
        "05 Expected program codes",
        len(set(MAPPING.values())) == 20
    )

    DB_BEFORE = database_snapshot()
    SOURCE_BEFORE = source_snapshot()

    # B. SQLITE INTEGRITY - 5

    uri = DB.resolve().as_uri() + "?mode=ro"

    connection = sqlite3.connect(
        uri,
        uri=True,
        timeout=10
    )

    connection.execute("PRAGMA query_only = ON")

    read_only = connection.execute(
        "PRAGMA query_only"
    ).fetchone()[0] == 1

    check(
        "06 SQLite read-only connection",
        read_only
    )

    integrity = [
        row[0]
        for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    check(
        "07 SQLite integrity",
        integrity == ["ok"],
        integrity
    )

    quick = [
        row[0]
        for row in connection.execute(
            "PRAGMA quick_check"
        )
    ]

    check(
        "08 SQLite quick check",
        quick == ["ok"],
        quick
    )

    connection.execute("BEGIN")

    DB_CANDIDATES = inspect_database(connection)

    connection.rollback()

    check(
        "09 Database schema discovered",
        len(DB_SCHEMA) > 0,
        f"Tables={len(DB_SCHEMA)}"
    )

    exact_db = [
        item
        for item in DB_CANDIDATES
        if item["ExactMapping"]
    ]

    if exact_db:
        DB_SELECTED = exact_db[0]

    check(
        "10 Database catalog mapping found",
        DB_SELECTED is not None,
        (
            DB_SELECTED["Table"]
            if DB_SELECTED else "UNRESOLVED"
        )
    )

    connection.close()
    connection = None

    # C. DATABASE MAPPING - 20

    for major in EXPECTED:

        expected = MAPPING[major]

        actual = (
            DB_SELECTED["Mapping"].get(major)
            if DB_SELECTED else None
        )

        ok = actual == expected

        DB_MATRIX.append({
            "Major": major,
            "ExpectedCode": expected,
            "DatabaseCode": actual,
            "Status": "PASS" if ok else "FAIL"
        })

        check(
            f"Database {major}",
            ok,
            f"{actual} / {expected}"
        )

    # D. BACKEND MAPPING - 20

    try:
        api_payload = get_catalog()

        API_CANDIDATES = inspect_api(api_payload)

        exact_api = [
            item
            for item in API_CANDIDATES
            if item["ExactMapping"]
        ]

        if exact_api:
            API_SELECTED = exact_api[0]

        (OUTPUT / "API_CATALOG.json").write_text(
            json.dumps(
                api_payload,
                ensure_ascii=False,
                indent=2
            ),
            encoding="utf-8"
        )

    except Exception as exc:
        ERROR = f"API: {exc}"

    for major in EXPECTED:

        expected = MAPPING[major]

        actual = (
            API_SELECTED["Mapping"].get(major)
            if API_SELECTED else None
        )

        ok = actual == expected

        API_MATRIX.append({
            "Major": major,
            "ExpectedCode": expected,
            "BackendCode": actual,
            "Status": "PASS" if ok else "FAIL"
        })

        check(
            f"Backend {major}",
            ok,
            f"{actual} / {expected}"
        )

    # E. DATA PROTECTION - 5

    DB_AFTER = database_snapshot()
    SOURCE_AFTER = source_snapshot()

    check(
        "51 Database SHA256 unchanged",
        DB_BEFORE[DB.name] == DB_AFTER[DB.name]
    )

    check(
        "52 SQLite WAL and journal unchanged",
        all(
            DB_BEFORE[name] == DB_AFTER[name]
            for name in DB_BEFORE
            if not name.endswith("-shm")
        )
    )

    check(
        "53 Backend source unchanged",
        {
            k: v for k, v in SOURCE_BEFORE.items()
            if k.startswith("06_Backend")
        } == {
            k: v for k, v in SOURCE_AFTER.items()
            if k.startswith("06_Backend")
        }
    )

    check(
        "54 Frontend source unchanged",
        {
            k: v for k, v in SOURCE_BEFORE.items()
            if k.startswith("07_Frontend")
        } == {
            k: v for k, v in SOURCE_AFTER.items()
            if k.startswith("07_Frontend")
        }
    )

    check(
        "55 Launcher unchanged",
        SOURCE_BEFORE.get(
            "Start_EduPath_AI_EAUT.bat"
        ) is not None
        and SOURCE_BEFORE.get(
            "Start_EduPath_AI_EAUT.bat"
        ) == SOURCE_AFTER.get(
            "Start_EduPath_AI_EAUT.bat"
        )
    )

except Exception as exc:
    ERROR = str(exc)

finally:
    if connection is not None:
        connection.close()

PASSED = sum(
    item["Status"] == "PASS"
    for item in RESULTS
)

FAILED = sum(
    item["Status"] == "FAIL"
    for item in RESULTS
)

FINAL_OK = (
    PASSED == 55
    and FAILED == 0
    and len(RESULTS) == 55
    and ERROR is None
)

REPORT = {
    "Version": VERSION,
    "Status": "PASS" if FINAL_OK else "FAIL",
    "Pass": PASSED,
    "Warn": 0,
    "Fail": FAILED,
    "Skipped": 55 - len(RESULTS),
    "Total": 55,

    "DatabaseTables": len(DB_SCHEMA),

    "DatabaseCatalogTable": (
        DB_SELECTED["Table"]
        if DB_SELECTED else None
    ),

    "DatabaseMajorColumn": (
        DB_SELECTED["MajorColumn"]
        if DB_SELECTED else None
    ),

    "DatabaseProgramCodeColumn": (
        DB_SELECTED["CodeColumn"]
        if DB_SELECTED else None
    ),

    "DatabaseMappingPassed": sum(
        x["Status"] == "PASS"
        for x in DB_MATRIX
    ),

    "BackendMappingPassed": sum(
        x["Status"] == "PASS"
        for x in API_MATRIX
    ),

    "BackendMajorField": (
        API_SELECTED["MajorField"]
        if API_SELECTED else None
    ),

    "BackendProgramCodeField": (
        API_SELECTED["CodeField"]
        if API_SELECTED else None
    ),

    "DatabaseCandidates": len(DB_CANDIDATES),
    "BackendCandidates": len(API_CANDIDATES),

    "DatabaseUnchanged": (
        DB_BEFORE is not None
        and DB_BEFORE[DB.name] == sha256(DB)
    ),

    "SourceUnchanged": (
        SOURCE_BEFORE is not None
        and SOURCE_BEFORE == source_snapshot()
    ),

    "DatabaseWriteRequested": False,
    "ProductionSourceWriteRequested": False,
    "BrowserStorageAccessed": False,

    "Error": ERROR,
    "Output": str(OUTPUT),
    "ReadyForI1C": FINAL_OK
}

ARTIFACTS = {
    "REPORT.json": REPORT,
    "TEST_RESULTS.json": RESULTS,
    "DATABASE_SCHEMA.json": DB_SCHEMA,
    "DATABASE_CANDIDATES.json": DB_CANDIDATES,
    "BACKEND_CANDIDATES.json": API_CANDIDATES,
    "DATABASE_MATRIX.json": DB_MATRIX,
    "BACKEND_MATRIX.json": API_MATRIX
}

for name, content in ARTIFACTS.items():

    (OUTPUT / name).write_text(
        json.dumps(
            content,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

print()
print(json.dumps(
    REPORT,
    ensure_ascii=True,
    indent=2
))

print()

if FINAL_OK:
    print("I.1.B DATABASE MAPPING PASS 55/55")
else:
    print("I.1.B DATABASE MAPPING FAIL")

sys.exit(0 if FINAL_OK else 1)