import os
import re
import json
import hashlib
import shutil
import subprocess
from pathlib import Path

VERSION = "25.02.H.2.B"

root = Path(os.environ["EP_ROOT"])
backup = Path(os.environ["EP_BACKUP"])
output = Path(os.environ["EP_OUTPUT"])

front = root / "07_Frontend"
html = front / "eaut.html"

module = (
    front / "js" /
    "eaut_account_isolation_v25.js"
)

targets = {html, module}

BEGIN = "<!-- EP_ACCOUNT_ISOLATION_V25_BEGIN -->"
END = "<!-- EP_ACCOUNT_ISOLATION_V25_END -->"

ANCHOR = "<!-- EP_ROADMAP_PAGE_V25_END -->"

JS = r"""
(() => {
    "use strict";

    const VERSION = "25.02.H.2.B";

    const SESSION =
        "edupath_active_student_v1";

    const MAJORS = Object.freeze([
        "IT", "MECH", "AUTO", "THERMAL",
        "CONTROL", "ELECTRIC", "CIVIL",
        "FOOD", "FOOD_BUSINESS",
        "FOOD_NUTRITION", "BUSINESS",
        "MARKETING", "BANKING",
        "ACCOUNTING", "LAW", "ENGLISH",
        "HOTEL", "TOURISM",
        "PHARMACY", "NURSING"
    ]);

    const PREFIX = Object.freeze({
        current: "edupath_v25_roadmap_current:",
        history: "edupath_v25_roadmap_history:",
        progress: "edupath_v25_progress:"
    });

    function validStudentId(value) {
        return typeof value === "string" &&
            /^\d{8}$/.test(value);
    }

    function validMajor(value) {
        return MAJORS.includes(value);
    }

    function validPlanId(value) {
        return typeof value === "string" &&
            /^[a-f0-9]{64}$/.test(value);
    }

    function resolveContext(raw, profile) {
        if (!validStudentId(raw)) return null;

        if (!profile ||
            profile.studentId !== raw ||
            !validMajor(profile.major)) {
            return null;
        }

        return Object.freeze({
            studentId: raw,
            majorId: profile.major
        });
    }

    function validContext(context) {
        return !!(
            context &&
            validStudentId(context.studentId) &&
            validMajor(context.majorId)
        );
    }

    function currentContext() {
        try {
            const raw = sessionStorage.getItem(SESSION);

            const profile =
                window.EduPathStudentProfile?.load?.();

            return resolveContext(raw, profile);
        } catch {
            return null;
        }
    }

    function isCurrent(context) {
        if (!validContext(context)) return false;

        const active = currentContext();

        return !!(
            active &&
            active.studentId === context.studentId &&
            active.majorId === context.majorId
        );
    }

    function makeKey(type, context, planId) {
        if (!Object.hasOwn(PREFIX, type) ||
            !validContext(context)) {
            return null;
        }

        const base = PREFIX[type] +
            "student:" + context.studentId +
            ":" + context.majorId;

        if (type === "current") {
            return base;
        }

        if (!validPlanId(planId)) {
            return null;
        }

        return base + ":" + planId;
    }

    function ownsRecord(context, record) {
        return !!(
            validContext(context) &&
            record &&
            record.version === 25 &&
            record.schemaVersion === 1 &&
            record.studentId === context.studentId &&
            record.majorId === context.majorId &&
            validPlanId(record.planId) &&
            record.fingerprint === record.planId
        );
    }

    function getStatus() {
        const active = currentContext();

        return {
            Version: VERSION,
            Ready: true,
            SupportedMajors: MAJORS.length,
            ActiveContext: !!active,
            Major: active?.majorId ?? null,
            Namespaces: Object.keys(PREFIX),
            ReadOnly: true,
            AutoSave: false,
            ProgressConnected: false,
            LegacyModified: false
        };
    }

    window.EduPathAccountIsolationV25 =
        Object.freeze({
            version: VERSION,
            validStudentId,
            validMajor,
            validPlanId,
            validContext,
            resolveContext,
            currentContext,
            isCurrent,
            makeKey,
            ownsRecord,
            getMajors: () => [...MAJORS],
            getStatus
        });

    console.log(
        "[EduPath] Account Isolation V25 ready"
    );
})();
""".strip() + "\n"

results = []
originals = {}
changed = False

def check(name, condition):
    results.append({
        "Test": name,
        "Status": "PASS" if condition else "FAIL"
    })
    if not condition:
        raise RuntimeError(name)

def sha(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def inventory():
    result = {}

    for folder in (
        root / "06_Backend",
        root / "08_Database",
        front
    ):
        if not folder.exists():
            continue

        for path in folder.rglob("*"):
            if not path.is_file():
                continue

            if path in targets:
                continue

            if path.suffix.lower() in {
                ".py", ".js", ".css", ".html",
                ".sqlite", ".sqlite3", ".db",
                ".wal", ".shm"
            } or path.name.endswith(("-wal", "-shm")):
                result[str(path)] = sha(path)

    launcher = root / "Start_EduPath_AI_EAUT.bat"

    if launcher.exists():
        result[str(launcher)] = sha(launcher)

    return result

def atomic_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".h2b.tmp")
    temp.write_bytes(content)
    os.replace(temp, path)

