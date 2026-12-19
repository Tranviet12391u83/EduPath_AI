import json
import hashlib
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(r"D:\EduPath_AI")

PREVIOUS = ROOT / "Tests" / (
    "V25_02_I1D2B_20261202_002018_889"
)

CHECKPOINT = ROOT / "Tests" / (
    "V25_02_I1D_FIX01_20261202_000849_307"
)

OUT = Path(__file__).resolve().parent

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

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

report = load(PREVIOUS / "REPORT.json")
results = load(PREVIOUS / "TEST_RESULTS.json")
contracts = load(PREVIOUS / "CONTRACTS.json")
matrix = load(CHECKPOINT / "GOAL_MATRIX.json")

if not isinstance(results, list):
    raise RuntimeError("TEST_RESULTS must be a list")

majors = {row["Major"] for row in matrix}

legacy = {
    row["Major"]
    for row in matrix
    if row["Engine"] == "LEGACY"
}

print("\n=== JSON ARRAY VERIFICATION ===")
print("JSON type:", type(results).__name__)
print("Actual records:", len(results))
print("Expected records: 144")

checks = {}

def check(name, condition):
    checks[name] = bool(condition)
    print(
        ("PASS" if condition else "FAIL"),
        "-", name
    )

print("\n=== CORE VERIFICATION ===")

check(
    "Previous report PASS",
    report.get("status") == "PASS"
)

check(
    "Actual record count 144",
    len(results) == 144
)

check(
    "All HTTP tests PASS",
    all(
        x.get("status") == "PASS"
        and x.get("actual") == x.get("expected")
        for x in results
    )
)

check(
    "Previous counters consistent",
    report.get("pass") == 144
    and report.get("total") == 144
    and report.get("fail") == 0
    and report.get("warn") == 0
)

check(
    "Major coverage 20/20",
    len(majors) == 20
    and {x["major"] for x in results} == majors
    and report.get("majors_covered") == 20
)

check(
    "Correct Generate endpoint",
    report.get("endpoint") ==
    "/api/eaut/v25/roadmap/generate"
)

common = {
    "VALID_BASELINE",
    "GENERATE_4_WEEKS",
    "GENERATE_12_WEEKS",
    "MISSING_GOALS",
    "NULL_GOALS",
    "EMPTY_GOALS",
    "UNKNOWN_GOAL_GROUP"
}

legacy_extra = {
    "PARTIAL_GOALS",
    "INVALID_GOAL_VALUE"
}

expected_pairs = {
    (major, case)
    for major in majors
    for case in (
        common | legacy_extra
        if major in legacy
        else common
    )
}

actual_pairs = Counter(
    (x["major"], x["case"])
    for x in results
)

check(
    "Exact test matrix without duplicates",
    len(expected_pairs) == 144
    and set(actual_pairs) == expected_pairs
    and all(
        count == 1
        for count in actual_pairs.values()
    )
)

def expected_http(row):
    case = row["case"]
    major = row["major"]

    if case in (
        "VALID_BASELINE",
        "GENERATE_4_WEEKS",
        "GENERATE_12_WEEKS"
    ):
        return 200

    if case in (
        "MISSING_GOALS",
        "NULL_GOALS",
        "EMPTY_GOALS"
    ):
        return 422 if major in legacy else 200

    return 422

check(
    "Goal behavior policy consistent",
    all(
        x.get("actual") == expected_http(x)
        for x in results
    )
)

print("\n=== DURATION COVERAGE ===")

duration_cases = {
    4: "GENERATE_4_WEEKS",
    8: "VALID_BASELINE",
    12: "GENERATE_12_WEEKS"
}

coverage = {}
duration_results = []

for weeks, case in duration_cases.items():

    rows = [
        x for x in results
        if x["case"] == case
        and x.get("actual") == 200
        and x.get("status") == "PASS"
    ]

    covered = {x["major"] for x in rows}

    coverage[str(weeks)] = {
        "records": len(rows),
        "unique_majors": len(covered)
    }

    check(
        f"{weeks}-week HTTP coverage 20/20",
        len(rows) == 20
        and covered == majors
    )

    for row in rows:
        duration_results.append({
            "major": row["major"],
            "duration_weeks": weeks,
            "response": row["response"]
        })

print("\n=== SQLITE VERIFICATION ===")

def db_state():
    state = {}

    for suffix in ("", "-wal", "-shm", "-journal"):
        path = Path(str(DB) + suffix)

        state[path.name] = (
            hashlib.sha256(
                path.read_bytes()
            ).hexdigest().upper()
            if path.exists()
            else None
        )

    return state

current = db_state()

check(
    "SQLite and sidecar files unchanged",
    report.get("sqlite_unchanged") is True
    and report.get("sqlite_before")
        == report.get("sqlite_after")
        == current
    and current.get(DB.name) == EXPECTED_HASH
)

print("\n=== RESPONSE STRUCTURE SAMPLES ===")

def describe(value, depth=0):

    if depth >= 5:
        return type(value).__name__

    if isinstance(value, dict):
        return {
            key: describe(item, depth + 1)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return {
            "type": "list",
            "count": len(value),
            "first_item": (
                describe(value[0], depth + 1)
                if value else None
            )
        }

    return type(value).__name__

samples = {}

for major in ("IT", "THERMAL", "MECH"):

    rows = [
        x for x in duration_results
        if x["major"] == major
        and x["duration_weeks"] == 8
    ]

    if len(rows) != 1:
        continue

    body = rows[0]["response"]

    samples[major] = body

    print("\nMAJOR:", major)

    print(
        json.dumps(
            describe(body),
            ensure_ascii=True,
            indent=2
        )
    )

passed = sum(checks.values())
total = len(checks)

final = "PASS" if passed == total else "FAIL"

fixed_report = {
    "stage": "V25.02.I.1.D.2.B.FIX01",
    "status": final,
    "http_tests": len(results),
    "http_pass": sum(
        x.get("status") == "PASS"
        for x in results
    ),
    "majors_covered": len({
        x["major"] for x in results
    }),
    "duration_coverage": coverage,
    "duration_responses": len(duration_results),
    "verification_pass": passed,
    "verification_total": total,
    "checks": checks,
    "sqlite_current": current,
    "api_calls": 0,
    "source_modified": False,
    "output_content_validated": False
}

save("REPORT.json", fixed_report)
save("RESPONSE_SAMPLES.json", samples)
save("DURATION_RESPONSES.json", duration_results)

print("\n" + "=" * 65)
print("FINAL VERIFICATION")
print("=" * 65)

print("HTTP tests:", len(results))
print("Majors:", len(majors))

for weeks, item in coverage.items():
    print(
        f"{weeks}-week HTTP coverage:",
        f'{item["unique_majors"]}/20'
    )

print("Duration responses:", len(duration_results))
print(f"Final checks: {passed}/{total}")
print("API calls: 0")
print("Report folder:", OUT)

if final == "PASS":
    print("\nI.1.D.2.B FIX01 PASS")
    print("GENERATE HTTP PASS 144/144")
    print("READY FOR I.1.D.2.C")
else:
    print("\nI.1.D.2.B FIX01 FAIL")

sys.exit(0 if final == "PASS" else 1)

