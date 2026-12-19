import json
import re
import sys
import hashlib
import shutil
import subprocess
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
REPORT = Path(sys.argv[1])
BACKUP = Path(sys.argv[2])

FRONT = ROOT / "07_Frontend"

RESTORE = FRONT / "js/eaut_academic_v2_restore.js"
STORAGE = FRONT / "js/eaut_academic_v2_storage.js"
FORM = FRONT / "js/eaut_academic_student_form.js"
CATALOG = FRONT / "js/eaut_profile_catalog_v25.js"
HTML = FRONT / "eaut.html"
DB = ROOT / "08_Database/edupath_k14.sqlite3"

checks = []
warnings = []
originals = {}
modified = []

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def passed(name):
    checks.append(name)
    print("PASS -", name)

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def replace_once(source, old, new):
    require(
        source.count(old) == 1,
        "Source anchor not unique: " + old[:100]
    )
    return source.replace(old, new, 1)

print("=" * 65)
print("FULL AUDIT 05.C.4.B")
print("ACADEMIC V2 RESTORE EXPANSION")
print("=" * 65)

db_before = sha(DB)

try:

    require(
        all(p.is_file() for p in [
            RESTORE, STORAGE, FORM,
            CATALOG, HTML, DB
        ]),
        "Required files missing"
    )

    passed("Required files found")

    storage_before = sha(STORAGE)
    form_before = sha(FORM)

    require(
        "EDUPATH_ACADEMIC_V2_STORAGE_20_MAJORS"
        in STORAGE.read_text(encoding="utf-8-sig"),
        "Previous storage checkpoint missing"
    )

    passed("Previous storage checkpoint verified")

    raw = CATALOG.read_text(
        encoding="utf-8-sig"
    )

    match = re.search(
        r"const DATA\s*=\s*(\[.*?\]);",
        raw,
        re.S
    )

    require(
        match is not None,
        "Catalog DATA missing"
    )

    catalog = json.loads(match.group(1))

    require(
        len(catalog) == 20
        and len({m["id"] for m in catalog}) == 20
        and all(
            m["active"] is True
            and m["profileSupported"] is True
            for m in catalog
        ),
        "Catalog validation failed"
    )

    passed("Restore major catalog 20/20 verified")

    for path in [RESTORE, HTML]:

        originals[path] = path.read_bytes()

        destination = (
            BACKUP / path.relative_to(ROOT)
        )

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        shutil.copy2(path, destination)

        require(
            sha(path) == sha(destination),
            "Backup verification failed"
        )

    passed("Source backup verified")

    source = RESTORE.read_text(
        encoding="utf-8-sig"
    )

    html = HTML.read_text(
        encoding="utf-8-sig"
    )

    marker = "EDUPATH_ACADEMIC_V2_RESTORE_20_MAJORS"

    require(
        marker not in source,
        "Restore patch already installed"
    )

    anchor = "    let initialized = false;"

    extension = """
    // EDUPATH_ACADEMIC_V2_RESTORE_20_MAJORS

    function validRestoreMajor(majorId) {

        const item =
            window.EduPathProfileCatalogV25
                ?.getMajor?.(majorId);

        return !!(
            item &&
            item.id === majorId &&
            item.active === true &&
            item.profileSupported === true
        );
    }

    function validRestoreScope(profile, form) {

        return !!(
            profile?.studentId &&
            validRestoreMajor(profile.major) &&
            profile.studentId ===
                sessionStorage.getItem(
                    "edupath_active_student_v1"
                ) &&
            form?.isConnected &&
            document.getElementById(
                "epStudentAcademicDataForm"
            ) === form &&
            window.EduPathStudentAcademicForm
                ?.major === profile.major
        );
    }

    window.EduPathAcademicV2RestoreContract =
        Object.freeze({

            version: "25.02.AUDIT05C4B",

            supportsMajor(majorId) {
                return validRestoreMajor(majorId);
            },

            getStatus() {

                const majors = (
                    window.EduPathProfileCatalogV25
                        ?.getMajors?.() || []
                ).filter(item =>
                    validRestoreMajor(item.id)
                );

                return {
                    version: "25.02.AUDIT05C4B",
                    totalMajors: majors.length,
                    accountScopeGuard: true,
                    readOnly: true,
                    storageSchemaChanged: false
                };
            }
        });

"""

    patched = replace_once(
        source,
        anchor,
        extension + anchor
    )

    passed("Canonical restore contract prepared")

    old_ready = (
        "                form &&\n"
        "                profile?.studentId &&\n"
        "                profile?.major &&"
    )

    new_ready = (
        "                validRestoreScope(profile, form) &&"
    )

    patched = replace_once(
        patched,
        old_ready,
        new_ready
    )

    passed("Restore readiness scope verified")

    old_guard = (
        "    if (!form || !profile?.studentId "
        "|| !profile?.major) {"
    )

    new_guard = (
        "    if (!validRestoreScope(profile, form)) {"
    )

    patched = replace_once(
        patched,
        old_guard,
        new_guard
    )

    passed("Student and major restore guard installed")

    for guard in [
        "edupath_academic_v2_",
        "encodeURIComponent(profile.studentId)",
        '"_" + profile.major',
        "localStorage.getItem(key)",
        "data.student_id !== profile.studentId",
        "data.major !== profile.major"
    ]:

        require(
            source.count(guard) > 0
            and source.count(guard)
            == patched.count(guard),
            "Restore storage contract changed: " + guard
        )

    passed("Existing restore storage contract preserved")

    fields = [
        "academic_year",
        "credits_expected",
        "failed_courses",
        "academic_warning",
        "study_hours_per_week",
        "attendance_rate",
        "data_source",
        "consent_status"
    ]

    for field in fields:

        require(
            source.count('"' + field + '"') > 0
            and source.count('"' + field + '"')
            == patched.count('"' + field + '"'),
            "Academic field changed: " + field
        )

    require(
        "element.value = String(data[name]);"
        in patched,
        "Original restore assignment missing"
    )

    passed("All 8 academic restore fields preserved")

    require(
        not re.search(
            r"(?:localStorage|sessionStorage)"
            r"\s*\.\s*(?:setItem|removeItem|clear)\s*\(",
            patched
        ),
        "Unexpected storage write detected"
    )

    passed("Restore module remains read-only")

    require(
        patched.replace(
            extension + anchor,
            anchor,
            1
        ).replace(
            new_ready,
            old_ready,
            1
        ).replace(
            new_guard,
            old_guard,
            1
        ) == source,
        "Unexpected source modification"
    )

    passed("Only approved source changes applied")

    html, count = re.subn(
        r"js/eaut_academic_v2_restore\.js"
        r"(?:\?[^\"'\s<>]*)?",
        "js/eaut_academic_v2_restore.js"
        "?v=2502AUDIT05C4B",
        html
    )

    require(
        count == 1,
        "HTML restore reference invalid"
    )

    require(
        html.index(
            "js/eaut_profile_catalog_v25.js"
        ) < html.index(
            "js/eaut_academic_v2_restore.js"
        ),
        "Catalog dependency order invalid"
    )

    passed("HTML cache and dependency order verified")

    node = shutil.which("node")

    if node:

        candidate = REPORT / RESTORE.name

        candidate.write_text(
            patched,
            encoding="utf-8"
        )

        result = subprocess.run(
            [node, "--check", str(candidate)],
            capture_output=True,
            text=True
        )

        require(
            result.returncode == 0,
            result.stderr
        )

        print("PASS - JavaScript syntax")

    else:

        warnings.append(
            "Node.js unavailable; browser test required"
        )

    for path, content in [
        (RESTORE, patched),
        (HTML, html)
    ]:

        require(
            path.read_bytes() == originals[path],
            "Source changed during installation"
        )

        modified.append(path)

        path.write_text(
            content,
            encoding="utf-8"
        )

        require(
            path.read_text(
                encoding="utf-8"
            ) == content,
            "Write verification failed"
        )

    passed("Academic V2 restore patch installed")

    require(
        sha(STORAGE) == storage_before
        and sha(FORM) == form_before,
        "Unexpected academic module modification"
    )

    passed("Storage and academic form unchanged")

    require(
        sha(DB) == db_before,
        "SQLite changed during installation"
    )

    passed("SQLite unchanged")

    status = "PASS"

except Exception as exc:

    status = "FAIL"

    print("FAIL:", str(exc))

    for path in reversed(modified):

        path.write_bytes(originals[path])

        print("RESTORED:", path.name)

summary = {
    "stage": "FULL_AUDIT05C4B",
    "status": status,
    "passed": len(checks),
    "checks": checks,
    "warnings": warnings,
    "supported_majors_expected": 20,
    "restore_fields": 8,
    "storage_schema_changed": False,
    "student_data_written": False,
    "sqlite_unchanged": sha(DB) == db_before,
    "runtime_verified": False,
    "backup": str(BACKUP)
}

(REPORT / "REPORT.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

for warning in warnings:
    print("WARN -", warning)

print("\n" + "=" * 65)

print(
    f"FULL AUDIT 05.C.4.B "
    f"{status} {len(checks)}/15"
)

print("Supported majors expected: 20")
print("Restore fields: 8")
print("Storage schema changed: False")
print("Student data written: False")
print("SQLite unchanged:", summary["sqlite_unchanged"])
print("Runtime verified: False")
print("Backup:", BACKUP)
print("Report:", REPORT)
print("=" * 65)

sys.exit(0 if status == "PASS" else 1)
