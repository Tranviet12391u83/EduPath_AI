import os
import re
import json
import shutil
import hashlib
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(os.environ["EP_ROOT"])
BACKUP = Path(os.environ["EP_BACKUP"])
OUTPUT = Path(os.environ["EP_OUTPUT"])

VERSION = "25.02.G.5.E4"

FRONT = ROOT / "07_Frontend"

HTML = FRONT / "eaut.html"

CONTROLLER = FRONT / "js/eaut_roadmap_controller_v25.js"

JS = FRONT / "js/eaut_roadmap_page_v25.js"

CSS = FRONT / "css/eaut_roadmap_page_v25.css"

TESTS = []
ORIGINAL = {}
CHANGED = []

def check(name, condition):
    TESTS.append({
        "Test": name,
        "Status": "PASS" if condition else "FAIL"
    })

    print(("PASS" if condition else "FAIL") + " - " + name)

    if not condition:
        raise RuntimeError(name)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def atomic(path, data):
    temp = path.with_name(path.name + ".g5e4.tmp")

    try:
        temp.write_bytes(data)
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()

JS_CODE = r"""
(() => {
    "use strict";

    const VERSION = "25.02.G.5.E4";

    const EVENT = "edupath:v25:roadmap-generated";

    const ANCHOR_ID = "epRoadmapPageAnchorV25";

    const PANEL_ID = "epRoadmapRendererV25";

    window.EduPathRoadmapPagePreviewV25?.destroy?.();

    window.EduPathRoadmapPreviewStateV25?.destroy?.();

    window.EduPathRoadmapPageV25?.destroy?.();

    let record = null;
    let marker = null;
    let destroyed = false;
    let scheduled = false;
    let mountedFingerprint = null;
    let dismissed = false;
    let lastRoute = location.hash;

    const stats = {
        Captured: 0,
        Rendered: 0,
        Rejected: 0,
        OwnershipCleared: 0,
        Errors: 0
    };

    const renderer = () =>
        window.EduPathRoadmapRendererV25;

    const controller = () =>
        window.EduPathRoadmapControllerV25;

    const owner = () =>
        sessionStorage.getItem(
            "edupath_active_student_v1"
        );

    const profileMajor = () =>
        window.EduPathStudentProfile?.load?.()?.major;

    function visible(node) {
        if (!node?.isConnected) return false;

        if (!node.getClientRects().length)
            return false;

        for (let p = node; p; p = p.parentElement) {
            const style = getComputedStyle(p);

            if (
                p.hidden ||
                style.display === "none" ||
                style.visibility === "hidden"
            ) return false;
        }

        return true;
    }

    function valid() {
        return !!record &&
            !!owner() &&
            record.owner === owner() &&
            record.major === profileMajor();
    }

    function getPlan() {
        return valid()
            ? structuredClone(record.plan)
            : null;
    }

    function findAnchor() {
        return [
            document.getElementById(
                "epRoadmapDashboardV24"
            ),

            document.getElementById(
                "epLegacyRoadmapRendererV1"
            )
        ].find(visible) || null;
    }

    function unmount() {
        if (!marker) return;

        const panel = document.getElementById(PANEL_ID);

        if (
            panel &&
            panel.previousElementSibling === marker
        ) {
            renderer()?.unmount();
        }

        marker.remove();

        marker = null;
        mountedFingerprint = null;
    }

    function clear() {
        record = null;
        dismissed = false;
        unmount();
    }

    function capture(event) {
        if (destroyed) return;

        if (
            !["#analysis", "#ai"].includes(location.hash)
        ) return;

        try {
            const R = renderer();
            const C = controller();

            const plan = R?.getPlan();
            const status = C?.getStatus();

            const student = owner();
            const major = profileMajor();

            if (
                !R ||
                !C ||
                !plan ||
                !student ||
                !major ||
                plan.major_id !== major ||
                status?.Major !== major ||
                status?.LastResult?.Major !== major ||
                status?.LastResult?.StudentDataSaved !== false ||
                plan.roadmap_fingerprint !==
                    event.detail?.fingerprint
            ) {
                stats.Rejected++;
                return;
            }

            R.validatePlan(plan);

            const select = document.getElementById(
                "ep2350MajorSelect"
            );

            record = {
                owner: student,
                major,
                majorName:
                    select?.selectedOptions[0]?.textContent
                    || major,
                fingerprint: plan.roadmap_fingerprint,
                plan: structuredClone(plan)
            };

            dismissed = false;

            stats.Captured++;

        } catch (error) {
            stats.Errors++;

            console.error(
                "[EP25 Preview Capture]",
                error
            );
        }
    }

    function sync() {
        if (destroyed) return false;

        if (record && !valid()) {
            stats.OwnershipCleared++;
            clear();
        }

        if (location.hash !== "#roadmap") {
            unmount();
            return false;
        }

        if (!valid() || dismissed) {
            unmount();
            return false;
        }

        const R = renderer();

        const anchor = findAnchor();

        if (!R || !anchor) {
            unmount();
            return false;
        }

        const existing =
            document.getElementById(PANEL_ID);

        if (
            marker?.isConnected &&
            mountedFingerprint === record.fingerprint
        ) {
            if (
                existing &&
                existing.previousElementSibling === marker &&
                visible(existing)
            ) return true;

            // Renderer was closed by the user.
            if (!existing) {
                dismissed = true;
                unmount();
                return false;
            }
        }

        unmount();

        marker = document.createElement("div");

        marker.id = ANCHOR_ID;

        marker.className = "ep25-roadmap-page-anchor";

        anchor.before(marker);

        try {
            R.render(
                structuredClone(record.plan),
                {
                    anchor: marker,
                    majorName: record.majorName,
                    synthetic: false
                }
            );

            mountedFingerprint = record.fingerprint;

            stats.Rendered++;

            return true;

        } catch (error) {
            stats.Errors++;

            R.unmount();

            unmount();

            console.error(
                "[EP25 Roadmap Page]",
                error
            );

            return false;
        }
    }

    function schedule() {
        if (destroyed || scheduled) return;

        scheduled = true;

        requestAnimationFrame(() => {
            scheduled = false;
            sync();
        });
    }

    function onRoute() {
        const next = location.hash;

        if (next !== lastRoute) {
            dismissed = false;
            lastRoute = next;

            unmount();
        }

        schedule();
    }

    const observer = new MutationObserver(schedule);

    observer.observe(document.documentElement, {
        childList: true,
        subtree: true,
        attributes: true,
        attributeFilter: ["hidden", "style", "class"]
    });

    window.addEventListener(EVENT, capture);

    window.addEventListener("hashchange", onRoute);

    window.addEventListener("storage", schedule);

    const timer = setInterval(schedule, 500);

    window.EduPathRoadmapPageV25 = Object.freeze({
        version: VERSION,

        sync,

        getPlan,

        clear,

        getStatus() {
            const plan = getPlan();

            const panel = document.getElementById(PANEL_ID);

            return {
                Version: VERSION,
                Ready: !destroyed,
                Route: location.hash,
                HasPreview: !!plan,
                Mounted:
                    location.hash === "#roadmap" &&
                    !!marker &&
                    panel?.previousElementSibling === marker &&
                    visible(panel),
                Major: plan?.major_id || null,
                Weeks: plan?.duration_weeks ?? null,
                WeeklyHours: plan?.weekly_hours ?? null,
                TotalHours: plan?.total_hours ?? null,
                Tasks: plan?.total_tasks ?? null,
                ...stats,
                MemoryOnly: true,
                AutoSave: false,
                ProgressConnected: false
            };
        },

        destroy() {
            destroyed = true;

            observer.disconnect();

            clearInterval(timer);

            window.removeEventListener(EVENT, capture);

            window.removeEventListener(
                "hashchange", onRoute
            );

            window.removeEventListener(
                "storage", schedule
            );

            clear();

            delete window.EduPathRoadmapPageV25;
        }
    });

    schedule();

    console.log(
        "[EP25] Roadmap Page READY",
        VERSION
    );
})();
"""

