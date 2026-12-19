import os
import re
import json
import hashlib
import shutil
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(os.environ["EP_ROOT"])
BACKUP = Path(os.environ["EP_BACKUP"])
OUTPUT = Path(os.environ["EP_OUTPUT"])

VERSION = "25.02.G.5.D3"

FRONT = ROOT / "07_Frontend"

HTML = FRONT / "eaut.html"

JS = FRONT / "js/eaut_roadmap_controller_v25.js"

CSS = FRONT / "css/eaut_roadmap_controller_v25.css"

TESTS = []
CHANGED = []
ORIGINAL = {}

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
    temp = path.with_name(path.name + ".g5d3.tmp")
    try:
        temp.write_bytes(data)
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()

JS_CODE = r"""
(() => {
    "use strict";

    const VERSION = "25.02.G.5.D3";

    const ID = "epRoadmapControllerStatusV25";

    const LEGACY = new Set(["IT", "THERMAL"]);

    window.EduPathRoadmapControllerPreviewV25?.destroy?.();
    window.EduPathRoadmapControllerV25?.destroy?.();

    let destroyed = false;
    let binding = null;
    let busy = false;
    let revision = 0;
    let lastResult = null;
    let scheduled = false;

    const stats = {
        Requests: 0,
        ValidationCalls: 0,
        GenerateCalls: 0,
        RenderCalls: 0,
        DuplicateBlocked: 0,
        ProfileBlocked: 0,
        StaleBlocked: 0,
        Errors: 0
    };

    const routeOK = () =>
        ["#analysis", "#ai"].includes(location.hash);

    const profileMajor = () =>
        window.EduPathStudentProfile?.load?.()?.major;

    const session = () =>
        sessionStorage.getItem("edupath_active_student_v1");

    const renderer = () =>
        window.EduPathRoadmapRendererV25;

    function message(text, state = "idle") {
        if (!binding || destroyed) return;

        const node = binding.status;

        if (node.textContent !== text)
            node.textContent = text;

        if (node.dataset.state !== state)
            node.dataset.state = state;
    }

    function invalidate() {
        revision++;
        lastResult = null;
        renderer()?.unmount();

        message(
            "Hãy hoàn thành đánh giá và tạo lộ trình."
        );
    }

    function errorText(error) {
        const text = String(error?.message || error);

        if (/score|question/i.test(text))
            return "Vui lòng hoàn thành đủ 9 câu hỏi đánh giá.";

        if (/goal/i.test(text))
            return "Vui lòng chọn đầy đủ mục tiêu học tập.";

        if (/hour|duration|time/i.test(text))
            return "Vui lòng kiểm tra thời lượng học tập.";

        return "Không thể tạo lộ trình. Hãy kiểm tra dữ liệu và kết nối.";
    }

    async function generate() {
        if (destroyed || !binding || !routeOK())
            return false;

        if (busy) {
            stats.DuplicateBlocked++;
            return false;
        }

        const current = binding;
        const major = current.select.value;
        const owner = session();

        if (!owner || profileMajor() !== major) {
            stats.ProfileBlocked++;

            message(
                "Chỉ được tạo lộ trình cho ngành trong hồ sơ sinh viên.",
                "error"
            );

            return false;
        }

        const api = window.EduPathUnifiedRoadmapAPIV25;
        const duration = window.EduPathRoadmapDurationV25;
        const view = renderer();

        if (!api || !duration || !view) {
            stats.Errors++;
            message("Module tạo lộ trình chưa sẵn sàng.", "error");
            return false;
        }

        const token = revision;

        function isCurrent() {
            return !destroyed &&
                binding === current &&
                current.root.isConnected &&
                revision === token &&
                current.select.value === major &&
                profileMajor() === major &&
                session() === owner &&
                routeOK();
        }

        function guard() {
            if (!isCurrent()) {
                stats.StaleBlocked++;
                return false;
            }
            return true;
        }

        busy = true;
        stats.Requests++;
        lastResult = null;

        current.root.setAttribute("aria-busy", "true");

        view.unmount();

        message("Đang kiểm tra dữ liệu đánh giá...", "busy");

        try {
            const payload = await duration.collectCurrent();

            if (!guard()) return false;

            if (payload.major_id !== major)
                throw new Error("Major mismatch");

            stats.ValidationCalls++;

            const validation = await api.validate(payload);

            if (!guard()) return false;

            if (validation.status !== "valid")
                throw new Error("Validation failed");

            message(
                "Đang tạo lộ trình học tập cá nhân hóa...",
                "busy"
            );

            stats.GenerateCalls++;

            const result = await api.generate(payload);

            if (!guard()) return false;

            if (
                result.status !== "success" ||
                result.student_data_saved !== false
            ) throw new Error("Invalid API result");

            const plan = result.roadmap;

            if (
                plan.major_id !== major ||
                plan.duration_weeks !== payload.duration_weeks ||
                plan.weekly_hours !== payload.weekly_hours
            ) throw new Error("Roadmap mismatch");

            view.render(plan, {
                anchor: current.root,
                majorName:
                    current.select.selectedOptions[0]
                        ?.textContent || major,
                synthetic: false
            });

            stats.RenderCalls++;

            lastResult = {
                Major: plan.major_id,
                Weeks: plan.duration_weeks,
                WeeklyHours: plan.weekly_hours,
                TotalHours: plan.total_hours,
                Tasks: plan.total_tasks,
                StudentDataSaved: false
            };

            message(
                "Đã tạo lộ trình thành công. Lộ trình xem trước, chưa lưu.",
                "success"
            );

            document.getElementById(
                "epRoadmapRendererV25"
            )?.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

            return true;

        } catch (error) {
            stats.Errors++;

            if (isCurrent())
                message(errorText(error), "error");

            console.error("[EP25 Controller]", error);

            return false;

        } finally {
            busy = false;
            current.root.removeAttribute("aria-busy");
        }
    }

    function onSubmit(event) {
        if (!binding || !routeOK()) return;

        const {itForm, thermalForm, select} = binding;

        if (
            event.target !== itForm &&
            event.target !== thermalForm
        ) return;

        event.preventDefault();
        event.stopImmediatePropagation();

        const expected =
            event.target === itForm ? "IT" : "THERMAL";

        if (select.value !== expected) return;

        void generate();
    }

    function onClick(event) {
        if (!binding || !routeOK()) return;

        const button = event.target?.closest?.("button");

        if (button !== binding.mmButton) return;

        event.preventDefault();
        event.stopImmediatePropagation();

        if (LEGACY.has(binding.select.value)) return;

        void generate();
    }

    function onInput(event) {
        if (event.target.matches?.("input,select,textarea"))
            invalidate();
    }

    function detach() {
        if (!binding) return;

        const root = binding.root;

        root.removeEventListener("submit", onSubmit, true);
        root.removeEventListener("click", onClick, true);
        root.removeEventListener("input", onInput, true);
        root.removeEventListener("change", onInput, true);

        root.removeAttribute("aria-busy");

        binding.status.remove();

        binding = null;

        revision++;
        lastResult = null;

        renderer()?.unmount();
    }

    function sync() {
        if (destroyed) return false;

        const root = document.getElementById(
            "epUnifiedAssessmentV2350"
        );

        const select = root?.querySelector("#ep2350MajorSelect");
        const itForm = root?.querySelector("#itForm");
        const thermalForm = root?.querySelector("#thermalForm");
        const panel = root?.querySelector("#epMultiMajorPanel");

        const buttons = Array.from(
            panel?.querySelectorAll("button") || []
        ).filter(button =>
            button.textContent.trim() === "Tạo lộ trình"
        );

        if (
            !root || !select ||
            !itForm || !thermalForm ||
            buttons.length !== 1
        ) {
            if (binding) detach();
            return false;
        }

        if (
            binding?.root === root &&
            binding.select === select &&
            binding.itForm === itForm &&
            binding.thermalForm === thermalForm &&
            binding.mmButton === buttons[0] &&
            binding.status.isConnected
        ) return true;

        detach();

        const status = document.createElement("p");

        status.id = ID;
        status.setAttribute("role", "status");
        status.setAttribute("aria-live", "polite");

        root.appendChild(status);

        binding = {
            root,
            select,
            itForm,
            thermalForm,
            mmButton: buttons[0],
            status
        };

        root.addEventListener("submit", onSubmit, true);
        root.addEventListener("click", onClick, true);
        root.addEventListener("input", onInput, true);
        root.addEventListener("change", onInput, true);

        message("Roadmap Controller V25 đã sẵn sàng.");

        return true;
    }

    function schedule() {
        if (scheduled || destroyed) return;

        scheduled = true;

        requestAnimationFrame(() => {
            scheduled = false;
            sync();
        });
    }

    function onRoute() {
        invalidate();
        schedule();
    }

    const observer = new MutationObserver(schedule);

    observer.observe(document.documentElement, {
        childList: true,
        subtree: true
    });

    window.addEventListener("hashchange", onRoute);

    window.EduPathRoadmapControllerV25 = Object.freeze({
        version: VERSION,

        sync,

        getStatus() {
            return {
                Version: VERSION,
                Ready: !!binding && !destroyed,
                Busy: busy,
                Major: binding?.select.value || null,
                ProfileMajor: profileMajor(),
                ...stats,
                LastResult: structuredClone(lastResult),
                AutoSave: false,
                AutoGenerate: false,
                ProgressConnected: false
            };
        },

        destroy() {
            destroyed = true;

            observer.disconnect();

            window.removeEventListener("hashchange", onRoute);

            detach();

            delete window.EduPathRoadmapControllerV25;
        }
    });

    sync();

    console.log("[EP25] Roadmap Controller READY", VERSION);

})();
"""

