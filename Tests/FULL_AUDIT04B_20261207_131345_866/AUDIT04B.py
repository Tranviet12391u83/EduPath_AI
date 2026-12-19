import re
import json
import hashlib
import sys
from pathlib import Path
from collections import defaultdict
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

ROOT = Path(r"D:\EduPath_AI")
FRONT = ROOT / "07_Frontend"
REPORT = Path(sys.argv[1])
HTML = FRONT / "eaut.html"
DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def save(name, data):
    (REPORT / name).write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag == "script" and attrs.get("src"):
            self.refs.append(attrs["src"])

parser = Parser()

parser.feed(
    HTML.read_text(encoding="utf-8-sig")
)

scripts = []

for ref in parser.refs:
    url = urlsplit(ref)

    if url.scheme or url.netloc:
        continue

    path = (
        FRONT / unquote(url.path).lstrip("/")
    ).resolve()

    if (
        path.is_relative_to(FRONT.resolve())
        and path.is_file()
    ):
        scripts.append(path)

hashes = {
    str(path): sha(path)
    for path in scripts
}

db_before = sha(DB)
html_before = sha(HTML)

events = [
    "edupath:profile-updated",
    "edupath:roadmap-updated",
    "edupath:skill-analysis-invalidated",
    "edupath:skill-analysis-updated",
    "edupath:progress-updated",
    "edupath:v25:progress-updated",
    "edupath:v25:roadmap-generated",
    "edupath:v25:roadmap-saved",
    "edupath:mm-roadmap-saved",
    "edupath:major-selected"
]

event_map = defaultdict(list)
storage_map = []
dependencies = []
timer_map = []
sync_context = []

def context(lines, index, radius=5):
    start = max(0, index-radius)
    end = min(len(lines), index+radius+1)

    return [
        {
            "line": n+1,
            "source": lines[n]
        }
        for n in range(start, end)
    ]

storage_re = re.compile(
    r"\b(?:localStorage|sessionStorage)\b"
    r"|\b(?:getItem|setItem|removeItem)\s*\("
)

dependency_re = re.compile(
    r"\bEduPath[A-Za-z0-9_]+V25\b"
)

timer_re = re.compile(
    r"\b(?:setInterval|setTimeout|"
    r"MutationObserver)\s*\("
)

sync_re = re.compile(
    r"progressPercent|progress_percent|"
    r"completedTasks|completed_tasks|"
    r"totalTasks|total_tasks|"
    r"task_uid|plan_id|"
    r"roadmapId|roadmap_id",
    re.I
)

print("=" * 65)
print("FULL AUDIT 04.B - DEEP SYNCHRONIZATION")
print("=" * 65)

for path in scripts:
    name = path.relative_to(FRONT).as_posix()

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    )

    lines = text.splitlines()

    for index, line in enumerate(lines):

        for event in events:
            if event not in line:
                continue

            event_map[event].append({
                "file": name,
                "line": index+1,
                "source": line.strip(),
                "context": context(lines, index)
            })

        if storage_re.search(line):
            storage_map.append({
                "file": name,
                "line": index+1,
                "source": line.strip(),
                "context": context(lines, index, 3)
            })

        matches = sorted(
            set(dependency_re.findall(line))
        )

        if matches:
            dependencies.append({
                "file": name,
                "line": index+1,
                "modules": matches,
                "source": line.strip()
            })

        if timer_re.search(line):
            timer_map.append({
                "file": name,
                "line": index+1,
                "source": line.strip(),
                "context": context(lines, index, 3)
            })

        if sync_re.search(line):
            sync_context.append({
                "file": name,
                "line": index+1,
                "source": line.strip()
            })

print("\n=== ALL EVENT REFERENCES ===")

for event in events:
    matches = event_map[event]

    print("\nEVENT:", event)
    print("References:", len(matches))

    for item in matches:
        print(
            f'  {item["file"]}:'
            f'{item["line"]}'
        )

        print(
            "    " + item["source"][:240]
        )