CSS_CODE = """
#epRoadmapPageAnchorV25 {
    display: block;
    width: 100%;
    height: 0;
    min-height: 0;
    margin: 0;
    padding: 0;
}

#epRoadmapPageAnchorV25 + #epRoadmapRendererV25 {
    margin-top: 0;
    margin-bottom: 20px;
    min-width: 0;
    max-width: 100%;
    box-sizing: border-box;
}
"""

EVENT_BEGIN = "// EP_ROADMAP_PAGE_EVENT_V25_BEGIN"
EVENT_END = "// EP_ROADMAP_PAGE_EVENT_V25_END"

EVENT_CODE = """
            // EP_ROADMAP_PAGE_EVENT_V25_BEGIN
            window.dispatchEvent(new CustomEvent(
                "edupath:v25:roadmap-generated",
                {
                    detail: {
                        fingerprint: plan.roadmap_fingerprint
                    }
                }
            ));
            // EP_ROADMAP_PAGE_EVENT_V25_END
"""

def add_event(source):
    pattern = (
        re.escape(EVENT_BEGIN)
        + r".*?"
        + re.escape(EVENT_END)
    )

    matches = list(re.finditer(pattern, source, re.S))

    if len(matches) > 1:
        raise RuntimeError("Duplicate Controller event")

    if matches:
        return re.sub(
            pattern,
            lambda _: EVENT_CODE.strip(),
            source,
            flags=re.S
        )

    if EVENT_BEGIN in source or EVENT_END in source:
        raise RuntimeError("Broken Controller event markers")

    anchor = (
        'StudentDataSaved: false\n'
        '            };'
    )

    if source.count(anchor) != 1:
        raise RuntimeError(
            "Controller source anchor mismatch"
        )

    return source.replace(
        anchor,
        anchor + "\n" + EVENT_CODE,
        1
    )

