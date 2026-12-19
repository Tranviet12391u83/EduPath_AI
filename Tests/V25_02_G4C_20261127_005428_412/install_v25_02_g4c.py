import os
import re
import json
import shutil
import hashlib
import subprocess

from pathlib import Path

import httpx

ROOT = Path(os.environ["EP_ROOT"])
BACKUP = Path(os.environ["EP_BACKUP"])
OUTPUT = Path(os.environ["EP_OUTPUT"])

FRONTEND = ROOT / "07_Frontend"

HTML = FRONTEND / "eaut.html"

JS_TARGET = (
    FRONTEND / "js"
    / "eaut_roadmap_duration_ui_v25.js"
)

CSS_TARGET = (
    FRONTEND / "css"
    / "eaut_roadmap_duration_ui_v25.css"
)

JS = r"""
(function () {

    "use strict";

    const VERSION = "25.02.G.4.C";

    const ID = "epMultiMajorTimeV25";

    const INPUT = "epMultiMajorWeeklyHoursV25";

    const bridge =
        window.EduPathAssessmentBridgeV25;

    if (!bridge) {

        throw new Error(
            "Assessment Bridge missing"
        );
    }

    window.EduPathRoadmapDurationV25?.destroy();

    let panel = null;
    let duration = null;
    let selector = null;
    let input = null;
    let frame = 0;

    const values = new Map();

    let currentMajor = "";

    function activeRoute() {

        return [
            "#analysis", "#ai"
        ].includes(location.hash);
    }

    function validHours(value) {

        return Number.isFinite(value) &&
            value >= 1 &&
            value <= 40 &&
            Number.isInteger(value * 2);
    }

    function refresh() {

        if (!panel || !input || !duration) {
            return false;
        }

        const hours = Number(input.value);
        const weeks = Number(duration.value);

        const valid =
            validHours(hours) &&
            [4, 8, 12].includes(weeks);

        const output = {

            weeks: weeks + " tuần",

            hours: valid
                ? hours + " giờ"
                : "--",

            total: valid
                ? weeks * hours + " giờ"
                : "--",

            message: valid
                ? ""
                : "Vui lòng kiểm tra số giờ học."
        };

        for (
            const [key, value] of
            Object.entries(output)
        ) {

            const el = panel.querySelector(
                '[data-time="' + key + '"]'
            );

            if (el.textContent !== value) {

                el.textContent = value;
            }
        }

        return valid;
    }

    function onInput() {

        if (currentMajor && input) {

            values.set(
                currentMajor,
                input.value
            );
        }

        refresh();
    }

    function unmount() {

        input?.removeEventListener(
            "input", onInput
        );

        duration?.removeEventListener(
            "change", refresh
        );

        panel?.remove();

        panel = null;
        input = null;
        duration = null;
        selector = null;
        currentMajor = "";
    }

    function mount(root, major, target) {

        unmount();

        selector = root.querySelector(
            "#ep2350MajorSelect"
        );

        duration = target;

        currentMajor = major;

        panel = document.createElement("div");

        panel.id = ID;

        panel.innerHTML = `
            <label for="${INPUT}">
                Số giờ học mỗi tuần
            </label>

            <input
                id="${INPUT}"
                type="number"
                min="1"
                max="40"
                step="0.5"
            >

            <small>
                Nhập thời gian học phù hợp
                với lịch cá nhân.
            </small>

            <div class="ep25-time-grid">

                <div class="ep25-time-stat">
                    <small>Thời lượng</small>
                    <div class="ep25-time-value"
                         data-time="weeks"></div>
                </div>

                <div class="ep25-time-stat">
                    <small>Giờ mỗi tuần</small>
                    <div class="ep25-time-value"
                         data-time="hours"></div>
                </div>

                <div class="ep25-time-stat">
                    <small>Tổng giờ học</small>
                    <div class="ep25-time-value"
                         data-time="total"></div>
                </div>

            </div>

            <p data-time="message"
               role="status"></p>
        `;

        duration.insertAdjacentElement(
            "afterend",
            panel
        );

        input = panel.querySelector("input");

        input.value = values.get(major) ?? "5";

        input.addEventListener(
            "input", onInput
        );

        duration.addEventListener(
            "change", refresh
        );

        refresh();
    }

    function sync() {

        const root = document.getElementById(
            "epUnifiedAssessmentV2350"
        );

        const selected = root?.querySelector(
            "#ep2350MajorSelect"
        );

        const original = root?.querySelector(
            "#epMultiMajorSelect"
        );

        const target = root?.querySelector(
            "#epMultiMajorDuration"
        );

        const major = selected?.value || "";

        if (
            !activeRoute() ||
            !root ||
            !target ||
            !major ||
            ["IT", "THERMAL"].includes(major) ||
            original?.value !== major ||
            target.getClientRects().length === 0
        ) {

            if (panel) unmount();

            return;
        }

        if (
            !panel ||
            !panel.isConnected ||
            duration !== target ||
            currentMajor !== major
        ) {

            mount(root, major, target);
        }

        refresh();
    }

    function schedule() {

        if (frame) return;

        frame = requestAnimationFrame(() => {

            frame = 0;

            sync();
        });
    }

    function onChange(event) {

        if (
            [
                "ep2350MajorSelect",
                "epMultiMajorSelect",
                "epMultiMajorDuration"
            ].includes(event.target?.id)
        ) {

            schedule();
        }
    }

    const observer = new MutationObserver(
        schedule
    );

    observer.observe(document.body, {

        childList: true,

        subtree: true,

        attributes: true,

        attributeFilter: [
            "hidden",
            "style",
            "class"
        ]
    });

    document.addEventListener(
        "change", onChange
    );

    window.addEventListener(
        "hashchange", schedule
    );

    window.EduPathRoadmapDurationV25 =
        Object.freeze({

            version: VERSION,

            sync,

            getSettings() {

                sync();

                if (!panel || !refresh()) {

                    throw new Error(
                        "Invalid or unavailable study time"
                    );
                }

                return {

                    weeklyHours: Number(input.value)
                };
            },

            async collectCurrent() {

                const root = document.getElementById(
                    "epUnifiedAssessmentV2350"
                );

                const major = root?.querySelector(
                    "#ep2350MajorSelect"
                )?.value;

                if (
                    ["IT", "THERMAL"].includes(major)
                ) {

                    return bridge.collectCurrent();
                }

                return bridge.collectCurrent(
                    this.getSettings()
                );
            },

            getStatus() {

                return {

                    Version: VERSION,

                    Mounted: !!panel?.isConnected,

                    Major: currentMajor,

                    WeeklyHours: input
                        ? Number(input.value)
                        : null,

                    DurationWeeks: duration
                        ? Number(duration.value)
                        : null,

                    TotalHours: input && duration
                        ? Number(input.value) *
                          Number(duration.value)
                        : null,

                    Valid: refresh(),

                    Theme:
                        document.documentElement
                            .getAttribute("data-ep-theme"),

                    AutoSave: false,

                    LegacyHandlersReplaced: false
                };
            },

            destroy() {

                observer.disconnect();

                cancelAnimationFrame(frame);

                document.removeEventListener(
                    "change", onChange
                );

                window.removeEventListener(
                    "hashchange", schedule
                );

                unmount();

                values.clear();

                delete window.EduPathRoadmapDurationV25;
            }
        });

    sync();

})();
""".strip() + "\n"

