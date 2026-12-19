import os
import sys
import json
import hashlib
import shutil
import importlib.util

from pathlib import Path
from copy import deepcopy

ROOT = Path(os.environ["EP_ROOT"])
BACKUP = Path(os.environ["EP_BACKUP"])
OUTPUT = Path(os.environ["EP_OUTPUT"])
TARGET = Path(os.environ["EP_TARGET"])

sys.path.insert(0, str(ROOT / "06_Backend"))

tests = []
matrix = []
samples = {}

def check(name, ok, detail=""):

    tests.append({
        "Name": name,
        "Status": "PASS" if ok else "FAIL",
        "Detail": str(detail)
    })

    if not ok:
        print(f"FAIL: {name} | {detail}")

    return bool(ok)


def sha(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def write_json(path, value):

    path.write_text(
        json.dumps(
            value,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )


print("===== V25.02.E =====")

print("\n[1/6] BACKUP AND PROTECTION")

protected_names = [
    "06_Backend/main.py",
    "06_Backend/eaut_unified_data_v25.py",
    "06_Backend/eaut_roadmap_input_v25.py",
    "06_Backend/eaut_unified_roadmap_engine_v25.py",
    "06_Backend/eaut_roadmap_duration_v25.py",
    "06_Backend/eaut_multimajor_engine.py",
    "01_Data/config/it_plan_generator.py",
    "01_Data/config/thermal_plan_generator.py",
    "07_Frontend/eaut.html",
    "Start_EduPath_AI_EAUT.bat",
    "08_Database/edupath_k14.sqlite3"
]

protected = {
    name: sha(ROOT / name)
    for name in protected_names
}

previous_exists = TARGET.is_file()

if previous_exists:

    shutil.copy2(
        TARGET,
        BACKUP / TARGET.name
    )

    if sha(TARGET) != sha(BACKUP / TARGET.name):
        raise RuntimeError("Backup mismatch")

write_json(
    BACKUP / "BACKUP_STATE.json",
    {
        "Target": str(TARGET),
        "PreviousExists": previous_exists,
        "PreviousSHA256": (
            sha(TARGET)
            if previous_exists else None
        ),
        "Protected": protected
    }
)

check("Backup verified", True)

print("PASS: Backup and protection")

print("\n[2/6] LOAD STAGED MODULE")

stage = OUTPUT / TARGET.name

spec = importlib.util.spec_from_file_location(
    "skill_task_staged",
    stage
)

module = importlib.util.module_from_spec(spec)

spec.loader.exec_module(module)

engine = module.SkillTaskAllocationEngine()

check(
    "Module version",
    module.VERSION == "25.02.E"
)

print("PASS: Module loaded")

print("\n[3/6] RESCHEDULING UNIT TESTS")

fixture = [
    {
        "week": 1,
        "total_hours": 1,
        "tasks": [
            {
                "task_id": "T1",
                "skill_id": "S1",
                "self_rating": 2,
                "hours": 1
            }
        ],
        "deferred_tasks": [
            {
                "task_id": "T2",
                "skill_id": "S2",
                "self_rating": 1,
                "hours": 0
            }
        ]
    },
    {
        "week": 2,
        "total_hours": 0.5,
        "tasks": [
            {
                "task_id": "T3",
                "skill_id": "S3",
                "self_rating": 3,
                "hours": 0.5
            }
        ],
        "deferred_tasks": []
    }
]

original = deepcopy(fixture)

weeks, moved = module.redistribute_deferred(
    fixture, 1
)

check("Reschedule available capacity", moved == 1)

check(
    "Rescheduled destination",
    weeks[1]["tasks"][-1]["task_id"] == "T2"
)

check(
    "Original week preserved",
    weeks[1]["tasks"][-1]["original_week"] == 1
)

check(
    "No weekly overflow",
    all(w["total_hours"] <= 1 for w in weeks)
)

check(
    "Input fixture unchanged",
    fixture == original
)

full = deepcopy(fixture)

full[1]["tasks"][0]["hours"] = 1

full[1]["total_hours"] = 1

weeks, moved = module.redistribute_deferred(
    full, 1
)

check("Full capacity no movement", moved == 0)

check(
    "Deferred task retained",
    weeks[0]["deferred_tasks"][0]["task_id"]
    == "T2"
)

print("PASS: Rescheduling tests completed")

print("\n[4/6] ALL-MAJOR MATRIX")

majors = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS",
    "FOOD_NUTRITION", "BUSINESS",
    "MARKETING", "BANKING", "ACCOUNTING",
    "LAW", "ENGLISH", "HOTEL",
    "TOURISM", "PHARMACY", "NURSING"
]

generated = 0
active_total = 0
deferred_total = 0
rescheduled_total = 0

for major in majors:

    contract = engine.validator.get_contract(
        major
    )

    scores = {
        key: index % 5 + 1
        for index, key in enumerate(
            contract["required_score_ids"]
        )
    }

    goals = {
        key: values[0]
        for key, values in
        engine.get_goal_options(major).items()
    }

    count = 0

    for duration in [4, 8, 12]:

        for hours in [1, 1.5, 5, 10, 40]:

            label = f"{major}/{duration}w/{hours}h"

            try:

                plan = engine.generate(
                    major,
                    scores,
                    duration,
                    hours,
                    goals
                )

                base = engine.engine.generate(
                    major,
                    scores,
                    duration,
                    hours,
                    goals
                )

                active, deferred = (
                    module.collect_tasks(
                        plan["weeks"]
                    )
                )

                old_active, old_deferred = (
                    module.collect_tasks(
                        base["weeks"]
                    )
                )

                summary = plan["allocation_summary"]

                skills = plan[
                    "skill_allocation_summary"
                ]

                legacy = major in {
                    "IT", "THERMAL"
                }

                ids = [
                    t["task_id"]
                    for t in active + deferred
                ]

                old_ids = [
                    t["task_id"]
                    for t in old_active + old_deferred
                ]

                check(
                    label + " task conservation",
                    sorted(ids) == sorted(old_ids)
                )

                check(
                    label + " unique tasks",
                    len(ids) == len(set(ids))
                )

                check(
                    label + " active count",
                    len(active) == plan["total_tasks"]
                )

                check(
                    label + " deferred count",
                    len(deferred)
                    == plan["deferred_task_count"]
                )

                check(
                    label + " queue count",
                    len(plan["deferred_task_queue"])
                    == len(deferred)
                )

                check(
                    label + " queue identity",
                    {
                        t["task_id"]
                        for t in
                        plan["deferred_task_queue"]
                    } == {
                        t["task_id"]
                        for t in deferred
                    }
                )

                check(
                    label + " weekly budget",
                    all(
                        w["total_hours"] <= hours
                        for w in plan["weeks"]
                    )
                )

                check(
                    label + " exact week totals",
                    all(
                        sum(
                            t["hours"]
                            for t in w["tasks"]
                        ) == w["total_hours"]
                        for w in plan["weeks"]
                    )
                )

                check(
                    label + " total budget",
                    plan["total_hours"]
                    <= duration * hours
                )

                check(
                    label + " skill task totals",
                    sum(
                        s["total_tasks"]
                        for s in skills
                    ) == len(ids)
                )

                check(
                    label + " skill hour totals",
                    sum(
                        s["allocated_hours"]
                        for s in skills
                    ) == plan["total_hours"]
                )

                check(
                    label + " priority order",
                    [
                        s["self_rating"]
                        for s in skills
                    ] == sorted(
                        s["self_rating"]
                        for s in skills
                    )
                )

                check(
                    label + " task UID preserved",
                    {
                        t["task_id"]: t["task_uid"]
                        for t in active + deferred
                    } == {
                        t["task_id"]: t["task_uid"]
                        for t in
                        old_active + old_deferred
                    }
                )

                check(
                    label + " deterministic",
                    plan == engine.generate(
                        major,
                        scores,
                        duration,
                        hours,
                        goals
                    )
                )

                if legacy:

                    check(
                        label + " legacy preserved",
                        plan["weeks"] == base["weeks"]
                        and
                        plan["roadmap_fingerprint"]
                        == base["roadmap_fingerprint"]
                    )

                else:

                    check(
                        label + " scheduled weeks",
                        all(
                            t["scheduled_week"]
                            == w["week"]
                            for w in plan["weeks"]
                            for t in w["tasks"]
                        )
                    )

                    check(
                        label + " minimum duration",
                        all(
                            t["hours"] >= 0.5
                            for t in active
                        )
                    )

                    check(
                        label + " capacity status",
                        summary["status"] == (
                            "CAPACITY_LIMITED"
                            if deferred
                            else "FULLY_ALLOCATED"
                        )
                    )

                generated += 1
                count += 1

                active_total += len(active)
                deferred_total += len(deferred)

                rescheduled_total += summary[
                    "rescheduled_tasks"
                ]

                matrix.append({
                    "Major": major,
                    "Weeks": duration,
                    "WeeklyHours": hours,
                    **summary
                })

                if duration == 8 and hours == 5:
                    samples[major] = plan

            except Exception as error:

                check(label, False, repr(error))

    print(
        f"{major}: {count}/15 plans generated",
        flush=True
    )

check("300 plans generated", generated == 300)

check("20 major samples", len(samples) == 20)

print("\n[5/6] PROTECTED FILE VERIFICATION")

for relative, original_hash in protected.items():

    check(
        f"Protected {relative}",
        sha(ROOT / relative) == original_hash
    )

write_json(
    OUTPUT / "SKILL_TASK_ALLOCATION_MATRIX.json",
    matrix
)

write_json(
    OUTPUT / "SKILL_TASK_ALLOCATION_SAMPLES.json",
    samples
)

print("\n[6/6] INSTALLATION GATE")

failed = sum(
    t["Status"] == "FAIL"
    for t in tests
)

installed = False

if failed == 0:

    temporary = TARGET.with_suffix(
        ".py.installing"
    )

    try:

        shutil.copy2(stage, temporary)

        if sha(stage) != sha(temporary):
            raise RuntimeError(
                "Staged copy mismatch"
            )

        os.replace(temporary, TARGET)

        if sha(TARGET) != sha(stage):
            raise RuntimeError(
                "Installed file mismatch"
            )

        installed = True

        check("Module installed", True)

    except Exception as error:

        if previous_exists:

            shutil.copy2(
                BACKUP / TARGET.name,
                TARGET
            )

        elif TARGET.exists():

            TARGET.unlink()

        check(
            "Module installed",
            False,
            repr(error)
        )

    finally:

        if temporary.exists():
            temporary.unlink()

else:

    print("INSTALLATION BLOCKED")

passed = sum(
    t["Status"] == "PASS"
    for t in tests
)

failed = sum(
    t["Status"] == "FAIL"
    for t in tests
)

report = {
    "Version": "25.02.E",
    "Status": (
        "PASS"
        if installed and failed == 0
        else "FAIL"
    ),
    "Pass": passed,
    "Warn": 0,
    "Fail": failed,
    "Total": len(tests),
    "MajorsVerified": len(samples),
    "RoadmapsGenerated": generated,
    "ActiveTasks": active_total,
    "DeferredTasks": deferred_total,
    "RescheduledTasks": rescheduled_total,
    "SkillTaskModuleInstalled": installed,
    "TaskIdentityPreserved": (
        installed and failed == 0
    ),
    "LegacyEnginePreserved": (
        installed and failed == 0
    ),
    "SyntheticDataOnly": True,
    "StudentDataSaved": False,
    "APIRegistered": False,
    "FrontendConnected": False,
    "TargetPath": str(TARGET),
    "TargetSHA256": (
        sha(TARGET) if installed else None
    ),
    "BackupPath": str(BACKUP),
    "OutputPath": str(OUTPUT),
    "Tests": tests
}

write_json(
    OUTPUT / "V25_02_E_AUDIT.json",
    report
)

print("\n===== V25.02.E FINAL REPORT =====")

for key, value in report.items():

    if key != "Tests":
        print(f"{key}: {value}")

sys.exit(
    0 if report["Status"] == "PASS" else 1
)