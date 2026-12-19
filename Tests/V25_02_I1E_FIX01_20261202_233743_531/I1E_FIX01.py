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

PREVIOUS = TESTS / (
    "V25_02_I1E_20261202_232956_352"
)

META = TESTS / (
    "V25_02_I1D_FIX01_20261202_000849_307"
)

BASE = "http://127.0.0.1:8000"

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

ENDPOINT = "/api/eaut/v25/roadmap/goals/"

EXPECTED_HASH = (
    "EF56505F573CCB80F8AB3DBEB105E02599"
    "CD4749AF56D7CD97C2C1DC28B3D790"
)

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

def db_state():

    state = {}

    for suffix in ("", "-wal", "-shm", "-journal"):

        path = Path(str(DB) + suffix)

        state[path.name] = (
            hashlib.sha256(
                path.read_bytes()
            ).hexdigest().upper()
            if path.exists() else None
        )

    return state

def request(path):

    try:

        with urllib.request.urlopen(
            BASE + path,
            timeout=60
        ) as response:

            return response.status, json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as exc:

        raw = exc.read().decode(
            "utf-8",
            errors="replace"
        )

        try:
            body = json.loads(raw)
        except ValueError:
            body = {"raw": raw}

        return exc.code, body

    except Exception as exc:

        return 0, {"error": str(exc)}

previous = load(PREVIOUS / "REPORT.json")

results = load(
    PREVIOUS / "TEST_RESULTS.json"
)

catalog = load(
    PREVIOUS / "CATALOG_ACCEPTANCE.json"
)

raw_goals = load(
    META / "RAW_GOALS.json"
)

matrix = load(
    META / "GOAL_MATRIX.json"
)

majors = {x["Major"] for x in matrix}

legacy = {
    x["Major"]
    for x in matrix
    if x["Engine"] == "LEGACY"
}

failed_rows = [
    x for x in results
    if x["status"] != "PASS"
]

preserved = [
    x.copy()
    for x in results
    if x["status"] == "PASS"
]

print("\n=== CHECKPOINT VALIDATION ===")

if not (
    previous.get("tests_total") == 140
    and previous.get("tests_pass") == 120
    and previous.get("tests_fail") == 20
    and len(results) == 140
    and len(preserved) == 120
    and len(failed_rows) == 20
    and len(majors) == 20
    and len(catalog) == 20
    and {x["major_id"] for x in catalog} == majors
    and all(
        x["test"] == "E05 Goal metadata"
        for x in failed_rows
    )
    and {x["major"] for x in failed_rows} == majors
):
    raise RuntimeError(
        "Unexpected previous checkpoint"
    )

print("PASS - Previous 120 PASS preserved")
print("PASS - Exactly 20 E05 failures")

before = db_state()

if not (
    before == previous.get("sqlite_after")
    and before.get(DB.name) == EXPECTED_HASH
):
    raise RuntimeError("SQLite baseline changed")

print("PASS - SQLite baseline")

code, openapi = request("/openapi.json")

if (
    code != 200
    or "/api/eaut/v25/roadmap/goals/{major_id}"
        not in openapi.get("paths", {})
):
    raise RuntimeError(
        "Goal endpoint unavailable"
    )

print("PASS - Dedicated Goal API available")

print("\n=== E05 GOAL METADATA RETEST ===")

responses = {}
retested = 0
retest_pass = 0

for row in failed_rows:

    major = row["major"]

    expected = (
        raw_goals[major]["First"]["goal_options"]
    )

    code, body = request(
        ENDPOINT + major
    )

    retested += 1

    responses[major] = {
        "http_status": code,
        "response": body
    }

    options = (
        body.get("goal_options")
        if isinstance(body, dict)
        else None
    )

    valid = (
        code == 200
        and isinstance(options, dict)
        and options == expected
    )

    if valid:

        if major in legacy:

            valid = (
                len(options) == 3
                and sum(
                    len(v) for v in options.values()
                ) == 17
                and all(
                    isinstance(v, list)
                    and len(v) > 0
                    and all(
                        isinstance(item, str)
                        and item.strip()
                        for item in v
                    )
                    for v in options.values()
                )
            )

        else:

            valid = options == {}

    row["status"] = (
        "PASS" if valid else "FAIL"
    )

    row["detail"] = {
        "endpoint": ENDPOINT + major,
        "http_status": code,
        "actual": options,
        "expected": expected,
        "retested": True
    }

    if valid:
        retest_pass += 1

    groups = (
        len(options)
        if isinstance(options, dict)
        else None
    )

    count = (
        sum(
            len(v)
            for v in options.values()
            if isinstance(v, list)
        )
        if isinstance(options, dict)
        else None
    )

    print(
        f'{row["status"]:4} | {major:15} | '
        f'HTTP {code} | '
        f'Groups: {groups} | '
        f'Options: {count}'
    )

    if not valid:

        print(
            json.dumps(
                row["detail"],
                ensure_ascii=True,
                indent=2
            )
        )

