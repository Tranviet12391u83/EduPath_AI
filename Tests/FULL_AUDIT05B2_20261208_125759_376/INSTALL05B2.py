import json
import hashlib
import urllib.request
import shutil
import re
import sys
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
FRONT = ROOT / "07_Frontend"
HTML = FRONT / "eaut.html"
DB = ROOT / "08_Database" / "edupath_k14.sqlite3"
TARGET = FRONT / "js/eaut_profile_catalog_v25.js"

REPORT = Path(sys.argv[1])
BACKUP = Path(sys.argv[2])

API = "http://127.0.0.1:8000"

EXPECTED = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS", "FOOD_NUTRITION",
    "BUSINESS", "MARKETING", "BANKING",
    "ACCOUNTING", "LAW", "ENGLISH",
    "HOTEL", "TOURISM", "PHARMACY", "NURSING"
]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def get(path):
    with urllib.request.urlopen(
        API + path, timeout=15
    ) as response:
        return json.load(response)

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

print("=" * 65)
print("FULL AUDIT 05.B.2 - UNIFIED PROFILE CATALOG")
print("=" * 65)

db_before = sha(DB)
original_html = HTML.read_bytes()
original_target = (
    TARGET.read_bytes() if TARGET.exists() else None
)

checks = {}
catalog = []
modified = False

