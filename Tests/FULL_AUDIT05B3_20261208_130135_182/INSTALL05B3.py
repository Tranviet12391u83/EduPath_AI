import json
import hashlib
import shutil
import re
import sys
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
FRONT = ROOT / "07_Frontend"
HTML = FRONT / "eaut.html"
DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

TARGET = FRONT / "js/eaut_student_profile.js"
CATALOG = FRONT / "js/eaut_profile_catalog_v25.js"

REPORT = Path(sys.argv[1])
BACKUP = Path(sys.argv[2])

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

print("=" * 65)
print("FULL AUDIT 05.B.3 - PROFILE MANAGER 20 MAJORS")
print("=" * 65)

checks = {}
originals = {}
modified = False
db_before = sha(DB)

try:
    require(
        TARGET.is_file() and CATALOG.is_file(),
        "Required modules missing"
    )

    checks["Required modules found"] = True

    catalog_source = CATALOG.read_text(
        encoding="utf-8-sig"
    )

    match = re.search(
        r"const DATA\s*=\s*(\[.*?\]);",
        catalog_source,
        re.S
    )

    require(match is not None, "Catalog data missing")

    catalog = json.loads(match.group(1))

    ids = [
        m["id"] for m in catalog
        if m["active"] and m["profileSupported"]
    ]

    require(
        len(ids) == 20 and len(set(ids)) == 20,
        "Catalog must contain 20 unique majors"
    )

    checks["Catalog validated 20/20"] = True

    for path in [TARGET, HTML]:
        originals[path] = path.read_bytes()
        shutil.copy2(path, BACKUP / path.name)

        require(
            sha(path) == sha(BACKUP / path.name),
            f"Backup failed: {path.name}"
        )

    checks["Backup verified"] = True

    source = TARGET.read_text(encoding="utf-8-sig")

    marker = "EDUPATH_PROFILE_MANAGER_20_MAJORS"

    old = 'const MAJORS = ["IT", "THERMAL"];'

    new = """// EDUPATH_PROFILE_MANAGER_20_MAJORS
    const MAJORS = Object.freeze(
        window.EduPathProfileCatalogV25
            ?.getMajors()
            ?.filter(item =>
                item.active === true &&
                item.profileSupported === true
            )
            ?.map(item => item.id)
        ?? ["IT", "THERMAL"]
    );"""

    if marker not in source:

        require(
            source.count(old) == 1,
            "Legacy major anchor not unique"
        )

        updated = source.replace(old, new, 1)

    else:
        updated = source

    checks["Major validation upgraded"] = True

    guards = [
        'function activeStudentId()',
        'function scopedKey(prefix, suffix)',
        'function validStudentId(studentId)',
        'function validProfile(profile)',
        'function validMajor(major)',
        'return MAJORS.includes(major);',
        'studentId.trim() !== activeStudentId()',
        'if (!activeStudentId() || hasProfile())',
        'if (!activeStudentId() || !validMajor(newMajor))',
        'window.EduPathStudentProfile = Object.freeze'
    ]

    for guard in guards:
        require(
            guard in source and guard in updated,
            f"Security guard missing: {guard}"
        )

    checks["Account guards preserved"] = True

    require(
        source.count("localStorage.setItem") ==
        updated.count("localStorage.setItem")
        and
        source.count("localStorage.getItem") ==
        updated.count("localStorage.getItem"),
        "Storage operations changed"
    )

    checks["Storage operations preserved"] = True

    html = HTML.read_text(encoding="utf-8-sig")

    pattern = (
        r'(js/eaut_student_profile\.js)'
        r'(?:\?[^"\']*)?(?=["\'])'
    )

    updated_html, count = re.subn(
        pattern,
        r'\g<1>?v=2502AUDIT05B3',
        html
    )

    require(count == 1, "Profile script reference not unique")

    require(
        updated_html.index(
            "js/eaut_profile_catalog_v25.js"
        ) < updated_html.index(
            "js/eaut_student_profile.js"
        ),
        "Incorrect catalog load order"
    )

    checks["Script order verified"] = True

    require(
        sha(DB) == db_before,
        "SQLite changed during preflight"
    )

    modified = True

    TARGET.write_text(updated, encoding="utf-8")
    HTML.write_text(updated_html, encoding="utf-8")

    require(
        marker in TARGET.read_text(encoding="utf-8"),
        "Profile patch missing"
    )

    checks["Profile patch installed"] = True

    require(
        "eaut_student_profile.js?v=2502AUDIT05B3"
        in HTML.read_text(encoding="utf-8"),
        "Cache reference update failed"
    )

    checks["Cache reference updated"] = True

    require(
        sha(DB) == db_before,
        "SQLite changed"
    )

    checks["SQLite unchanged"] = True

    print("\n=== SUPPORTED MAJORS ===")

    for i, mid in enumerate(ids, 1):
        print(f"PASS - {i:02} {mid}")

    status = "PASS"

except Exception as exc:

    status = "FAIL"
    print("\nFAIL:", str(exc))

    if modified:
        for path, content in originals.items():
            path.write_bytes(content)

        print("ROLLBACK COMPLETED")

summary = {
    "stage": "FULL_AUDIT05B3",
    "status": status,
    "checks": checks,
    "sqlite_unchanged": sha(DB) == db_before,
    "runtime_verified": False,
    "student_data_modified": False,
    "profile_ui_updated": False,
    "backup": str(BACKUP)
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
    f"FULL AUDIT 05.B.3 {status} "
    f"{sum(checks.values())}/10"
)
print("SQLite unchanged:", summary["sqlite_unchanged"])
print("Student data modified: False")
print("Runtime verified: False")
print("Backup:", BACKUP)
print("Report:", REPORT)
print("=" * 65)

sys.exit(0 if status == "PASS" else 1)
