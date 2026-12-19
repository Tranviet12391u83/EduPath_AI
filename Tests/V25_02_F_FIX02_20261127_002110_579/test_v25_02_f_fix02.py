import os
import sys
import json
import hashlib
import shutil
import importlib
import importlib.util

from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(os.environ["EP_ROOT"])
BACKUP = Path(os.environ["EP_BACKUP"])
OUTPUT = Path(os.environ["EP_OUTPUT"])
TARGET = Path(os.environ["EP_TARGET"])

MAIN = ROOT / "06_Backend/main.py"

PREFIX = "/api/eaut/v25/roadmap"

BEGIN = "# EP_UNIFIED_ROADMAP_V25_BEGIN"
END = "# EP_UNIFIED_ROADMAP_V25_END"

tests = []
matrix = []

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

def check(name, ok, detail=""):

    tests.append({
        "Name": name,
        "Status": "PASS" if ok else "FAIL",
        "Detail": str(detail)
    })

    if not ok:
        print(f"FAIL: {name} | {detail}")

    return bool(ok)

def require(ok, message):

    if not ok:
        raise RuntimeError(message)


print("===== V25.02.F =====")

print("\n[1/7] BACKUP AND PROTECTION")

shutil.copy2(MAIN, BACKUP / "main.py")

require(
    sha(MAIN) == sha(BACKUP / "main.py"),
    "main.py backup mismatch"
)

previous_exists = TARGET.is_file()

if previous_exists:

    shutil.copy2(
        TARGET,
        BACKUP / TARGET.name
    )

    require(
        sha(TARGET) == sha(BACKUP / TARGET.name),
        "Router backup mismatch"
    )

protected_names = [
    "06_Backend/eaut_unified_data_v25.py",
    "06_Backend/eaut_unified_data_router_v25.py",
    "06_Backend/eaut_roadmap_input_v25.py",
    "06_Backend/eaut_unified_roadmap_engine_v25.py",
    "06_Backend/eaut_roadmap_duration_v25.py",
    "06_Backend/eaut_skill_task_allocation_v25.py",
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

write_json(
    BACKUP / "BACKUP_STATE.json",
    {
        "MainSHA256": sha(MAIN),
        "RouterPreviouslyExisted": previous_exists,
        "Protected": protected
    }
)

check("Backup verified", True)

print("PASS: Backup verified")

print("\n[2/7] LOAD EXISTING BACKEND")

backend = importlib.import_module(
    "06_Backend.main"
)

app = backend.app

from copy import deepcopy

before_document = deepcopy(app.openapi())
before = before_document["paths"]

old_paths = {
    path: data
    for path, data in before.items()
    if not path.startswith(PREFIX + "/")
}

check(
    "Existing API inventory",
    len(old_paths) == 32,
    len(old_paths)
)

source = MAIN.read_text(
    encoding="utf-8-sig"
)

require(
    source.count(BEGIN) == source.count(END),
    "Invalid existing registration markers"
)

require(
    source.count(BEGIN) <= 1,
    "Duplicate registration markers"
)

print("PASS: Existing backend loaded")

print("\n[3/7] LOAD STAGED ROUTER")

stage = OUTPUT / TARGET.name

spec = importlib.util.spec_from_file_location(
    "roadmap_router_staged",
    stage
)

module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)

# Remove only prior marked router registrations
# from this isolated test application.
if BEGIN in source:

    app.router.routes[:] = [
        route for route in app.router.routes
        if not getattr(
            route, "path", ""
        ).startswith(PREFIX + "/")
    ]

app.include_router(module.router)
app.openapi_schema = None

after_document = deepcopy(app.openapi())
after = after_document["paths"]

new_paths = {
    path for path in after
    if path.startswith(PREFIX + "/")
}

check("Six new API paths", len(new_paths) == 6)

check("Total API paths", len(after) == 38)

print("\n[FIX02] SEMANTIC OPENAPI COMPARISON")


def resolve_pointer(document, reference):

    if not reference.startswith("#/"):
        raise ValueError(
            "Unsupported external reference: "
            + reference
        )

    value = document

    for part in reference[2:].split("/"):

        key = part.replace(
            "~1", "/"
        ).replace(
            "~0", "~"
        )

        if isinstance(value, list):
            value = value[int(key)]
        else:
            value = value[key]

    return value


