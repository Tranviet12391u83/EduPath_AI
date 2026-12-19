import sys
import json
import hashlib
import sqlite3
import urllib.request
import urllib.error

from pathlib import Path

VERSION = "25.02.I.1.D.2"

ROOT = Path(r"D:\EduPath_AI")
OUTPUT = Path(sys.argv[1])
GOALS_PATH = Path(sys.argv[2])
CONTRACT_PATH = Path(sys.argv[3])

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
REQUESTS = []
ERRORS = []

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

def validate(name, major, goals=None):

    contract = CONTRACTS[major]["contract"]

    payload = {
        "major_id": major,

        "scores": {
            score_id: 3

            for score_id in
            contract["required_score_ids"]
        },

        "duration_weeks": 8,

        "weekly_hours": 5
    }

    if goals is not None:

        payload["goal_choices"] = goals

    request = urllib.request.Request(
        BASE + "/validate",

        data=json.dumps(
            payload,
            ensure_ascii=False
        ).encode("utf-8"),

        headers={
            "Content-Type": "application/json",
            "Accept": "application/json"
        },

        method="POST"
    )

    status = None
    body = None

    try:

        with urllib.request.urlopen(
            request,
            timeout=30
        ) as response:

            status = response.status

            body = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as exc:

        status = exc.code

        raw = exc.read().decode(
            "utf-8",
            errors="replace"
        )

        try:
            body = json.loads(raw)

        except ValueError:
            body = {"raw": raw}

    except Exception as exc:

        ERRORS.append({
            "Test": name,
            "Error": str(exc)
        })

    result = {
        "Test": name,
        "Major": major,
        "Request": payload,
        "HTTP": status,
        "Response": body
    }

    REQUESTS.append(result)

    return result

def accepted(result):

    body = result["Response"]

    return (
        result["HTTP"] == 200

        and isinstance(body, dict)

        and body.get("status") == "valid"

        and body.get("student_data_saved")
        is False
    )

def rejected(result):

    body = result["Response"]

    return (
        result["HTTP"] in (400, 422)

        and isinstance(body, dict)

        and bool(body.get("detail"))

        and body.get("student_data_saved")
        is not True
    )

def outcome(result):

    return (
        f"HTTP={result['HTTP']} "
        f"Response={json.dumps(result['Response'], ensure_ascii=True)}"
    )

def default_goals(major):

    return {
        goal_id: values[0]

        for goal_id, values in
        GOAL_OPTIONS[major].items()
    }

print()
print(VERSION)
print("GOAL BEHAVIOR VALIDATION")
print()

GOAL_REPORT = read_json(
    GOALS_PATH / "REPORT.json"
)

CONTRACT_REPORT = read_json(
    CONTRACT_PATH / "REPORT.json"
)

RAW_GOALS = read_json(
    GOALS_PATH / "RAW_GOALS.json"
)

CONTRACTS = read_json(
    CONTRACT_PATH / "RAW_CONTRACTS.json"
)

GOAL_OPTIONS = {
    major: RAW_GOALS[major]["First"]["goal_options"]

    for major in MAJORS
}

BEFORE = snapshot()

# =========================================
# A. CHECKPOINT - 10 TESTS
# =========================================

check(
    "A01 Project root",
    ROOT.is_dir()
)

check(
    "A02 Database exists",
    DB.is_file()
)

check(
    "A03 Goal checkpoint version",

    GOAL_REPORT.get("Version")
    == "25.02.I.1.D.FIX01"
)

check(
    "A04 Goal checkpoint passed",

    GOAL_REPORT.get("Status") == "PASS"

    and GOAL_REPORT.get("Pass") == 260

    and GOAL_REPORT.get("Fail") == 0

    and GOAL_REPORT.get(
        "ReadyForGoalBehaviorTests"
    ) is True
)

check(
    "A05 Contract checkpoint passed",

    CONTRACT_REPORT.get("Status") == "PASS"

    and CONTRACT_REPORT.get("Pass") == 330

    and CONTRACT_REPORT.get("Fail") == 0
)

check(
    "A06 Complete major catalog",

    set(CONTRACTS) == set(MAJORS)

    and set(RAW_GOALS) == set(MAJORS)
)

check(
    "A07 Six legacy goal groups",

    sum(
        len(GOAL_OPTIONS[m])
        for m in LEGACY
    ) == 6
)

check(
    "A08 Exactly 34 legacy options",

    sum(
        len(values)

        for major in LEGACY

        for values in
        GOAL_OPTIONS[major].values()

    ) == 34
)

check(
    "A09 No unverified goal options",

    all(
        GOAL_OPTIONS[m] == {}

        for m in MAJORS

        if m not in LEGACY
    )
)

check(
    "A10 Previous data protection",

    GOAL_REPORT.get("DatabaseUnchanged")
    is True

    and GOAL_REPORT.get("SourceUnchanged")
    is True
)

if any(
    row["Status"] == "FAIL"
    for row in RESULTS
):

    write_json(
        "PREFLIGHT_RESULTS.json",
        RESULTS
    )

    print("I.1.D.2 PREFLIGHT FAIL")
    sys.exit(1)

# =========================================
# B. BASIC INPUTS - 40 TESTS
# =========================================

for major in MAJORS:

    result = validate(
        f"{major} Goals omitted",
        major
    )

    check(
        f"B {major} Goals omitted",

        accepted(result),

        outcome(result)
        if not accepted(result)
        else "HTTP=200"
    )

    result = validate(
        f"{major} Empty goals",
        major,
        {}
    )

    check(
        f"B {major} Empty goals",

        accepted(result),

        outcome(result)
        if not accepted(result)
        else "HTTP=200"
    )

