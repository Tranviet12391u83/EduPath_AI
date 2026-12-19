import sys
import json
import hashlib
import sqlite3
import urllib.request

from pathlib import Path

VERSION = "25.02.I.1.D"

ROOT = Path(r"D:\EduPath_AI")
OUTPUT = Path(sys.argv[1])
PREVIOUS = Path(sys.argv[2])

BASE = (
    "http://127.0.0.1:5501"
    "/api/eaut/v25/roadmap"
)

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

MAJORS = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS", "FOOD_NUTRITION",
    "BUSINESS", "MARKETING", "BANKING",
    "ACCOUNTING", "LAW", "ENGLISH",
    "HOTEL", "TOURISM", "PHARMACY", "NURSING"
]

LEGACY = {"IT", "THERMAL"}

RESULTS = []
MATRIX = []
RAW_GOALS = {}
ERRORS = []

def check(name, ok, detail=""):

    status = "PASS" if ok else "FAIL"

    RESULTS.append({
        "No": len(RESULTS) + 1,
        "Test": name,
        "Status": status,
        "Detail": str(detail)
    })

    print(
        f"[{status}] {name} {detail}",
        flush=True
    )

def read_json(path):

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

def digest(path):

    if not path.is_file():
        return None

    h = hashlib.sha256()

    with path.open("rb") as stream:

        for chunk in iter(
            lambda: stream.read(1048576),
            b""
        ):
            h.update(chunk)

    return h.hexdigest()

def folder_snapshot(folder):

    return {
        str(p.relative_to(ROOT)): digest(p)

        for p in folder.rglob("*")

        if p.is_file()

        and "__pycache__" not in p.parts

        and p.suffix.lower() in {
            ".py", ".js", ".css",
            ".html", ".json"
        }
    }

def snapshot():

    return {
        "Database": digest(DB),

        "WAL": digest(
            Path(str(DB) + "-wal")
        ),

        "Journal": digest(
            Path(str(DB) + "-journal")
        ),

        "Backend": folder_snapshot(
            ROOT / "06_Backend"
        ),

        "Frontend": folder_snapshot(
            ROOT / "07_Frontend"
        ),

        "UnifiedData": folder_snapshot(
            ROOT / "01_Data" / "unified_v25"
        ),

        "Launcher": digest(
            ROOT / "Start_EduPath_AI_EAUT.bat"
        )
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

def canonical(value):

    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":")
    )

def normalize(key):

    return "".join(
        c for c in str(key).lower()
        if c.isalnum()
    )

def walk(node, path="$"):

    yield path, node

    if isinstance(node, dict):

        for key, value in node.items():

            yield from walk(
                value,
                f"{path}.{key}"
            )

    elif isinstance(node, list):

        for i, value in enumerate(node):

            yield from walk(
                value,
                f"{path}[{i}]"
            )

def inspect_goal_schema(payload):

    identities = []
    policies = []
    collections = []
    flags = []

    for path, node in walk(payload):

        if not isinstance(node, dict):
            continue

        for key, value in node.items():

            name = normalize(key)
            field_path = f"{path}.{key}"

            if name == "majorid":

                identities.append({
                    "Path": field_path,
                    "Value": value
                })

            if name in {
                "goalchoicespolicy",
                "goalpolicy",
                "policy"
            } and isinstance(value, str):

                policies.append({
                    "Path": field_path,
                    "Value": value
                })

            if name in {
                "goals",
                "goalchoices",
                "goaloptions",
                "goaldefinitions",
                "goalfields",
                "availablegoals"
            }:

                if isinstance(value, (list, dict)):

                    collections.append({
                        "Path": field_path,
                        "Count": len(value),
                        "Type": type(value).__name__
                    })

            if name in {
                "verified",
                "goalchoicesverified",
                "goalsverified",
                "supported",
                "available",
                "hasverifiedgoals"
            } and type(value) is bool:

                flags.append({
                    "Path": field_path,
                    "Value": value
                })

    return {
        "Identities": identities,
        "Policies": policies,
        "Collections": collections,
        "Flags": flags
    }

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
print("GOAL CHOICES INTEGRATION")
print()

PREVIOUS_REPORT = read_json(
    PREVIOUS / "REPORT.json"
)

CONTRACTS = read_json(
    PREVIOUS / "RAW_CONTRACTS.json"
)

BEFORE = snapshot()

# =====================================
# A. CHECKPOINT - 8 TESTS
# =====================================

check(
    "A01 Project root",
    ROOT.is_dir()
)