try:
    check("Frontend HTML exists", html.is_file())

    required = [
        "eaut_student_profile.js",
        "eaut_progress.js",
        "eaut_roadmap_store.js",
        "eaut_roadmap_controller_v25.js",
        "eaut_roadmap_page_v25.js",
        "eaut_roadmap_renderer_v25.js"
    ]

    check(
        "Required modules available",
        all((front / "js" / x).is_file()
            for x in required)
    )

    protected_before = inventory()

    text = html.read_text(encoding="utf-8-sig")

    check(
        "Unique insertion anchor",
        text.count(ANCHOR) == 1
    )

    for path in targets:
        originals[path] = (
            path.read_bytes() if path.exists()
            else None
        )

        if path.exists():
            destination = backup / path.relative_to(root)
            destination.parent.mkdir(
                parents=True, exist_ok=True
            )
            shutil.copy2(path, destination)

    state = {
        str(path.relative_to(root)): {
            "Existed": data is not None,
            "SHA256": hashlib.sha256(data).hexdigest()
            if data is not None else None
        }
        for path, data in originals.items()
    }

    (backup / "BACKUP_STATE.json").write_text(
        json.dumps(state, indent=2),
        encoding="utf-8"
    )

    check(
        "Backup verified",
        all(
            data is None or
            (backup / path.relative_to(root)).read_bytes()
            == data
            for path, data in originals.items()
        )
    )

    block = (
        BEGIN + "\n"
        '<script src="js/eaut_account_isolation_v25.js'
        '?v=2502H2B"></script>\n'
        + END
    )

    if BEGIN in text or END in text:
        check(
            "Existing marker integrity",
            text.count(BEGIN) == 1 and
            text.count(END) == 1 and
            text.index(BEGIN) < text.index(END)
        )

        text = re.sub(
            re.escape(BEGIN) + r".*?" + re.escape(END),
            lambda _: block,
            text,
            count=1,
            flags=re.S
        )
    else:
        text = text.replace(
            ANCHOR,
            ANCHOR + "\n" + block,
            1
        )

    check(
        "Unique module reference",
        text.count(
            "js/eaut_account_isolation_v25.js"
        ) == 1
    )

    check(
        "No storage write operations",
        not re.search(
            r"\.(setItem|removeItem|clear)\s*\(",
            JS
        )
    )

    check(
        "No network operations",
        not re.search(
            r"\b(fetch|XMLHttpRequest|WebSocket)\s*\(",
            JS
        )
    )

    candidate = output / module.name
    candidate.write_text(JS, encoding="utf-8")

    node = shutil.which("node")

    if node:
        result = subprocess.run(
            [node, "--check", str(candidate)],
            capture_output=True,
            text=True
        )
        check("JavaScript syntax", result.returncode == 0)
    else:
        results.append({
            "Test": "Node syntax check",
            "Status": "WARN"
        })

    changed = True

    atomic_write(module, JS.encode("utf-8"))
    atomic_write(html, text.encode("utf-8"))

    check(
        "Installed module integrity",
        module.read_bytes() == JS.encode("utf-8")
    )

    check(
        "HTML registration verified",
        html.read_text(encoding="utf-8").count(BEGIN) == 1
        and html.read_text(encoding="utf-8").count(END) == 1
    )

    check(
        "Protected source and database integrity",
        inventory() == protected_before
    )

except Exception as error:
    if changed:
        for path, data in originals.items():
            if data is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, data)

    if not any(x["Status"] == "FAIL" for x in results):
        results.append({
            "Test": str(error),
            "Status": "FAIL"
        })

    print("ERROR:", str(error))

    if changed:
        print("ROLLBACK COMPLETED")

passes = sum(x["Status"] == "PASS" for x in results)
warns = sum(x["Status"] == "WARN" for x in results)
fails = sum(x["Status"] == "FAIL" for x in results)

report = {
    "Version": VERSION,
    "Status": "FAIL" if fails else "PASS",
    "Pass": passes,
    "Warn": warns,
    "Fail": fails,
    "Total": len(results),
    "Installed": not bool(fails),
    "SupportedMajors": 20,
    "DatabaseWriteRequested": False,
    "AutoSave": False,
    "ProgressConnected": False,
    "BackupPath": str(backup),
    "OutputPath": str(output),
    "Tests": results
}

(output / "H2B_INSTALL_REPORT.json").write_text(
    json.dumps(report, indent=2),
    encoding="utf-8"
)

for item in results:
    print(item["Status"], "-", item["Test"])

print(json.dumps(report, indent=2))

raise SystemExit(1 if fails else 0)