try:
    data = get("/api/eaut/v25/roadmap/majors")
    majors = data["majors"]

    ids = [m["MajorId"] for m in majors]
    codes = [m["ProgramCode"] for m in majors]

    require(
        len(ids) == 20 and set(ids) == set(EXPECTED),
        "Invalid major catalog"
    )

    require(
        len(set(codes)) == 20,
        "Duplicate program codes"
    )

    require(
        all(m["Active"] is True for m in majors),
        "Inactive major detected"
    )

    checks["Catalog 20/20"] = True
    checks["Unique program codes"] = True
    checks["All majors active"] = True

    print("\n=== VALIDATING MAJOR SKILLS ===")

    for major in majors:

        mid = major["MajorId"]

        skills = get(
            f"/api/eaut/v25/majors/{mid}/skills"
        )["skills"]

        contract = get(
            f"/api/eaut/v25/roadmap/contract/{mid}"
        )["contract"]

        required = contract["required_score_ids"]

        skill_map = {
            s["question_id"]: s
            for s in skills
        }

        require(
            len(required) > 0
            and len(set(required)) == len(required),
            f"{mid}: invalid required skill IDs"
        )

        require(
            len(skill_map) == len(skills),
            f"{mid}: duplicate skill IDs"
        )

        require(
            set(required).issubset(skill_map),
            f"{mid}: missing required skills"
        )

        fields = []

        for sid in required:
            s = skill_map[sid]

            require(
                s["major_id"] == mid
                and s["program_code"] == major["ProgramCode"]
                and s["score_min"] == 1
                and s["score_max"] == 5
                and bool(s["skill_name"].strip()),
                f"{mid}: invalid skill {sid}"
            )

            fields.append({
                "id": sid,
                "name": s["skill_name"],
                "min": s["score_min"],
                "max": s["score_max"]
            })

        catalog.append({
            "id": mid,
            "code": major["ProgramCode"],
            "name": major["Name"],
            "sqliteName": major["SQLiteName"],
            "group": major["Group"],
            "programType": major["ProgramType"],
            "active": True,
            "profileSupported": True,
            "roadmapSupported": True,
            "legacyAISupported": bool(
                major["AISupported"]
            ),
            "engine": contract["engine"],
            "skills": fields
        })

        print(
            f"PASS - {mid:18} "
            f"| {major['ProgramCode']} "
            f"| Skills: {len(fields)}"
        )

    checks["Skills validated 20/20"] = True

    order = [
        "IT", "THERMAL"
    ] + [
        m for m in EXPECTED
        if m not in ("IT", "THERMAL")
    ]

    catalog.sort(
        key=lambda item: order.index(item["id"])
    )

    payload = json.dumps(
        catalog,
        ensure_ascii=False,
        indent=2
    )

    js = r"""
/* EDUPATH_PROFILE_CATALOG_V25 */
/* FULL AUDIT 05.B.2 */
(function () {
    "use strict";

    const DATA = __CATALOG__;

    const copy = value =>
        JSON.parse(JSON.stringify(value));

    const normalize = value =>
        String(value ?? "").trim().toUpperCase();

    function find(value) {
        const key = normalize(value);

        return DATA.find(item =>
            normalize(item.id) === key ||
            normalize(item.code) === key ||
            normalize(item.name) === key ||
            normalize(item.sqliteName) === key
        ) || null;
    }

    function getMajor(value) {
        const item = find(value);
        return item ? copy(item) : null;
    }

    function getMajors() {
        return copy(DATA);
    }

    function getMajorId(value) {
        return find(value)?.id ?? null;
    }

    function getProgramCode(value) {
        return find(value)?.code ?? null;
    }

    function getSkills(value) {
        const item = find(value);
        return item ? copy(item.skills) : [];
    }

    function isSupported(value) {
        return find(value)?.profileSupported === true;
    }

    function getStatus() {
        return {
            version: "25.02.AUDIT05B2",
            ready: true,
            total: DATA.length,
            profileSupported: DATA.filter(
                m => m.profileSupported
            ).length,
            roadmapSupported: DATA.filter(
                m => m.roadmapSupported
            ).length,
            legacyAISupported: DATA.filter(
                m => m.legacyAISupported
            ).length,
            totalSkills: DATA.reduce(
                (n, m) => n + m.skills.length, 0
            ),
            source: "V25_API_SNAPSHOT",
            readOnly: true
        };
    }

    window.EduPathProfileCatalogV25 = Object.freeze({
        getMajor,
        getMajors,
        getMajorId,
        getProgramCode,
        getSkills,
        isSupported,
        getStatus
    });

    console.info(
        "[EduPath Profile Catalog V25]",
        getStatus()
    );
})();
""".replace("__CATALOG__", payload)

    html = original_html.decode("utf-8-sig")

    # Remove only this module's previous reference.
    html = re.sub(
        r'<script\b[^>]*src=["\']'
        r'js/eaut_profile_catalog_v25\.js'
        r'(?:\?[^"\']*)?["\'][^>]*>'
        r'\s*</script>\s*',
        '',
        html,
        flags=re.I
    )

    anchor = re.compile(
        r'<script\b[^>]*src=["\']'
        r'js/eaut_student_profile\.js'
        r'(?:\?[^"\']*)?["\'][^>]*>',
        re.I
    )

    matches = list(anchor.finditer(html))

    require(
        len(matches) == 1,
        "Student profile script anchor is not unique"
    )

    position = matches[0].start()

    reference = (
        '<script src="js/eaut_profile_catalog_v25.js'
        '?v=2502AUDIT05B2"></script>\n    '
    )

    updated_html = (
        html[:position] + reference + html[position:]
    )

    checks["Unique integration anchor"] = True

    shutil.copy2(HTML, BACKUP / "eaut.html")

    if TARGET.exists():
        shutil.copy2(
            TARGET,
            BACKUP / TARGET.name
        )

    require(
        sha(BACKUP / "eaut.html") == sha(HTML),
        "HTML backup verification failed"
    )

    checks["Backup verified"] = True

    require(
        sha(DB) == db_before,
        "SQLite changed during preflight"
    )

    modified = True

    TARGET.write_text(js, encoding="utf-8")

    HTML.write_text(
        updated_html,
        encoding="utf-8"
    )

    require(
        TARGET.is_file()
        and TARGET.stat().st_size > 0,
        "Catalog module installation failed"
    )

    checks["Catalog module installed"] = True

    installed = HTML.read_text(encoding="utf-8-sig")

    require(
        installed.count(
            "js/eaut_profile_catalog_v25.js"
        ) == 1,
        "Duplicate catalog reference"
    )

    require(
        installed.index(
            "js/eaut_profile_catalog_v25.js"
        ) < installed.index(
            "js/eaut_student_profile.js"
        ),
        "Incorrect module load order"
    )

    checks["Script order verified"] = True

    require(
        sha(DB) == db_before,
        "SQLite hash changed"
    )

    checks["SQLite unchanged"] = True

    (REPORT / "CATALOG.json").write_text(
        json.dumps(
            catalog,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    checks["Catalog report created"] = True

    status = "PASS"

except Exception as exc:

    status = "FAIL"

    print("\nFAIL:", str(exc))

    if modified:
        HTML.write_bytes(original_html)

        if original_target is None:
            TARGET.unlink(missing_ok=True)
        else:
            TARGET.write_bytes(original_target)

        print("ROLLBACK COMPLETED")

summary = {
    "stage": "FULL_AUDIT05B2",
    "status": status,
    "checks": checks,
    "major_count": len(catalog),
    "total_skills": sum(
        len(m["skills"]) for m in catalog
    ),
    "sqlite_unchanged": sha(DB) == db_before,
    "runtime_verified": False,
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
    f"FULL AUDIT 05.B.2 {status} "
    f"{sum(checks.values())}/10"
)
print("Majors:", len(catalog))
print("Total skills:", summary["total_skills"])
print("SQLite unchanged:", summary["sqlite_unchanged"])
print("Runtime verified: False")
print("Backup:", BACKUP)
print("Report:", REPORT)
print("=" * 65)

sys.exit(0 if status == "PASS" else 1)
