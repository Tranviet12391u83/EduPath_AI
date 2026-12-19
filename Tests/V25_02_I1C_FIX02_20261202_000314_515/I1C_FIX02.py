import sys
import json
import hashlib
import sqlite3
import urllib.request
from pathlib import Path
from collections import Counter

VERSION = "25.02.I.1.C.FIX02"

ROOT = Path(r"D:\EduPath_AI")
OUTPUT = Path(sys.argv[1])

BASE = (
    "http://127.0.0.1:5501"
    "/api/eaut/v25/roadmap"
)

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

DATA = ROOT / "01_Data" / "unified_v25"

REGISTRY = DATA / "UNIFIED_MAJOR_REGISTRY_V25.json"
RULES = DATA / "UNIFIED_SKILL_RULES_V25.json"
INDEX = DATA / "REPOSITORY_INDEX.json"

BACKEND = ROOT / "06_Backend"
FRONTEND = ROOT / "07_Frontend"

ROUTER = BACKEND / "eaut_unified_roadmap_router_v25.py"

BRIDGE = (
    FRONTEND / "js"
    / "eaut_assessment_bridge_v25.js"
)

HTML = FRONTEND / "eaut.html"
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

LEGACY = {"IT", "THERMAL"}

RESULTS = []
MATRIX = []
CONTRACTS = {}
ALL_IDS = []
ERRORS = []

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

def folder_snapshot(folder):

    return {
        str(path.relative_to(ROOT)): digest(path)

        for path in folder.rglob("*")

        if path.is_file()

        and "__pycache__" not in path.parts

        and path.suffix.lower() in {
            ".py", ".js", ".css",
            ".html", ".json"
        }
    }

def snapshot():

    return {
        "Database": digest(DB),
        "WAL": digest(Path(str(DB) + "-wal")),
        "Journal": digest(Path(str(DB) + "-journal")),
        "Registry": digest(REGISTRY),
        "Rules": digest(RULES),
        "Index": digest(INDEX),
        "Backend": folder_snapshot(BACKEND),
        "Frontend": folder_snapshot(FRONTEND),
        "Launcher": digest(LAUNCHER)
    }

