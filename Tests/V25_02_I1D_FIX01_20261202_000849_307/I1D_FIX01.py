import sys
import json
import hashlib
import sqlite3
import urllib.request

from pathlib import Path

VERSION = "25.02.I.1.D.FIX01"

ROOT = Path(r"D:\EduPath_AI")
OUTPUT = Path(sys.argv[1])
PREVIOUS = Path(sys.argv[2])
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

EXPECTED_GOALS = {
    "IT": {
        "IT10": [
            "Phát triển phần mềm và Web",
            "Trí tuệ nhân tạo và Khoa học dữ liệu",
            "Mạng máy tính và An toàn thông tin",
            "Cơ sở dữ liệu và Hệ thống thông tin",
            "Kiểm thử và Công nghệ phần mềm",
            "Chưa xác định"
        ],
        "IT11": [
            "Củng cố kiến thức nền tảng",
            "Xây dựng dự án thực hành",
            "Nâng cao kỹ năng lập trình",
            "Chuẩn bị thực tập",
            "Chuẩn bị việc làm"
        ],
        "IT12": [
            "Lập trình",
            "Cơ sở dữ liệu",
            "Phát triển Web",
            "Mạng máy tính",
            "Trí tuệ nhân tạo",
            "Công nghệ phần mềm"
        ]
    },
    "THERMAL": {
        "T10": [
            "Điều hòa không khí và thông gió",
            "Hệ thống lạnh công nghiệp",
            "Thiết kế hệ thống HVAC",
            "Bảo trì và vận hành thiết bị",
            "Năng lượng và tiết kiệm năng lượng",
            "Chưa xác định"
        ],
        "T11": [
            "Củng cố kiến thức cơ sở",
            "Nâng cao kỹ năng thực hành",
            "Học thiết kế và tính toán",
            "Chuẩn bị thực tập",
            "Chuẩn bị việc làm"
        ],
        "T12": [
            "Tính toán nhiệt",
            "Đọc bản vẽ kỹ thuật",
            "Thiết kế HVAC",
            "Vận hành và bảo trì",
            "An toàn kỹ thuật",
            "Tiếng Anh chuyên ngành"
        ]
    }
}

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

def expected_policy(major):

    return (
        "LEGACY_ENGINE_VALIDATION_REQUIRED"

        if major in LEGACY

        else "NO_VERIFIED_GOAL_SOURCE"
    )

def expected_coverage(major):

    return (
        "LEGACY_SOURCE_VERIFIED"

        if major in LEGACY

        else "NO_VERIFIED_GOAL_SOURCE"
    )

def valid_options(options):

    if not isinstance(options, dict):
        return False

    for key, values in options.items():

        if not isinstance(key, str):
            return False

        if not key.strip():
            return False

        if not isinstance(values, list):
            return False

        if not values:
            return False

        if not all(
            isinstance(value, str)
            and bool(value.strip())
            and value == value.strip()
            and "\ufffd" not in value

            for value in values
        ):
            return False

        if len(values) != len(set(values)):
            return False

    return True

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
print("EXACT GOAL SCHEMA VALIDATION")
print()

OLD_REPORT = read_json(
    PREVIOUS / "REPORT.json"
)

OLD_GOALS = read_json(
    PREVIOUS / "RAW_GOALS.json"
)

CONTRACT_REPORT = read_json(
    CONTRACT_PATH / "REPORT.json"
)

CONTRACTS = read_json(
    CONTRACT_PATH / "RAW_CONTRACTS.json"
)

BEFORE = snapshot()

# =========================================
# A. CHECKPOINT - 10 TESTS
# =========================================

check(
    "A01 Project root",
    ROOT.is_dir()
)

check(
    "A02 SQLite database",
    DB.is_file()
)

check(
    "A03 Previous goal report",
    OLD_REPORT.get("Version")
    == "25.02.I.1.D"
)

check(
    "A04 Previous result 141/182",

    OLD_REPORT.get("Pass") == 141

    and OLD_REPORT.get("Fail") == 41

    and OLD_REPORT.get("Total") == 182
)

check(
    "A05 Previous stable responses",

    OLD_REPORT.get("StableResponses") == 20

    and OLD_REPORT.get("Errors") == []
)

check(
    "A06 Previous raw goals complete",
    set(OLD_GOALS) == set(MAJORS)
)

check(
    "A07 Contract checkpoint",

    CONTRACT_REPORT.get("Status") == "PASS"

    and CONTRACT_REPORT.get("Pass") == 330

    and CONTRACT_REPORT.get("Fail") == 0
)