def normalize_schema(
    value,
    document,
    active_refs=()
):

    if isinstance(value, list):

        return [
            normalize_schema(
                item,
                document,
                active_refs
            )
            for item in value
        ]

    if not isinstance(value, dict):
        return value

    if "$ref" in value:

        reference = value["$ref"]

        if reference in active_refs:

            return {
                "__recursive_ref_depth__": (
                    len(active_refs)
                    - active_refs.index(reference)
                ),
                "__siblings__": {
                    key: normalize_schema(
                        item,
                        document,
                        active_refs
                    )
                    for key, item in value.items()
                    if key != "$ref"
                }
            }

        resolved = resolve_pointer(
            document,
            reference
        )

        normalized = normalize_schema(
            resolved,
            document,
            active_refs + (reference,)
        )

        siblings = {
            key: normalize_schema(
                item,
                document,
                active_refs
            )
            for key, item in value.items()
            if key != "$ref"
        }

        return {
            "__resolved_reference__": normalized,
            "__siblings__": siblings
        }

    return {
        key: normalize_schema(
            item,
            document,
            active_refs
        )
        for key, item in value.items()
    }


def collect_differences(
    old,
    new,
    location="",
    result=None
):

    if result is None:
        result = []

    if type(old) is not type(new):

        result.append({
            "Location": location,
            "Before": old,
            "After": new
        })

        return result

    if isinstance(old, dict):

        keys = sorted(
            set(old) | set(new)
        )

        for key in keys:

            child = location + "/" + key

            if key not in old:

                result.append({
                    "Location": child,
                    "Change": "ADDED",
                    "After": new[key]
                })

            elif key not in new:

                result.append({
                    "Location": child,
                    "Change": "REMOVED",
                    "Before": old[key]
                })

            else:

                collect_differences(
                    old[key],
                    new[key],
                    child,
                    result
                )

    elif isinstance(old, list):

        if len(old) != len(new):

            result.append({
                "Location": location,
                "BeforeLength": len(old),
                "AfterLength": len(new)
            })

        for index, pair in enumerate(
            zip(old, new)
        ):

            collect_differences(
                pair[0],
                pair[1],
                location + "/" + str(index),
                result
            )

    elif old != new:

        result.append({
            "Location": location,
            "Before": old,
            "After": new
        })

    return result


comparison = []

raw_changed = 0
semantic_changed = 0

for path, old_contract in old_paths.items():

    new_contract = after.get(path)

    if new_contract is None:

        semantic_changed += 1

        comparison.append({
            "Path": path,
            "Status": "FAIL",
            "Reason": "API path removed"
        })

        continue

    raw_equal = (
        old_contract == new_contract
    )

    if not raw_equal:
        raw_changed += 1

    try:

        old_normalized = normalize_schema(
            old_contract,
            before_document
        )

        new_normalized = normalize_schema(
            new_contract,
            after_document
        )

        differences = collect_differences(
            old_normalized,
            new_normalized
        )

        semantic_equal = not differences

        if not semantic_equal:
            semantic_changed += 1

        comparison.append({
            "Path": path,
            "RawEqual": raw_equal,
            "SemanticEqual": semantic_equal,
            "Status": (
                "PASS"
                if semantic_equal
                else "FAIL"
            ),
            "Differences": differences
        })

        if not semantic_equal:

            print(
                "FAIL: Contract changed:",
                path
            )

            for item in differences[:10]:

                print(
                    json.dumps(
                        item,
                        ensure_ascii=False
                    )
                )

        elif not raw_equal:

            print(
                "PASS: Equivalent resolved schema:",
                path
            )

    except Exception as error:

        semantic_changed += 1

        comparison.append({
            "Path": path,
            "Status": "FAIL",
            "Reason": repr(error)
        })


# Preserve global OpenAPI metadata and security
# configuration as well.
global_keys = (
    set(before_document)
    | set(after_document)
) - {"paths", "components"}

global_before = {
    key: before_document[key]
    for key in global_keys
    if key in before_document
}

global_after = {
    key: after_document[key]
    for key in global_keys
    if key in after_document
}

global_differences = collect_differences(
    global_before,
    global_after
)

old_security = before_document.get(
    "components", {}
).get("securitySchemes", {})

new_security = after_document.get(
    "components", {}
).get("securitySchemes", {})

security_differences = collect_differences(
    old_security,
    new_security
)

write_json(
    OUTPUT / "OPENAPI_BEFORE.json",
    before_document
)

write_json(
    OUTPUT / "OPENAPI_AFTER.json",
    after_document
)

write_json(
    OUTPUT / "API_CONTRACT_COMPARISON_FIX02.json",
    {
        "ExistingPaths": len(old_paths),
        "RawChangedPaths": raw_changed,
        "SemanticChangedPaths": semantic_changed,
        "GlobalDifferences": global_differences,
        "SecurityDifferences": security_differences,
        "Comparisons": comparison
    }
)