# =========================================
# C. LEGACY VALID OPTIONS - 34 TESTS
# =========================================

for major in ["IT", "THERMAL"]:

    for goal_id, values in (
        GOAL_OPTIONS[major].items()
    ):

        for index, value in enumerate(values):

            choices = default_goals(major)

            choices[goal_id] = value

            name = (
                f"C {major} {goal_id} "
                f"Option {index + 1}"
            )

            result = validate(
                name,
                major,
                choices
            )

            check(
                name,

                accepted(result),

                outcome(result)
                if not accepted(result)
                else "HTTP=200"
            )

# =========================================
# D. LEGACY INVALID OPTIONS - 12 TESTS
# =========================================

for major in ["IT", "THERMAL"]:

    for goal_id in GOAL_OPTIONS[major]:

        for label, invalid_value in [
            ("Unknown value", "__INVALID_GOAL_V25__"),
            ("Cross-major value", "__OTHER_MAJOR_GOAL__")
        ]:

            choices = default_goals(major)

            if label == "Cross-major value":

                other = (
                    "THERMAL"
                    if major == "IT"
                    else "IT"
                )

                candidates = [
                    value

                    for values in
                    GOAL_OPTIONS[other].values()

                    for value in values

                    if value not in
                    GOAL_OPTIONS[major][goal_id]
                ]

                if not candidates:
                    raise RuntimeError(
                        "No cross-major test value"
                    )

                invalid_value = candidates[0]

            choices[goal_id] = invalid_value

            name = (
                f"D {major} {goal_id} {label}"
            )

            result = validate(
                name,
                major,
                choices
            )

            check(
                name,

                rejected(result),

                outcome(result)
            )

# =========================================
# E. UNVERIFIED GOALS - 36 TESTS
# =========================================

for major in MAJORS:

    if major in LEGACY:
        continue

    for label, choices in [

        (
            "Unverified own goal",
            {
                major + "10":
                "__UNVERIFIED_GOAL__"
            }
        ),

        (
            "Foreign legacy goal",
            {
                "IT10":
                GOAL_OPTIONS["IT"]["IT10"][0]
            }
        )
    ]:

        name = f"E {major} {label}"

        result = validate(
            name,
            major,
            choices
        )

        check(
            name,

            rejected(result),

            outcome(result)
        )

# =========================================
# F. DATA PROTECTION - 8 TESTS
# =========================================

try:

    integrity = integrity_check()

except Exception as exc:

    integrity = [str(exc)]

AFTER = snapshot()

check(
    "F01 SQLite integrity",
    integrity == ["ok"],
    integrity
)

check(
    "F02 Database SHA256 unchanged",

    BEFORE["Database"] is not None

    and BEFORE["Database"]
    == AFTER["Database"]
)

check(
    "F03 WAL unchanged",
    BEFORE["WAL"] == AFTER["WAL"]
)

check(
    "F04 Journal unchanged",
    BEFORE["Journal"] == AFTER["Journal"]
)

check(
    "F05 Backend unchanged",

    bool(BEFORE["Backend"])

    and BEFORE["Backend"] == AFTER["Backend"]
)

check(
    "F06 Frontend unchanged",

    bool(BEFORE["Frontend"])

    and BEFORE["Frontend"] == AFTER["Frontend"]
)

check(
    "F07 Unified data unchanged",

    bool(BEFORE["UnifiedData"])

    and BEFORE["UnifiedData"]
    == AFTER["UnifiedData"]
)

check(
    "F08 Launcher unchanged",

    BEFORE["Launcher"] is not None

    and BEFORE["Launcher"]
    == AFTER["Launcher"]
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
    PASSED == 140

    and FAILED == 0

    and len(RESULTS) == 140

    and len(REQUESTS) == 122

    and BEFORE == AFTER

    and not ERRORS
)

def group_passed(prefix):

    return sum(
        row["Status"] == "PASS"

        and row["Test"].startswith(prefix)

        for row in RESULTS
    )

REPORT = {
    "Version": VERSION,

    "Status": "PASS" if OK else "FAIL",

    "Pass": PASSED,

    "Warn": 0,

    "Fail": FAILED,

    "Skipped": 140 - len(RESULTS),

    "Total": 140,

    "MajorsTested": len({
        row["Major"]
        for row in REQUESTS
    }),

    "ValidationPOSTRequests": len(REQUESTS),

    "BasicInputsPassed": group_passed("B "),

    "ValidLegacyOptionsPassed":
        group_passed("C "),

    "InvalidLegacyOptionsRejected":
        group_passed("D "),

    "UnverifiedGoalInputsRejected":
        group_passed("E "),

    "HTTPStatusCounts": {
        str(status): sum(
            row["HTTP"] == status
            for row in REQUESTS
        )

        for status in (200, 400, 422, 500)
    },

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

    "SyntheticAssessmentOnly": True,

    "FrontendGoalUITested": False,

    "Errors": ERRORS,

    "FailedTests": [
        row

        for row in RESULTS

        if row["Status"] == "FAIL"
    ],

    "Output": str(OUTPUT),

    "ReadyForI1E": OK
}

for name, value in {

    "REPORT.json": REPORT,

    "TEST_RESULTS.json": RESULTS,

    "RAW_VALIDATION_RESPONSES.json": REQUESTS

}.items():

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

    print("I.1.D.2 PASS 140/140")

    print("GOAL BEHAVIOR VALIDATION COMPLETED")

    print("READY FOR I.1.E")

else:

    print("I.1.D.2 REQUIRES REVIEW")

sys.exit(0 if OK else 1)