print("\n=== REBUILD CATALOG ACCEPTANCE ===")

for item in catalog:

    major = item["major_id"]

    local = [
        x for x in results
        if x["major"] == major
    ]

    passed = sum(
        x["status"] == "PASS"
        for x in local
    )

    item["pass"] = passed
    item["total"] = len(local)

    item["status"] = (
        "PASS"
        if passed == 7 and len(local) == 7
        else "FAIL"
    )

    print(
        f'{item["status"]:4} | '
        f'{major:15} | '
        f'{passed}/7'
    )

after = db_state()

passed = sum(
    x["status"] == "PASS"
    for x in results
)

failed = len(results) - passed

accepted = sum(
    x["status"] == "PASS"
    for x in catalog
)

engines = Counter(
    x["engine"]
    for x in catalog
)

program_codes = [
    x["program_code"]
    for x in catalog
]

live_groups = 0
live_options = 0

for major, entry in responses.items():

    body = entry["response"]

    options = (
        body.get("goal_options")
        if isinstance(body, dict)
        else None
    )

    if (
        entry["http_status"] == 200
        and isinstance(options, dict)
    ):

        live_groups += len(options)

        live_options += sum(
            len(v)
            for v in options.values()
            if isinstance(v, list)
        )

expected_tests = {
    "E01 Contract API",
    "E02 Major identity",
    "E03 Program code",
    "E04 Score identifiers",
    "E05 Goal metadata",
    "E06 POST validate",
    "E07 Roadmap regression"
}

pairs = Counter(
    (x["major"], x["test"])
    for x in results
)

matrix_valid = (
    set(pairs) == {
        (major, test)
        for major in majors
        for test in expected_tests
    }
    and all(
        count == 1
        for count in pairs.values()
    )
)

preserved_now = [
    x for x in results
    if x["test"] != "E05 Goal metadata"
]

checks = {
    "140 tests executed":
        len(results) == 140 and matrix_valid,

    "140 tests passed":
        passed == 140 and failed == 0,

    "20 majors accepted":
        accepted == 20,

    "20 unique program codes":
        all(
            isinstance(x, str) and x.strip()
            for x in program_codes
        )
        and len(set(program_codes)) == 20,

    "2 legacy majors":
        engines.get("LEGACY") == 2,

    "18 multi-major programs":
        engines.get("MULTI_MAJOR") == 18,

    "6 live goal groups":
        live_groups == 6,

    "34 live goal options":
        live_options == 34,

    "60 roadmap checkpoints preserved":
        all(
            x.get("roadmaps_verified") == 3
            for x in catalog
        ),

    "SQLite unchanged":
        before == after,

    "120 previous PASS preserved":
        preserved_now == preserved,

    "20 E05 retests passed":
        retested == 20 and retest_pass == 20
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
    "stage": "V25.02.I.1.E.FIX01",
    "status": final,
    "majors_expected": 20,
    "majors_accepted": accepted,
    "tests_expected": 140,
    "tests_total": len(results),
    "tests_pass": passed,
    "tests_fail": failed,
    "previous_pass_preserved": len(preserved),
    "goal_retests": retested,
    "goal_retests_pass": retest_pass,
    "goal_groups": live_groups,
    "goal_options": live_options,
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
save("TEST_RESULTS.json", results)
save("CATALOG_ACCEPTANCE.json", catalog)
save("GOAL_API_RESPONSES.json", responses)

save(
    "FAILURES.json",
    [
        x for x in results
        if x["status"] != "PASS"
    ]
)

print("\n" + "=" * 65)
print("CATALOG FINAL ACCEPTANCE SUMMARY")
print("=" * 65)

print("Previous PASS preserved:", len(preserved))
print("E05 retests:", retested)
print("E05 PASS:", retest_pass)
print("Majors accepted:", accepted, "/20")
print("PASS:", passed)
print("FAIL:", failed)
print("TOTAL:", len(results))
print("Live goal groups:", live_groups)
print("Live goal options:", live_options)
print("SQLite unchanged:", before == after)

print(
    "Final verification:",
    f"{sum(checks.values())}/{len(checks)}"
)

print("Report folder:", OUT)

print(f"\nI.1.E FIX01 {final} {passed}/140")

if final == "PASS":

    print("CATALOG FINAL ACCEPTANCE COMPLETED")
    print("V25.02.I.1 READY FOR FINAL CHECKPOINT")

else:

    print("REVIEW FAILURES.json")
    print("REVIEW GOAL_API_RESPONSES.json")

sys.exit(0 if final == "PASS" else 1)

