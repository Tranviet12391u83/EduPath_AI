import json
import hashlib
import re
import sys

from pathlib import Path
from html.parser import HTMLParser
from urllib.request import urlopen
from urllib.parse import urlsplit

ROOT = Path(r"D:\EduPath_AI")
FRONT = ROOT / "07_Frontend"
JS = FRONT / "js"
OUT = Path(__file__).resolve().parent

AUDIT = ROOT / "Tests" / (
    "V25_02_I2A_20261202_234138_122"
)

STABLE = ROOT / "99_Backups" / (
    "V25_02_I1_STABLE_20261202_233859_090"
)

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

BASE = "http://127.0.0.1:8000"

MODULES = [
    "eaut_unified_roadmap_api_v25.js",
    "eaut_assessment_bridge_v25.js",
    "eaut_roadmap_duration_ui_v25.js",
    "eaut_roadmap_renderer_v25.js",
    "eaut_roadmap_controller_v25.js",
    "eaut_roadmap_page_v25.js",
    "eaut_roadmap_store_v25.js",
    "eaut_roadmap_restore_v25.js"
]

EXPECTED_ROUTES = {
    "CONTRACT": (
        "get",
        "/api/eaut/v25/roadmap/contract/{major_id}"
    ),
    "GOALS": (
        "get",
        "/api/eaut/v25/roadmap/goals/{major_id}"
    ),
    "VALIDATE": (
        "post",
        "/api/eaut/v25/roadmap/validate"
    ),
    "GENERATE": (
        "post",
        "/api/eaut/v25/roadmap/generate"
    ),
    "CATALOG": (
        "get",
        "/api/eaut/v25/majors"
    )
}

CHECKS = {}
WARNINGS = []
MODULE_DATA = {}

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

def check(name, condition):

    CHECKS[name] = bool(condition)

    print(
        "PASS" if condition else "FAIL",
        "-", name
    )

def db_state():

    result = {}

    for suffix in ("", "-wal", "-shm", "-journal"):

        path = Path(str(DB) + suffix)

        result[path.name] = (
            digest(path)
            if path.exists() else None
        )

    return result

def get_json(path):

    with urlopen(
        BASE + path,
        timeout=20
    ) as response:

        return (
            response.status,
            json.loads(
                response.read().decode("utf-8")
            )
        )

class Parser(HTMLParser):

    def __init__(self):

        super().__init__()
        self.scripts = []

    def handle_starttag(self, tag, attrs):

        attrs = dict(attrs)

        if tag == "script" and attrs.get("src"):

            self.scripts.append(
                attrs["src"]
            )

print("\n=== PHASE 1: CHECKPOINT ===")

audit = load(AUDIT / "REPORT.json")
stable = load(STABLE / "CHECKPOINT.json")
manifest = load(STABLE / "MANIFEST.json")

check(
    "I.2.A PASS 13/13",
    audit.get("status") == "PASS"
    and audit.get("verification_pass") == 13
    and audit.get("verification_total") == 13
)

check(
    "I.1 stable checkpoint PASS",
    stable.get("status") == "PASS"
)

before = db_state()

check(
    "SQLite baseline",
    before == stable.get("sqlite_after")
)

stable_hashes = {
    item["path"].replace("\\", "/"):
        item["sha256"]
    for item in manifest
}

html = FRONT / "eaut.html"

tracked = [html] + [
    JS / name for name in MODULES
]

source_before = {
    str(p): digest(p)
    for p in tracked
    if p.is_file()
}

print("\n=== PHASE 2: ACTIVE MODULES ===")

parser = Parser()

parser.feed(
    html.read_text(encoding="utf-8-sig")
)

loaded = [
    urlsplit(src).path
    for src in parser.scripts
]

positions = {}

for name in MODULES:

    path = JS / name

    matches = [
        index
        for index, src in enumerate(loaded, 1)
        if src == "js/" + name
    ]

    key = str(
        path.relative_to(ROOT)
    ).replace("\\", "/")

    valid = (
        path.is_file()
        and len(matches) == 1
        and stable_hashes.get(key) == digest(path)
    )

    check(name, valid)

    positions[name] = matches

    if matches:
        print("     Script position:", matches)

check(
    "Main HTML baseline",
    digest(html) == stable_hashes.get(
        "07_Frontend/eaut.html"
    )
)

client = MODULES[0]
bridge = MODULES[1]
controller = MODULES[4]

check(
    "API client before bridge and controller",
    all(
        len(positions[name]) == 1
        for name in (client, bridge, controller)
    )
    and positions[client][0]
        < positions[bridge][0]
        < positions[controller][0]
)

print("\n=== PHASE 3: API CLIENT SOURCE ===")

api_path = JS / client

if api_path.is_file():

    api_source = api_path.read_text(
        encoding="utf-8-sig"
    )

    print(api_source)

    (OUT / "API_CLIENT_SOURCE.txt").write_text(
        api_source,
        encoding="utf-8"
    )

    check(
        "API client source readable",
        bool(api_source.strip())
    )

else:

    api_source = ""
    check("API client source readable", False)

print("\n=== PHASE 4: MODULE INTERFACES ===")