CSS_CODE = """
#epRoadmapControllerStatusV25 {
    padding: 12px 16px;
    margin: 14px 0;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    background: #f8fafc;
    color: #334155;
    font-size: 14px;
    line-height: 1.6;
}

#epRoadmapControllerStatusV25[data-state="success"] {
    border-color: #86efac;
    color: #166534;
    background: #f0fdf4;
}

#epRoadmapControllerStatusV25[data-state="error"] {
    border-color: #fca5a5;
    color: #991b1b;
    background: #fef2f2;
}

#epRoadmapControllerStatusV25[data-state="busy"] {
    border-color: #93c5fd;
    color: #1d4ed8;
    background: #eff6ff;
}

html[data-ep-theme="dark"] #epRoadmapControllerStatusV25 {
    background: #172033;
    color: #e2e8f0;
    border-color: #475569;
}

html[data-ep-theme="dark"]
#epRoadmapControllerStatusV25[data-state="success"] {
    background: #10291f;
    color: #86efac;
    border-color: #166534;
}

html[data-ep-theme="dark"]
#epRoadmapControllerStatusV25[data-state="error"] {
    background: #321b24;
    color: #fca5a5;
    border-color: #991b1b;
}

html[data-ep-theme="dark"]
#epRoadmapControllerStatusV25[data-state="busy"] {
    background: #172b48;
    color: #93c5fd;
    border-color: #1d4ed8;
}
"""