print("\n=== V25 MODULE DEPENDENCIES ===")

module_files = defaultdict(set)

for item in dependencies:
    for module in item["modules"]:
        module_files[module].add(
            item["file"]
        )

for module, files in sorted(
    module_files.items()
):
    print(
        module,
        "references_in_modules=",
        len(files)
    )

    for name in sorted(files):
        print("  -", name)

print("\n=== STORAGE MODULES ===")

storage_files = defaultdict(int)

for item in storage_map:
    storage_files[item["file"]] += 1

for name, count in sorted(
    storage_files.items(),
    key=lambda x: -x[1]
):
    print(f"{count:4} {name}")

print("\n=== PROGRESS DATA REFERENCES ===")

progress_files = defaultdict(int)

for item in sync_context:
    progress_files[item["file"]] += 1

for name, count in sorted(
    progress_files.items(),
    key=lambda x: -x[1]
):
    print(f"{count:4} {name}")

print("\n=== CORE V25 SOURCE INVENTORY ===")

core_files = [
    path for path in scripts
    if path.stem.endswith("_v25")
]

core_source = []

for path in core_files:
    name = path.relative_to(FRONT).as_posix()

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    )

    core_source.append(
        "\n" + "=" * 75
        + "\nFILE: " + name
        + "\n" + "=" * 75
    )

    core_source.extend(
        f"{i:5}: {line}"
        for i, line in enumerate(
            text.splitlines(), 1
        )
    )

    print("CAPTURED:", name)

(REPORT / "V25_CORE_SOURCE.txt").write_text(
    "\n".join(core_source),
    encoding="utf-8"
)

save(
    "EVENT_REFERENCES.json",
    dict(event_map)
)

save("STORAGE_CONTEXT.json", storage_map)
save("V25_DEPENDENCIES.json", dependencies)
save("TIMER_CONTEXT.json", timer_map)
save("PROGRESS_REFERENCES.json", sync_context)

source_unchanged = all(
    sha(Path(path)) == digest
    for path, digest in hashes.items()
)

db_unchanged = sha(DB) == db_before

checks = {
    "Active scripts 97/97":
        len(scripts) == 97,

    "V25 modules 17/17":
        len(core_files) == 17,

    "Event references captured":
        sum(map(len, event_map.values())) > 0,

    "Storage references captured":
        len(storage_map) > 0,

    "V25 dependencies captured":
        len(dependencies) > 0,

    "Progress references captured":
        len(sync_context) > 0,

    "Timer references captured":
        len(timer_map) > 0,

    "Core source exported":
        (REPORT / "V25_CORE_SOURCE.txt").is_file(),

    "Source hashes unchanged":
        source_unchanged,

    "HTML unchanged":
        sha(HTML) == html_before,

    "SQLite hash unchanged":
        db_unchanged
}

print("\n=== VERIFICATION ===")

for name, ok in checks.items():
    print(
        "PASS" if ok else "FAIL",
        "-", name
    )

passed = sum(checks.values())
total = len(checks)

status = (
    "PASS" if passed == total
    else "FAIL"
)

summary = {
    "stage": "FULL_AUDIT04B",
    "status": status,
    "passed": passed,
    "total": total,
    "active_scripts": len(scripts),
    "v25_modules": len(core_files),
    "event_references": {
        event: len(event_map[event])
        for event in events
    },
    "storage_references": len(storage_map),
    "progress_references": len(sync_context),
    "dependency_references": len(dependencies),
    "timer_references": len(timer_map),
    "checks": checks,
    "source_modified": False,
    "database_written": False,
    "runtime_verified": False
}

save("REPORT.json", summary)

print("\n" + "=" * 65)
print(f"FULL AUDIT 04.B {status} {passed}/{total}")
print("Active scripts:", len(scripts))
print("V25 modules:", len(core_files))
print("Storage references:", len(storage_map))
print("Progress references:", len(sync_context))
print("Timer references:", len(timer_map))
print("Source modified: False")
print("Database written: False")
print("Report:", REPORT)
print("=" * 65)
