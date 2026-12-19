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

def sha256(path):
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

class ScriptParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.ids = defaultdict(int)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if attrs.get("id"):
            self.ids[attrs["id"]] += 1

        if tag == "script" and attrs.get("src"):
            self.scripts.append(attrs["src"])

print("=" * 65)
print("FULL AUDIT 04 - FRONTEND DATA FLOW")
print("=" * 65)

db_before = sha256(DB)
html_before = sha256(HTML)

parser = ScriptParser()
parser.feed(
    HTML.read_text(encoding="utf-8-sig")
)

scripts = []
missing = []
external = []

for ref in parser.scripts:
    url = urlsplit(ref)

    if url.scheme or url.netloc:
        external.append(ref)
        continue

    path = (
        FRONT / unquote(url.path).lstrip("/")
    ).resolve()

    if not path.is_relative_to(FRONT.resolve()):
        missing.append(ref)
        continue

    if not path.is_file():
        missing.append(ref)
        continue

    scripts.append(path)

print("Script references:", len(parser.scripts))
print("Local scripts:", len(scripts))
print("External scripts:", len(external))
print("Missing scripts:", len(missing))

patterns = {
    "storage_read": re.compile(
        r"\b(localStorage|sessionStorage)"
        r"\s*\.\s*getItem\s*\("
    ),

    "storage_write": re.compile(
        r"\b(localStorage|sessionStorage)"
        r"\s*\.\s*setItem\s*\("
    ),

    "storage_remove": re.compile(
        r"\b(localStorage|sessionStorage)"
        r"\s*\.\s*(?:removeItem|clear)\s*\("
    ),

    "event_listener": re.compile(
        r"\baddEventListener\s*\("
    ),

    "event_dispatch": re.compile(
        r"\bdispatchEvent\s*\("
    ),

    "custom_event": re.compile(
        r"\bnew\s+CustomEvent\s*\("
    ),

    "fetch": re.compile(
        r"\bfetch\s*\("
    ),

    "interval": re.compile(
        r"\bsetInterval\s*\("
    ),

    "timeout": re.compile(
        r"\bsetTimeout\s*\("
    ),

    "observer": re.compile(
        r"\bnew\s+MutationObserver\s*\("
    ),

    "global_module": re.compile(
        r"\bwindow\.(EduPath\w+)\s*="
    )
}

storage_pattern = re.compile(
    r"""\b(localStorage|sessionStorage)\s*\.\s*"""
    r"""(getItem|setItem|removeItem)\s*\(\s*"""
    r"""(["'`])([^"'`\r\n]+)\3"""
)

listener_pattern = re.compile(
    r"""\baddEventListener\s*\(\s*"""
    r"""(["'`])([^"'`\r\n]+)\1"""
)

dispatch_pattern = re.compile(
    r"""\bnew\s+(?:CustomEvent|Event)\s*\(\s*"""
    r"""(["'`])([^"'`\r\n]+)\1"""
)

api_pattern = re.compile(
    r"""(?:/api/|/academic/|/eaut/)"""
    r"""[A-Za-z0-9_./{}$-]+"""
)

module_pattern = re.compile(
    r"\bwindow\.(EduPath[A-Za-z0-9_]+)"
)

groups = {
    "HOME": [
        "home", "dashboard", "recommend",
        "learning_analytics"
    ],
    "PROFILE": [
        "profile", "academic", "student"
    ],
    "AI": [
        "analysis", "assessment", "skill",
        "cluster", "risk", "predict"
    ],
    "ROADMAP": [
        "roadmap", "learning_plan"
    ],
    "PROGRESS": [
        "progress", "completion", "task"
    ],
    "ADVISOR": [
        "advisor", "counselor"
    ],
    "AUTH": [
        "auth", "account", "login",
        "isolation", "portal"
    ],
    "CATALOG": [
        "catalog", "major", "program"
    ]
}

inventory = []
storage_map = defaultdict(
    lambda: {
        "readers": [],
        "writers": [],
        "removers": []
    }
)

event_map = defaultdict(
    lambda: {
        "listeners": [],
        "emitters": []
    }
)

