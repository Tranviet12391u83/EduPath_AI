import sys
import json
import sqlite3
import hashlib
import urllib.request
from pathlib import Path

VERSION = "25.02.I.1.B.FIX02"

ROOT = Path(r"D:\EduPath_AI")
OUTPUT = Path(sys.argv[1])

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

DATA = ROOT / "01_Data" / "unified_v25"

REGISTRY = DATA / "UNIFIED_MAJOR_REGISTRY_V25.json"
INDEX = DATA / "REPOSITORY_INDEX.json"
RULES = DATA / "UNIFIED_SKILL_RULES_V25.json"

ROUTER = (
    ROOT / "06_Backend"
    / "eaut_unified_roadmap_router_v25.py"
)

LAUNCHER = ROOT / "Start_EduPath_AI_EAUT.bat"

MAJORS = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS", "FOOD_NUTRITION",
    "BUSINESS", "MARKETING", "BANKING",
    "ACCOUNTING", "LAW", "ENGLISH",
    "HOTEL", "TOURISM", "PHARMACY", "NURSING"
]

EXPECTED = {
    major: f"EAUT{i:03d}"
    for i, major in enumerate(MAJORS, 1)
}

CODES = set(EXPECTED.values())

RESULTS = []
MATRIX = []
ERROR = None

DB_ROWS = []
REGISTRY_PAIRS = []
API_PAIRS = []

REGISTRY_MAPPING = {}
API_MAPPING = {}

REGISTRY_CONFLICTS = []
API_CONFLICTS = []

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

def source_snapshot():

    files = [
        REGISTRY, INDEX, RULES,
        ROUTER, LAUNCHER
    ]

    for folder in [
        ROOT / "06_Backend",
        ROOT / "07_Frontend"
    ]:

        for path in folder.rglob("*"):

            if not path.is_file():
                continue

            if "__pycache__" in path.parts:
                continue

            if path.suffix.lower() in {
                ".py", ".js", ".css",
                ".html", ".json"
            }:
                files.append(path)

    return {
        str(path.relative_to(ROOT)): digest(path)
        for path in sorted(set(files))
    }

