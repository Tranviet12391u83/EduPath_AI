import re
import json
import hashlib

from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit

ROOT = Path(r"D:\EduPath_AI")
FRONT = ROOT / "07_Frontend"
OUT = Path(__file__).resolve().parent

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

def digest(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest().upper()

def db_state():
    result = {}
    for suffix in ("", "-wal", "-shm", "-journal"):
        path = Path(str(DB) + suffix)
        result[path.name] = (
            digest(path) if path.is_file() else None
        )
    return result

class Parser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag == "script" and attrs.get("src"):
            self.scripts.append(
                urlsplit(attrs["src"]).path
            )

print("=" * 65)
print("PERSONAL FIX 01.A - SAVE LATENCY AUDIT")
print("=" * 65)

before_db = db_state()

html = FRONT / "eaut.html"

parser = Parser()
parser.feed(
    html.read_text(encoding="utf-8-sig")
)

PATTERNS = {
    "SAVE": (
        r"saveRoadmap|savePlan|saveCurrent"
        r"|persistRoadmap|saveDraft"
        r"|luuLoTrinh|Lưu lộ trình"
        r"|roadmap.saved|roadmap:saved"
    ),

    "TIMER": (
        r"setTimeout\s*\("
        r"|setInterval\s*\("
        r"|debounce|throttle"
        r"|await\s+sleep"
        r"|await\s+delay"
        r"|\b(?:500|800|1000|1500|2000"
        r"|2500|3000|3500|4000|5000)\b"
    ),

    "RESTORE": (
        r"restoreRoadmap|restoreCurrent"
        r"|loadRoadmap|refreshRoadmap"
        r"|hydrate|rehydrate"
    ),

    "API": (
        r"await\s+.*(?:generate|validate|save|load)"
        r"|fetch\s*\("
        r"|/api/.*(?:roadmap|progress)"
    ),

    "RENDER": (
        r"renderRoadmap|renderCurrent"
        r"|renderSaved|renderPlan"
        r"|requestAnimationFrame"
    ),

    "EVENT": (
        r"dispatchEvent|CustomEvent"
        r"|hashchange|storage"
        r"|roadmap:saved|roadmap:updated"
    ),

    "NAVIGATION": (
        r"location\.hash"
        r"|#roadmap"
        r"|navigateTo"
    )
}

compiled = {
    name: re.compile(pattern, re.I)
    for name, pattern in PATTERNS.items()
}

sources = {}
candidates = []
seen = set()

print("\n=== PHASE 1: ACTIVE SCRIPT DISCOVERY ===")

for src in parser.scripts:

    if src in seen:
        continue

    seen.add(src)

    path = (FRONT / src).resolve()

    if not path.is_relative_to(FRONT.resolve()):
        continue

    if not path.is_file():
        continue

    if path.suffix.lower() != ".js":
        continue

    sources[str(path)] = digest(path)

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    )

    if not re.search(
        r"roadmap|lộ trình|lotrinh",
        text,
        re.I
    ):
        continue

    lines = text.splitlines()

    groups = {}

    for category, pattern in compiled.items():

        groups[category] = [
            {
                "line": number,
                "source": line.strip()[:1000]
            }
            for number, line in enumerate(lines, 1)
            if pattern.search(line)
        ]

    weight = (
        len(groups["SAVE"]) * 5
        + len(groups["TIMER"]) * 3
        + len(groups["RESTORE"]) * 3
        + len(groups["API"]) * 2
        + len(groups["RENDER"])
        + len(groups["EVENT"])
        + len(groups["NAVIGATION"])
    )

    if weight:

        candidates.append({
            "file": src,
            "lines": len(lines),
            "weight": weight,
            "matches": groups
        })

candidates.sort(
    key=lambda row: row["weight"],
    reverse=True
)

print("Active scripts:", len(sources))
print("Roadmap candidates:", len(candidates))

print("\n=== PHASE 2: LATENCY CANDIDATES ===")

for row in candidates[:25]:

    print(
        f'{row["file"]:55} | '
        f'Weight: {row["weight"]:4}'
    )

    print(
        "    ",
        " | ".join(
            f"{key}={len(value)}"
            for key, value in row["matches"].items()
        )
    )

