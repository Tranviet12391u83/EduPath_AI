import json
import math
import hashlib
import sys

from pathlib import Path
from collections import Counter

ROOT = Path(r"D:\EduPath_AI")
OUT = Path(__file__).resolve().parent

TESTS = ROOT / "Tests"

META = TESTS / "V25_02_I1D_FIX01_20261202_000849_307"

VALIDATE = TESTS / "V25_02_I1D2A_FIX02_20261202_001925_414"

GENERATE = TESTS / "V25_02_I1D2B_20261202_002018_889"

PREVIOUS = TESTS / "V25_02_I1D2B_FIX01_20261202_002110_729"

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

RESULTS = []
MATRIX = []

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

def check(major, duration, name, condition, detail=None):

    status = "PASS" if condition else "FAIL"

    RESULTS.append({
        "major": major,
        "duration_weeks": duration,
        "check": name,
        "status": status,
        "detail": detail
    })

    if not condition:
        print(
            f"FAIL | {major} | {duration} | "
            f"{name} | {detail}"
        )

def number(value):

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )

def nonnegative(value):
    return number(value) and value >= 0

def integer(value):
    return type(value) is int and value >= 0

def text(value):
    return isinstance(value, str) and bool(value.strip())

def close(a, b):
    return (
        number(a)
        and number(b)
        and math.isclose(
            a, b,
            rel_tol=1e-8,
            abs_tol=0.02
        )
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

previous = load(PREVIOUS / "REPORT.json")

responses = load(
    PREVIOUS / "DURATION_RESPONSES.json"
)

contracts = load(
    GENERATE / "CONTRACTS.json"
)

goal_matrix = load(META / "GOAL_MATRIX.json")

majors = {x["Major"] for x in goal_matrix}

legacy = {
    x["Major"]
    for x in goal_matrix
    if x["Engine"] == "LEGACY"
}

before = db_state()

print("=" * 65)
print("V25.02.I.1.D.2.C")
print("ROADMAP OUTPUT & REGRESSION VALIDATION")
print("=" * 65)

print("\n=== CHECKPOINT REGRESSION ===")

def global_check(name, condition, detail=None):
    check("GLOBAL", 0, name, condition, detail)
    print(
        ("PASS" if condition else "FAIL"),
        "-", name
    )

global_check(
    "Goal metadata checkpoint",
    len(majors) == 20
    and all(
        x.get("Status") == "PASS"
        for x in goal_matrix
    )
    and sum(
        x.get("GoalGroups", 0)
        for x in goal_matrix
    ) == 6
    and sum(
        x.get("GoalOptions", 0)
        for x in goal_matrix
    ) == 34
)

validation_report = load(
    VALIDATE / "REPORT.json"
)

global_check(
    "Validate checkpoint 104/104",
    validation_report.get("status") == "PASS"
    and validation_report.get("pass") == 104
    and validation_report.get("total") == 104
    and validation_report.get("fail") == 0
    and validation_report.get("warn") == 0
)

generation_report = load(
    GENERATE / "REPORT.json"
)

global_check(
    "Generate checkpoint 144/144",
    generation_report.get("status") == "PASS"
    and generation_report.get("pass") == 144
    and generation_report.get("total") == 144
    and generation_report.get("fail") == 0
    and generation_report.get("warn") == 0
)

global_check(
    "Previous verification 12/12",
    previous.get("status") == "PASS"
    and previous.get("verification_pass") == 12
    and previous.get("verification_total") == 12
)

global_check(
    "Response count 60",
    isinstance(responses, list)
    and len(responses) == 60
)

expected_pairs = {
    (major, duration)
    for major in majors
    for duration in (4, 8, 12)
}

actual_pairs = Counter(
    (x["major"], x["duration_weeks"])
    for x in responses
)

global_check(
    "Exact major-duration matrix",
    set(actual_pairs) == expected_pairs
    and all(
        count == 1
        for count in actual_pairs.values()
    )
)

global_check(
    "SQLite baseline preserved",
    before == previous.get("sqlite_current")
    and before.get(DB.name) ==
    "EF56505F573CCB80F8AB3DBEB105E02599CD4749AF56D7CD97C2C1DC28B3D790"
)

print("\n=== ROADMAP CONTENT VALIDATION ===")

for row in responses:

    major = row["major"]
    duration = row["duration_weeks"]

    start = len(RESULTS)

    def c(name, condition, detail=None):
        check(
            major, duration,
            name, condition, detail
        )

    body = row.get("response", {})

    if not isinstance(body, dict):
        c("Response object", False, type(body).__name__)
        continue

    roadmap = body.get("roadmap", {})

    if not isinstance(roadmap, dict):
        c("Roadmap object", False)
        continue

    contract = contracts.get(
        major, {}
    ).get("contract", {})

    weeks = roadmap.get("weeks", [])

    skills = roadmap.get(
        "skill_allocation_summary", []
    )

    allocation = roadmap.get(
        "allocation_summary", {}
    )

    deferred = roadmap.get(
        "deferred_task_queue", []
    )

    if not isinstance(weeks, list):
        c("Weeks array", False)
        continue

    if not isinstance(skills, list):
        c("Skills array", False)
        continue

    if not isinstance(allocation, dict):
        c("Allocation object", False)
        continue

    if not isinstance(deferred, list):
        c("Deferred queue array", False)
        continue

    if not all(
        isinstance(w, dict)
        and isinstance(w.get("tasks"), list)
        for w in weeks
    ):
        c("Week structure", False)
        continue

    if not all(
        isinstance(s, dict)
        for s in skills
    ):
        c("Skill structure", False)
        continue

    tasks = [
        task
        for week in weeks
        for task in week["tasks"]
    ]

    week_hours = [
        week.get("total_hours")
        for week in weeks
    ]

    total_hours = roadmap.get("total_hours")

    active_count = roadmap.get("total_tasks")

    deferred_count = roadmap.get(
        "deferred_task_count"
    )

    c(
        "01 Response success",
        body.get("status") == "success",
        body.get("status")
    )

    c(
        "02 Student data not saved",
        body.get("student_data_saved") is False
    )

    c(
        "03 Major identity",
        roadmap.get("major_id") == major
    )

    c(
        "04 Program code",
        text(contract.get("program_code"))
        and roadmap.get("program_code") ==
            contract.get("program_code")
    )

    c(
        "05 Requested duration",
        roadmap.get("duration_weeks") == duration
    )

    c(
        "06 Exact week count",
        len(weeks) == duration,
        len(weeks)
    )

    c(
        "07 Sequential week numbers",
        [w.get("week") for w in weeks]
        == list(range(1, duration + 1))
    )

    c(
        "08 Valid task objects",
        all(
            isinstance(t, dict) and bool(t)
            for t in tasks
        )
    )

    c(
        "09 Active task count",
        integer(active_count)
        and active_count == len(tasks),
        {
            "reported": active_count,
            "actual": len(tasks)
        }
    )

    c(
        "10 Nonempty roadmap",
        len(tasks) > 0
    )

    c(
        "11 Requested weekly hours",
        close(
            roadmap.get("requested_weekly_hours"),
            5
        )
    )

    c(
        "12 Valid weekly hours",
        nonnegative(roadmap.get("weekly_hours"))
    )

    c(
        "13 Valid total hours",
        nonnegative(total_hours)
    )

    valid_week_hours = all(
        nonnegative(h) for h in week_hours
    )

    c(
        "14 Valid week hours",
        valid_week_hours
    )

    c(
        "15 Week hours reconcile",
        valid_week_hours
        and close(
            sum(week_hours),
            total_hours
        ),
        {
            "week_hours": week_hours,
            "total_hours": total_hours
        }
    )

    c(
        "16 Total time budget",
        nonnegative(total_hours)
        and total_hours <= duration * 5 + 0.02
    )

    c(
        "17 Weekly time budget",
        valid_week_hours
        and all(
            h <= 5.02
            for h in week_hours
        ),
        week_hours
    )

    c(
        "18 Deferred task count",
        integer(deferred_count)
        and deferred_count == len(deferred)
    )

    c(
        "19 Allocation active tasks",
        allocation.get("active_tasks") == len(tasks)
    )

    c(
        "20 Allocation deferred tasks",
        allocation.get("deferred_tasks") ==
            len(deferred)
    )

    c(
        "21 Allocation hours",
        close(
            allocation.get("allocated_hours"),
            total_hours
        )
    )

    c(
        "22 Skill summary present",
        len(skills) > 0
    )

    skill_ids = [
        s.get("skill_id")
        for s in skills
    ]

    c(
        "23 Unique skill identifiers",
        all(text(x) for x in skill_ids)
        and len(skill_ids) == len(set(skill_ids))
    )

    skill_counts_valid = all(
        integer(s.get("active_tasks"))
        and integer(s.get("deferred_tasks"))
        and integer(s.get("total_tasks"))
        for s in skills
    )

    c(
        "24 Skill task counts reconcile",
        skill_counts_valid
        and all(
            s["active_tasks"] +
            s["deferred_tasks"] ==
            s["total_tasks"]
            for s in skills
        )
    )

    c(
        "25 Skill active task sum",
        skill_counts_valid
        and sum(
            s["active_tasks"] for s in skills
        ) == len(tasks)
    )

    c(
        "26 Skill deferred task sum",
        skill_counts_valid
        and sum(
            s["deferred_tasks"] for s in skills
        ) == len(deferred)
    )

    skill_hours_valid = all(
        nonnegative(s.get("allocated_hours"))
        for s in skills
    )

    c(
        "27 Skill allocated hours",
        skill_hours_valid
        and close(
            sum(
                s["allocated_hours"]
                for s in skills
            ),
            total_hours
        )
    )

    c(
        "28 Roadmap fingerprint",
        text(roadmap.get("roadmap_fingerprint"))
    )

    c(
        "29 Base fingerprint",
        text(
            roadmap.get(
                "base_roadmap_fingerprint"
            )
        )
    )

    c(
        "30 Duration fingerprint",
        text(
            roadmap.get(
                "duration_roadmap_fingerprint"
            )
        )
    )

    c(
        "31 Engine versions",
        all(
            text(roadmap.get(key))
            for key in (
                "schema_version",
                "engine_version",
                "duration_engine_version",
                "skill_task_engine_version"
            )
        )
    )

    c(
        "32 Goal verification field",
        type(
            roadmap.get("goal_choices_verified")
        ) is bool
    )

    c(
        "33 Legacy goal verification",
        major not in legacy
        or roadmap.get("goal_choices_verified") is True
    )

    c(
        "34 Legacy preservation",
        major not in legacy
        or allocation.get("legacy_preserved") is True
    )

    source = roadmap.get("source_record", {})

    c(
        "35 Source record identity",
        isinstance(source, dict)
        and source.get("major_id") == major
    )

    local = RESULTS[start:]

    passed = sum(
        x["status"] == "PASS"
        for x in local
    )

    status = (
        "PASS"
        if passed == 35 and len(local) == 35
        else "FAIL"
    )

    MATRIX.append({
        "major": major,
        "duration_weeks": duration,
        "weeks": len(weeks),
        "active_tasks": len(tasks),
        "deferred_tasks": len(deferred),
        "total_hours": total_hours,
        "skills": len(skills),
        "goal_choices_verified":
            roadmap.get("goal_choices_verified"),
        "source_engine":
            roadmap.get("source_engine"),
        "pass": passed,
        "total": len(local),
        "status": status
    })

    print(
        f"{status:4} | {major:15} | "
        f"{duration:2} weeks | "
        f"Tasks: {len(tasks):3} | "
        f"Deferred: {len(deferred):3} | "
        f"Hours: {str(total_hours):7} | "
        f"{passed}/{len(local)}"
    )

print("\n=== FINAL REGRESSION ===")

after = db_state()

global_check(
    "SQLite unchanged during audit",
    before == after
)

global_check(
    "All 60 roadmaps audited",
    len(MATRIX) == 60
)

global_check(
    "All roadmap content checks PASS",
    len(MATRIX) == 60
    and all(
        x["status"] == "PASS"
        for x in MATRIX
    )
)

passed = sum(
    x["status"] == "PASS"
    for x in RESULTS
)

failed = len(RESULTS) - passed

roadmap_pass = sum(
    x["status"] == "PASS"
    for x in MATRIX
)

expected_checks = 60 * 35 + 10

final = (
    "PASS"
    if failed == 0
    and len(RESULTS) == expected_checks
    and roadmap_pass == 60
    else "FAIL"
)

failures = [
    x for x in RESULTS
    if x["status"] == "FAIL"
]

report = {
    "stage": "V25.02.I.1.D.2.C",
    "status": final,
    "majors": len(majors),
    "roadmaps_expected": 60,
    "roadmaps_audited": len(MATRIX),
    "roadmaps_pass": roadmap_pass,
    "checks_expected": expected_checks,
    "checks_total": len(RESULTS),
    "checks_pass": passed,
    "checks_fail": failed,
    "sqlite_unchanged": before == after,
    "sqlite_before": before,
    "sqlite_after": after,
    "api_calls": 0,
    "source_modified": False
}

save("REPORT.json", report)
save("ROADMAP_MATRIX.json", MATRIX)
save("TEST_RESULTS.json", RESULTS)
save("FAILURES.json", failures)

print("\n" + "=" * 65)
print("FINAL SUMMARY")
print("=" * 65)

print("Majors:", len(majors), "/20")
print("Roadmaps audited:", len(MATRIX), "/60")
print("Roadmaps PASS:", roadmap_pass, "/60")
print("Expected checks:", expected_checks)
print("Actual checks:", len(RESULTS))
print("PASS:", passed)
print("FAIL:", failed)
print("SQLite unchanged:", before == after)
print("API calls: 0")
print("Report folder:", OUT)

print(
    f"\nI.1.D.2.C {final} "
    f"{passed}/{expected_checks}"
)

if final == "PASS":
    print("I.1.D.2 COMPLETED")
    print("READY FOR I.1.E")
else:
    print("REVIEW FAILURES.json")

sys.exit(0 if final == "PASS" else 1)

