import json
import hashlib
import sys
import time
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError

ROOT = Path(r"D:\EduPath_AI")
REPORT = Path(sys.argv[1])

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

def sha256(path):
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()

db_before = sha256(DB)

checks = []
responses = []
warnings = []

def check(name, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    checks.append({
        "check": name,
        "status": status,
        "detail": detail
    })
    print(f"{status} - {name} {detail}")

def request(base, path):
    started = time.perf_counter()

    try:
        with urlopen(base + path, timeout=10) as r:
            raw = r.read()
            status = r.status

        try:
            data = json.loads(raw)
        except Exception:
            data = None

        return {
            "path": path,
            "status": status,
            "ms": round(
                (time.perf_counter()-started)*1000, 2
            ),
            "data": data
        }

    except HTTPError as e:
        return {
            "path": path,
            "status": e.code,
            "data": None
        }

    except Exception as e:
        return {
            "path": path,
            "status": 0,
            "error": str(e),
            "data": None
        }

print("=" * 60)
print("FULL AUDIT 02 - BACKEND AND API HEALTH")
print("=" * 60)

base = None
schema = None

for port in [8000, 8001, 8080]:
    candidate = f"http://127.0.0.1:{port}"
    result = request(candidate, "/openapi.json")

    data = result.get("data")

    if (
        result["status"] == 200
        and isinstance(data, dict)
        and "paths" in data
        and "/api/eaut/v25/roadmap/status" in data["paths"]
    ):
        base = candidate
        schema = data
        break

check("EduPath backend detected", base is not None)

if not base:
    print("FAIL - Start EduPath normally and retry")
    sys.exit(1)

print("Backend:", base)
print("API title:", schema.get("info", {}).get("title"))
print("API version:", schema.get("info", {}).get("version"))

paths = schema.get("paths", {})

inventory = []

for path, methods in sorted(paths.items()):
    for method, operation in methods.items():
        if method.upper() not in {
            "GET", "POST", "PUT",
            "PATCH", "DELETE", "OPTIONS", "HEAD"
        }:
            continue

        inventory.append({
            "method": method.upper(),
            "path": path,
            "summary": operation.get("summary", ""),
            "tags": operation.get("tags", [])
        })

check("OpenAPI inventory", len(inventory) > 0)

print("\n=== ALL API ENDPOINTS ===")

for item in inventory:
    print(f'{item["method"]:7} {item["path"]}')

print("\nTotal operations:", len(inventory))

groups = {
    "Authentication": [
        "login", "register", "auth", "logout"
    ],
    "Student Profile": [
        "student", "profile", "academic"
    ],
    "AI Analysis": [
        "analysis", "predict", "risk",
        "cluster", "skill", "assessment"
    ],
    "Roadmap": [
        "roadmap", "learning-plan"
    ],
    "Progress": [
        "progress", "completion", "task"
    ],
    "Advisor": [
        "advisor", "teacher", "counselor"
    ],
    "Major Catalog": [
        "major", "program", "catalog"
    ],
    "Recommendation": [
        "recommend", "career", "suggest"
    ]
}

group_report = {}

print("\n=== API GROUPS ===")

for name, keywords in groups.items():
    matched = [
        item for item in inventory
        if any(
            word in item["path"].lower()
            for word in keywords
        )
    ]

    group_report[name] = matched

    print(f"{name:22} {len(matched):3} operations")

    if not matched:
        warnings.append(
            f"No matching API group: {name}"
        )

prefix = "/api/eaut/v25/roadmap"

required = [
    ("GET", prefix + "/status"),
    ("GET", prefix + "/majors"),
    ("GET", prefix + "/contract/{major_id}"),
    ("GET", prefix + "/goals/{major_id}"),
    ("POST", prefix + "/validate"),
    ("POST", prefix + "/generate")
]

print("\n=== ROADMAP API CONTRACT ===")

for method, path in required:
    exists = method.lower() in paths.get(path, {})
    check(f"{method} {path}", exists)

print("\n=== READ-ONLY API TESTS ===")

status = request(base, prefix + "/status")
responses.append(status)

check(
    "Roadmap status HTTP 200",
    status["status"] == 200,
    f'{status.get("ms", "-")} ms'
)

status_data = status.get("data") or {}

check(
    "Roadmap engine ready",
    status_data.get("status") == "ready"
)

majors = request(base, prefix + "/majors")
responses.append(majors)

check(
    "Major catalog HTTP 200",
    majors["status"] == 200
)

expected_majors = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS", "FOOD_NUTRITION",
    "BUSINESS", "MARKETING", "BANKING",
    "ACCOUNTING", "LAW", "ENGLISH",
    "HOTEL", "TOURISM", "PHARMACY", "NURSING"
]

