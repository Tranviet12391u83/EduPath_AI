import json
import re
import hashlib
import sys
import os

from pathlib import Path
from html.parser import HTMLParser
from collections import Counter
from urllib.parse import urlsplit, unquote

ROOT = Path(r"D:\EduPath_AI")

FRONTEND = ROOT / "07_Frontend"
BACKEND = ROOT / "06_Backend"

STABLE = ROOT / "99_Backups" / (
    "V25_02_I1_STABLE_20261202_233859_090"
)

OUT = Path(__file__).resolve().parent

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

EXCLUDED = {
    "__pycache__",
    "node_modules",
    ".git",
    ".venv",
    "99_Backups"
}

CHECKS = {}
WARNINGS = []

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

def relative(path):
    return str(path.relative_to(ROOT))

def check(name, condition):

    CHECKS[name] = bool(condition)

    print(
        ("PASS" if condition else "FAIL"),
        "-", name
    )

def db_state():

    state = {}

    for suffix in ("", "-wal", "-shm", "-journal"):

        path = Path(str(DB) + suffix)

        state[path.name] = (
            digest(path)
            if path.exists() else None
        )

    return state

def collect(folder):

    result = []

    for current, dirs, files in os.walk(folder):

        current = Path(current)

        dirs[:] = [
            d for d in dirs
            if d not in EXCLUDED
            and not (current / d).is_symlink()
        ]

        for name in files:

            path = current / name

            if (
                path.is_file()
                and not path.is_symlink()
            ):

                result.append(path)

    return sorted(result)

def read_source(path):

    return path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    )

checkpoint = load(
    STABLE / "CHECKPOINT.json"
)

manifest = load(
    STABLE / "MANIFEST.json"
)

print("\n=== PHASE 1: STABLE BASELINE ===")

check(
    "I.1 stable checkpoint PASS",
    checkpoint.get("status") == "PASS"
    and checkpoint.get("verification_pass") == 31
    and checkpoint.get("verification_total") == 31
)

check(
    "20 majors and 60 roadmaps accepted",
    checkpoint.get("majors_accepted") == 20
    and checkpoint.get("roadmaps_accepted") == 60
)

check(
    "1062 backup files verified",
    len(manifest) == 1062
    and all(
        item.get("verified") is True
        for item in manifest
    )
)

before = db_state()

check(
    "SQLite stable baseline",
    before == checkpoint.get("sqlite_after")
)

frontend_files = collect(FRONTEND)
backend_files = collect(BACKEND)

source_files = [
    p for p in frontend_files + backend_files
    if p.suffix.lower() in {
        ".html", ".htm", ".js",
        ".mjs", ".css", ".json", ".py"
    }
]

source_before = {
    relative(p): digest(p)
    for p in source_files
}

stable_map = {
    item["path"].replace("\\", "/"):
        item["sha256"]
    for item in manifest
}

baseline_changes = []

for path in source_files:

    key = relative(path).replace("\\", "/")

    if stable_map.get(key) != digest(path):

        baseline_changes.append(key)

check(
    "Frontend and Backend source baseline",
    len(baseline_changes) == 0
)

print("\n=== PHASE 2: FRONTEND INVENTORY ===")

html_files = [
    p for p in frontend_files
    if p.suffix.lower() in {".html", ".htm"}
]

js_files = [
    p for p in frontend_files
    if p.suffix.lower() in {".js", ".mjs"}
]

css_files = [
    p for p in frontend_files
    if p.suffix.lower() == ".css"
]

print("Frontend files:", len(frontend_files))
print("HTML files:", len(html_files))
print("JavaScript files:", len(js_files))
print("CSS files:", len(css_files))
print("Backend files:", len(backend_files))

check(
    "Frontend HTML available",
    bool(html_files)
)

check(
    "Frontend JavaScript available",
    bool(js_files)
)

check(
    "Frontend CSS available",
    bool(css_files)
)

class PageParser(HTMLParser):

    def __init__(self):

        super().__init__()

        self.scripts = []
        self.styles = []
        self.links = []

    def handle_starttag(self, tag, attrs):

        attrs = dict(attrs)

        if tag == "script" and attrs.get("src"):

            self.scripts.append(
                attrs["src"]
            )

        if tag == "link" and attrs.get("href"):

            if "stylesheet" in attrs.get(
                "rel", ""
            ).lower():

                self.styles.append(
                    attrs["href"]
                )

        if tag == "a" and attrs.get("href"):

            self.links.append(
                attrs["href"]
            )

def resolve_asset(page, value):

    parts = urlsplit(value)

    if parts.scheme or parts.netloc:
        return None

    path = unquote(parts.path)

    if not path:
        return None

    if path.startswith("/"):

        return FRONTEND / path.lstrip("/")

    return page.parent / path