pattern = re.compile(
    r"fetch\s*\("
    r"|window\."
    r"|globalThis\."
    r"|async\s+function"
    r"|goal_choices"
    r"|goal_options"
    r"|required_score_ids"
    r"|\.generate\s*\("
    r"|\.validate\s*\("
    r"|\.contract\s*\("
    r"|\.goals\s*\("
    r"|\.getContract\s*\("
    r"|\.getGoals\s*\("
    r"|\.getMajors\s*\(",
    re.IGNORECASE
)

for name in MODULES:

    path = JS / name

    if not path.is_file():
        continue

    content = path.read_text(
        encoding="utf-8-sig"
    )

    lines = content.splitlines()

    hits = [
        {
            "line": index,
            "source": line.strip()[:500]
        }
        for index, line in enumerate(lines, 1)
        if pattern.search(line)
    ]

    MODULE_DATA[name] = {
        "lines": len(lines),
        "script_positions": positions[name],
        "sha256": digest(path),
        "interface_matches": hits
    }

    print(
        f"{name:45} | "
        f"{len(lines):4} lines | "
        f"{len(hits):3} interface matches"
    )

    if name in (bridge, controller):

        for hit in hits[:40]:

            print(
                f'  L{hit["line"]}: '
                f'{hit["source"]}'
            )

save("MODULE_INTERFACES.json", MODULE_DATA)

print("\n=== PHASE 5: LIVE BACKEND CONTRACT ===")

api_calls = 0
paths = {}
openapi = {}

try:

    api_calls += 1

    status, openapi = get_json(
        "/openapi.json"
    )

    paths = openapi.get("paths", {})

    check(
        "Backend OpenAPI available",
        status == 200 and bool(paths)
    )

except Exception as exc:

    check("Backend OpenAPI available", False)
    WARNINGS.append(str(exc))

route_results = {}

for name, (method, path) in EXPECTED_ROUTES.items():

    operation = paths.get(path, {}).get(method)

    valid = isinstance(operation, dict)

    check(
        f"{name} backend endpoint",
        valid
    )

    route_results[name] = {
        "method": method.upper(),
        "path": path,
        "available": valid,
        "operation": operation
    }

    print("    ", method.upper(), path)

save("BACKEND_ROUTES.json", route_results)

save(
    "OPENAPI_SCHEMAS.json",
    openapi.get("components", {}).get(
        "schemas", {}
    )
)

print("\n=== PHASE 6: LIVE GOAL CONTRACT ===")

live_samples = {}

for major in ("IT", "THERMAL", "MECH"):

    live_samples[major] = {}

    for kind in ("contract", "goals"):

        try:

            api_calls += 1

            status, body = get_json(
                f"/api/eaut/v25/roadmap/{kind}/{major}"
            )

            valid = (
                status == 200
                and isinstance(body, dict)
                and body.get("status") == "success"
            )

            live_samples[major][kind] = {
                "http": status,
                "body": body
            }

            check(
                f"{major} {kind} API",
                valid
            )

            if kind == "contract":

                contract = body.get(
                    "contract", {}
                )

                print(
                    "     Engine:",
                    contract.get("engine")
                )

                print(
                    "     Scores:",
                    contract.get(
                        "required_score_ids"
                    )
                )

            else:

                options = body.get(
                    "goal_options"
                )

                print(
                    "     Response keys:",
                    list(body.keys())
                )

                print(
                    "     Goal options:",
                    options
                )

        except Exception as exc:

            check(
                f"{major} {kind} API",
                False
            )

            WARNINGS.append(
                f"{major} {kind}: {exc}"
            )

save("LIVE_API_SAMPLES.json", live_samples)

print("\n=== PHASE 7: INTEGRITY ===")

source_after = {
    str(p): digest(p)
    for p in tracked
    if p.is_file()
}

after = db_state()

check(
    "Tracked source files unchanged",
    source_before == source_after
)

check(
    "SQLite unchanged",
    before == after
)

passed = sum(CHECKS.values())
total = len(CHECKS)

final = (
    "PASS"
    if passed == total
    else "FAIL"
)

report = {
    "stage": "V25.02.I.2.B.1",
    "status": final,
    "active_modules": len(MODULE_DATA),
    "backend_endpoints_available": sum(
        x["available"]
        for x in route_results.values()
    ),
    "backend_endpoints_expected": 5,
    "verification_pass": passed,
    "verification_total": total,
    "sqlite_unchanged": before == after,
    "source_modified": source_before != source_after,
    "browser_runtime_verified": False,
    "api_calls": api_calls,
    "warnings": WARNINGS,
    "checks": CHECKS
}

save("REPORT.json", report)

print("\n" + "=" * 65)
print("API CLIENT VERIFICATION SUMMARY")
print("=" * 65)

print("Active modules:", len(MODULE_DATA), "/8")

print(
    "Backend endpoints:",
    report["backend_endpoints_available"],
    "/5"
)

print("API calls:", api_calls)
print("SQLite unchanged:", before == after)
print("Source unchanged:", source_before == source_after)
print("Warnings:", len(WARNINGS))
print(f"Final verification: {passed}/{total}")
print("Report folder:", OUT)

for warning in WARNINGS:
    print("WARN -", warning)

if final == "PASS":

    print(f"\nI.2.B.1 PASS {passed}/{total}")
    print("API CLIENT DISCOVERY COMPLETED")
    print("READY FOR I.2.B.2")

else:

    print("\nI.2.B.1 FAIL")
    print("REVIEW REPORT.json")

sys.exit(0 if final == "PASS" else 1)