def add_block(text, begin, end, content, anchor):
    pattern = (
        re.escape(begin) + r".*?" + re.escape(end)
    )

    block = begin + "\n" + content + "\n" + end

    matches = list(re.finditer(pattern, text, re.S))

    if len(matches) > 1:
        raise RuntimeError("Duplicate marker: " + begin)

    if matches:
        return re.sub(
            pattern,
            lambda _: block,
            text,
            flags=re.S
        )

    if begin in text or end in text:
        raise RuntimeError("Broken marker: " + begin)

    if text.count(anchor) != 1:
        raise RuntimeError("Invalid anchor: " + anchor)

    return text.replace(
        anchor,
        anchor + "\n" + block,
        1
    )

TARGETS = {HTML, CONTROLLER, JS, CSS}

def protected_inventory():
    paths = []

    for folder in [
        ROOT / "06_Backend",
        ROOT / "08_Database",
        FRONT
    ]:
        if not folder.exists():
            continue

        for p in folder.rglob("*"):
            if not p.is_file():
                continue

            if "__pycache__" in p.parts:
                continue

            if p in TARGETS:
                continue

            if p.suffix.lower() in {
                ".py", ".js", ".css", ".html",
                ".sqlite", ".sqlite3", ".db"
            }:
                paths.append(p)

    launcher = ROOT / "Start_EduPath_AI_EAUT.bat"

    if launcher.exists():
        paths.append(launcher)

    return {
        str(p): sha(p)
        for p in sorted(set(paths))
    }

status = "FAIL"
error = None
rollback = False

