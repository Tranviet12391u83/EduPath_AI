import re
import json
import hashlib
import sys
from pathlib import Path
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

class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and attrs.get("src"):
            self.refs.append(attrs["src"])

parser = Parser()
parser.feed(HTML.read_text(encoding="utf-8-sig"))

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

before = {
    str(p): sha(p)
    for p in scripts + [HTML, DB]
}

keywords = re.compile(
    r"unsupported|disabled|coming.soon|"
    r"not.supported|developing|"
    r"đang phát triển|"
    r"đang được phát triển|"
    r"chưa hỗ trợ|"
    r"ai_supported|aiSupported|"
    r"MajorId|major_id|majorCode|"
    r"THERMAL|EAUT001|"
    r"/api/eaut/programs|"
    r"/api/eaut/v25/majors",
    re.I
)

priority = [
    "eaut_student_profile.js",
    "eaut_profile_ui.js",
    "eaut_profile_update.js",
    "eaut_profile_update_controller.js",
    "eaut_profile_controller.js",
    "eaut_simple_portal_v1.js",
    "eaut_unified_major_selector_v2.js",
    "eaut_multimajor_ui_v1.js",
    "eaut_academic_student_form.js",
    "eaut_academic_v2_extension.js",
    "eaut_academic_v2_storage.js",
    "eaut_academic_v2_restore.js",
    "eaut_major_identity_v24.js",
    "eaut_assessment_bridge_v25.js",
    "eaut_account_isolation_v25.js"
]

print("=" * 65)
print("FULL AUDIT 05.A - PROFILE MAJOR SOURCE")
print("=" * 65)

matches = []
sources = []
captured = []

for path in scripts + [HTML]:

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    )

    lines = text.splitlines()

    relative = path.relative_to(
        FRONT
    ).as_posix()

    file_matches = []

    for i, line in enumerate(lines):
        if not keywords.search(line):
            continue

        item = {
            "file": relative,
            "line": i + 1,
            "source": line.strip(),
            "context": [
                {
                    "line": j + 1,
                    "source": lines[j]
                }
                for j in range(
                    max(0, i - 4),
                    min(len(lines), i + 5)
                )
            ]
        }

        file_matches.append(item)
        matches.append(item)

    if path.name in priority:

        captured.append(path.name)

        sources.append(
            "\n" + "=" * 75
            + "\nFILE: " + relative
            + "\n" + "=" * 75
        )

        sources.extend(
            f"{i:5}: {line}"
            for i, line in enumerate(lines, 1)
        )

        print(
            "CAPTURED:",
            relative,
            "| matches:",
            len(file_matches)
        )

    if path == HTML:

        for item in file_matches:
            sources.append(
                "\nHTML CONTEXT:"
            )

            sources.extend(
                f'{r["line"]:5}: {r["source"]}'
                for r in item["context"]
            )

print("\n=== PROFILE RESTRICTION CANDIDATES ===")

restriction = re.compile(
    r"unsupported|disabled|"
    r"coming.soon|developing|"
    r"not.supported|"
    r"đang phát triển|"
    r"chưa hỗ trợ|"
    r"ai_supported|aiSupported",
    re.I
)

for item in matches:

    if not restriction.search(
        item["source"]
    ):
        continue

    name = Path(item["file"]).name

    if (
        name not in priority
        and name != "eaut.html"
        and "catalog" not in name.lower()
    ):
        continue

    print(
        f'{item["file"]}:{item["line"]}'
    )

    print(
        "  " + item["source"][:250]
    )

print("\n=== CATALOG API REFERENCES ===")

for item in matches:
    if (
        "/api/eaut/programs" in item["source"]
        or "/api/eaut/v25/majors" in item["source"]
    ):
        print(
            f'{item["file"]}:{item["line"]}'
        )
        print("  " + item["source"][:250])

(REPORT / "PROFILE_MAJOR_SOURCE.txt").write_text(
    "\n".join(sources),
    encoding="utf-8"
)

(REPORT / "MAJOR_REFERENCES.json").write_text(
    json.dumps(
        matches,
        ensure_ascii=False,
        indent=2
    ),
    encoding="utf-8"
)

unchanged = all(
    sha(Path(p)) == digest
    for p, digest in before.items()
)

checks = {
    "Active scripts 97/97":
        len(scripts) == 97,

    "Profile source captured":
        "eaut_student_profile.js" in captured,

    "Portal source captured":
        "eaut_simple_portal_v1.js" in captured,

    "Major selector captured":
        "eaut_unified_major_selector_v2.js" in captured,

    "Assessment bridge captured":
        "eaut_assessment_bridge_v25.js" in captured,

    "Major references captured":
        len(matches) > 0,

    "Source report created":
        (REPORT / "PROFILE_MAJOR_SOURCE.txt").is_file(),

    "Source and SQLite unchanged":
        unchanged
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
    "stage": "FULL_AUDIT05A",
    "status": status,
    "passed": passed,
    "total": total,
    "captured_modules": captured,
    "major_references": len(matches),
    "checks": checks,
    "source_modified": False,
    "database_written": False,
    "profile_sync_fixed": False
}

(REPORT / "REPORT.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("\n" + "=" * 65)
print(f"FULL AUDIT 05.A {status} {passed}/{total}")
print("Modules captured:", len(captured))
print("Major references:", len(matches))
print("Source modified: False")
print("Database written: False")
print("Report:", REPORT)
print("UPLOAD FILE:")
print(REPORT / "PROFILE_MAJOR_SOURCE.txt")
print("=" * 65)
