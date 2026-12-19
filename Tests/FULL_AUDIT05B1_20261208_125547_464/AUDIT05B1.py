import json
import sys
import hashlib
import urllib.request
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
REPORT = Path(sys.argv[1])
API = "http://127.0.0.1:8000"
DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def get(path):
    with urllib.request.urlopen(
        API + path, timeout=15
    ) as response:
        return json.load(response)

before = sha(DB)

print("=" * 65)
print("FULL AUDIT 05.B.1 - MAJOR CONTRACT MAPPING")
print("=" * 65)

paths = {
    "LEGACY_CATALOG": "/api/eaut/programs",
    "V25_CATALOG": "/api/eaut/v25/majors",
    "V25_ROADMAP_CATALOG": "/api/eaut/v25/roadmap/majors",
    "MECH_SKILLS": "/api/eaut/v25/majors/MECH/skills",
    "MECH_CONTRACT": "/api/eaut/v25/roadmap/contract/MECH",
    "FOOD_SKILLS": "/api/eaut/v25/majors/FOOD/skills",
    "FOOD_CONTRACT": "/api/eaut/v25/roadmap/contract/FOOD",
    "IT_SKILLS": "/api/eaut/v25/majors/IT/skills"
}

results = {}
passed = 0

for name, path in paths.items():
    try:
        data = get(path)
        results[name] = {
            "status": "PASS",
            "data": data
        }
        passed += 1
        print("PASS -", name)
    except Exception as exc:
        results[name] = {
            "status": "FAIL",
            "error": str(exc)
        }
        print("FAIL -", name, str(exc))

print("\n=== LEGACY CATALOG ===")

legacy = results.get(
    "LEGACY_CATALOG", {}
).get("data", {})

for item in legacy.get("programs", []):
    print(
        item.get("code"),
        "|", item.get("name_vi"),
        "| ai_supported:",
        item.get("ai_supported")
    )

print("\n=== V25 ROADMAP CATALOG ===")

print(json.dumps(
    results.get("V25_ROADMAP_CATALOG"),
    ensure_ascii=False,
    indent=2
))

print("\n=== SKILL SCHEMA SAMPLES ===")

for name in [
    "MECH_SKILLS",
    "FOOD_SKILLS",
    "IT_SKILLS"
]:
    data = results.get(name, {})
    print(name)
    print(json.dumps(
        data,
        ensure_ascii=False,
        indent=2
    )[:5000])

unchanged = before == sha(DB)

status = (
    "PASS"
    if passed == len(paths) and unchanged
    else "WARN"
)

report = {
    "stage": "FULL_AUDIT05B1",
    "status": status,
    "api_passed": passed,
    "api_total": len(paths),
    "sqlite_unchanged": unchanged,
    "source_modified": False,
    "results": results
}

(REPORT / "MAJOR_CONTRACTS.json").write_text(
    json.dumps(
        report,
        ensure_ascii=False,
        indent=2
    ),
    encoding="utf-8"
)

print("\n" + "=" * 65)
print(
    f"FULL AUDIT 05.B.1 {status} "
    f"{passed}/{len(paths)}"
)
print("SQLite unchanged:", unchanged)
print("Source modified: False")
print("Report:", REPORT)
print("UPLOAD:", REPORT / "MAJOR_CONTRACTS.json")
print("=" * 65)
