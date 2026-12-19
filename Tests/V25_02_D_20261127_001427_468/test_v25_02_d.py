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
sys.path.insert(0, str(ROOT))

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
        print(
            f"FAIL: {name} | {detail}",
            flush=True
        )

    return bool(ok)

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def write_json(path, data):
    path.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

print("===== V25.02.D =====")

print("\n[1/6] BACKUP AND PROTECTION")

protected_names = [
    "06_Backend/main.py",
    "06_Backend/eaut_unified_data_v25.py",
    "06_Backend/eaut_roadmap_input_v25.py",
    "06_Backend/eaut_unified_roadmap_engine_v25.py",
    "06_Backend/eaut_multimajor_engine.py",
    "01_Data/config/it_plan_generator.py",
    "01_Data/config/thermal_plan_generator.py",
    "07_Frontend/eaut.html",
    "Start_EduPath_AI_EAUT.bat",
    "08_Database/edupath_k14.sqlite3"
]

protected = {}

for relative in protected_names:
    path = ROOT / relative

    if not path.is_file():
        raise RuntimeError(
            f"Protected file missing: {relative}"
        )

    protected[relative] = sha(path)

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

check("Backup state", True)

print("PASS: Backup and protection")

print("\n[2/6] LOAD STAGED MODULE")

stage = OUTPUT / TARGET.name

spec = importlib.util.spec_from_file_location(
    "duration_v25_staged",
    stage
)

module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

engine = module.PersonalizedRoadmapEngine()

check(
    "Module version",
    module.VERSION == "25.02.D"
)

print("PASS: Staged module loaded")

print("\n[3/6] ALLOCATION UNIT TESTS")

fixture = [
    {
        "task_id": "T1",
        "skill_id": "S1",
        "self_rating": 1
    },
    {
        "task_id": "T2",
        "skill_id": "S2",
        "self_rating": 3
    },
    {
        "task_id": "T3",
        "skill_id": "S3",
        "self_rating": 5
    }
]

original = deepcopy(fixture)

for units in range(2, 81):
    hours = units / 2

    result = module.allocate_week(
        fixture, hours
    )

    active = result["tasks"]
    deferred = result["deferred_tasks"]

    check(
        f"{hours}h exact allocation",
        sum(t["hours"] for t in active)
        == hours
    )

    check(
        f"{hours}h task conservation",
        len(active) + len(deferred) == 3
    )

    check(
        f"{hours}h minimum task duration",
        all(
            t["hours"] >= 0.5
            and t["hours"] * 2
                == int(t["hours"] * 2)
            for t in active
        )
    )

    check(
        f"{hours}h priority",
        all(
            active[i]["hours"]
            >= active[i + 1]["hours"]
            for i in range(len(active) - 1)
        )
    )

    check(
        f"{hours}h deterministic",
        result == module.allocate_week(
            fixture, hours
        )
    )

check("Input fixture unchanged", fixture == original)

for invalid in [
    0, 0.5, 1.25, 41,
    True, "5", float("nan")
]:
    try:
        module.allocate_week(fixture, invalid)
        rejected = False
    except module.RoadmapInputError:
        rejected = True

    check(
        f"Reject invalid hours {invalid}",
        rejected
    )

print("Completed: 79 valid time settings")

print("\n[4/6] ALL-MAJOR MATRIX")

major_ids = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS",
    "FOOD_NUTRITION", "BUSINESS",
    "MARKETING", "BANKING", "ACCOUNTING",
    "LAW", "ENGLISH", "HOTEL",
    "TOURISM", "PHARMACY", "NURSING"
]

generated = 0
tasks_generated = 0
deferred_total = 0

for major_id in major_ids:

    contract = engine.validator.get_contract(
        major_id
    )

    scores = {
        key: (index % 5) + 1
        for index, key in enumerate(
            contract["required_score_ids"]
        )
    }

    options = engine.get_goal_options(
        major_id
    )

    goals = {
        key: values[0]
        for key, values in options.items()
    }

    major_count = 0

    for duration in [4, 8, 12]:

        for hours in [1, 1.5, 5, 10, 40]:

            label = (
                f"{major_id}/{duration}w/{hours}h"
            )

            try:
                plan = engine.generate(
                    major_id,
                    scores,
                    duration,
                    hours,
                    goals
                )

                base = engine.engine.generate(
                    major_id,
                    scores,
                    duration,
                    hours,
                    goals
                )

                legacy = major_id in {
                    "IT", "THERMAL"
                }

                active = [
                    t
                    for w in plan["weeks"]
                    for t in w["tasks"]
                ]

                deferred = [
                    t
                    for w in plan["weeks"]
                    for t in w.get(
                        "deferred_tasks", []
                    )
                ]

                check(
                    label + " duration",
                    len(plan["weeks"]) == duration
                )

                check(
                    label + " weekly hours",
                    all(
                        w["total_hours"] == hours
                        for w in plan["weeks"]
                    )
                )

                check(
                    label + " total hours",
                    plan["total_hours"]
                    == duration * hours
                )

                check(
                    label + " active count",
                    len(active) == plan["total_tasks"]
                )

                check(
                    label + " task conservation",
                    len(active) + len(deferred)
                    == base["total_tasks"]
                )

                check(
                    label + " unique task IDs",
                    len({
                        t["task_uid"]
                        for t in active
                    }) == len(active)
                )

                check(
                    label + " deferred count",
                    len(deferred)
                    == plan["deferred_task_count"]
                )

                check(
                    label + " deterministic",
                    plan == engine.generate(
                        major_id,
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
                        and plan["roadmap_fingerprint"]
                        == base["roadmap_fingerprint"]
                    )
                else:
                    check(
                        label + " task durations",
                        all(
                            t["hours"] >= 0.5
                            and t["hours"] * 2
                                == int(t["hours"] * 2)
                            for t in active
                        )
                    )

                    check(
                        label + " source task IDs",
                        {
                            t["task_id"]
                            for t in active + deferred
                        } == {
                            t["task_id"]
                            for w in base["weeks"]
                            for t in w["tasks"]
                        }
                    )

                generated += 1
                major_count += 1
                tasks_generated += len(active)
                deferred_total += len(deferred)

                matrix.append({
                    "Major": major_id,
                    "Weeks": duration,
                    "WeeklyHours": hours,
                    "TotalHours": plan["total_hours"],
                    "ActiveTasks": len(active),
                    "DeferredTasks": len(deferred),
                    "Legacy": legacy
                })

                if duration == 8 and hours == 5:
                    samples[major_id] = plan

            except Exception as error:
                check(label, False, repr(error))

    print(
        f"{major_id}: "
        f"{major_count}/15 plans generated",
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
    OUTPUT / "PERSONALIZED_DURATION_MATRIX.json",
    matrix
)

write_json(
    OUTPUT / "PERSONALIZED_ROADMAP_SAMPLES.json",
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
    print(
        "INSTALLATION BLOCKED - tests failed"
    )

passed = sum(
    t["Status"] == "PASS"
    for t in tests
)

failed = sum(
    t["Status"] == "FAIL"
    for t in tests
)

summary = {
    "Version": "25.02.D",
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
    "TasksGenerated": tasks_generated,
    "DeferredTasks": deferred_total,
    "DurationModuleInstalled": installed,
    "AllMajorHoursSupported": (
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
    OUTPUT / "V25_02_D_AUDIT.json",
    summary
)

print("\n===== V25.02.D FINAL REPORT =====")

for key, value in summary.items():
    if key != "Tests":
        print(f"{key}: {value}")

sys.exit(
    0 if summary["Status"] == "PASS" else 1
)