CSS = r"""
#epMultiMajorTimeV25 {
    margin: 14px 0;
    padding: 16px;
    border: 1px solid;
    border-radius: 12px;
    font: inherit;
}

html[data-ep-theme="dark"]
#epMultiMajorTimeV25 {
    background: rgba(148,163,184,.06);
    border-color: rgba(148,163,184,.22);
    color: #e2e8f0;
}

html[data-ep-theme="light"]
#epMultiMajorTimeV25 {
    background: #f8fafc;
    border-color: #dbe3ed;
    color: #1e293b;
}

#epMultiMajorTimeV25 label {
    display: block;
    font-weight: 600;
    margin-bottom: 8px;
}

#epMultiMajorTimeV25 input {
    width: 100%;
    box-sizing: border-box;
    padding: 10px 12px;
    border: 1px solid #94a3b8;
    border-radius: 8px;
    background: transparent;
    color: inherit;
    font: inherit;
}

#epMultiMajorTimeV25 .ep25-time-grid {
    display: grid;
    grid-template-columns:
        repeat(auto-fit,minmax(110px,1fr));
    gap: 10px;
    margin-top: 14px;
}

#epMultiMajorTimeV25 .ep25-time-stat {
    padding: 12px;
    border: 1px solid rgba(148,163,184,.25);
    border-radius: 8px;
}

#epMultiMajorTimeV25 .ep25-time-value {
    font-size: 22px;
    font-weight: 700;
    margin-top: 5px;
}

#epMultiMajorTimeV25 small {
    opacity: .8;
}

#epMultiMajorTimeV25 [data-time="message"] {
    margin-bottom: 0;
}

#epMultiMajorTimeV25
[data-time="message"]:empty {
    display: none;
}
""".strip() + "\n"