def get_json(path):

    request = urllib.request.Request(
        BASE + path,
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

        return (
            response.status,
            json.loads(
                response.read().decode("utf-8")
            )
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

def valid_ids(ids):

    return (
        isinstance(ids, list)
        and all(
            isinstance(value, str)
            and bool(value.strip())
            and value == value.strip()
            for value in ids
        )
    )

def expected_engine(major):

    return (
        "LEGACY"
        if major in LEGACY
        else "MULTI_MAJOR"
    )

def expected_policy(major):

    return (
        "LEGACY_ENGINE_VALIDATION_REQUIRED"
        if major in LEGACY
        else "NO_VERIFIED_GOAL_SOURCE"
    )

def integrity_check():

    connection = sqlite3.connect(
        DB.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=10
    )

    try:

        connection.execute(
            "PRAGMA query_only = ON"
        )

        return [
            row[0]
            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]

    finally:

        connection.close()

print()
print(VERSION)
print("EXACT ASSESSMENT CONTRACT VALIDATION")
print()

BEFORE = snapshot()

# =========================================
# A. ENVIRONMENT - 10 TESTS
# =========================================

check(
    "A01 Project root",
    ROOT.is_dir()
)

check(
    "A02 Python environment",
    sys.version_info >= (3, 10)
)

check(
    "A03 SQLite database",
    DB.is_file()
)

check(
    "A04 Unified Registry",
    REGISTRY.is_file()
)

check(
    "A05 Unified Skill Rules",
    RULES.is_file()
)

check(
    "A06 Backend Router",
    ROUTER.is_file()
)

check(
    "A07 Assessment Bridge",
    BRIDGE.is_file()
)

check(
    "A08 Main HTML",
    HTML.is_file()
)

try:

    status, payload = get_json("/status")

    check(
        "A09 Backend HTTP status",
        status == 200
        and isinstance(payload, dict)
    )

except Exception as exc:

    check(
        "A09 Backend HTTP status",
        False,
        exc
    )

check(
    "A10 Expected catalog unique",
    len(EXPECTED) == 20
    and len(set(EXPECTED.values())) == 20
)

# =========================================
# B. 20 MAJORS x 15 TESTS = 300
# =========================================

for major in MAJORS:

    print()
    print("==========", major, "==========")

    start = len(RESULTS)

    status = None
    payload = {}
    contract = {}

    try:

        status, payload = get_json(
            "/contract/" + major
        )

        CONTRACTS[major] = payload

        if isinstance(payload, dict):

            candidate = payload.get("contract")

            if isinstance(candidate, dict):
                contract = candidate

    except Exception as exc:

        ERRORS.append({
            "Major": major,
            "Error": str(exc)
        })

    ids = contract.get("required_score_ids")

    ids_valid = valid_ids(ids)

    count = (
        len(ids)
        if isinstance(ids, list)
        else 0
    )

    unique = (
        ids_valid
        and len(set(ids)) == 9
        and count == 9
    )

    engine = contract.get("engine")

    policy = contract.get(
        "goal_choices_policy"
    )

    # 01
    check(
        f"{major} 01 HTTP success",
        status == 200
    )

    # 02
    check(
        f"{major} 02 Contract envelope",
        isinstance(payload, dict)
        and payload.get("status") == "success"
        and bool(contract)
    )

    # 03
    check(
        f"{major} 03 Schema version",
        contract.get("schema_version") == "1.0"
    )

    # 04
    check(
        f"{major} 04 Major identity",
        contract.get("major_id") == major
    )

    # 05
    check(
        f"{major} 05 Program code",
        contract.get("program_code")
        == EXPECTED[major]
    )

    # 06
    check(
        f"{major} 06 Engine mapping",
        engine == expected_engine(major),
        engine
    )

    # 07
    check(
        f"{major} 07 Required score IDs",
        ids_valid
    )

    # 08
    check(
        f"{major} 08 Exactly nine criteria",
        count == 9,
        count
    )

    # 09
    check(
        f"{major} 09 Unique score IDs",
        unique
    )

    # 10
    check(
        f"{major} 10 Score minimum",
        type(contract.get("score_min")) is int
        and contract.get("score_min") == 1
    )

    # 11
    check(
        f"{major} 11 Score maximum",
        type(contract.get("score_max")) is int
        and contract.get("score_max") == 5
    )

    # 12
    check(
        f"{major} 12 Supported durations",
        contract.get("durations") == [4, 8, 12]
    )

    # 13
    check(
        f"{major} 13 Weekly hour range",
        type(contract.get("weekly_hours_min"))
        in (int, float)

        and type(contract.get("weekly_hours_max"))
        in (int, float)

        and contract.get("weekly_hours_min") == 1

        and contract.get("weekly_hours_max") == 40
    )

    # 14
    check(
        f"{major} 14 Weekly hour step",
        contract.get("weekly_hours_step") == 0.5
    )

    # 15
    check(
        f"{major} 15 Goal policy",
        policy == expected_policy(major),
        policy
    )

    if ids_valid:

        for skill_id in ids:

            ALL_IDS.append({
                "Major": major,
                "ScoreId": skill_id
            })

    passed = sum(
        item["Status"] == "PASS"
        for item in RESULTS[start:]
    )

    MATRIX.append({
        "Major": major,
        "ProgramCode": contract.get("program_code"),
        "Engine": engine,
        "Criteria": count,
        "ScoreIds": ids if ids_valid else [],
        "UniqueCriteria": unique,
        "ScoreMin": contract.get("score_min"),
        "ScoreMax": contract.get("score_max"),
        "Durations": contract.get("durations"),
        "WeeklyHoursMin": contract.get(
            "weekly_hours_min"
        ),
        "WeeklyHoursMax": contract.get(
            "weekly_hours_max"
        ),
        "WeeklyHoursStep": contract.get(
            "weekly_hours_step"
        ),
        "GoalPolicy": policy,
        "Pass": passed,
        "Total": 15,
        "Status": (
            "PASS"
            if passed == 15
            else "FAIL"
        )
    })

# =========================================
# C. GLOBAL CONSISTENCY - 10 TESTS
# =========================================

counts = Counter(
    row["Major"]
    for row in ALL_IDS
)

scoped_ids = {
    (row["Major"], row["ScoreId"])
    for row in ALL_IDS
}

by_major = {
    row["Major"]: row
    for row in MATRIX
}

check(
    "C01 All majors requested",
    len(MATRIX) == 20
)

check(
    "C02 All contracts received",
    len(CONTRACTS) == 20
)

check(
    "C03 All majors represented",
    set(counts) == set(MAJORS)
)

check(
    "C04 Exactly 180 score IDs",
    len(ALL_IDS) == 180,
    len(ALL_IDS)
)

check(
    "C05 Nine criteria per major",
    all(
        counts.get(major) == 9
        for major in MAJORS
    )
)

check(
    "C06 Scoped IDs unique",
    len(scoped_ids) == 180
)

check(
    "C07 Legacy engines exact",
    {
        row["Major"]
        for row in MATRIX
        if row["Engine"] == "LEGACY"
    } == LEGACY
)

check(
    "C08 Multi-major engines exact",
    {
        row["Major"]
        for row in MATRIX
        if row["Engine"] == "MULTI_MAJOR"
    } == set(MAJORS) - LEGACY
)

check(
    "C09 Legacy score IDs preserved",

    by_major["IT"]["ScoreIds"]
    == [f"IT{i:02d}" for i in range(1, 10)]

    and

    by_major["THERMAL"]["ScoreIds"]
    == [f"T{i:02d}" for i in range(1, 10)]
)

check(
    "C10 All major contracts valid",
    len(MATRIX) == 20
    and all(
        row["Status"] == "PASS"
        for row in MATRIX
    )
)

# =========================================
# D. DATA PROTECTION - 10 TESTS
# =========================================

try:

    integrity = integrity_check()

except Exception as exc:

    integrity = [str(exc)]

AFTER = snapshot()

check(
    "D01 SQLite integrity",
    integrity == ["ok"],
    integrity
)

check(
    "D02 Database SHA256 unchanged",
    BEFORE["Database"] is not None
    and BEFORE["Database"] == AFTER["Database"]
)

check(
    "D03 WAL unchanged",
    BEFORE["WAL"] == AFTER["WAL"]
)

check(
    "D04 Journal unchanged",
    BEFORE["Journal"] == AFTER["Journal"]
)

for number, key in [
    ("05", "Registry"),
    ("06", "Rules"),
    ("07", "Index"),
    ("08", "Backend"),
    ("09", "Frontend"),
    ("10", "Launcher")
]:

    check(
        f"D{number} {key} unchanged",
        BEFORE[key] is not None
        and BEFORE[key] == AFTER[key]
    )

# =========================================
# FINAL REPORT
# =========================================

PASSED = sum(
    row["Status"] == "PASS"
    for row in RESULTS
)

FAILED = sum(
    row["Status"] == "FAIL"
    for row in RESULTS
)

OK = (
    PASSED == 330
    and FAILED == 0
    and len(RESULTS) == 330
    and BEFORE == AFTER
    and not ERRORS
)

REPORT = {
    "Version": VERSION,

    "Status": "PASS" if OK else "FAIL",

    "Pass": PASSED,
    "Warn": 0,
    "Fail": FAILED,
    "Skipped": 330 - len(RESULTS),
    "Total": 330,

    "ExpectedMajors": 20,

    "ContractsReceived": len(CONTRACTS),

    "MajorContractsPassed": sum(
        row["Status"] == "PASS"
        for row in MATRIX
    ),

    "ExpectedCriteria": 180,

    "DiscoveredCriteria": len(ALL_IDS),

    "UniqueScopedCriteria": len(scoped_ids),

    "LegacyEngines": sum(
        row["Engine"] == "LEGACY"
        for row in MATRIX
    ),

    "MultiMajorEngines": sum(
        row["Engine"] == "MULTI_MAJOR"
        for row in MATRIX
    ),

    "RatingScalesVerified": sum(
        row["ScoreMin"] == 1
        and row["ScoreMax"] == 5
        for row in MATRIX
    ),

    "DurationContractsVerified": sum(
        row["Durations"] == [4, 8, 12]
        for row in MATRIX
    ),

    "WeeklyHoursContractsVerified": sum(
        row["WeeklyHoursMin"] == 1
        and row["WeeklyHoursMax"] == 40
        and row["WeeklyHoursStep"] == 0.5
        for row in MATRIX
    ),

    "GoalPoliciesVerified": sum(
        row["GoalPolicy"]
        == expected_policy(row["Major"])
        for row in MATRIX
    ),

    "SchemaPath":
        "$.contract.required_score_ids",

    "DatabaseUnchanged": all(
        BEFORE[key] == AFTER[key]
        for key in [
            "Database", "WAL", "Journal"
        ]
    ),

    "SourceUnchanged": all(
        BEFORE[key] == AFTER[key]
        for key in [
            "Registry", "Rules", "Index",
            "Backend", "Frontend", "Launcher"
        ]
    ),

    "DatabaseWriteRequested": False,

    "ProductionSourceWriteRequested": False,

    "BrowserStorageAccessed": False,

    "RoadmapGenerationRequested": False,

    "AssessmentValidationPOSTTested": False,

    "FrontendAssessmentUITested": False,

    "CriterionLabelsVerified": False,

    "SkillRulesSemanticMappingVerified": False,

    "Errors": ERRORS,

    "FailedTests": [
        row
        for row in RESULTS
        if row["Status"] == "FAIL"
    ],

    "Output": str(OUTPUT),

    "ReadyForI1D": OK
}

for name, value in {
    "REPORT.json": REPORT,
    "TEST_RESULTS.json": RESULTS,
    "CONTRACT_MATRIX.json": MATRIX,
    "RAW_CONTRACTS.json": CONTRACTS,
    "ASSESSMENT_SCORE_IDS.json": ALL_IDS
}.items():

    write_json(name, value)

print()
print("========== CONTRACT MATRIX ==========")

for row in MATRIX:

    print(
        f"{row['Major']:<18} "
        f"{str(row['Engine']):<13} "
        f"Criteria={row['Criteria']} "
        f"PASS={row['Pass']}/15 "
        f"{row['Status']}"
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

    print("I.1.C FIX02 PASS 330/330")

    print(
        "ASSESSMENT CONTRACT MATRIX COMPLETED"
    )

    print("READY FOR I.1.D")

else:

    print("I.1.C FIX02 FAIL")

sys.exit(0 if OK else 1)