def find_major_ids(obj):
    found = set()

    if isinstance(obj, dict):
        for key, value in obj.items():
            normalized = key.lower().replace("_", "")

            if (
                normalized == "majorid"
                and isinstance(value, str)
            ):
                found.add(value)

            if isinstance(value, (dict, list)):
                found.update(find_major_ids(value))

    elif isinstance(obj, list):
        for item in obj:
            found.update(find_major_ids(item))

    return found

actual = find_major_ids(majors.get("data"))

check(
    "Exact 20 major IDs",
    actual == set(expected_majors),
    f"{len(actual)}/20"
)

print("\n=== ALL 20 MAJORS - CONTRACT AND GOALS ===")

major_results = []

for major in expected_majors:
    contract = request(
        base, prefix + "/contract/" + major
    )

    goals = request(
        base, prefix + "/goals/" + major
    )

    responses.extend([contract, goals])

    contract_data = contract.get("data") or {}
    definition = contract_data.get("contract") or {}
    goals_data = goals.get("data") or {}

    scores = definition.get("required_score_ids", [])
    durations = definition.get("durations", [])

    contract_ok = (
        contract["status"] == 200
        and definition.get("major_id") == major
        and isinstance(scores, list)
        and len(scores) > 0
        and durations == [4, 8, 12]
    )

    goals_ok = (
        goals["status"] == 200
        and isinstance(
            goals_data.get("goal_options"), dict
        )
    )

    check(f"{major} contract", contract_ok)
    check(f"{major} goals", goals_ok)

    major_results.append({
        "major": major,
        "contract": contract_ok,
        "goals": goals_ok,
        "score_count": len(scores),
        "durations": durations,
        "contract_ms": contract.get("ms"),
        "goals_ms": goals.get("ms")
    })

print("\n=== SYNCHRONIZATION API DISCOVERY ===")

sync_endpoints = [
    item for item in inventory
    if any(
        word in item["path"].lower()
        for word in [
            "progress", "profile", "roadmap",
            "recommend", "dashboard", "academic",
            "advisor", "student"
        ]
    )
]

for item in sync_endpoints:
    print(f'{item["method"]:7} {item["path"]}')

db_after = sha256(DB)

if db_before != db_after:
    warnings.append(
        "SQLite hash changed during audit; "
        "concurrent application writes are possible"
    )

print("\n=== DATABASE OBSERVATION ===")
print("SHA256 BEFORE:", db_before)
print("SHA256 AFTER :", db_after)
print("Hash unchanged:", db_before == db_after)

passed = sum(
    item["status"] == "PASS"
    for item in checks
)

total = len(checks)

result = (
    "FAIL" if passed != total
    else "WARN" if warnings
    else "PASS"
)

report = {
    "stage": "FULL_AUDIT02",
    "status": result,
    "backend": base,
    "passed": passed,
    "total": total,
    "api_operations": len(inventory),
    "checks": checks,
    "warnings": warnings,
    "major_results": major_results,
    "api_groups": {
        name: len(items)
        for name, items in group_report.items()
    },
    "sqlite_before": db_before,
    "sqlite_after": db_after,
    "sqlite_hash_unchanged": db_before == db_after,
    "source_modified": False,
    "write_requests_sent": False,
    "authenticated_sync_tested": False
}

def save(name, data):
    (REPORT / name).write_text(
        json.dumps(
            data, ensure_ascii=False, indent=2
        ),
        encoding="utf-8"
    )

save("REPORT.json", report)
save("API_INVENTORY.json", inventory)
save("API_GROUPS.json", group_report)
save("OPENAPI.json", schema)
save("PUBLIC_RESPONSES.json", responses)
save("SYNC_ENDPOINTS.json", sync_endpoints)

for warning in warnings:
    print("WARN -", warning)

print("\n" + "=" * 60)
print(f"FULL AUDIT 02 {result} {passed}/{total}")
print("API operations:", len(inventory))
print("Majors tested:", len(major_results))
print("Source modified: False")
print("Write requests sent: False")
print("Report:", REPORT)
print("=" * 60)
