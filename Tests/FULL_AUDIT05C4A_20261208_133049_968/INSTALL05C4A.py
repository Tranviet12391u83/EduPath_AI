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

STORAGE = FRONT / "js/eaut_academic_v2_storage.js"
RESTORE = FRONT / "js/eaut_academic_v2_restore.js"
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
print("FULL AUDIT 05.C.4.A")
print("ACADEMIC V2 STORAGE EXPANSION")
print("=" * 65)

db_before = sha(DB)

try:

    require(
        all(p.is_file() for p in [
            STORAGE, RESTORE, FORM,
            CATALOG, HTML, DB
        ]),
        "Required files missing"
    )

    passed("Required files found")

    restore_before = sha(RESTORE)
    form_before = sha(FORM)

    require(
        "EDUPATH_ACADEMIC_CANONICAL_V25"
        in FORM.read_text(encoding="utf-8-sig"),
        "Previous checkpoint missing"
    )

    passed("Previous canonical checkpoint verified")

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

    passed("Academic major catalog 20/20 verified")

    for path in [STORAGE, HTML]:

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

    source = STORAGE.read_text(
        encoding="utf-8-sig"
    )

    html = HTML.read_text(
        encoding="utf-8-sig"
    )

    marker = "EDUPATH_ACADEMIC_V2_STORAGE_20_MAJORS"

    require(
        marker not in source,
        "Storage patch already installed"
    )

    # Capture the profile associated with this form.

    anchor = (
        "    const manager = "
        "window.EduPathStudentProfile;"
    )

    replacement = anchor + """

    // EDUPATH_ACADEMIC_V2_STORAGE_20_MAJORS

    const catalog = window.EduPathProfileCatalogV25;

    const initialProfile = manager?.load?.();

    const initialScope = initialProfile
        ? Object.freeze({
            studentId: initialProfile.studentId,
            major: initialProfile.major
        })
        : null;

    function validAcademicMajor(majorId) {

        const item = catalog?.getMajor?.(majorId);

        return !!(
            item &&
            item.id === majorId &&
            item.active === true &&
            item.profileSupported === true
        );
    }

    function validAcademicScope(profile) {

        return !!(
            profile &&
            initialScope &&
            profile.studentId === initialScope.studentId &&
            profile.major === initialScope.major &&
            profile.studentId === sessionStorage.getItem(
                "edupath_active_student_v1"
            ) &&
            form.isConnected &&
            document.getElementById(
                "epStudentAcademicDataForm"
            ) === form &&
            window.EduPathStudentAcademicForm?.major
                === profile.major
        );
    }

    window.EduPathAcademicV2StorageContract = Object.freeze({
        version: "25.02.AUDIT05C4A",

        supportsMajor(majorId) {
            return validAcademicMajor(majorId);
        },

        getStatus() {

            const majors = (
                catalog?.getMajors?.() || []
            ).filter(item =>
                validAcademicMajor(item.id)
            );

            return {
                version: "25.02.AUDIT05C4A",
                totalMajors: majors.length,
                accountScopeGuard: true,
                storageSchemaChanged: false,
                automaticDataMigration: false
            };
        }
    });
"""

    patched = replace_once(
        source,
        anchor,
        replacement
    )

    old_guard = (
        '        if (!profile?.studentId ||\n'
        '            !["IT", "THERMAL"].includes(profile.major)) {'
    )

    new_guard = (
        '        if (!profile?.studentId ||\n'
        '            !validAcademicMajor(profile.major) ||\n'
        '            !validAcademicScope(profile)) {'
    )

    patched = replace_once(
        patched,
        old_guard,
        new_guard
    )

    passed("Legacy major restriction replaced")

    require(
        patched.count(marker) == 1
        and "validAcademicScope(profile)" in patched
        and "initialScope.studentId" in patched
        and "initialScope.major" in patched
        and "form.isConnected" in patched,
        "Account scope guard invalid"
    )

    passed("Student and major scope guard installed")

    # Verify that the existing payload is unchanged.

    payload_pattern = (
        r"const data = \{.*?\n        \};"
    )

    original_payload = re.search(
        payload_pattern,
        source,
        re.S
    )

    patched_payload = re.search(
        payload_pattern,
        patched,
        re.S
    )

    require(
        original_payload is not None
        and patched_payload is not None
        and original_payload.group(0)
            == patched_payload.group(0),
        "Academic data schema changed"
    )

    passed("Existing academic payload preserved")

    # Preserve every existing validation rule.

    validation_pattern = (
        r"const valid =.*?"
        r"\.includes\(data\.consent_status\);"
    )

    original_validation = re.search(
        validation_pattern,
        source,
        re.S
    )

    patched_validation = re.search(
        validation_pattern,
        patched,
        re.S
    )

    require(
        original_validation is not None
        and patched_validation is not None
        and original_validation.group(0)
            == patched_validation.group(0),
        "Academic validation changed"
    )

    passed("Existing academic validation preserved")

    for guard in [
        "edupath_academic_v2_",
        "encodeURIComponent(profile.studentId)",
        '"_" + profile.major',
        "localStorage.setItem(key, JSON.stringify(data))"
    ]:

        require(
            source.count(guard) > 0
            and source.count(guard)
            == patched.count(guard),
            "Storage contract changed: " + guard
        )

    passed("Existing LocalStorage contract preserved")

    require(
        patched.replace(
            new_guard,
            old_guard,
            1
        ).replace(
            replacement,
            anchor,
            1
        ) == source,
        "Unexpected source changes"
    )

    passed("Only approved source changes applied")

    html, count = re.subn(
        r"js/eaut_academic_v2_storage\.js"
        r"(?:\?[^\"'\s<>]*)?",
        "js/eaut_academic_v2_storage.js"
        "?v=2502AUDIT05C4A",
        html
    )

    require(
        count == 1,
        "HTML reference invalid"
    )

    require(
        html.index(
            "js/eaut_profile_catalog_v25.js"
        ) < html.index(
            "js/eaut_academic_v2_storage.js"
        ),
        "Catalog dependency order invalid"
    )

    passed("HTML cache and dependency order verified")

    node = shutil.which("node")

    if node:

        candidate = REPORT / STORAGE.name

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
        (STORAGE, patched),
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

    passed("Academic V2 storage patch installed")

    require(
        sha(RESTORE) == restore_before
        and sha(FORM) == form_before,
        "Unexpected academic module modification"
    )

    passed("Restore and academic form unchanged")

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
    "stage": "FULL_AUDIT05C4A",
    "status": status,
    "passed": len(checks),
    "checks": checks,
    "warnings": warnings,
    "supported_majors_expected": 20,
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
    f"FULL AUDIT 05.C.4.A "
    f"{status} {len(checks)}/14"
)

print("Supported majors expected: 20")
print("Storage schema changed: False")
print("Student data written: False")
print("SQLite unchanged:", summary["sqlite_unchanged"])
print("Runtime verified: False")
print("Backup:", BACKUP)
print("Report:", REPORT)
print("=" * 65)

sys.exit(0 if status == "PASS" else 1)
