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

print("=" * 65)
print("FULL AUDIT 05.C.3.B")
print("CANONICAL ACADEMIC SKILL CONTRACT")
print("=" * 65)

db_before = sha(DB)

try:

    require(
        all(p.is_file() for p in [
            FORM, CATALOG, HTML, DB
        ]),
        "Required files missing"
    )

    passed("Required files found")

    source = FORM.read_text(
        encoding="utf-8-sig"
    )

    html = HTML.read_text(
        encoding="utf-8-sig"
    )

    require(
        "EDUPATH_ACADEMIC_PROFILE_20_MAJORS"
        in source
        and 'version: "25.02.AUDIT05C2"'
        in source,
        "Previous academic checkpoint missing"
    )

    passed("Previous academic checkpoint verified")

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

    data = json.loads(match.group(1))

    require(
        len(data) == 20
        and len({m["id"] for m in data}) == 20,
        "Major catalog invalid"
    )

    passed("Canonical major catalog 20/20")

    ids = []

    for major in data:

        require(
            major["active"] is True
            and major["profileSupported"] is True
            and len(major["skills"]) == 9,
            "Invalid major: " + major["id"]
        )

        for skill in major["skills"]:

            require(
                skill["min"] == 1
                and skill["max"] == 5
                and bool(skill["name"]),
                "Invalid skill"
            )

            ids.append(skill["id"])

    require(
        len(ids) == 180
        and len(set(ids)) == 180,
        "Canonical skill matrix invalid"
    )

    passed("Canonical skills 180/180")

    for path in [FORM, HTML]:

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

    marker = "EDUPATH_ACADEMIC_CANONICAL_V25"

    require(
        marker not in source,
        "Canonical contract already installed"
    )

    anchor = '        version: "25.02.AUDIT05C2",'

    require(
        source.count(anchor) == 1,
        "Academic configuration anchor invalid"
    )

    replacement = """
        version: "25.02.AUDIT05C3B",

        // EDUPATH_ACADEMIC_CANONICAL_V25

        getCanonicalSkills(majorId) {

            const item = catalog?.getMajor?.(majorId);

            if (
                !item ||
                item.active !== true ||
                item.profileSupported !== true
            ) {
                return [];
            }

            return (
                catalog.getSkills(item.id) || []
            ).map(skill => ({
                id: skill.id,
                name: skill.name,
                min: skill.min,
                max: skill.max
            }));
        },

        getSkillContract(majorId) {

            const item = catalog?.getMajor?.(majorId);

            if (
                !item ||
                item.active !== true ||
                item.profileSupported !== true
            ) {
                return null;
            }

            const canonical = (
                catalog.getSkills(item.id) || []
            ).map(skill => ({
                id: skill.id,
                name: skill.name,
                min: skill.min,
                max: skill.max
            }));

            const existing = (
                subjects[item.id] || []
            ).map(([id, name]) => ({
                id,
                name
            }));

            const legacy =
                item.id === "IT" ||
                item.id === "THERMAL";

            return {
                majorId: item.id,
                programCode: item.code,
                majorName: item.name,

                canonicalSkills: canonical,
                academicSkills: existing,

                canonicalCount: canonical.length,
                academicCount: existing.length,

                legacyCompatibility: legacy,
                automaticScoreConversion: false,

                scoreMin: 1,
                scoreMax: 5,

                source: "V25_PROFILE_CATALOG"
            };
        },

        getCanonicalStatus() {

            const majors = (
                catalog?.getMajors?.() || []
            ).filter(item =>
                item.active === true &&
                item.profileSupported === true
            );

            return {
                version: "25.02.AUDIT05C3B",
                totalMajors: majors.length,

                totalCanonicalSkills:
                    majors.reduce(
                        (sum, item) =>
                            sum +
                            catalog.getSkills(
                                item.id
                            ).length,
                        0
                    ),

                totalAcademicSkills:
                    Object.values(subjects).reduce(
                        (sum, skills) =>
                            sum + skills.length,
                        0
                    ),

                legacyCompatibility: true,
                automaticScoreConversion: false
            };
        },
""".strip("\n")

    patched = source.replace(
        anchor,
        replacement,
        1
    )

    require(
        patched.replace(
            replacement,
            anchor,
            1
        ) == source,
        "Unexpected existing source modification"
    )

    passed("Existing academic form preserved")

    for method in [
        "getCanonicalSkills",
        "getSkillContract",
        "getCanonicalStatus"
    ]:

        require(
            patched.count(method + "(") == 1,
            "Canonical method invalid: " + method
        )

    passed("Canonical academic contract prepared")

    require(
        patched.count(marker) == 1
        and "automaticScoreConversion: false"
        in patched,
        "Legacy compatibility contract invalid"
    )

    passed("Automatic score conversion disabled")

    for guard in [
        "edupath_academic_form_v1_",
        "saved.studentId === profile.studentId",
        "saved.major === major",
        "currentProfile.studentId !== profile.studentId",
        "currentProfile.major !== major",
        "localStorage.setItem(key, JSON.stringify(data))"
    ]:

        require(
            source.count(guard) > 0
            and source.count(guard)
            == patched.count(guard),
            "Storage guard changed: " + guard
        )

    passed("Existing storage and account guards preserved")

    html, count = re.subn(
        r"js/eaut_academic_student_form\.js"
        r"(?:\?[^\"'\s<>]*)?",
        "js/eaut_academic_student_form.js"
        "?v=2502AUDIT05C3B",
        html
    )

    require(
        count == 1,
        "HTML script reference invalid"
    )

    passed("HTML cache reference updated")

    node = shutil.which("node")

    if node:

        candidate = REPORT / FORM.name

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
        (FORM, patched),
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

    passed("Canonical contract installed")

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
    "stage": "FULL_AUDIT05C3B",
    "status": status,
    "passed": len(checks),
    "checks": checks,
    "warnings": warnings,
    "canonical_majors_expected": 20,
    "canonical_skills_expected": 180,
    "existing_academic_skills_expected": 170,
    "automatic_score_conversion": False,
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
    f"FULL AUDIT 05.C.3.B "
    f"{status} {len(checks)}/12"
)

print("Canonical majors expected: 20")
print("Canonical skills expected: 180")
print("Existing academic skills: 170")
print("Automatic score conversion: False")
print("SQLite unchanged:", summary["sqlite_unchanged"])
print("Runtime verified: False")
print("Backup:", BACKUP)
print("Report:", REPORT)
print("=" * 65)

sys.exit(0 if status == "PASS" else 1)