pages = []

for path in html_files:

    parser = PageParser()

    parser.feed(read_source(path))

    assets = []

    for value in parser.scripts + parser.styles:

        target = resolve_asset(path, value)

        if target is None:
            continue

        assets.append({
            "reference": value,
            "exists": target.is_file(),
            "resolved": str(target.resolve())
        })

    pages.append({
        "path": relative(path),
        "scripts": parser.scripts,
        "styles": parser.styles,
        "hash_links": sorted({
            link for link in parser.links
            if link.startswith("#")
        }),
        "assets": assets,
        "missing_assets": [
            x for x in assets
            if not x["exists"]
        ]
    })

print("\n=== PHASE 3: HTML ENTRY POINTS ===")

entry_candidates = [
    page for page in pages
    if Path(page["path"]).name.lower()
        in {"eaut.html", "index.html"}
]

for page in entry_candidates:

    print("\nPAGE:", page["path"])

    print(
        "Scripts:", len(page["scripts"]),
        "| Styles:", len(page["styles"]),
        "| Missing:", len(page["missing_assets"])
    )

    print("Hash links:", page["hash_links"])

    for index, script in enumerate(
        page["scripts"], 1
    ):

        print(f"  JS {index:02}: {script}")

check(
    "HTML entry candidates found",
    bool(entry_candidates)
)

if not entry_candidates:

    WARNINGS.append(
        "Main HTML entry point not identified"
    )

print("\n=== PHASE 4: MODULE DISCOVERY ===")

PATTERNS = {
    "V25_CONTRACT":
        r"/api/eaut/v25/roadmap/contract",

    "V25_GOALS":
        r"/api/eaut/v25/roadmap/goals",

    "V25_VALIDATE":
        r"/api/eaut/v25/roadmap/validate",

    "V25_GENERATE":
        r"/api/eaut/v25/roadmap/generate",

    "V25_CATALOG":
        r"/api/eaut/v25/majors",

    "LEGACY_IT":
        r"/eaut/it/roadmap",

    "LEGACY_THERMAL":
        r"/eaut/thermal/roadmap",

    "MULTI_MAJOR":
        r"/api/eaut/multimajor",

    "GOAL_CHOICES":
        r"goal_choices|goal_options",

    "ASSESSMENT":
        r"required_score_ids|assessment|skill_scores",

    "ROADMAP":
        r"roadmap|duration_weeks|weekly_hours",

    "PROGRESS":
        r"progress|completed_tasks",

    "STUDENT_PROFILE":
        r"student_profile|studentProfile|major_id",

    "ADVISOR":
        r"advisor|cohort",

    "THEME":
        r"data-ep-theme|darkMode|lightMode",

    "SPA":
        r"hashchange|location\.hash|data-route",

    "LOCAL_STORAGE":
        r"localStorage|sessionStorage"
}

module_matrix = []

for path in js_files:

    content = read_source(path)

    matches = {}

    for name, pattern in PATTERNS.items():

        count = len(
            re.findall(
                pattern,
                content,
                flags=re.IGNORECASE
            )
        )

        if count:

            matches[name] = count

    if matches:

        module_matrix.append({
            "path": relative(path),
            "lines": len(content.splitlines()),
            "matches": matches,
            "score": len(matches)
        })

module_matrix.sort(
    key=lambda item: item["score"],
    reverse=True
)

coverage = {
    name: [
        item["path"]
        for item in module_matrix
        if name in item["matches"]
    ]
    for name in PATTERNS
}

for name, paths in coverage.items():

    print(
        f"{name:22} | "
        f"{len(paths):3} matching modules"
    )

    if not paths:

        WARNINGS.append(
            f"No direct source match: {name}"
        )

print("\n=== TOP INTEGRATION CANDIDATES ===")

for item in module_matrix[:20]:

    print(
        f'{item["score"]:2} | '
        f'{item["lines"]:5} lines | '
        f'{item["path"]}'
    )

    print(
        "     ",
        ", ".join(item["matches"])
    )

check(
    "Integration module inventory available",
    bool(module_matrix)
)

print("\n=== PHASE 5: API REFERENCE DISCOVERY ===")

api_references = []

for path in js_files + html_files:

    content = read_source(path)

    for line_number, line in enumerate(
        content.splitlines(), 1
    ):

        matches = re.findall(
            r"""(?:/api/|/eaut/)[A-Za-z0-9_./{}$-]+""",
            line
        )

        if matches:

            api_references.append({
                "path": relative(path),
                "line": line_number,
                "references": sorted(set(matches)),
                "source": line.strip()[:350]
            })