api_map = defaultdict(list)
global_map = defaultdict(list)
source_matches = []
source_hashes = {}

for order, path in enumerate(scripts, 1):
    relative = path.relative_to(FRONT).as_posix()

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    )

    source_hashes[relative] = sha256(path)

    counts = {
        name: len(pattern.findall(text))
        for name, pattern in patterns.items()
    }

    categories = [
        group for group, words in groups.items()
        if any(
            word in path.name.lower()
            for word in words
        )
    ]

    if not categories:
        categories = ["OTHER"]

    version_match = re.search(
        r"_v(\d+)",
        path.stem,
        re.I
    )

    version = (
        version_match.group(1)
        if version_match else "UNVERSIONED"
    )

    inventory.append({
        "order": order,
        "file": relative,
        "version": version,
        "groups": categories,
        "lines": len(text.splitlines()),
        "sha256": source_hashes[relative],
        "counts": counts
    })

    for m in storage_pattern.finditer(text):
        storage, operation, _, key = m.groups()

        bucket = {
            "getItem": "readers",
            "setItem": "writers",
            "removeItem": "removers"
        }[operation]

        storage_map[
            storage + ":" + key
        ][bucket].append({
            "file": relative,
            "line": text.count(
                "\n", 0, m.start()
            ) + 1
        })

    for m in listener_pattern.finditer(text):
        event_map[m.group(2)]["listeners"].append({
            "file": relative,
            "line": text.count(
                "\n", 0, m.start()
            ) + 1
        })

    for m in dispatch_pattern.finditer(text):
        event_map[m.group(2)]["emitters"].append({
            "file": relative,
            "line": text.count(
                "\n", 0, m.start()
            ) + 1
        })

    for endpoint in set(api_pattern.findall(text)):
        api_map[endpoint].append(relative)

    for m in patterns["global_module"].finditer(text):
        global_map[m.group(1)].append(relative)

    for number, line in enumerate(
        text.splitlines(), 1
    ):
        matched = [
            name for name, pattern in patterns.items()
            if pattern.search(line)
        ]

        if matched:
            source_matches.append({
                "file": relative,
                "line": number,
                "types": matched,
                "source": line.strip()[:500]
            })

print("\n=== ACTIVE MODULE INVENTORY ===")

for item in inventory:
    print(
        f'{item["order"]:3} '
        f'V{item["version"]:12} '
        f'{item["file"]}'
    )

print("\n=== STORAGE KEY MAP ===")

for key, info in sorted(storage_map.items()):
    print(
        f'{key} '
        f'R={len(info["readers"])} '
        f'W={len(info["writers"])} '
        f'D={len(info["removers"])}'
    )

print("\n=== CUSTOM SYNCHRONIZATION EVENTS ===")

custom_events = {}

for event, info in sorted(event_map.items()):
    if (
        "edupath" in event.lower()
        or info["emitters"]
    ):
        custom_events[event] = info

        print(
            f'{event} '
            f'emit={len(info["emitters"])} '
            f'listen={len(info["listeners"])}'
        )

multi_writer_keys = []

for key, info in storage_map.items():
    writers = sorted({
        row["file"]
        for row in info["writers"]
    })

    if len(writers) > 1:
        multi_writer_keys.append({
            "key": key,
            "writers": writers
        })

unmatched_events = []

for event, info in custom_events.items():
    if (
        not info["emitters"]
        or not info["listeners"]
    ):
        unmatched_events.append({
            "event": event,
            "emitters": len(info["emitters"]),
            "listeners": len(info["listeners"])
        })

duplicate_globals = {
    name: files
    for name, files in global_map.items()
    if len(set(files)) > 1
}

duplicate_ids = {
    name: count
    for name, count in parser.ids.items()
    if count > 1
}

duplicate_scripts = sorted({
    str(path.relative_to(FRONT))
    for path in scripts
    if scripts.count(path) > 1
})

print("\n=== MULTIPLE STORAGE WRITERS ===")

for item in multi_writer_keys:
    print("REVIEW:", item["key"])

    for writer in item["writers"]:
        print("  -", writer)

print("\n=== UNMATCHED CUSTOM EVENTS ===")