check(
    "A02 SQLite database",
    DB.is_file()
)

check(
    "A03 Previous report version",
    PREVIOUS_REPORT.get("Version")
    == "25.02.I.1.C.FIX02"
)

check(
    "A04 Previous acceptance 330/330",

    PREVIOUS_REPORT.get("Status") == "PASS"

    and PREVIOUS_REPORT.get("Pass") == 330

    and PREVIOUS_REPORT.get("Fail") == 0

    and PREVIOUS_REPORT.get("ReadyForI1D")
    is True
)

check(
    "A05 Previous catalog complete",
    set(CONTRACTS) == set(MAJORS)
)

check(
    "A06 Legacy catalog exact",

    {
        major

        for major, payload in CONTRACTS.items()

        if payload.get(
            "contract", {}
        ).get("engine") == "LEGACY"

    } == LEGACY
)

check(
    "A07 Previous database protection",
    PREVIOUS_REPORT.get(
        "DatabaseUnchanged"
    ) is True
)

check(
    "A08 Previous source protection",
    PREVIOUS_REPORT.get(
        "SourceUnchanged"
    ) is True
)

if any(
    row["Status"] == "FAIL"
    for row in RESULTS
):

    write_json(
        "PREFLIGHT_RESULTS.json",
        RESULTS
    )

    print("I.1.D PREFLIGHT FAIL")
    sys.exit(1)

# =====================================
# B. 20 MAJORS x 8 TESTS = 160
# =====================================

for major in MAJORS:

    print()
    print("==========", major, "==========")

    start = len(RESULTS)

    contract = CONTRACTS[major]["contract"]

    expected_policy = (
        "LEGACY_ENGINE_VALIDATION_REQUIRED"

        if major in LEGACY

        else "NO_VERIFIED_GOAL_SOURCE"
    )

    status1 = None
    status2 = None

    first = None
    second = None

    try:

        status1, first = get_json(
            "/goals/" + major
        )

        status2, second = get_json(
            "/goals/" + major
        )

    except Exception as exc:

        ERRORS.append({
            "Major": major,
            "Error": str(exc)
        })

    RAW_GOALS[major] = {
        "First": first,
        "Second": second
    }

    schema = inspect_goal_schema(first)

    identity_values = [
        item["Value"]
        for item in schema["Identities"]
    ]

    policy_values = [
        item["Value"]
        for item in schema["Policies"]
    ]

    stable = (
        first is not None

        and second is not None

        and canonical(first)
        == canonical(second)
    )

    check(
        f"{major} 01 First HTTP success",
        status1 == 200
    )

    check(
        f"{major} 02 Second HTTP success",
        status2 == 200
    )

    check(
        f"{major} 03 JSON object",
        isinstance(first, dict)
    )

    check(
        f"{major} 04 Success envelope",

        isinstance(first, dict)

        and first.get("status") == "success"
    )

    check(
        f"{major} 05 Stable response",
        stable
    )

    check(
        f"{major} 06 Contract policy",

        contract.get("goal_choices_policy")
        == expected_policy
    )

    check(
        f"{major} 07 Goal major identity",

        bool(identity_values)

        and all(
            value == major
            for value in identity_values
        ),

        identity_values
    )

    check(
        f"{major} 08 Goal policy alignment",

        bool(policy_values)

        and all(
            value == expected_policy
            for value in policy_values
        ),

        policy_values
    )

    passed = sum(
        row["Status"] == "PASS"
        for row in RESULTS[start:]
    )

    MATRIX.append({
        "Major": major,

        "Engine": contract.get("engine"),

        "ExpectedPolicy": expected_policy,

        "Schema": schema,

        "Stable": stable,

        "Pass": passed,

        "Total": 8,

        "Status": (
            "PASS" if passed == 8 else "FAIL"
        )
    })

# =====================================
# C. GLOBAL CONSISTENCY - 6 TESTS
# =====================================

check(
    "C01 All majors tested",
    len(MATRIX) == 20
)

check(
    "C02 All goal responses received",

    len(RAW_GOALS) == 20

    and all(
        item["First"] is not None

        and item["Second"] is not None

        for item in RAW_GOALS.values()
    )
)

check(
    "C03 Legacy contracts preserved",

    all(
        CONTRACTS[major]["contract"][
            "goal_choices_policy"
        ] == "LEGACY_ENGINE_VALIDATION_REQUIRED"

        for major in LEGACY
    )
)

check(
    "C04 Multi-major policies preserved",

    all(
        CONTRACTS[major]["contract"][
            "goal_choices_policy"
        ] == "NO_VERIFIED_GOAL_SOURCE"

        for major in MAJORS

        if major not in LEGACY
    )
)