print("\n=== PHASE 3: SAVE HANDLERS ===")

for row in candidates:

    hits = row["matches"]["SAVE"]

    if not hits:
        continue

    print("\n---", row["file"], "---")

    for hit in hits[:25]:

        print(
            f'L{hit["line"]}: '
            f'{hit["source"]}'
        )

print("\n=== PHASE 4: TIMER CONTEXT ===")

timer_context = []

for row in candidates:

    path = FRONT / row["file"]

    lines = path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    ).splitlines()

    for hit in row["matches"]["TIMER"]:

        number = hit["line"]

        start = max(0, number - 8)
        end = min(len(lines), number + 15)

        context = "\n".join(
            f"L{i+1}: {lines[i]}"
            for i in range(start, end)
        )

        timer_context.append({
            "file": row["file"],
            "line": number,
            "context": context
        })

        if (
            re.search(
                r"setTimeout|setInterval"
                r"|debounce|throttle",
                hit["source"],
                re.I
            )
            and (
                row["matches"]["SAVE"]
                or row["matches"]["RESTORE"]
                or "roadmap" in row["file"].lower()
            )
        ):

            print(
                "\n---",
                row["file"],
                "---"
            )

            print(context)

print("\n=== PHASE 5: CORE MODULE SOURCE ===")

core = [
    "eaut_roadmap_controller_v25.js",
    "eaut_roadmap_page_v25.js",
    "eaut_roadmap_store_v25.js",
    "eaut_roadmap_restore_v25.js",
    "eaut_progress_writer_v25.js",
    "eaut_assessment_bridge_v25.js"
]

core_count = 0

for name in core:

    path = FRONT / "js" / name

    if not path.is_file():

        print("WARN - Missing:", name)
        continue

    text = path.read_text(
        encoding="utf-8-sig"
    )

    target = OUT / (name + ".txt")

    target.write_text(
        text,
        encoding="utf-8"
    )

    core_count += 1

    print(
        "PASS - Source captured:",
        name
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

save(
    "LATENCY_CANDIDATES.json",
    candidates
)

save(
    "TIMER_CONTEXT.json",
    timer_context
)

after_sources = {
    name: digest(Path(name))
    for name in sources
    if Path(name).is_file()
}

after_db = db_state()

checks = {
    "active_scripts_discovered":
        len(sources) > 0,

    "roadmap_candidates_discovered":
        len(candidates) > 0,

    "save_handlers_discovered":
        any(
            row["matches"]["SAVE"]
            for row in candidates
        ),

    "core_modules_captured":
        core_count == 6,

    "source_unchanged":
        sources == after_sources,

    "sqlite_unchanged":
        before_db == after_db
}

passed = sum(checks.values())

final = (
    "PASS"
    if all(checks.values())
    else "WARN"
)

report = {
    "stage": "PERSONAL_FIX01A",
    "status": final,
    "active_scripts": len(sources),
    "roadmap_candidates": len(candidates),
    "timer_contexts": len(timer_context),
    "core_modules_captured": core_count,
    "verification_pass": passed,
    "verification_total": len(checks),
    "source_modified": sources != after_sources,
    "sqlite_unchanged": before_db == after_db,
    "api_calls": 0,
    "latency_measured": False,
    "checks": checks
}

save("REPORT.json", report)

print("\n" + "=" * 65)
print("SAVE LATENCY AUDIT SUMMARY")
print("=" * 65)

for name, valid in checks.items():

    print(
        "PASS" if valid else "WARN",
        "-",
        name
    )

print("Active scripts:", len(sources))
print("Roadmap candidates:", len(candidates))
print("Timer contexts:", len(timer_context))
print("Core modules:", core_count, "/6")
print("SQLite unchanged:", before_db == after_db)
print("Source unchanged:", sources == after_sources)
print("Report folder:", OUT)

print(
    f"\nPERSONAL FIX 01.A "
    f"{final} {passed}/{len(checks)}"
)

print(
    "READY FOR SAVE LATENCY RUNTIME TRACE"
)