def add_block(text, begin, end, content, anchor):
    pattern = (
        re.escape(begin) + r".*?" + re.escape(end)
    )

    block = begin + "\n" + content + "\n" + end

    matches = list(re.finditer(pattern, text, re.S))

    if len(matches) > 1:
        raise RuntimeError("Duplicate markers: " + begin)

    if matches:
        return re.sub(pattern, lambda _: block, text, flags=re.S)

    if begin in text or end in text:
        raise RuntimeError("Broken markers: " + begin)

    if text.count(anchor) != 1:
        raise RuntimeError("Invalid anchor: " + anchor)

    return text.replace(anchor, anchor + "\n" + block, 1)

def protected_inventory():
    paths = []

    for folder in [
        ROOT / "06_Backend",
        ROOT / "08_Database",
        FRONT
    ]:
        if folder.exists():
            for p in folder.rglob("*"):
                if not p.is_file():
                    continue
                if "__pycache__" in p.parts:
                    continue
                if p.suffix.lower() not in {
                    ".py", ".js", ".css", ".html",
                    ".sqlite", ".sqlite3", ".db"
                }:
                    continue
                if p in {HTML, JS, CSS}:
                    continue
                paths.append(p)

    launcher = ROOT / "Start_EduPath_AI_EAUT.bat"

    if launcher.exists():
        paths.append(launcher)

    return {str(p): sha(p) for p in sorted(set(paths))}

status = "FAIL"
error = None
rollback = False