tests = []
originals = {}
started = False

def sha(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def check(name, ok):

    tests.append({
        "Name": name,
        "Status": "PASS" if ok else "FAIL"
    })

    print(
        f"{'PASS' if ok else 'FAIL'}: {name}"
    )

    if not ok:
        raise RuntimeError(name)

def insert_block(text, begin, end, anchor, block):

    check(
        begin + " markers",
        text.count(begin) == text.count(end)
        and text.count(begin) <= 1
    )

    text = re.sub(
        re.escape(begin)
        + r".*?"
        + re.escape(end),
        "",
        text,
        flags=re.S
    )

    check(
        "Registration anchor " + anchor,
        text.count(anchor) == 1
    )

    return text.replace(
        anchor,
        block + "\n" + anchor,
        1
    )

try:

    print("===== V25.02.G.4.C =====")

    print("\n[1/6] PREFLIGHT")

    check("HTML exists", HTML.is_file())

    check(
        "Assessment Bridge exists",
        (
            FRONTEND / "js"
            / "eaut_assessment_bridge_v25.js"
        ).is_file()
    )

    with httpx.Client(
        timeout=10,
        trust_env=False
    ) as client:

        response = client.get(
            "http://127.0.0.1:5501"
            "/api/eaut/v25/roadmap/status"
        )

        check(
            "Roadmap API ready",
            response.status_code == 200
            and response.json().get("status") == "ready"
        )

    print("\n[2/6] BACKUP")

    for path in (HTML, JS_TARGET, CSS_TARGET):

        originals[path] = (
            path.read_bytes()
            if path.exists()
            else None
        )

        if path.exists():

            destination = BACKUP / path.name

            shutil.copy2(path, destination)

            check(
                "Backup " + path.name,
                sha(path) == sha(destination)
            )

    protected = [
        "06_Backend/main.py",
        "06_Backend/eaut_unified_roadmap_router_v25.py",
        "06_Backend/eaut_roadmap_duration_v25.py",
        "06_Backend/eaut_skill_task_allocation_v25.py",
        "07_Frontend/js/eaut_unified_assessment_v2350.js",
        "07_Frontend/js/eaut_assessment_bridge_v25.js",
        "07_Frontend/js/eaut_unified_roadmap_api_v25.js",
        "07_Frontend/js/eaut_multimajor_ui_v1.js",
        "07_Frontend/js/eaut_it_form.js",
        "07_Frontend/js/eaut_form.js",
        "07_Frontend/js/eaut_progress.js",
        "07_Frontend/js/eaut_roadmap_store.js",
        "08_Database/edupath_k14.sqlite3",
        "Start_EduPath_AI_EAUT.bat"
    ]

    manifest = {
        name: sha(ROOT / name)
        for name in protected
    }

    (BACKUP / "BACKUP_STATE.json").write_text(
        json.dumps({
            "OriginalFiles": {
                str(path): data is not None
                for path, data in originals.items()
            },
            "Protected": manifest
        }, indent=2),
        encoding="utf-8"
    )

    print("\n[3/6] PREPARE")

    text = originals[HTML].decode("utf-8")

    js_ref = "js/" + JS_TARGET.name
    css_ref = "css/" + CSS_TARGET.name

    js_begin = "<!-- EP_DURATION_UI_V25_BEGIN -->"
    js_end = "<!-- EP_DURATION_UI_V25_END -->"

    css_begin = "<!-- EP_DURATION_CSS_V25_BEGIN -->"
    css_end = "<!-- EP_DURATION_CSS_V25_END -->"

    check(
        "Bridge registration exists",
        text.count(
            "<!-- EP_ASSESSMENT_BRIDGE_V25_END -->"
        ) == 1
    )

    text = insert_block(
        text,
        js_begin,
        js_end,
        "</body>",
        js_begin + "\n"
        + '<script src="' + js_ref
        + '?v=2502G4C"></script>\n'
        + js_end
    )

    text = insert_block(
        text,
        css_begin,
        css_end,
        "</head>",
        css_begin + "\n"
        + '<link rel="stylesheet" href="'
        + css_ref + '?v=2502G4C">\n'
        + css_end
    )

    check(
        "Single JS reference",
        text.count(js_ref) == 1
    )

    check(
        "Single CSS reference",
        text.count(css_ref) == 1
    )

    check(
        "Bridge loads before duration UI",
        text.index(
            "<!-- EP_ASSESSMENT_BRIDGE_V25_END -->"
        ) < text.index(js_begin)
    )

    check(
        "Both themes supported",
        'data-ep-theme="dark"' in CSS
        and 'data-ep-theme="light"' in CSS
    )

    check(
        "No storage access",
        "localStorage" not in JS
        and "sessionStorage" not in JS
    )

    check(
        "No automatic generation",
        ".generate(" not in JS
    )

    staged = {

        HTML: OUTPUT / HTML.name,

        JS_TARGET: OUTPUT / JS_TARGET.name,

        CSS_TARGET: OUTPUT / CSS_TARGET.name
    }

    staged[HTML].write_bytes(
        text.encode("utf-8")
    )

    staged[JS_TARGET].write_text(
        JS, encoding="utf-8"
    )

    staged[CSS_TARGET].write_text(
        CSS, encoding="utf-8"
    )

    node = shutil.which("node")

    if node:

        result = subprocess.run(
            [
                node,
                "--check",
                str(staged[JS_TARGET])
            ],
            capture_output=True,
            text=True
        )

        check(
            "JavaScript syntax",
            result.returncode == 0
        )

    else:

        print(
            "INFO: Browser syntax test required"
        )

    print("\n[4/6] INSTALL")

    started = True

    for target in (JS_TARGET, CSS_TARGET, HTML):

        temporary = target.with_name(
            target.name + ".installing"
        )

        shutil.copy2(
            staged[target],
            temporary
        )

        os.replace(temporary, target)

        check(
            "Installed " + target.name,
            sha(target) == sha(staged[target])
        )

    print("\n[5/6] VERIFY")

    with httpx.Client(
        timeout=15,
        trust_env=False
    ) as client:

        for path in (
            HTML,
            JS_TARGET,
            CSS_TARGET
        ):

            url = (
                "http://127.0.0.1:5501/"
                + path.relative_to(
                    FRONTEND
                ).as_posix()
            )

            response = client.get(url)

            check(
                "HTTP " + path.name,
                response.status_code == 200
                and hashlib.sha256(
                    response.content
                ).hexdigest() == sha(path)
            )

    for name, digest in manifest.items():

        check(
            "Protected " + name,
            sha(ROOT / name) == digest
        )

except Exception as error:

    tests.append({
        "Name": "Installation gate",
        "Status": "FAIL",
        "Detail": repr(error)
    })

    print("FAIL:", repr(error))

    if started:

        for path, data in originals.items():

            if data is None:

                path.unlink(missing_ok=True)

            else:

                path.write_bytes(data)

        print("ROLLBACK: Original files restored")

finally:

    passed = sum(
        row["Status"] == "PASS"
        for row in tests
    )

    failed = sum(
        row["Status"] == "FAIL"
        for row in tests
    )

    report = {

        "Version": "25.02.G.4.C",

        "Status": "PASS" if failed == 0 else "FAIL",

        "Pass": passed,

        "Warn": 0,

        "Fail": failed,

        "Total": len(tests),

        "DurationModuleInstalled": failed == 0,

        "BrowserRuntimeVerified": False,

        "LegacyHandlersReplaced": False,

        "ProgressConnected": False,

        "BackupPath": str(BACKUP),

        "OutputPath": str(OUTPUT),

        "Tests": tests
    }

    (OUTPUT / "V25_02_G4C_AUDIT.json").write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n[6/6] FINAL REPORT")

    for key, value in report.items():

        if key != "Tests":
            print(f"{key}: {value}")

    raise SystemExit(
        0 if failed == 0 else 1
    )