check(
    "C05 All responses stable",

    len(MATRIX) == 20

    and all(
        row["Stable"]
        for row in MATRIX
    )
)

check(
    "C06 All major checks passed",

    len(MATRIX) == 20

    and all(
        row["Status"] == "PASS"
        for row in MATRIX
    )
)

# =====================================
# D. PROTECTION - 8 TESTS
# =====================================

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

    and BEFORE["Database"]
    == AFTER["Database"]
)

check(
    "D03 WAL unchanged",
    BEFORE["WAL"] == AFTER["WAL"]
)

check(
    "D04 Journal unchanged",
    BEFORE["Journal"] == AFTER["Journal"]
)

check(
    "D05 Backend unchanged",

    bool(BEFORE["Backend"])

    and BEFORE["Backend"] == AFTER["Backend"]
)

check(
    "D06 Frontend unchanged",

    bool(BEFORE["Frontend"])

    and BEFORE["Frontend"] == AFTER["Frontend"]
)

check(
    "D07 Unified data unchanged",

    bool(BEFORE["UnifiedData"])

    and BEFORE["UnifiedData"]
    == AFTER["UnifiedData"]
)

check(
    "D08 Launcher unchanged",

    BEFORE["Launcher"] is not None

    and BEFORE["Launcher"]
    == AFTER["Launcher"]
)

# =====================================
# FINAL REPORT
# =====================================

PASSED = sum(
    row["Status"] == "PASS"
    for row in RESULTS
)

FAILED = sum(
    row["Status"] == "FAIL"
    for row in RESULTS
)

OK = (
    PASSED == 182

    and FAILED == 0

    and len(RESULTS) == 182

    and BEFORE == AFTER

    and not ERRORS
)

REPORT = {
    "Version": VERSION,

    "Status": "PASS" if OK else "FAIL",

    "Pass": PASSED,

    "Warn": 0,

    "Fail": FAILED,

    "Skipped": 182 - len(RESULTS),

    "Total": 182,

    "MajorsTested": len(MATRIX),

    "MajorChecksPassed": sum(
        row["Status"] == "PASS"
        for row in MATRIX
    ),

    "LegacyMajors": 2,

    "MultiMajorMajors": 18,

    "StableResponses": sum(
        row["Stable"]
        for row in MATRIX
    ),

    "DatabaseUnchanged": all(
        BEFORE[key] == AFTER[key]

        for key in [
            "Database",
            "WAL",
            "Journal"
        ]
    ),

    "SourceUnchanged": all(
        BEFORE[key] == AFTER[key]

        for key in [
            "Backend",
            "Frontend",
            "UnifiedData",
            "Launcher"
        ]
    ),

    "DatabaseWriteRequested": False,

    "ProductionSourceWriteRequested": False,

    "BrowserStorageAccessed": False,

    "RoadmapGenerationRequested": False,

    "GoalPOSTValidationTested": False,

    "GoalOptionSemanticsVerified": False,

    "FrontendGoalUITested": False,

    "Errors": ERRORS,

    "FailedTests": [
        row

        for row in RESULTS

        if row["Status"] == "FAIL"
    ],

    "Output": str(OUTPUT),

    "ReadyForGoalBehaviorTests": OK
}

for name, value in {

    "REPORT.json": REPORT,

    "TEST_RESULTS.json": RESULTS,

    "GOAL_MATRIX.json": MATRIX,

    "RAW_GOALS.json": RAW_GOALS

}.items():

    write_json(name, value)

print()
print("========== GOAL MATRIX ==========")

for row in MATRIX:

    print(
        f"{row['Major']:<18} "
        f"{row['Engine']:<13} "
        f"PASS={row['Pass']}/8 "
        f"{row['Status']}"
    )

print()
print("========== RAW GOAL SCHEMA ==========")

for major in ["IT", "THERMAL", "MECH"]:

    print()
    print(major)

    print(json.dumps(
        RAW_GOALS[major]["First"],
        ensure_ascii=True,
        indent=2
    ))

print()
print("========== FINAL REPORT ==========")

print(json.dumps(
    REPORT,
    ensure_ascii=True,
    indent=2
))

print()

if OK:

    print("I.1.D GOAL METADATA PASS 182/182")
    print("READY FOR GOAL BEHAVIOR VALIDATION")

else:

    print("I.1.D GOAL METADATA REQUIRES REVIEW")

sys.exit(0 if OK else 1)