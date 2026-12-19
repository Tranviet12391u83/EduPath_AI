import json
import hashlib
import shutil
import re
import sys
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
FRONT = ROOT / "07_Frontend"
HTML = FRONT / "eaut.html"
DB = ROOT / "08_Database/edupath_k14.sqlite3"

UI = FRONT / "js/eaut_profile_ui.js"
UPDATE = FRONT / "js/eaut_profile_update.js"
MANAGER = FRONT / "js/eaut_student_profile.js"
CATALOG = FRONT / "js/eaut_profile_catalog_v25.js"

REPORT = Path(sys.argv[1])
BACKUP = Path(sys.argv[2])

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def replace_once(source, old, new, label):
    require(
        source.count(old) == 1,
        f"Anchor not unique: {label}"
    )
    return source.replace(old, new, 1)

print("=" * 65)
print("FULL AUDIT 05.B.4.A - PROFILE UI 20 MAJORS")
print("=" * 65)

checks = {}
originals = {}
modified = False
db_before = sha(DB)

try:
    require(
        all(p.is_file() for p in [
            UI, UPDATE, MANAGER, CATALOG, HTML
        ]),
        "Required files missing"
    )

    checks["Required files found"] = True

    require(
        "EDUPATH_PROFILE_MANAGER_20_MAJORS"
        in MANAGER.read_text(encoding="utf-8-sig"),
        "Profile manager patch missing"
    )

    raw = CATALOG.read_text(encoding="utf-8-sig")

    match = re.search(
        r"const DATA\s*=\s*(\[.*?\]);",
        raw,
        re.S
    )

    require(match is not None, "Catalog missing")

    catalog = json.loads(match.group(1))

    ids = [
        m["id"] for m in catalog
        if m["active"] and m["profileSupported"]
    ]

    require(
        len(ids) == 20 and len(set(ids)) == 20,
        "Invalid catalog"
    )

    checks["Dependencies validated"] = True

    for path in [UI, UPDATE, HTML]:

        originals[path] = path.read_bytes()

        shutil.copy2(path, BACKUP / path.name)

        require(
            sha(path) == sha(BACKUP / path.name),
            f"Backup failed: {path.name}"
        )

    checks["Backup verified"] = True

    ui = UI.read_text(encoding="utf-8-sig")
    update = UPDATE.read_text(encoding="utf-8-sig")

    marker = "EDUPATH_PROFILE_UI_20_MAJORS"

    catalog_block = """// EDUPATH_PROFILE_UI_20_MAJORS
        const majors =
            window.EduPathProfileCatalogV25
                ?.getMajors()
                ?.filter(item =>
                    item.active === true &&
                    item.profileSupported === true
                )
            ?? (
                Array.isArray(options.majors)
                    ? options.majors.filter(item =>
                        item &&
                        ["IT", "THERMAL"].includes(item.id)
                    )
                    : []
            );"""

    if marker not in ui:

        old = """const majors = Array.isArray(options.majors)
            ? options.majors
            : [];"""

        ui_new = replace_once(
            ui, old, catalog_block, "Profile UI catalog"
        )

        old_filter = (
            '!["IT", "THERMAL"].includes(major.id)'
        )

        new_filter = """!(
                    window.EduPathProfileCatalogV25
                        ?.isSupported(major.id)
                    ?? ["IT", "THERMAL"].includes(major.id)
                )"""

        ui_new = replace_once(
            ui_new,
            old_filter,
            new_filter,
            "Profile UI major filter"
        )

    else:
        ui_new = ui

    checks["Create profile UI upgraded"] = True

    if marker not in update:

        old = """const majors = Array.isArray(options.majors)
            ? options.majors.filter(
                item =>
                    item &&
                    ["IT", "THERMAL"].includes(item.id)
            )
            : [];"""

        update_new = replace_once(
            update,
            old,
            catalog_block,
            "Update profile catalog"
        )

    else:
        update_new = update

    checks["Update profile UI upgraded"] = True

    for guard in [
        "manager.create(studentId, major)",
        'typeof options.onCreated === "function"'
    ]:
        require(
            guard in ui and guard in ui_new,
            f"Create guard missing: {guard}"
        )

    for guard in [
        "window.confirm(",
        "if (!confirmed) return;",
        "manager.updateMajor(newMajor)",
        "majors.some(item => item.id === newMajor)",
        "if (major.id === profile.major) continue;",
        'typeof options.onUpdated === "function"'
    ]:
        require(
            guard in update and guard in update_new,
            f"Update guard missing: {guard}"
        )

    checks["Existing handlers preserved"] = True

    html = HTML.read_text(encoding="utf-8-sig")

    for name in [UI.name, UPDATE.name]:

        pattern = (
            r"(js/" + re.escape(name) + r")"
            r"(?:\?[^\"']*)?(?=[\"'])"
        )

        html, count = re.subn(
            pattern,
            r"\g<1>?v=2502AUDIT05B4A",
            html
        )

        require(
            count == 1,
            f"Script reference not unique: {name}"
        )

    checks["Cache references prepared"] = True

    require(
        sha(DB) == db_before,
        "SQLite changed during preflight"
    )

    modified = True

    UI.write_text(ui_new, encoding="utf-8")
    UPDATE.write_text(update_new, encoding="utf-8")
    HTML.write_text(html, encoding="utf-8")

    for path in [UI, UPDATE]:

        content = path.read_text(encoding="utf-8")

        require(
            marker in content and
            "EduPathProfileCatalogV25" in content,
            f"Patch missing: {path.name}"
        )

    checks["UI patches installed"] = True

    installed = HTML.read_text(encoding="utf-8")

    require(
        installed.count("?v=2502AUDIT05B4A") == 2,
        "Cache references invalid"
    )

    checks["Cache references verified"] = True

    require(
        sha(DB) == db_before,
        "SQLite changed"
    )

    checks["SQLite unchanged"] = True

    status = "PASS"

    print("\n=== CATALOG OPTIONS ===")

    for i, item in enumerate(catalog, 1):
        print(
            f"PASS - {i:02} "
            f"{item['id']:18} "
            f"| {item['code']}"
        )

except Exception as exc:

    status = "FAIL"
    print("\nFAIL:", str(exc))

    if modified:
        for path, content in originals.items():
            path.write_bytes(content)

        print("ROLLBACK COMPLETED")

summary = {
    "stage": "FULL_AUDIT05B4A",
    "status": status,
    "checks": checks,
    "sqlite_unchanged": sha(DB) == db_before,
    "student_data_modified": False,
    "portal_modified": False,
    "runtime_verified": False,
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
    f"FULL AUDIT 05.B.4.A {status} "
    f"{sum(checks.values())}/10"
)
print("SQLite unchanged:", summary["sqlite_unchanged"])
print("Student data modified: False")
print("Portal modified: False")
print("Runtime verified: False")
print("Backup:", BACKUP)
print("Report:", REPORT)
print("=" * 65)

sys.exit(0 if status == "PASS" else 1)
