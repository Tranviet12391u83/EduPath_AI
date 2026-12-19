import json
import hashlib
import sys
import urllib.request
import urllib.error

from pathlib import Path
from collections import Counter

ROOT = Path(r"D:\EduPath_AI")
TESTS = ROOT / "Tests"
OUT = Path(__file__).resolve().parent

BASE = "http://127.0.0.1:8000"

META = TESTS / "V25_02_I1D_FIX01_20261202_000849_307"

GENERATE = TESTS / "V25_02_I1D2B_20261202_002018_889"

PREVIOUS = TESTS / "V25_02_I1D2C_20261202_002233_746"

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

RESULTS = []
CATALOG = []

def load(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def save(name, data):
    (OUT / name).write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

def digest(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest().upper()

def db_state():
    state = {}

    for suffix in ("", "-wal", "-shm", "-journal"):

        path = Path(str(DB) + suffix)

        state[path.name] = (
            digest(path)
            if path.exists() else None
        )

    return state

def request(path, payload=None):

    data = None
    headers = {}

    if payload is not None:

        data = json.dumps(
            payload,
            ensure_ascii=False
        ).encode("utf-8")

        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers=headers
    )

    try:

        with urllib.request.urlopen(
            req,
            timeout=60
        ) as res:

            code = res.status
            raw = res.read().decode("utf-8")

    except urllib.error.HTTPError as exc:

        code = exc.code

        raw = exc.read().decode(
            "utf-8",
            errors="replace"
        )

    except Exception as exc:

        return 0, {"error": str(exc)}

    try:
        body = json.loads(raw)
    except ValueError:
        body = {"raw": raw}

    return code, body

def check(major, name, condition, detail=None):

    status = "PASS" if condition else "FAIL"

    RESULTS.append({
        "major": major,
        "test": name,
        "status": status,
        "detail": detail
    })

    if not condition:
        print(
            f"FAIL | {major} | {name} | {detail}"
        )

def text(value):
    return (
        isinstance(value, str)
        and bool(value.strip())
    )

previous = load(PREVIOUS / "REPORT.json")

if not (
    previous.get("status") == "PASS"
    and previous.get("checks_pass") == 2110
    and previous.get("checks_total") == 2110
    and previous.get("roadmaps_pass") == 60
    and previous.get("sqlite_unchanged") is True
):
    raise RuntimeError(
        "Previous checkpoint is not valid"
    )

matrix = load(META / "GOAL_MATRIX.json")

raw_goals = load(META / "RAW_GOALS.json")

old_contracts = load(
    GENERATE / "CONTRACTS.json"
)

roadmaps = load(
    PREVIOUS / "ROADMAP_MATRIX.json"
)

majors = {row["Major"] for row in matrix}

if len(matrix) != 20 or len(majors) != 20:
    raise RuntimeError("Expected 20 unique majors")

before = db_state()

if before != previous.get("sqlite_after"):
    raise RuntimeError("SQLite baseline changed")

print("PASS - Previous checkpoint 2110/2110")
print("PASS - SQLite baseline")
print("\n=== CATALOG FINAL ACCEPTANCE ===")

for row in matrix:

    major = row["Major"]
    engine = row["Engine"]
    legacy = engine == "LEGACY"

    start = len(RESULTS)

    def c(name, condition, detail=None):
        check(major, name, condition, detail)

    code, body = request(
        "/api/eaut/v25/roadmap/contract/" + major
    )

    if not isinstance(body, dict):
        body = {}

    contract = body.get("contract", body)

    if not isinstance(contract, dict):
        contract = {}

    old_body = old_contracts.get(major, {})

    old_contract = old_body.get(
        "contract",
        old_body
    )

    c(
        "E01 Contract API",
        code == 200 and bool(contract),
        code
    )

    c(
        "E02 Major identity",
        contract.get("major_id") == major
    )

    program_code = contract.get("program_code")

    c(
        "E03 Program code",
        text(program_code)
        and program_code ==
            old_contract.get("program_code"),
        program_code
    )

    ids = contract.get("required_score_ids", [])

    valid_ids = (
        isinstance(ids, list)
        and len(ids) == 9
        and all(text(x) for x in ids)
        and len(set(ids)) == 9
    )

    c(
        "E04 Score identifiers",
        valid_ids
        and ids ==
            old_contract.get("required_score_ids"),
        ids
    )

    expected_options = (
        raw_goals[major]["First"]["goal_options"]
    )

    options = contract.get("goal_options")

    if options is None:
        options = body.get("goal_options")

    metadata_valid = (
        isinstance(options, dict)
        and options == expected_options
    )

    if metadata_valid:

        metadata_valid = (
            len(options) == 3
            and all(
                isinstance(values, list)
                and len(values) > 0
                for values in options.values()
            )
            if legacy
            else len(options) == 0
        )

    c(
        "E05 Goal metadata",
        metadata_valid,
        {
            "actual": options,
            "expected": expected_options
        }
    )

    goals = {
        key: values[0]
        for key, values in expected_options.items()
        if values
    }

    if valid_ids:

        payload = {
            "major_id": major,
            "scores": {
                key: 3 for key in ids
            },
            "duration_weeks": 8,
            "weekly_hours": 5,
            "goal_choices": goals
        }

        validate_code, validate_body = request(
            "/api/eaut/v25/roadmap/validate",
            payload
        )

    else:

        validate_code = 0

        validate_body = {
            "error": "Invalid score identifiers"
        }

    c(
        "E06 POST validate",
        validate_code == 200,
        validate_body if validate_code != 200 else None
    )

    saved_roadmaps = [
        x for x in roadmaps
        if x["major"] == major
    ]

    roadmap_valid = (
        len(saved_roadmaps) == 3
        and {
            x["duration_weeks"]
            for x in saved_roadmaps
        } == {4, 8, 12}
        and all(
            x.get("status") == "PASS"
            and x.get("pass") == 35
            and x.get("total") == 35
            for x in saved_roadmaps
        )
    )

    c(
        "E07 Roadmap regression",
        roadmap_valid
    )

    local = RESULTS[start:]

    passed = sum(
        x["status"] == "PASS"
        for x in local
    )

    status = (
        "PASS"
        if passed == 7 and len(local) == 7
        else "FAIL"
    )

    CATALOG.append({
        "major_id": major,
        "program_code": program_code,
        "engine": engine,
        "score_count": len(ids) if isinstance(ids, list) else 0,
        "goal_groups": len(expected_options),
        "goal_options": sum(
            len(v) for v in expected_options.values()
        ),
        "roadmaps_verified": len(saved_roadmaps),
        "pass": passed,
        "total": len(local),
        "status": status
    })

    print(
        f"{status:4} | {major:15} | "
        f"{engine:12} | {passed}/7"
    )

after = db_state()

passed = sum(
    x["status"] == "PASS"
    for x in RESULTS
)

failed = len(RESULTS) - passed

accepted = sum(
    x["status"] == "PASS"
    for x in CATALOG
)

program_codes = [
    x["program_code"]
    for x in CATALOG
]

codes_unique = (
    all(text(x) for x in program_codes)
    and len(set(program_codes)) == 20
)

goal_groups = sum(
    x["goal_groups"]
    for x in CATALOG
)

goal_options = sum(
    x["goal_options"]
    for x in CATALOG
)

engines = Counter(
    x["engine"]
    for x in CATALOG
)

checks = {
    "140 tests executed": len(RESULTS) == 140,
    "140 tests passed": passed == 140,
    "20 majors accepted": accepted == 20,
    "20 unique program codes": codes_unique,
    "2 legacy majors": engines.get("LEGACY") == 2,
    "18 multi-major programs":
        engines.get("MULTI_MAJOR") == 18,
    "6 goal groups": goal_groups == 6,
    "34 goal options": goal_options == 34,
    "60 roadmap checkpoints": len(roadmaps) == 60,
    "SQLite unchanged": before == after
}

print("\n=== FINAL VERIFICATION ===")

for name, condition in checks.items():

    print(
        ("PASS" if condition else "FAIL"),
        "-", name
    )

final = (
    "PASS"
    if all(checks.values())
    else "FAIL"
)

report = {
    "stage": "V25.02.I.1.E",
    "status": final,
    "majors_expected": 20,
    "majors_accepted": accepted,
    "tests_expected": 140,
    "tests_total": len(RESULTS),
    "tests_pass": passed,
    "tests_fail": failed,
    "goal_groups": goal_groups,
    "goal_options": goal_options,
    "engines": dict(engines),
    "verification_pass": sum(checks.values()),
    "verification_total": len(checks),
    "checks": checks,
    "sqlite_unchanged": before == after,
    "sqlite_before": before,
    "sqlite_after": after,
    "source_modified": False
}

save("REPORT.json", report)

save("CATALOG_ACCEPTANCE.json", CATALOG)

save("TEST_RESULTS.json", RESULTS)

save(
    "FAILURES.json",
    [
        x for x in RESULTS
        if x["status"] != "PASS"
    ]
)

print("\n" + "=" * 65)
print("CATALOG FINAL ACCEPTANCE SUMMARY")
print("=" * 65)

print("Majors accepted:", accepted, "/20")
print("PASS:", passed)
print("FAIL:", failed)
print("TOTAL:", len(RESULTS))
print("Goal groups:", goal_groups)
print("Goal options:", goal_options)
print("SQLite unchanged:", before == after)

print(
    "Final verification:",
    f"{sum(checks.values())}/{len(checks)}"
)

print("Report folder:", OUT)

print(f"\nI.1.E {final} {passed}/140")

if final == "PASS":

    print("CATALOG FINAL ACCEPTANCE COMPLETED")
    print("V25.02.I.1 READY FOR FINAL CHECKPOINT")

else:

    print("REVIEW FAILURES.json")

sys.exit(0 if final == "PASS" else 1)