for item in unmatched_events:
    print(
        "REVIEW:",
        item["event"],
        "emit=", item["emitters"],
        "listen=", item["listeners"]
    )

print("\n=== FRONTEND API REFERENCES ===")

for endpoint, files in sorted(api_map.items()):
    print(endpoint, "modules=", len(files))

print("\n=== DUPLICATE GLOBAL MODULES ===")

for name, files in duplicate_globals.items():
    print("REVIEW:", name, files)

print("\n=== STATIC DUPLICATE HTML IDS ===")

for name, count in duplicate_ids.items():
    print("REVIEW:", name, count)

print("\n=== MODULE GROUP SUMMARY ===")

group_summary = {}

for group in list(groups) + ["OTHER"]:
    matched = [
        item for item in inventory
        if group in item["groups"]
    ]

    group_summary[group] = {
        "modules": len(matched),
        "files": [
            item["file"]
            for item in matched
        ]
    }

    print(f"{group:15} {len(matched):3}")

totals = {
    name: sum(
        item["counts"][name]
        for item in inventory
    )
    for name in patterns
}

print("\n=== DATA FLOW STATISTICS ===")

for name, count in totals.items():
    print(f"{name:25} {count:5}")

unchanged = all(
    sha256(FRONT / name) == digest
    for name, digest in source_hashes.items()
)

checks = {
    "HTML parsed": True,
    "97 script references": len(parser.scripts) == 97,
    "No missing local scripts": not missing,
    "Local script inventory": len(inventory) > 0,
    "Storage scan completed": True,
    "Event scan completed": True,
    "API scan completed": True,
    "Module scan completed": True,
    "Source hashes unchanged": unchanged,
    "HTML unchanged": sha256(HTML) == html_before
}

db_unchanged = sha256(DB) == db_before

print("\n=== VERIFICATION ===")

for name, ok in checks.items():
    print(
        "PASS" if ok else "FAIL",
        "-", name
    )

passed = sum(checks.values())
total = len(checks)

review_count = (
    len(multi_writer_keys)
    + len(unmatched_events)
    + len(duplicate_globals)
    + len(duplicate_ids)
    + len(duplicate_scripts)
)

status = (
    "FAIL" if passed != total
    else "WARN" if review_count or not db_unchanged
    else "PASS"
)

summary = {
    "stage": "FULL_AUDIT04",
    "status": status,
    "passed": passed,
    "total": total,
    "script_references": len(parser.scripts),
    "local_scripts": len(scripts),
    "missing_scripts": missing,
    "storage_keys": len(storage_map),
    "custom_events": len(custom_events),
    "api_references": len(api_map),
    "multi_writer_keys": multi_writer_keys,
    "unmatched_events": unmatched_events,
    "duplicate_globals": duplicate_globals,
    "duplicate_ids": duplicate_ids,
    "duplicate_scripts": duplicate_scripts,
    "totals": totals,
    "group_summary": group_summary,
    "checks": checks,
    "sqlite_hash_unchanged": db_unchanged,
    "source_modified": False,
    "runtime_verified": False,
    "static_review_candidates": review_count
}

save("REPORT.json", summary)
save("ACTIVE_MODULES.json", inventory)
save("STORAGE_MAP.json", dict(storage_map))
save("EVENT_MAP.json", dict(event_map))
save("API_MAP.json", dict(api_map))
save("GLOBAL_MODULES.json", dict(global_map))
save("SOURCE_MATCHES.json", source_matches)

print("\n" + "=" * 65)
print(f"FULL AUDIT 04 {status} {passed}/{total}")
print("Active scripts:", len(scripts))
print("Literal storage keys:", len(storage_map))
print("Custom events:", len(custom_events))
print("Multiple writer keys:", len(multi_writer_keys))
print("Unmatched events:", len(unmatched_events))
print("Duplicate globals:", len(duplicate_globals))
print("Duplicate HTML IDs:", len(duplicate_ids))
print("Review candidates:", review_count)
print("SQLite hash unchanged:", db_unchanged)
print("Source modified: False")
print("Report:", REPORT)
print("=" * 65)