api_counts = Counter(
    endpoint
    for item in api_references
    for endpoint in item["references"]
)

for endpoint, count in api_counts.most_common(30):

    print(
        f"{count:4} | {endpoint}"
    )

print("\n=== PHASE 6: ROUTE AND THEME DISCOVERY ===")

routes = {
    "home": r"#home\b",
    "profile": r"#profile\b",
    "ai": r"#(?:ai|analysis)\b",
    "roadmap": r"#roadmap\b",
    "progress": r"#progress\b",
    "about": r"#about\b"
}

route_matrix = {}

for route, pattern in routes.items():

    found = []

    for path in html_files + js_files:

        if re.search(
            pattern,
            read_source(path),
            flags=re.IGNORECASE
        ):

            found.append(relative(path))

    route_matrix[route] = found

    print(
        f"{route:12} | "
        f"{len(found)} source matches"
    )

    if not found:

        WARNINGS.append(
            f"No literal route match: {route}"
        )

theme_files = []

for path in css_files + js_files + html_files:

    if "data-ep-theme" in read_source(path):

        theme_files.append(relative(path))

print("Theme-related files:", len(theme_files))

if not theme_files:

    WARNINGS.append(
        "No data-ep-theme selector found"
    )

print("\n=== PHASE 7: FINAL INTEGRITY ===")

source_after = {
    relative(p): digest(p)
    for p in source_files
    if p.is_file()
}

after = db_state()

check(
    "Frontend and Backend source unchanged",
    source_before == source_after
)

check(
    "SQLite unchanged",
    before == after
)

check(
    "Stable checkpoint unchanged",
    load(STABLE / "CHECKPOINT.json") == checkpoint
    and load(STABLE / "MANIFEST.json") == manifest
)

passed = sum(CHECKS.values())
total = len(CHECKS)

final = (
    "PASS"
    if passed == total
    else "FAIL"
)

report = {
    "stage": "V25.02.I.2.A",
    "status": final,
    "audit_only": True,
    "frontend_files": len(frontend_files),
    "backend_files": len(backend_files),
    "html_files": len(html_files),
    "javascript_files": len(js_files),
    "css_files": len(css_files),
    "entry_candidates": [
        page["path"]
        for page in entry_candidates
    ],
    "integration_candidates": len(module_matrix),
    "api_reference_records": len(api_references),
    "api_endpoints_discovered": len(api_counts),
    "v25_module_coverage": {
        key: len(value)
        for key, value in coverage.items()
        if key.startswith("V25_")
    },
    "route_source_coverage": {
        key: len(value)
        for key, value in route_matrix.items()
    },
    "theme_files": len(theme_files),
    "baseline_changes": baseline_changes,
    "verification_pass": passed,
    "verification_total": total,
    "sqlite_unchanged": before == after,
    "source_modified": source_before != source_after,
    "runtime_integration_verified": False,
    "warnings": WARNINGS,
    "checks": CHECKS,
    "api_calls": 0
}

save("REPORT.json", report)
save("HTML_ENTRY_POINTS.json", pages)
save("MODULE_MATRIX.json", module_matrix)
save("FEATURE_COVERAGE.json", coverage)
save("API_REFERENCES.json", api_references)
save("ROUTE_MATRIX.json", route_matrix)
save("THEME_FILES.json", theme_files)

print("\n" + "=" * 65)
print("FRONTEND INTEGRATION AUDIT SUMMARY")
print("=" * 65)

print("Frontend files:", len(frontend_files))
print("HTML files:", len(html_files))
print("JavaScript files:", len(js_files))
print("CSS files:", len(css_files))
print("Entry candidates:", len(entry_candidates))
print("Integration candidates:", len(module_matrix))
print("API references:", len(api_references))
print("Unique API references:", len(api_counts))
print("Theme files:", len(theme_files))
print("Baseline changes:", len(baseline_changes))
print("SQLite unchanged:", before == after)
print("Source unchanged:", source_before == source_after)
print("Warnings:", len(WARNINGS))
print(f"Final verification: {passed}/{total}")
print("Report folder:", OUT)

print("\n=== V25 INTEGRATION COVERAGE ===")

for name, paths in coverage.items():

    if name.startswith("V25_"):

        print(name, ":", len(paths))

if WARNINGS:

    print("\n=== WARNINGS ===")

    for warning in WARNINGS:

        print("WARN -", warning)

if final == "PASS":

    print(f"\nI.2.A AUDIT PASS {passed}/{total}")
    print("FRONTEND SOURCE DISCOVERY COMPLETED")
    print("READY FOR I.2.B")

else:

    print("\nI.2.A FAIL")
    print("REVIEW REPORT.json")

sys.exit(0 if final == "PASS" else 1)