try:
    check("Frontend HTML exists", HTML.is_file())

    required = [
        "eaut_unified_roadmap_api_v25.js",
        "eaut_assessment_bridge_v25.js",
        "eaut_roadmap_duration_ui_v25.js",
        "eaut_roadmap_renderer_v25.js",
        "eaut_unified_assessment_v2350.js",
        "eaut_it_form.js",
        "eaut_form.js",
        "eaut_multimajor_ui_v1.js"
    ]

    for name in required:
        check(name, (FRONT / "js" / name).is_file())

    with urllib.request.urlopen(
        "http://127.0.0.1:5501/api/eaut/v25/roadmap/status",
        timeout=15
    ) as response:
        api_status = json.load(response)

    check(
        "API ready - 20 majors",
        api_status.get("status") == "ready"
        and api_status.get("major_count") == 20
    )

    protected = protected_inventory()

    check("Protected inventory", len(protected) > 0)

    for p in (HTML, JS, CSS):
        ORIGINAL[p] = p.read_bytes() if p.exists() else None

        if p.exists():
            target = BACKUP / p.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)

            check("Backup verified: " + p.name, sha(p) == sha(target))

    (BACKUP / "BACKUP_STATE.json").write_text(
        json.dumps({
            str(p.relative_to(ROOT)): data is not None
            for p, data in ORIGINAL.items()
        }, indent=2),
        encoding="utf-8"
    )

    html = HTML.read_text(encoding="utf-8-sig")

    html = add_block(
        html,
        "<!-- EP_ROADMAP_CONTROLLER_V25_BEGIN -->",
        "<!-- EP_ROADMAP_CONTROLLER_V25_END -->",
        '<script src="js/eaut_roadmap_controller_v25.js?v=2502G5D3"></script>',
        "<!-- EP_ROADMAP_RENDERER_V25_END -->"
    )

    html = add_block(
        html,
        "<!-- EP_ROADMAP_CONTROLLER_CSS_V25_BEGIN -->",
        "<!-- EP_ROADMAP_CONTROLLER_CSS_V25_END -->",
        '<link rel="stylesheet" href="css/eaut_roadmap_controller_v25.css?v=2502G5D3">',
        "<!-- EP_ROADMAP_RENDERER_CSS_V25_END -->"
    )

    check(
        "Single controller JS reference",
        html.count("js/eaut_roadmap_controller_v25.js") == 1
    )

    check(
        "Single controller CSS reference",
        html.count("css/eaut_roadmap_controller_v25.css") == 1
    )

    check(
        "Correct script order",
        html.index("EP_ROADMAP_RENDERER_V25_END")
        < html.index("EP_ROADMAP_CONTROLLER_V25_BEGIN")
    )

    check(
        "No direct storage writes",
        not re.search(
            r"\.(setItem|removeItem|clear)\s*\(",
            JS_CODE
        )
    )

    check(
        "No direct legacy API calls",
        "/eaut/it/roadmap" not in JS_CODE
        and "/eaut/thermal/roadmap" not in JS_CODE
        and "/api/eaut/multimajor" not in JS_CODE
    )

    staged = OUTPUT / JS.name
    staged.write_text(JS_CODE, encoding="utf-8")

    node = shutil.which("node")

    if node:
        result = subprocess.run(
            [node, "--check", str(staged)],
            capture_output=True,
            text=True
        )

        check("JavaScript syntax", result.returncode == 0)
    else:
        TESTS.append({
            "Test": "Node syntax check unavailable",
            "Status": "WARN"
        })

    for p, data in [
        (JS, JS_CODE.encode("utf-8")),
        (CSS, CSS_CODE.encode("utf-8")),
        (HTML, html.encode("utf-8"))
    ]:
        CHANGED.append(p)
        atomic(p, data)

        check("Installed: " + p.name, p.read_bytes() == data)

    for p in (JS, CSS, HTML):
        url = (
            "http://127.0.0.1:5501/"
            + p.relative_to(FRONT).as_posix()
            + "?audit=2502G5D3"
        )

        with urllib.request.urlopen(url, timeout=15) as response:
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
        "Pass": sum(t["Status"] == "PASS" for t in TESTS),
        "Warn": sum(t["Status"] == "WARN" for t in TESTS),
        "Fail": sum(t["Status"] == "FAIL" for t in TESTS),
        "Backup": str(BACKUP),
        "Output": str(OUTPUT),
        "Rollback": rollback,
        "Error": error,
        "BrowserVerified": False,
        "DatabaseWriteRequested": False,
        "Tests": TESTS
    }

    (OUTPUT / "V25_02_G5D3_AUDIT.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("\n===== FINAL REPORT =====")

    print(json.dumps({
        k: v for k, v in report.items() if k != "Tests"
    }, ensure_ascii=False, indent=2))

if status != "PASS":
    raise SystemExit(1)