print("Existing API paths:", len(old_paths))
print("Raw changed paths:", raw_changed)
print("Semantic changed paths:", semantic_changed)
print("Global differences:", len(global_differences))
print("Security differences:", len(security_differences))

check(
    "Existing API contracts preserved",
    semantic_changed == 0
    and len(old_paths) == 32
    and not global_differences
    and not security_differences,
    (
        f"RawChanged={raw_changed}; "
        f"SemanticChanged={semantic_changed}; "
        f"GlobalChanged={len(global_differences)}; "
        f"SecurityChanged={len(security_differences)}"
    )
)

client = TestClient(
    app,
    raise_server_exceptions=False
)

response = client.get(PREFIX + "/status")

check(
    "Roadmap status",
    response.status_code == 200
    and response.json().get("status") == "ready"
    and response.json().get("major_count") == 20
)

response = client.get(PREFIX + "/majors")

check(
    "Major catalog",
    response.status_code == 200
    and response.json().get("total") == 20
)

print("PASS: Staged router loaded")

print("\n[4/7] ALL-MAJOR API MATRIX")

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
verified_majors = set()
valid_payload = None

for major in majors:

    contract_response = client.get(
        PREFIX + "/contract/" + major
    )

    goal_response = client.get(
        PREFIX + "/goals/" + major
    )

    if not check(
        major + " contract",
        contract_response.status_code == 200
    ):
        continue

    if not check(
        major + " goals",
        goal_response.status_code == 200
    ):
        continue

    contract = contract_response.json()[
        "contract"
    ]

    options = goal_response.json()[
        "goal_options"
    ]

    scores = {
        key: index % 5 + 1
        for index, key in enumerate(
            contract["required_score_ids"]
        )
    }

    goals = {
        key: values[0]
        for key, values in options.items()
    }

    count = 0

    for duration in [4, 8, 12]:

        for hours in [1, 1.5, 5, 10, 40]:

            payload = {
                "major_id": major,
                "scores": scores,
                "duration_weeks": duration,
                "weekly_hours": hours,
                "goal_choices": goals
            }

            label = f"{major}/{duration}w/{hours}h"

            validation = client.post(
                PREFIX + "/validate",
                json=payload
            )

            check(
                label + " validate",
                validation.status_code == 200
                and validation.json().get(
                    "status"
                ) == "valid",
                validation.status_code
            )

            response = client.post(
                PREFIX + "/generate",
                json=payload
            )

            if not check(
                label + " generate",
                response.status_code == 200,
                response.status_code
            ):
                continue

            data = response.json()
            plan = data["roadmap"]

            check(
                label + " correct major",
                plan["major_id"] == major
            )

            check(
                label + " duration",
                len(plan["weeks"]) == duration
            )

            check(
                label + " total hours",
                plan["total_hours"]
                == duration * hours
            )

            check(
                label + " weekly limit",
                all(
                    w["total_hours"] <= hours
                    for w in plan["weeks"]
                )
            )

            check(
                label + " no student save",
                data["student_data_saved"] is False
            )

            check(
                label + " allocation summary",
                "allocation_summary" in plan
                and "skill_allocation_summary" in plan
            )

            check(
                label + " task conservation",
                plan["total_tasks"]
                + plan["deferred_task_count"]
                == plan["allocation_summary"][
                    "source_tasks"
                ]
            )

            matrix.append({
                "Major": major,
                "Weeks": duration,
                "WeeklyHours": hours,
                "ActiveTasks": plan["total_tasks"],
                "DeferredTasks": plan[
                    "deferred_task_count"
                ],
                "HTTP": response.status_code
            })

            generated += 1
            count += 1

            if valid_payload is None:
                valid_payload = payload

    if count == 15:
        verified_majors.add(major)

    print(
        f"{major}: {count}/15 API plans",
        flush=True
    )

check("300 API roadmaps", generated == 300)

check(
    "20 majors verified",
    len(verified_majors) == 20
)

print("\n[5/7] INVALID INPUT TESTS")

for suffix in ["contract", "goals"]:

    response = client.get(
        PREFIX + "/" + suffix + "/UNKNOWN_MAJOR"
    )

    check(
        "Unknown major " + suffix,
        response.status_code == 404
    )

require(
    valid_payload is not None,
    "No valid payload available"
)

invalid_cases = [
    ("Unknown major", {"major_id": "UNKNOWN"}, 404),
    ("Invalid duration", {"duration_weeks": 7}, 422),
    ("Invalid hours", {"weekly_hours": 0}, 422),
    ("Fractional step", {"weekly_hours": 1.25}, 422),
    ("Boolean hours", {"weekly_hours": True}, 422),
    ("Missing scores", {"scores": {}}, 422),
    ("Extra field", {"unexpected": 1}, 422)
]