def load_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def write_json(name, value):

    (OUTPUT / name).write_text(
        json.dumps(
            value,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

def normalize_field(name):

    return "".join(
        ch for ch in name.lower()
        if ch.isalnum()
    )

MAJOR_FIELDS = {
    "majorid",
    "major",
    "majorcode",
    "industryid",
    "id"
}

CODE_FIELDS = {
    "programcode",
    "eautcode",
    "catalogcode",
    "code"
}

def collect_pairs(payload):

    pairs = []

    def walk(node, path="$", keyed_major=None):

        if isinstance(node, dict):

            major_values = set()
            code_values = set()

            for key, value in node.items():

                if not isinstance(value, str):
                    continue

                field = normalize_field(key)

                if (
                    field in MAJOR_FIELDS
                    and value in EXPECTED
                ):
                    major_values.add(value)

                if (
                    field in CODE_FIELDS
                    and value in CODES
                ):
                    code_values.add(value)

            if keyed_major in EXPECTED:
                major_values.add(keyed_major)

            if major_values and code_values:

                pairs.append({
                    "Path": path,
                    "MajorCandidates": sorted(
                        major_values
                    ),
                    "CodeCandidates": sorted(
                        code_values
                    )
                })

            for key, value in node.items():

                next_major = (
                    key if key in EXPECTED
                    else None
                )

                walk(
                    value,
                    f"{path}.{key}",
                    next_major
                )

        elif isinstance(node, list):

            for i, item in enumerate(node):

                walk(
                    item,
                    f"{path}[{i}]"
                )

    walk(payload)

    return pairs

def resolve_mapping(pairs):

    mapping = {}
    conflicts = []

    for item in pairs:

        majors = item["MajorCandidates"]
        codes = item["CodeCandidates"]

        if len(majors) != 1 or len(codes) != 1:

            conflicts.append({
                "Path": item["Path"],
                "Reason": "AMBIGUOUS_RECORD"
            })

            continue

        major = majors[0]
        code = codes[0]

        if (
            major in mapping
            and mapping[major] != code
        ):

            conflicts.append({
                "Path": item["Path"],
                "Major": major,
                "PreviousCode": mapping[major],
                "ConflictingCode": code
            })

        else:
            mapping[major] = code

    return mapping, conflicts

def exact_mapping(mapping, conflicts):

    return (
        not conflicts
        and mapping == EXPECTED
        and len(set(mapping.values())) == 20
    )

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

DB_BEFORE = db_snapshot()
SOURCE_BEFORE = source_snapshot()

connection = None

try:

    print()
    print(VERSION)
    print("CROSS-LAYER CATALOG MAPPING")
    print()

    # A. Environment - 5 tests

    check(
        "01 Database exists",
        DB.is_file()
    )

    check(
        "02 Unified Registry exists",
        REGISTRY.is_file()
    )

    check(
        "03 Repository Index exists",
        INDEX.is_file()
    )

    check(
        "04 Skill Rules exists",
        RULES.is_file()
    )

    check(
        "05 Backend Router exists",
        ROUTER.is_file()
    )

    if any(
        r["Status"] != "PASS"
        for r in RESULTS
    ):
        raise RuntimeError(
            "Required project files missing"
        )

    # B. SQLite catalog - 10 tests

    connection = sqlite3.connect(
        DB.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=10
    )

    connection.execute(
        "PRAGMA query_only = ON"
    )

    check(
        "06 SQLite query-only",
        connection.execute(
            "PRAGMA query_only"
        ).fetchone()[0] == 1
    )

    integrity = [
        row[0] for row in connection.execute(
            "PRAGMA integrity_check"
        )
    ]

    check(
        "07 SQLite integrity",
        integrity == ["ok"]
    )

    quick = [
        row[0] for row in connection.execute(
            "PRAGMA quick_check"
        )
    ]

    check(
        "08 SQLite quick check",
        quick == ["ok"]
    )

    connection.execute("BEGIN")

    columns = {
        row[1] for row in connection.execute(
            "PRAGMA table_info(eaut_program_catalog)"
        )
    }

    required_columns = {
        "code", "name_vi", "program_type",
        "ai_module", "ai_supported",
        "source_year", "active"
    }

    check(
        "09 Catalog schema valid",
        required_columns.issubset(columns)
    )

    if not required_columns.issubset(columns):
        raise RuntimeError(
            "Catalog schema changed"
        )

    connection.row_factory = sqlite3.Row

    DB_ROWS = [
        dict(row)
        for row in connection.execute(
            """
            SELECT
                code,
                name_vi,
                program_type,
                ai_module,
                ai_supported,
                source_year,
                active
            FROM eaut_program_catalog
            ORDER BY code
            """
        )
    ]

    connection.rollback()
    connection.close()
    connection = None

    db_codes = [
        row["code"] for row in DB_ROWS
    ]

    db_by_code = {
        row["code"]: row
        for row in DB_ROWS
    }

    check(
        "10 SQLite catalog row count",
        len(DB_ROWS) == 20
    )

    check(
        "11 Program codes unique",
        len(set(db_codes)) == 20
    )

    check(
        "12 Exact program code set",
        set(db_codes) == CODES
    )

    check(
        "13 All program names present",
        len(DB_ROWS) == 20
        and all(
            isinstance(row["name_vi"], str)
            and row["name_vi"].strip()
            for row in DB_ROWS
        )
    )

    check(
        "14 Active flags valid",
        len(DB_ROWS) == 20
        and all(
            row["active"] in (0, 1)
            for row in DB_ROWS
        )
    )

    check(
        "15 AI metadata flags valid",
        len(DB_ROWS) == 20
        and all(
            row["ai_supported"] in (0, 1)
            for row in DB_ROWS
        )
    )

    # C. Unified Registry - 5 tests

    registry_data = load_json(REGISTRY)

    REGISTRY_PAIRS = collect_pairs(
        registry_data
    )

    (
        REGISTRY_MAPPING,
        REGISTRY_CONFLICTS
    ) = resolve_mapping(REGISTRY_PAIRS)

    check(
        "16 Registry JSON parsed",
        isinstance(
            registry_data, (dict, list)
        )
    )

    check(
        "17 Registry mapping discovered",
        len(REGISTRY_PAIRS) > 0
    )

    check(
        "18 Registry major count",
        len(REGISTRY_MAPPING) == 20
    )

    check(
        "19 Registry mapping conflict-free",
        not REGISTRY_CONFLICTS
        and len(REGISTRY_MAPPING) == 20
    )

    check(
        "20 Registry exact mapping",
        exact_mapping(
            REGISTRY_MAPPING,
            REGISTRY_CONFLICTS
        )
    )

    # D. Backend API - 5 tests

    api_data = get_catalog()

    API_PAIRS = collect_pairs(api_data)

    (
        API_MAPPING,
        API_CONFLICTS
    ) = resolve_mapping(API_PAIRS)

    check(
        "21 Backend catalog response",
        isinstance(api_data, (dict, list))
    )

    check(
        "22 Backend mapping discovered",
        len(API_PAIRS) > 0
    )

    check(
        "23 Backend major count",
        len(API_MAPPING) == 20
    )

    check(
        "24 Backend mapping conflict-free",
        not API_CONFLICTS
        and len(API_MAPPING) == 20
    )

    check(
        "25 Backend exact mapping",
        exact_mapping(
            API_MAPPING,
            API_CONFLICTS
        )
    )

    # E. Cross-layer mapping - 20 tests

    for major in MAJORS:

        expected = EXPECTED[major]

        registry_code = REGISTRY_MAPPING.get(
            major
        )

        backend_code = API_MAPPING.get(
            major
        )

        db_row = db_by_code.get(
            registry_code
        )

        db_code = (
            db_row["code"]
            if db_row else None
        )

        ok = (
            registry_code == expected
            and backend_code == expected
            and db_code == expected
            and not REGISTRY_CONFLICTS
            and not API_CONFLICTS
        )

        MATRIX.append({
            "MajorId": major,
            "ExpectedCode": expected,
            "RegistryCode": registry_code,
            "BackendCode": backend_code,
            "DatabaseCode": db_code,
            "DatabaseName": (
                db_row["name_vi"]
                if db_row else None
            ),
            "Active": (
                db_row["active"]
                if db_row else None
            ),
            "LegacyAISupported": (
                db_row["ai_supported"]
                if db_row else None
            ),
            "Status": "PASS" if ok else "FAIL"
        })

        check(
            f"Cross-layer {major}",
            ok,
            f"DB={db_code} "
            f"Registry={registry_code} "
            f"API={backend_code}"
        )

    # F. Catalog consistency - 5 tests

    check(
        "46 Registry and Backend synchronized",
        exact_mapping(
            REGISTRY_MAPPING,
            REGISTRY_CONFLICTS
        )
        and exact_mapping(
            API_MAPPING,
            API_CONFLICTS
        )
        and REGISTRY_MAPPING == API_MAPPING
    )

    check(
        "47 SQLite and Registry code set",
        set(db_codes)
        == set(REGISTRY_MAPPING.values())
        == CODES
    )

    check(
        "48 SQLite and Backend code set",
        set(db_codes)
        == set(API_MAPPING.values())
        == CODES
    )

    check(
        "49 All catalog programs active",
        len(DB_ROWS) == 20
        and all(
            row["active"] == 1
            for row in DB_ROWS
        )
    )

    check(
        "50 All cross-layer mappings valid",
        len(MATRIX) == 20
        and all(
            row["Status"] == "PASS"
            for row in MATRIX
        )
    )

    # G. Data protection - 10 tests

    DB_AFTER = db_snapshot()
    SOURCE_AFTER = source_snapshot()

    check(
        "51 Database SHA256 unchanged",
        DB_BEFORE["Database"] is not None
        and DB_BEFORE["Database"]
        == DB_AFTER["Database"]
    )

    check(
        "52 WAL unchanged",
        DB_BEFORE["WAL"] == DB_AFTER["WAL"]
    )

    check(
        "53 Journal unchanged",
        DB_BEFORE["Journal"]
        == DB_AFTER["Journal"]
    )

    def unchanged(path):

        key = str(path.relative_to(ROOT))

        return (
            SOURCE_BEFORE.get(key) is not None
            and SOURCE_BEFORE.get(key)
            == SOURCE_AFTER.get(key)
        )

    check(
        "54 Unified Registry unchanged",
        unchanged(REGISTRY)
    )

    check(
        "55 Repository Index unchanged",
        unchanged(INDEX)
    )

    check(
        "56 Skill Rules unchanged",
        unchanged(RULES)
    )

    check(
        "57 Backend Router unchanged",
        unchanged(ROUTER)
    )

    check(
        "58 Launcher unchanged",
        unchanged(LAUNCHER)
    )

    check(
        "59 Backend source unchanged",
        {
            k: v
            for k, v in SOURCE_BEFORE.items()
            if k.startswith("06_Backend")
        } == {
            k: v
            for k, v in SOURCE_AFTER.items()
            if k.startswith("06_Backend")
        }
    )

    check(
        "60 Frontend source unchanged",
        {
            k: v
            for k, v in SOURCE_BEFORE.items()
            if k.startswith("07_Frontend")
        } == {
            k: v
            for k, v in SOURCE_AFTER.items()
            if k.startswith("07_Frontend")
        }
    )

except Exception as exc:

    ERROR = str(exc)

    print(
        "BLOCKER:", ERROR,
        flush=True
    )

finally:

    if connection is not None:
        connection.close()

PASSED = sum(
    row["Status"] == "PASS"
    for row in RESULTS
)

FAILED = sum(
    row["Status"] == "FAIL"
    for row in RESULTS
)

DB_UNCHANGED = DB_BEFORE == db_snapshot()

SOURCE_UNCHANGED = (
    SOURCE_BEFORE == source_snapshot()
)

OK = (
    PASSED == 60
    and FAILED == 0
    and len(RESULTS) == 60
    and ERROR is None
    and DB_UNCHANGED
    and SOURCE_UNCHANGED
)

REPORT = {
    "Version": VERSION,

    "Status": "PASS" if OK else "FAIL",

    "Pass": PASSED,
    "Warn": 0,
    "Fail": FAILED,
    "Skipped": 60 - len(RESULTS),
    "Total": 60,

    "DatabaseCatalogTable":
        "eaut_program_catalog",

    "DatabaseProgramCodeColumn":
        "code",

    "DatabaseCatalogRows": len(DB_ROWS),

    "DatabaseProgramCodes": len({
        row["code"] for row in DB_ROWS
    }),

    "RegistryMajors":
        len(REGISTRY_MAPPING),

    "BackendMajors":
        len(API_MAPPING),

    "RegistryMappingVerified":
        exact_mapping(
            REGISTRY_MAPPING,
            REGISTRY_CONFLICTS
        ),

    "BackendMappingVerified":
        exact_mapping(
            API_MAPPING,
            API_CONFLICTS
        ),

    "RegistryConflicts":
        REGISTRY_CONFLICTS,

    "BackendConflicts":
        API_CONFLICTS,

    "CrossLayerMappingPassed": sum(
        row["Status"] == "PASS"
        for row in MATRIX
    ),

    "ActivePrograms": sum(
        row["active"] == 1
        for row in DB_ROWS
    ),

    "LegacyAISupportedPrograms": sum(
        row["ai_supported"] == 1
        for row in DB_ROWS
    ),

    "DatabaseMajorIdColumnRequired": False,

    "MappingMethod":
        "PROGRAM_CODE_CROSS_REFERENCE",

    "BackendRegistryDependencyVerified":
        False,

    "VietnameseNameQualityVerified":
        False,

    "DatabaseUnchanged": DB_UNCHANGED,

    "SourceUnchanged": SOURCE_UNCHANGED,

    "DatabaseWriteRequested": False,

    "ProductionSourceWriteRequested":
        False,

    "BrowserStorageAccessed": False,

    "Error": ERROR,

    "Output": str(OUTPUT),

    "ReadyForI1C": OK
}

ARTIFACTS = {
    "REPORT.json": REPORT,
    "TEST_RESULTS.json": RESULTS,
    "CROSS_LAYER_MATRIX.json": MATRIX,
    "DATABASE_CATALOG.json": DB_ROWS,
    "REGISTRY_PAIRS.json": REGISTRY_PAIRS,
    "BACKEND_PAIRS.json": API_PAIRS,
    "REGISTRY_MAPPING.json": REGISTRY_MAPPING,
    "BACKEND_MAPPING.json": API_MAPPING
}

for name, value in ARTIFACTS.items():

    write_json(name, value)

print()
print("========== FINAL REPORT ==========")

print(json.dumps(
    REPORT,
    ensure_ascii=True,
    indent=2
))

print()

if OK:

    print("I.1.B FIX02 PASS 60/60")

    print(
        "I.1.B CROSS-LAYER MAPPING COMPLETED"
    )

    print("READY FOR I.1.C")

else:

    print("I.1.B FIX02 FAIL")

sys.exit(0 if OK else 1)