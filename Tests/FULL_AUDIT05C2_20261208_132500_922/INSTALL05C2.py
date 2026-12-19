import json
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
REPORT = Path(sys.argv[1])
BACKUP = Path(sys.argv[2])

FRONT = ROOT / "07_Frontend"

FORM = FRONT / "js/eaut_academic_student_form.js"
CATALOG = FRONT / "js/eaut_profile_catalog_v25.js"
HTML = FRONT / "eaut.html"

DB = ROOT / "08_Database/edupath_k14.sqlite3"

LEGACY = {"IT", "THERMAL"}

checks = {}
warnings = []
originals = {}
modified = []

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def passed(name):
    checks[name] = True
    print("PASS -", name)

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def replace_once(text, old, new):
    require(
        text.count(old) == 1,
        "Anchor not unique: " + old[:100]
    )
    return text.replace(old, new, 1)

print("=" * 65)
print("FULL AUDIT 05.C.2 - ACADEMIC PROFILE EXPANSION")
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
        and LEGACY.issubset(
            {m["id"] for m in catalog}
        ),
        "Catalog major count invalid"
    )

    passed("Catalog 20/20 verified")

    skill_ids = []

    for major in catalog:

        require(
            major["active"] is True
            and major["profileSupported"] is True
            and len(major["skills"]) == 9,
            "Invalid major configuration: " + major["id"]
        )

        for skill in major["skills"]:

            require(
                isinstance(skill["id"], str)
                and re.fullmatch(
                    r"[A-Z0-9_]+",
                    skill["id"]
                )
                and skill["name"]
                and skill["min"] == 1
                and skill["max"] == 5,
                "Invalid skill configuration"
            )

            skill_ids.append(skill["id"])

    require(
        len(skill_ids) == 180
        and len(set(skill_ids)) == 180,
        "Skill catalog mismatch"
    )

    passed("Skill catalog 180/180 verified")

    additions = [
        m for m in catalog
        if m["id"] not in LEGACY
    ]

    require(
        len(additions) == 18
        and sum(
            len(m["skills"])
            for m in additions
        ) == 162,
        "Additional major matrix invalid"
    )

    passed("18 new majors and 162 skills verified")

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
            "Backup mismatch"
        )

    passed("Source backup verified")

    source = FORM.read_text(
        encoding="utf-8-sig"
    )

    html = HTML.read_text(
        encoding="utf-8-sig"
    )

    marker = "EDUPATH_ACADEMIC_PROFILE_20_MAJORS"

    require(
        marker not in source,
        "Patch already installed"
    )

    # Preserve the original IT and THERMAL definitions.
    anchor = "    const key = profile && major"

    require(
        source.count(anchor) == 1,
        "Academic configuration anchor invalid"
    )

    extension = """
    // EDUPATH_ACADEMIC_PROFILE_20_MAJORS
    const catalog = window.EduPathProfileCatalogV25;

    const configuredMajors =
        catalog?.getMajors?.() || [];

    for (const item of configuredMajors) {

        if (
            item.active !== true ||
            item.profileSupported !== true ||
            Object.prototype.hasOwnProperty.call(
                subjects, item.id
            )
        ) {
            continue;
        }

        const skills = catalog.getSkills(item.id);

        if (
            !Array.isArray(skills) ||
            skills.length !== 9 ||
            !skills.every(skill =>
                typeof skill.id === "string" &&
                typeof skill.name === "string" &&
                skill.min === 1 &&
                skill.max === 5
            )
        ) {
            continue;
        }

        subjects[item.id] = skills.map(
            skill => [skill.id, skill.name]
        );

        names[item.id] = item.name;
    }

    const configuration = Object.freeze({
        version: "25.02.AUDIT05C2",

        getMajors() {
            return Object.keys(subjects);
        },

        getSkills(majorId) {
            return (subjects[majorId] || []).map(
                ([id, name]) => ({id, name})
            );
        },

        getMajorName(majorId) {
            return names[majorId] || null;
        }
    });

    window.EduPathAcademicConfigV25 = configuration;

"""

    patched = replace_once(
        source,
        anchor,
        extension + anchor
    )

    require(
        patched.replace(extension, "", 1) == source,
        "Existing form code changed unexpectedly"
    )

    passed("Legacy academic definitions preserved")

    guards = [
        "saved.studentId === profile.studentId",
        "saved.major === major",
        "currentProfile.studentId !== profile.studentId",
        "currentProfile.major !== major",
        "edupath_academic_form_v1_",
        "localStorage.setItem(key, JSON.stringify(data))",
        "form.checkValidity()",
        "value >= 1 && value <= 5"
    ]

    for guard in guards:

        require(
            source.count(guard) > 0
            and source.count(guard)
            == patched.count(guard),
            "Existing guard changed: " + guard
        )

    passed("Storage and validation guards preserved")

    require(
        patched.count(marker) == 1,
        "Academic extension marker invalid"
    )

    passed("Academic catalog extension prepared")

    html, count = re.subn(
        r"js/eaut_academic_student_form\.js"
        r"(?:\?[^\"'\s<>]*)?",
        "js/eaut_academic_student_form.js"
        "?v=2502AUDIT05C2",
        html
    )

    require(
        count == 1,
        "HTML script reference not unique"
    )

    require(
        html.index(
            "js/eaut_profile_catalog_v25.js"
        ) < html.index(
            "js/eaut_academic_student_form.js"
        ),
        "Catalog dependency order invalid"
    )

    passed("HTML reference and dependency order verified")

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

    passed("Academic profile patch installed")

    require(
        sha(DB) == db_before,
        "SQLite changed during installation"
    )

    passed("SQLite unchanged")

    print("\n=== ADDITIONAL ACADEMIC MAJORS ===")

    for index, major in enumerate(additions, 1):

        print(
            f"PASS - {index:02} "
            f"{major['id']:18} | "
            f"Skills: {len(major['skills'])}"
        )

    status = "PASS"

except Exception as exc:

    status = "FAIL"

    print("\nFAIL:", str(exc))

    for path in reversed(modified):

        path.write_bytes(originals[path])

        print("RESTORED:", path.name)

summary = {
    "stage": "FULL_AUDIT05C2",
    "status": status,
    "checks": checks,
    "warnings": warnings,
    "configured_majors_expected": 20,
    "additional_majors": 18,
    "additional_skills": 162,
    "legacy_definitions_preserved": True
        if status == "PASS" else None,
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
    f"FULL AUDIT 05.C.2 {status} "
    f"{sum(checks.values())}/11"
)

print("SQLite unchanged:", summary["sqlite_unchanged"])
print("Runtime verified: False")
print("Backup:", BACKUP)
print("Report:", REPORT)
print("=" * 65)

sys.exit(0 if status == "PASS" else 1)
