import json
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
REPORT = Path(sys.argv[1])
FRONT = ROOT / "07_Frontend"
BACKEND = ROOT / "06_Backend"
DB = ROOT / "08_Database/edupath_k14.sqlite3"

PORTAL = FRONT / "js/eaut_simple_portal_v1.js"
CATALOG = FRONT / "js/eaut_profile_catalog_v25.js"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

before = sha(DB)

print("=" * 65)
print("FULL AUDIT 05.B.4.B.1 - PORTAL MAJOR CONTRACT")
print("=" * 65)

checks = {}
output = []

def capture(path, pattern, radius=15):
    lines = path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    ).splitlines()

    hits = [
        i for i, line in enumerate(lines)
        if re.search(pattern, line, re.I)
    ]

    selected = set()

    for i in hits:
        selected.update(
            range(
                max(0, i-radius),
                min(len(lines), i+radius+1)
            )
        )

    relative = str(path.relative_to(ROOT))

    output.append("\n" + "=" * 75)
    output.append("FILE: " + relative)
    output.append("=" * 75)

    for i in sorted(selected):
        output.append(f"{i+1:5}: {lines[i]}")

    print(
        f"CAPTURED: {relative} "
        f"| Matches: {len(hits)}"
    )

    return len(hits)

checks["Portal found"] = PORTAL.is_file()
checks["Catalog found"] = CATALOG.is_file()

print("\n=== PORTAL REGISTRATION AND MAJOR GUARDS ===")

portal_hits = capture(
    PORTAL,
    r"majorInput\.value|"
    r"majors\[|"
    r"const majors\s*=|"
    r"option\.disabled|"
    r"program\.code|"
    r"ai_supported|"
    r"THERMAL|"
    r"/api/simple/students/register|"
    r"function.*register|"
    r"function.*student",
    18
)

checks["Portal guards captured"] = portal_hits > 0

print("\n=== BACKEND REGISTRATION CONTRACT ===")

backend_hits = 0
backend_files = []

for path in BACKEND.rglob("*.py"):

    if "__pycache__" in path.parts:
        continue

    source = path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    )

    if not re.search(
        r"simple_student_registry|"
        r"students/register|"
        r"SimpleStudentRegister|"
        r"simple_student_progress",
        source,
        re.I
    ):
        continue

    count = capture(
        path,
        r"students/register|"
        r"simple_student_registry|"
        r"SimpleStudentRegister|"
        r"valid_major|"
        r"allowed_major|"
        r"SUPPORTED_MAJOR|"
        r"major\s*[:=]|"
        r"THERMAL|"
        r"ai_supported",
        20
    )

    backend_hits += count
    backend_files.append(
        str(path.relative_to(ROOT))
    )

checks["Backend registration captured"] = (
    backend_hits > 0
)

print("\n=== PROFILE AND SESSION MAPPING ===")

for name in [
    "eaut_account_isolation_v25.js",
    "eaut_assessment_bridge_v25.js",
    "eaut_major_identity_v24.js",
    "eaut_profile_session_1p4f.js"
]:
    path = FRONT / "js" / name

    if path.is_file():
        capture(
            path,
            r"major|THERMAL|"
            r"active_student|"
            r"program_code",
            8
        )

target = REPORT / "PORTAL_MAJOR_CONTRACT.txt"

target.write_text(
    "\n".join(output),
    encoding="utf-8"
)

checks["Source report created"] = target.is_file()
checks["SQLite unchanged"] = before == sha(DB)

passed = sum(checks.values())

status = (
    "PASS"
    if all(checks.values())
    else "FAIL"
)

summary = {
    "stage": "FULL_AUDIT05B4B1",
    "status": status,
    "checks": checks,
    "portal_matches": portal_hits,
    "backend_matches": backend_hits,
    "backend_files": backend_files,
    "source_modified": False,
    "database_written": False
}

(REPORT / "REPORT.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("\n=== VERIFICATION ===")

for name, ok in checks.items():
    print("PASS" if ok else "FAIL", "-", name)

print("\n" + "=" * 65)
print(
    f"FULL AUDIT 05.B.4.B.1 {status} "
    f"{passed}/{len(checks)}"
)
print("Backend files:", len(backend_files))
print("Source modified: False")
print("Database written: False")
print("Report:", REPORT)
print("UPLOAD FILE:")
print(target)
print("=" * 65)