try:
    check("Frontend HTML exists", HTML.is_file())

    check("Controller exists", CONTROLLER.is_file())

    required = [
        "eaut_unified_roadmap_api_v25.js",
        "eaut_assessment_bridge_v25.js",
        "eaut_roadmap_duration_ui_v25.js",
        "eaut_roadmap_renderer_v25.js",
        "eaut_roadmap_workspace_v24.js"
    ]

    for name in required:
        check(
            name,
            (FRONT / "js" / name).is_file()
        )

    source = CONTROLLER.read_text(
        encoding="utf-8-sig"
    )

    check(
        "Expected Controller version",
        '25.02.G.5.D3' in source
    )

    with urllib.request.urlopen(
        "http://127.0.0.1:5501/api/eaut/v25/roadmap/status",
        timeout=15
    ) as response:
        api = json.load(response)

    check(
        "API ready - 20 majors",
        api.get("status") == "ready"
        and api.get("major_count") == 20
    )

    protected = protected_inventory()

    check("Protected inventory", bool(protected))

    for p in TARGETS:
        ORIGINAL[p] = (
            p.read_bytes() if p.exists() else None
        )

        if p.exists():
            target = BACKUP / p.relative_to(ROOT)

            target.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            shutil.copy2(p, target)

            check(
                "Backup verified: " + p.name,
                sha(p) == sha(target)
            )

    (BACKUP / "BACKUP_STATE.json").write_text(
        json.dumps({
            str(p.relative_to(ROOT)): data is not None
            for p, data in ORIGINAL.items()
        }, indent=2),
        encoding="utf-8"
    )

    controller_new = add_event(source)

    check(
        "Single Controller event",
        controller_new.count(
            '"edupath:v25:roadmap-generated"'
        ) == 1
    )

    html = HTML.read_text(encoding="utf-8-sig")

    html = add_block(
        html,
        "<!-- EP_ROADMAP_PAGE_V25_BEGIN -->",
        "<!-- EP_ROADMAP_PAGE_V25_END -->",
        '<script src="js/eaut_roadmap_page_v25.js?v=2502G5E4"></script>',
        "<!-- EP_ROADMAP_CONTROLLER_V25_END -->"
    )

    html = add_block(
        html,
        "<!-- EP_ROADMAP_PAGE_CSS_V25_BEGIN -->",
        "<!-- EP_ROADMAP_PAGE_CSS_V25_END -->",
        '<link rel="stylesheet" href="css/eaut_roadmap_page_v25.css?v=2502G5E4">',
        "<!-- EP_ROADMAP_CONTROLLER_CSS_V25_END -->"
    )

    html, count = re.subn(
        r'(js/eaut_roadmap_controller_v25\.js)'
        r'(?:\?[^"\']*)?',
        r'\1?v=2502G5E4',
        html
    )

    check("Controller cache version updated", count == 1)

    check(
        "Single page JS reference",
        html.count("js/eaut_roadmap_page_v25.js") == 1
    )

    check(
        "Single page CSS reference",
        html.count("css/eaut_roadmap_page_v25.css") == 1
    )

    check(
        "Correct script order",
        html.index("EP_ROADMAP_CONTROLLER_V25_END")
        < html.index("EP_ROADMAP_PAGE_V25_BEGIN")
    )

    check(
        "No direct storage writes",
        not re.search(
            r"\.(setItem|removeItem|clear)\s*\(",
            JS_CODE
        )
    )

    check(
        "No direct API requests",
        "fetch(" not in JS_CODE
        and "XMLHttpRequest" not in JS_CODE
    )

    node = shutil.which("node")

    if node:
        for name, content in [
            (JS.name, JS_CODE),
            (CONTROLLER.name, controller_new)
        ]:
            stage = OUTPUT / name

            stage.write_text(
                content,
                encoding="utf-8"
            )

            result = subprocess.run(
                [node, "--check", str(stage)],
                capture_output=True,
                text=True
            )

            check(
                "Syntax verified: " + name,
                result.returncode == 0
            )
    else:
        TESTS.append({
            "Test": "Node syntax check unavailable",
            "Status": "WARN"
        })

    for p, data in [
        (CONTROLLER, controller_new.encode("utf-8")),
        (JS, JS_CODE.encode("utf-8")),
        (CSS, CSS_CODE.encode("utf-8")),
        (HTML, html.encode("utf-8"))
    ]:
        CHANGED.append(p)

        atomic(p, data)

        check(
            "Installed: " + p.name,
            p.read_bytes() == data
        )

    for p in TARGETS:
        url = (
            "http://127.0.0.1:5501/"
            + p.relative_to(FRONT).as_posix()
            + "?audit=2502G5E4"
        )

        with urllib.request.urlopen(
            url,
            timeout=15
        ) as response:
            body = response.read()

        check(
            "HTTP asset verified: " + p.name,
            hashlib.sha256(body).hexdigest() == sha(p)
        )

    check(
        "Protected source and database unchanged",
        protected_inventory() == protected
    )

    status = "PASS"

except Exception as exc:
    error = str(exc)

    print("FAIL -", error)

    for p in reversed(CHANGED):
        data = ORIGINAL[p]

        if data is None:
            p.unlink(missing_ok=True)
        else:
            atomic(p, data)

    rollback = bool(CHANGED)

finally:
    report = {
        "Version": VERSION,
        "Status": status,
        "Pass": sum(
            t["Status"] == "PASS" for t in TESTS
        ),
        "Warn": sum(
            t["Status"] == "WARN" for t in TESTS
        ),
        "Fail": sum(
            t["Status"] == "FAIL" for t in TESTS
        ),
        "Backup": str(BACKUP),
        "Output": str(OUTPUT),
        "Rollback": rollback,
        "Error": error,
        "BrowserVerified": False,
        "DatabaseWriteRequested": False,
        "Tests": TESTS
    }

    (OUTPUT / "V25_02_G5E4_AUDIT.json").write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n===== FINAL REPORT =====")

    print(json.dumps({
        k: v
        for k, v in report.items()
        if k != "Tests"
    }, ensure_ascii=False, indent=2))

if status != "PASS":
    raise SystemExit(1)