for name, changes, expected in invalid_cases:

    payload = {
        **valid_payload,
        **changes
    }

    for endpoint in ["validate", "generate"]:

        response = client.post(
            PREFIX + "/" + endpoint,
            json=payload
        )

        check(
            name + " " + endpoint,
            response.status_code == expected,
            response.status_code
        )

for endpoint in [
    "/api/eaut/programs",
    "/api/eaut/v25/status"
]:

    response = client.get(endpoint)

    check(
        "Existing endpoint " + endpoint,
        response.status_code == 200
    )

print("\n[6/7] PROTECTED FILE VERIFICATION")

for relative, digest in protected.items():

    check(
        "Protected " + relative,
        sha(ROOT / relative) == digest
    )

check(
    "Main unchanged before installation",
    sha(MAIN) == sha(BACKUP / "main.py")
)

write_json(
    OUTPUT / "ROADMAP_API_MATRIX.json",
    matrix
)

write_json(
    OUTPUT / "ROADMAP_API_OPENAPI.json",
    {
        path: after[path]
        for path in sorted(new_paths)
    }
)

print("\n[7/7] INSTALLATION GATE")

failed = sum(
    t["Status"] == "FAIL"
    for t in tests
)

installed = False

if failed == 0:

    registration = (
        "\n\n" + BEGIN + "\n"
        "from eaut_unified_roadmap_router_v25 "
        "import router as ep_roadmap_router_v25\n"
        "app.include_router(ep_roadmap_router_v25)\n"
        + END + "\n"
    )

    if BEGIN in source:

        start = source.index(BEGIN)
        finish = source.index(END) + len(END)

        updated = (
            source[:start]
            + registration.strip()
            + source[finish:]
        )

    else:

        updated = source.rstrip() + registration

    compile(updated, str(MAIN), "exec")

    temp_router = TARGET.with_suffix(
        ".py.installing"
    )

    temp_main = MAIN.with_suffix(
        ".py.installing"
    )

    try:

        shutil.copy2(stage, temp_router)

        require(
            sha(temp_router) == sha(stage),
            "Staged router hash mismatch"
        )

        temp_main.write_text(
            updated,
            encoding="utf-8"
        )

        os.replace(temp_router, TARGET)
        os.replace(temp_main, MAIN)

        # Verify actual installed files in a fresh process.
        import subprocess

        verify_code = """
import importlib
app = importlib.import_module(
    '06_Backend.main'
).app
paths = app.openapi()['paths']
assert len(paths) == 38
assert len([
    p for p in paths
    if p.startswith('/api/eaut/v25/roadmap/')
]) == 6
print('PASS: Installed backend imports')
"""

        subprocess.run(
            [sys.executable, "-c", verify_code],
            cwd=ROOT,
            check=True,
            timeout=120
        )

        require(
            sha(TARGET) == sha(stage),
            "Installed router hash mismatch"
        )

        for relative, digest in protected.items():

            require(
                sha(ROOT / relative) == digest,
                "Protected file changed: " + relative
            )

        installed = True

        check("Installed backend verified", True)

    except Exception as error:

        shutil.copy2(
            BACKUP / "main.py",
            MAIN
        )

        if previous_exists:

            shutil.copy2(
                BACKUP / TARGET.name,
                TARGET
            )

        elif TARGET.exists():

            TARGET.unlink()

        check(
            "Installation rolled back",
            False,
            repr(error)
        )

    finally:

        for path in [temp_router, temp_main]:

            if path.exists():
                path.unlink()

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
    "Version": "25.02.F",
    "Status": (
        "PASS"
        if installed and failed == 0
        else "FAIL"
    ),
    "Pass": passed,
    "Warn": 0,
    "Fail": failed,
    "Total": len(tests),
    "MajorsVerified": len(verified_majors),
    "RoadmapsGenerated": generated,
    "ExistingAPIPaths": len(old_paths),
    "NewAPIPaths": len(new_paths),
    "TotalAPIPaths": len(after),
    "RouterInstalled": installed,
    "APIRegisteredInSource": installed,
    "LiveBackendVerified": False,
    "BackendRestartRequired": installed,
    "SyntheticDataOnly": True,
    "StudentDataSaved": False,
    "FrontendConnected": False,
    "BackupPath": str(BACKUP),
    "OutputPath": str(OUTPUT),
    "Tests": tests
}

write_json(
    OUTPUT / "V25_02_F_AUDIT.json",
    report
)

print("\n===== V25.02.F FINAL REPORT =====")

for key, value in report.items():

    if key != "Tests":
        print(f"{key}: {value}")

sys.exit(
    0 if report["Status"] == "PASS" else 1
)