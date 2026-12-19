import json
import hashlib
import shutil
import sqlite3
import re
import sys
import subprocess
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
REPORT = Path(sys.argv[1])
BACKUP = Path(sys.argv[2])

FRONT = ROOT / "07_Frontend"
PORTAL = FRONT / "js/eaut_simple_portal_v1.js"
SESSION = FRONT / "js/eaut_profile_session_1p4f.js"
CATALOG = FRONT / "js/eaut_profile_catalog_v25.js"
MANAGER = FRONT / "js/eaut_student_profile.js"
HTML = FRONT / "eaut.html"
DB = ROOT / "08_Database/edupath_k14.sqlite3"
ROUTER = ROOT / "06_Backend/eaut_simple_router.py"

PREVIOUS = (
    ROOT / "Tests"
    / "FULL_AUDIT05B4B2C1_FIX02_20261208_131007_656"
    / "REPORT.json"
)

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def replace_once(text, old, new):
    require(
        text.count(old) == 1,
        "Anchor not unique: " + old[:100]
    )
    return text.replace(old, new, 1)

def regex_once(text, pattern, replacement):
    result, count = re.subn(
        pattern,
        lambda _: replacement,
        text,
        flags=re.S
    )
    require(
        count == 1,
        "Regex anchor count: " + str(count)
        + " | " + pattern[:100]
    )
    return result

print("=" * 65)
print("FULL AUDIT 05.B.4.B.2.C.2 - PORTAL 20 MAJORS")
print("=" * 65)

checks = {}
warnings = []
originals = {}
modified = []

db_before = sha(DB)
router_before = sha(ROUTER)