check(
    "A08 Contract catalog complete",
    set(CONTRACTS) == set(MAJORS)
)

check(
    "A09 Previous database protection",
    OLD_REPORT.get("DatabaseUnchanged") is True
)

check(
    "A10 Previous source protection",
    OLD_REPORT.get("SourceUnchanged") is True
)

if any(
    row["Status"] == "FAIL"
    for row in RESULTS
):

    write_json(
        "PREFLIGHT_RESULTS.json",
        RESULTS
    )

    print("I.1.D FIX01 PREFLIGHT FAIL")
    sys.exit(1)

# =========================================
# B. 20 MAJORS x 10 TESTS = 200
# =========================================

for major in MAJORS:

    print()
    print("==========", major, "==========")

    start = len(RESULTS)

    contract = CONTRACTS[major]["contract"]

    expected = EXPECTED_GOALS.get(
        major, {}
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

    payload = (
        first
        if isinstance(first, dict)
        else {}
    )

    options = payload.get("goal_options")

    coverage = payload.get("coverage")

    option_count = (
        sum(
            len(values)
            for values in options.values()
            if isinstance(values, list)
        )

        if isinstance(options, dict)
        else 0
    )

    group_count = (
        len(options)
        if isinstance(options, dict)
        else 0
    )

    stable = (
        first is not None
        and second is not None
        and first == second
    )

    old = OLD_GOALS[major]

    check(
        f"{major} 01 First HTTP success",
        status1 == 200
    )

    check(
        f"{major} 02 Second HTTP success",
        status2 == 200
    )

    check(
        f"{major} 03 Success envelope",

        isinstance(first, dict)

        and payload.get("status") == "success"
    )

    check(
        f"{major} 04 Stable response",
        stable
    )

    check(
        f"{major} 05 Previous response preserved",

        first is not None

        and first == old.get("First")

        and second == old.get("Second")
    )

    check(
        f"{major} 06 Goal options schema",
        valid_options(options)
    )

    check(
        f"{major} 07 Coverage",

        coverage == expected_coverage(major),

        coverage
    )

    check(
        f"{major} 08 Contract alignment",

        contract.get("major_id") == major

        and contract.get("goal_choices_policy")
        == expected_policy(major)

        and coverage == expected_coverage(major)
    )

    check(
        f"{major} 09 Exact goal groups",

        isinstance(options, dict)

        and set(options) == set(expected),

        group_count
    )

    check(
        f"{major} 10 Exact goal options",

        isinstance(options, dict)

        and options == expected,

        f"Options={option_count}"
    )

    passed = sum(
        row["Status"] == "PASS"
        for row in RESULTS[start:]
    )

    MATRIX.append({
        "Major": major,

        "Engine": contract.get("engine"),

        "Coverage": coverage,

        "GoalGroups": group_count,

        "GoalOptions": option_count,

        "Stable": stable,

        "Pass": passed,

        "Total": 10,

        "Status": (
            "PASS" if passed == 10 else "FAIL"
        )
    })

# =========================================
# C. LEGACY OPTIONS - 34 TESTS
# =========================================

for major in ["IT", "THERMAL"]:

    payload = RAW_GOALS[major]["First"]

    options = (
        payload.get("goal_options", {})

        if isinstance(payload, dict)

        else {}
    )

    if not isinstance(options, dict):
        options = {}

    for goal_id, expected in (
        EXPECTED_GOALS[major].items()
    ):

        actual = options.get(goal_id, [])

        if not isinstance(actual, list):
            actual = []

        for index, value in enumerate(expected):

            check(
                f"{major} {goal_id} Option {index + 1}",

                index < len(actual)

                and actual[index] == value,

                value
            )

# =========================================
# D. GLOBAL CONSISTENCY - 8 TESTS
# =========================================

check(
    "D01 All majors tested",
    len(MATRIX) == 20
)

check(
    "D02 All responses stable",

    len(MATRIX) == 20

    and all(
        row["Stable"]
        for row in MATRIX
    )
)

check(
    "D03 Verified legacy coverage exact",

    {
        row["Major"]

        for row in MATRIX

        if row["Coverage"]
        == "LEGACY_SOURCE_VERIFIED"

    } == LEGACY
)

check(
    "D04 Unsupported goal coverage exact",

    {
        row["Major"]

        for row in MATRIX

        if row["Coverage"]
        == "NO_VERIFIED_GOAL_SOURCE"

    } == set(MAJORS) - LEGACY
)

check(
    "D05 Exactly six legacy goal groups",

    sum(
        row["GoalGroups"]
        for row in MATRIX
    ) == 6
)

check(
    "D06 Exactly 34 verified options",

    sum(
        row["GoalOptions"]
        for row in MATRIX
    ) == 34
)

check(
    "D07 No unverified goal options",

    all(
        row["GoalGroups"] == 0

        and row["GoalOptions"] == 0

        for row in MATRIX

        if row["Major"] not in LEGACY
    )
)

check(
    "D08 All major validations passed",

    len(MATRIX) == 20

    and all(
        row["Status"] == "PASS"
        for row in MATRIX
    )
)

# =========================================
# E. DATA PROTECTION - 8 TESTS
# =========================================

try:

    integrity = integrity_check()

except Exception as exc:

    integrity = [str(exc)]

AFTER = snapshot()

check(
    "E01 SQLite integrity",
    integrity == ["ok"],
    integrity
)

check(
    "E02 Database SHA256 unchanged",

    BEFORE["Database"] is not None

    and BEFORE["Database"]
    == AFTER["Database"]
)

check(
    "E03 WAL unchanged",
    BEFORE["WAL"] == AFTER["WAL"]
)

check(
    "E04 Journal unchanged",
    BEFORE["Journal"] == AFTER["Journal"]
)

check(
    "E05 Backend unchanged",

    bool(BEFORE["Backend"])

    and BEFORE["Backend"]
    == AFTER["Backend"]
)

check(
    "E06 Frontend unchanged",

    bool(BEFORE["Frontend"])

    and BEFORE["Frontend"]
    == AFTER["Frontend"]
)

check(
    "E07 Unified data unchanged",

    bool(BEFORE["UnifiedData"])

    and BEFORE["UnifiedData"]
    == AFTER["UnifiedData"]
)

check(
    "E08 Launcher unchanged",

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
    PASSED == 260

    and FAILED == 0

    and len(RESULTS) == 260

    and BEFORE == AFTER

    and not ERRORS
)

REPORT = {
    "Version": VERSION,

    "Status": "PASS" if OK else "FAIL",

    "Pass": PASSED,

    "Warn": 0,

    "Fail": FAILED,

    "Skipped": 260 - len(RESULTS),

    "Total": 260,

    "PreviousPassed": 141,

    "PreviousFailed": 41,

    "MajorsTested": len(MATRIX),

    "MajorChecksPassed": sum(
        row["Status"] == "PASS"
        for row in MATRIX
    ),

    "LegacyVerifiedMajors": sum(
        row["Coverage"] == "LEGACY_SOURCE_VERIFIED"
        and row["Status"] == "PASS"

        for row in MATRIX
    ),

    "MultiMajorEmptyGoalsVerified": sum(
        row["Major"] not in LEGACY

        and row["Coverage"]
        == "NO_VERIFIED_GOAL_SOURCE"

        and row["GoalOptions"] == 0

        and row["Status"] == "PASS"

        for row in MATRIX
    ),

    "GoalGroups": sum(
        row["GoalGroups"]
        for row in MATRIX
    ),

    "GoalOptions": sum(
        row["GoalOptions"]
        for row in MATRIX
    ),

    "StableResponses": sum(
        row["Stable"]
        for row in MATRIX
    ),

    "SchemaPaths": [
        "$.goal_options",
        "$.coverage"
    ],

    "GoalMajorIdentityFieldPresent": False,

    "IndependentResponseMajorIdentityVerified": False,

    "GoalLabelsMatchObservedBaseline": all(
        row["Status"] == "PASS"

        for row in RESULTS[210:244]
    ),

    "DatabaseUnchanged": all(
        BEFORE[key] == AFTER[key]

        for key in [
            "Database", "WAL", "Journal"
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

    "GoalPOSTValidationTested": False,

    "FrontendGoalUITested": False,

    "RoadmapGenerationRequested": False,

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
        f"Groups={row['GoalGroups']} "
        f"Options={row['GoalOptions']} "
        f"PASS={row['Pass']}/10 "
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

    print("I.1.D FIX01 PASS 260/260")

    print("GOAL METADATA VALIDATION COMPLETED")

    print("READY FOR I.1.D.2")

else:

    print("I.1.D FIX01 FAIL")

sys.exit(0 if OK else 1)