try:
    required = [
        PORTAL, SESSION, CATALOG,
        MANAGER, HTML, DB, ROUTER, PREVIOUS
    ]

    require(
        all(p.is_file() for p in required),
        "Required files missing"
    )

    checks["Required files found"] = True

    previous = json.loads(
        PREVIOUS.read_text(encoding="utf-8-sig")
    )

    require(
        previous["status"] == "PASS"
        and previous["production_migration_applied"] is True
        and len(previous["checks"]) == 14
        and all(previous["checks"].values()),
        "Production migration not accepted"
    )

    checks["Production migration verified"] = True

    raw = CATALOG.read_text(encoding="utf-8-sig")

    match = re.search(
        r"const DATA\s*=\s*(\[.*?\]);",
        raw,
        re.S
    )

    require(match is not None, "Catalog DATA missing")

    catalog = json.loads(match.group(1))

    ids = [m["id"] for m in catalog]
    codes = [m["code"] for m in catalog]

    require(
        len(catalog) == 20
        and len(set(ids)) == 20
        and len(set(codes)) == 20
        and all(
            m["active"] is True
            and m["profileSupported"] is True
            and m["name"]
            for m in catalog
        ),
        "Invalid profile catalog"
    )

    checks["Catalog 20/20 verified"] = True

    db = sqlite3.connect(
        DB.as_uri() + "?mode=ro",
        uri=True
    )

    try:
        sql = db.execute("""
            SELECT sql FROM sqlite_master
            WHERE type = 'table'
            AND name = 'simple_student_registry'
        """).fetchone()[0]

        require(
            all("'" + major + "'" in sql for major in ids),
            "SQLite major constraint incomplete"
        )

        require(
            db.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0] == "ok",
            "SQLite integrity failed"
        )

        require(
            not db.execute(
                "PRAGMA foreign_key_check"
            ).fetchall(),
            "Foreign key error"
        )

    finally:
        db.close()

    checks["SQLite supports catalog identifiers"] = True

    require(
        "EDUPATH_PROFILE_MANAGER_20_MAJORS"
        in MANAGER.read_text(encoding="utf-8-sig"),
        "Profile manager upgrade missing"
    )

    checks["Profile manager dependency verified"] = True

    for path in [PORTAL, SESSION, HTML]:
        originals[path] = path.read_bytes()

        destination = BACKUP / path.relative_to(ROOT)

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        shutil.copy2(path, destination)

        require(
            sha(path) == sha(destination),
            "Backup failed: " + path.name
        )

    checks["Source backup verified"] = True

    portal = PORTAL.read_text(encoding="utf-8-sig")
    session = SESSION.read_text(encoding="utf-8-sig")
    html = HTML.read_text(encoding="utf-8-sig")

    # 1. Shared canonical major catalog.
    portal = regex_once(
        portal,
        r"const majors\s*=\s*\{IT:.*?THERMAL:.*?\};",
        """// EDUPATH_PORTAL_20_MAJORS
  const profileCatalog = window.EduPathProfileCatalogV25;

  const portalMajors = (
    profileCatalog?.getMajors?.() || []
  ).filter(item =>
    item.active === true &&
    item.profileSupported === true
  );

  const majors = Object.freeze(
    Object.fromEntries(
      portalMajors.map(item => [item.id, item.name])
    )
  );"""
    )

    portal = replace_once(
        portal,
        "return program?.name_vi || majors[code] || code;",
        """return profileCatalog?.getMajor?.(code)?.name
      || program?.name_vi || majors[code] || code;"""
    )

    checks["Portal major names synchronized"] = True

    # 2. Replace registration dropdown population.
    portal = regex_once(
        portal,
        r"const previous = select\.value;"
        r".*?"
        r"select\.value = previous;",
        """const previous = select.value;

        const previousId =
          profileCatalog?.getMajorId?.(previous)
          || previous;

        if (portalMajors.length !== 20) {
          throw new Error('Profile catalog incomplete');
        }

        const placeholder = Array.from(select.options)
          .find(option => !option.value);

        const options = [
          placeholder
            ? placeholder.cloneNode(true)
            : new Option('Chon nganh hoc', '')
        ];

        for (const item of portalMajors) {
          const option = new Option(item.name, item.id);

          option.disabled = false;
          option.dataset.programCode = item.code;

          options.push(option);
        }

        select.replaceChildren(...options);

        select.value = portalMajors.some(
          item => item.id === previousId
        ) ? previousId : '';"""
    )

    checks["Registration dropdown upgraded"] = True

    # 3. Validate canonical IDs before registration.
    portal = replace_once(
        portal,
        "const major = majorInput.value;",
        """const major =
      profileCatalog?.getMajorId?.(majorInput.value)
      || '';"""
    )

    portal = replace_once(
        portal,
        "!eautProgramCatalog.some(p => p.code === major)",
        "!portalMajors.some(item => item.id === major)"
    )

    checks["Registration major validation upgraded"] = True

    # 4. Synchronize advisor filter identifiers.
    portal = regex_once(
        portal,
        r"const syncEautAdvisorMajors = \(\) => \{"
        r".*?"
        r"majorFilter\.value = values\.includes\(advisorMajor\)"
        r"\s*\?\s*advisorMajor\s*:\s*'all';"
        r"\s*\};",
        """const syncEautAdvisorMajors = () => {
      const selected =
        profileCatalog?.getMajorId?.(advisorMajor)
        || advisorMajor;

      const options = [
        new Option('T' + '\\u1ea5t c\\u1ea3 ng\\u00e0nh', 'all')
      ];

      for (const item of portalMajors) {
        options.push(new Option(item.name, item.id));
      }

      majorFilter.replaceChildren(...options);

      advisorMajor = portalMajors.some(
        item => item.id === selected
      ) ? selected : 'all';

      majorFilter.value = advisorMajor;
    };"""
    )

    checks["Advisor major filter synchronized"] = True

    # 5. Display the full major name in profile session.
    session = replace_once(
        session,
        'majors[major] || major || "Chua cap nhat"'
        if 'majors[major] || major || "Chua cap nhat"' in session
        else 'majors[major] || major || "Ch\u01b0a c\u1eadp nh\u1eadt"',
        """window.EduPathProfileCatalogV25
          ?.getMajor?.(major)?.name
          || majors[major] || major
          || "Ch\\u01b0a c\\u1eadp nh\\u1eadt" """
    )

    checks["Profile session names upgraded"] = True

    # 6. Preserve existing security and persistence anchors.
    guards = [
        "if (advisorToken)",
        "checkLocalProfile(id, major, name)",
        "localStorage.getItem(DEVICE + id)",
        "device_token: device || null",
        "window.EduPathStudentProfile?.create(id, major)",
        "/api/simple/students/register",
        "sessionStorage.setItem(STUDENT, id)"
    ]

    original_portal = originals[PORTAL].decode("utf-8-sig")

    for guard in guards:
        require(
            original_portal.count(guard) > 0
            and portal.count(guard)
            == original_portal.count(guard),
            "Existing guard changed: " + guard
        )

    checks["Existing authentication guards preserved"] = True

    require(
        "option.disabled = true;" not in portal
        or portal.count("option.disabled = true;")
        < original_portal.count("option.disabled = true;"),
        "Registration lock not removed"
    )

    require(
        "option.textContent += ' (\u0110ang ph\u00e1t tri\u1ec3n)';"
        not in portal,
        "Development label retained"
    )

    checks["Legacy registration lock removed"] = True

    # 7. Update script cache references.
    for filename in [PORTAL.name, SESSION.name]:
        html = regex_once(
            html,
            r"js/" + re.escape(filename)
            + r"(?:\?[^\"'\s<>]*)?",
            "js/" + filename + "?v=2502AUDIT05B4B2C2"
        )

    require(
        html.index("js/eaut_profile_catalog_v25.js")
        < html.index("js/eaut_simple_portal_v1.js")
        and html.index("js/eaut_profile_catalog_v25.js")
        < html.index("js/eaut_profile_session_1p4f.js"),
        "Catalog script order invalid"
    )

    checks["HTML references and order verified"] = True

    candidates = {
        PORTAL: portal,
        SESSION: session,
        HTML: html
    }

    node = shutil.which("node")

    if node:
        for path in [PORTAL, SESSION]:
            test = REPORT / path.name

            test.write_text(
                candidates[path],
                encoding="utf-8"
            )

            result = subprocess.run(
                [node, "--check", str(test)],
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
            "Node.js unavailable; browser syntax test pending"
        )

    # 8. Install only the three approved files.
    for path, content in candidates.items():

        require(
            path.read_bytes() == originals[path],
            "Source changed during installation"
        )

        modified.append(path)

        path.write_text(content, encoding="utf-8")

        require(
            path.read_text(encoding="utf-8") == content,
            "Write verification failed: " + path.name
        )

    checks["Portal patches installed"] = True

    require(
        sha(DB) == db_before,
        "SQLite changed"
    )

    checks["SQLite unchanged"] = True

    require(
        sha(ROUTER) == router_before,
        "Backend changed"
    )

    checks["Backend unchanged"] = True

    print("\n=== CANONICAL PORTAL MAJORS ===")

    for index, item in enumerate(catalog, 1):
        print(
            f"PASS - {index:02} "
            f"{item['id']:18} | {item['code']}"
        )

    status = "PASS"

except Exception as exc:
    status = "FAIL"

    print("\nFAIL:", str(exc))

    for path in reversed(modified):
        path.write_bytes(originals[path])
        print("RESTORED:", path.name)

summary = {
    "stage": "FULL_AUDIT05B4B2C2",
    "status": status,
    "checks": checks,
    "warnings": warnings,
    "sqlite_unchanged": sha(DB) == db_before,
    "backend_unchanged": sha(ROUTER) == router_before,
    "student_data_modified": False,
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

for warning in warnings:
    print("WARN -", warning)

print("\n" + "=" * 65)
print(
    f"FULL AUDIT 05.B.4.B.2.C.2 {status} "
    f"{sum(checks.values())}/16"
)
print("SQLite unchanged:", summary["sqlite_unchanged"])
print("Backend unchanged:", summary["backend_unchanged"])
print("Student data modified: False")
print("Runtime verified: False")
print("Backup:", BACKUP)
print("Report:", REPORT)
print("=" * 65)

sys.exit(0 if status == "PASS" else 1)
