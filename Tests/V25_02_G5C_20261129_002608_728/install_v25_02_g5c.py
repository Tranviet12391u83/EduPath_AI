import os
import re
import json
import math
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
    / "eaut_roadmap_renderer_v25.js"
)

CSS_TARGET = (
    FRONTEND / "css"
    / "eaut_roadmap_renderer_v25.css"
)

JS = r"""
(function () {

    "use strict";

    const VERSION = "25.02.G.5.C";
    const ID = "epRoadmapRendererV25";

    window.EduPathRoadmapRendererV25?.destroy();

    let panel = null;
    let currentPlan = null;

    function require(ok, message) {

        if (!ok) throw new Error(message);
    }

    function el(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined) {

            node.textContent = String(text);
        }

        if (className) {

            node.className = className;
        }

        return node;
    }

    function appendText(parent, label, value) {

        if (
            value === null ||
            value === undefined ||
            value === ""
        ) return;

        const row = el(
            "p", undefined, "ep25-meta"
        );

        row.appendChild(
            el("strong", label + ": ")
        );

        row.appendChild(
            document.createTextNode(
                Array.isArray(value)
                    ? value.join("; ")
                    : String(value)
            )
        );

        parent.appendChild(row);
    }

    function validatePlan(plan) {

        require(
            plan && typeof plan === "object",
            "Invalid roadmap"
        );

        require(
            typeof plan.major_id === "string" &&
            plan.major_id.length > 0,
            "Invalid major"
        );

        require(
            [4, 8, 12].includes(
                plan.duration_weeks
            ),
            "Invalid duration"
        );

        require(
            Number.isFinite(plan.weekly_hours) &&
            plan.weekly_hours >= 1 &&
            plan.weekly_hours <= 40,
            "Invalid weekly hours"
        );

        require(
            Array.isArray(plan.weeks) &&
            plan.weeks.length === plan.duration_weeks,
            "Invalid week count"
        );

        require(
            Number.isFinite(plan.total_hours) &&
            plan.total_hours >= 0,
            "Invalid total hours"
        );

        const ids = new Set();

        let total = 0;
        let count = 0;
        let deferred = 0;

        for (
            const [index, week] of
            plan.weeks.entries()
        ) {

            require(
                week.week === index + 1,
                "Invalid week sequence"
            );

            require(
                Array.isArray(week.tasks),
                "Invalid task list"
            );

            require(
                Number.isFinite(week.total_hours) &&
                week.total_hours >= 0 &&
                week.total_hours <= plan.weekly_hours,
                "Invalid weekly capacity"
            );

            let weekHours = 0;

            for (const task of week.tasks) {

                require(
                    typeof task.task_uid === "string" &&
                    task.task_uid &&
                    !ids.has(task.task_uid),
                    "Duplicate or missing task UID"
                );

                require(
                    Number.isFinite(task.hours) &&
                    task.hours > 0,
                    "Invalid task hours"
                );

                ids.add(task.task_uid);

                weekHours += task.hours;
                count++;
            }

            require(
                Math.abs(
                    weekHours - week.total_hours
                ) < 0.000001,
                "Weekly hour mismatch"
            );

            const pending = week.deferred_tasks ?? [];

            require(
                Array.isArray(pending),
                "Invalid deferred tasks"
            );

            deferred += pending.length;
            total += week.total_hours;
        }

        require(
            Math.abs(total - plan.total_hours)
                < 0.000001,
            "Total hour mismatch"
        );

        require(
            count === plan.total_tasks,
            "Task count mismatch"
        );

        require(
            deferred ===
                (plan.deferred_task_count ?? 0),
            "Deferred task count mismatch"
        );

        require(
            Array.isArray(
                plan.skill_allocation_summary
            ),
            "Skill allocation missing"
        );

        let skillHours = 0;

        for (
            const skill of
            plan.skill_allocation_summary
        ) {

            require(
                Number.isFinite(
                    skill.allocated_hours
                ) &&
                skill.allocated_hours >= 0,
                "Invalid skill allocation"
            );

            skillHours += skill.allocated_hours;
        }

        require(
            Math.abs(
                skillHours - plan.total_hours
            ) < 0.000001,
            "Skill allocation mismatch"
        );

        return {

            weeks: plan.weeks.length,

            tasks: count,

            deferred,

            hours: total
        };
    }

    function unmount() {

        panel?.remove();

        panel = null;
        currentPlan = null;
    }

    function render(plan, options = {}) {

        const metrics = validatePlan(plan);

        const anchor = options.anchor ||
            document.getElementById(
                "epUnifiedAssessmentV2350"
            );

        require(
            anchor instanceof HTMLElement &&
            anchor.isConnected,
            "Renderer anchor missing"
        );

        const next = el("section");

        next.id = ID;

        next.dataset.major = plan.major_id;

        next.dataset.fingerprint =
            plan.roadmap_fingerprint || "";

        next.appendChild(
            el(
                "h2",
                "Lộ trình học tập cá nhân hóa"
            )
        );

        next.appendChild(
            el(
                "p",
                options.majorName || plan.major_id,
                "ep25-subtitle"
            )
        );

        next.appendChild(
            el(
                "p",
                options.synthetic === true
                    ? "Dữ liệu kiểm thử - Chưa lưu"
                    : "Lộ trình xem trước - Chưa lưu",
                "ep25-notice"
            )
        );

        const grid = el(
            "div", undefined, "ep25-grid"
        );

        const stats = [

            [
                "Thời lượng",
                metrics.weeks + " tuần"
            ],

            [
                "Tổng giờ học",
                metrics.hours + " giờ"
            ],

            [
                "Nhiệm vụ học tập",
                metrics.tasks
            ],

            [
                "Giờ mỗi tuần",
                plan.weekly_hours + " giờ"
            ],

            [
                "Nhiệm vụ chờ phân bổ",
                metrics.deferred
            ]
        ];

        for (const [label, value] of stats) {

            const card = el(
                "div", undefined, "ep25-stat"
            );

            card.appendChild(
                el("small", label)
            );

            card.appendChild(
                el(
                    "div",
                    value,
                    "ep25-value"
                )
            );

            grid.appendChild(card);
        }

        next.appendChild(grid);

        next.appendChild(
            el(
                "h3",
                "Phân bổ thời gian theo kỹ năng"
            )
        );

        for (
            const skill of
            plan.skill_allocation_summary
        ) {

            const hours =
                skill.allocated_hours;

            next.appendChild(
                el(
                    "div",
                    (skill.skill_name ||
                     skill.skill_id) +
                    " - " + hours + " giờ"
                )
            );

            const track = el(
                "div", undefined, "ep25-track"
            );

            const fill = el(
                "div", undefined, "ep25-fill"
            );

            fill.style.width = Math.min(
                100,
                metrics.hours
                    ? hours / metrics.hours * 100
                    : 0
            ) + "%";

            track.appendChild(fill);
            next.appendChild(track);
        }

        next.appendChild(
            el(
                "h3",
                "Kế hoạch học tập theo tuần"
            )
        );

        for (const week of plan.weeks) {

            const details = el("details");

            details.dataset.week =
                String(week.week);

            details.open = week.week === 1;

            details.appendChild(
                el(
                    "summary",
                    "Tuần " + week.week +
                    " - " + week.tasks.length +
                    " nhiệm vụ - " +
                    week.total_hours + " giờ"
                )
            );

            for (const task of week.tasks) {

                const card = el(
                    "article",
                    undefined,
                    "ep25-task"
                );

                card.dataset.taskUid =
                    task.task_uid;

                card.appendChild(
                    el(
                        "div",
                        task.title || "Nhiệm vụ học tập",
                        "ep25-task-title"
                    )
                );

                appendText(
                    card,
                    "Kỹ năng",
                    task.skill_name
                );

                appendText(
                    card,
                    "Thời lượng",
                    task.hours + " giờ"
                );

                appendText(
                    card,
                    "Chủ đề",
                    task.topic
                );

                appendText(
                    card,
                    "Mục tiêu học tập",
                    task.learning_objective
                );

                appendText(
                    card,
                    "Hoạt động học tập",
                    task.description
                );

                appendText(
                    card,
                    "Sản phẩm cần hoàn thành",
                    task.assessment_deliverable ||
                    task.deliverable
                );

                appendText(
                    card,
                    "Tiêu chí đánh giá",
                    task.assessment_criteria
                );

                details.appendChild(card);
            }

            for (
                const task of
                week.deferred_tasks || []
            ) {

                const pending = el(
                    "article",
                    undefined,
                    "ep25-deferred"
                );

                pending.appendChild(
                    el(
                        "strong",
                        task.title ||
                        "Nhiệm vụ chờ phân bổ"
                    )
                );

                appendText(
                    pending,
                    "Trạng thái",
                    "Chưa được phân bổ thời gian"
                );

                details.appendChild(pending);
            }

            next.appendChild(details);
        }

        const close = el(
            "button",
            "Đóng lộ trình xem trước"
        );

        close.type = "button";

        close.addEventListener(
            "click", unmount
        );

        next.appendChild(close);

        const cloned = structuredClone(plan);

        unmount();

        anchor.insertAdjacentElement(
            "afterend", next
        );

        panel = next;
        currentPlan = cloned;

        return metrics;
    }

    function onRouteChange() {

        unmount();
    }

    window.addEventListener(
        "hashchange", onRouteChange
    );

    window.EduPathRoadmapRendererV25 =
        Object.freeze({

            version: VERSION,

            render,

            validatePlan,

            unmount,

            getPlan() {

                return currentPlan
                    ? structuredClone(currentPlan)
                    : null;
            },

            getStatus() {

                return {

                    Version: VERSION,

                    Mounted: !!panel?.isConnected,

                    Major:
                        currentPlan?.major_id || null,

                    Weeks:
                        currentPlan?.duration_weeks || 0,

                    Tasks:
                        currentPlan?.total_tasks || 0,

                    TotalHours:
                        currentPlan?.total_hours || 0,

                    Deferred:
                        currentPlan?.deferred_task_count || 0,

                    AutoSave: false,

                    AutoGenerate: false,

                    ProgressConnected: false,

                    LegacyHandlersReplaced: false
                };
            },

            destroy() {

                window.removeEventListener(
                    "hashchange", onRouteChange
                );

                unmount();

                delete window.EduPathRoadmapRendererV25;
            }
        });

})();
""".strip() + "\n"

CSS = r"""
#epRoadmapRendererV25 {
    margin: 20px 0;
    padding: 20px;
    border: 1px solid;
    border-radius: 14px;
    min-width: 0;
    overflow-wrap: anywhere;
    font: inherit;
}

html[data-ep-theme="dark"]
#epRoadmapRendererV25 {
    color: #e2e8f0;
    background: #111827;
    border-color: #334155;
}

html[data-ep-theme="light"]
#epRoadmapRendererV25 {
    color: #1e293b;
    background: #ffffff;
    border-color: #dbe3ed;
}

#epRoadmapRendererV25 .ep25-grid {
    display: grid;
    grid-template-columns:
        repeat(auto-fit,minmax(120px,1fr));
    gap: 12px;
    margin: 16px 0;
}

#epRoadmapRendererV25 .ep25-stat,
#epRoadmapRendererV25 details,
#epRoadmapRendererV25 .ep25-task,
#epRoadmapRendererV25 .ep25-deferred {
    padding: 14px;
    border: 1px solid rgba(148,163,184,.25);
    border-radius: 10px;
    background: rgba(148,163,184,.05);
}

#epRoadmapRendererV25 .ep25-value {
    font-size: 24px;
    font-weight: 700;
    margin-top: 5px;
}

#epRoadmapRendererV25 details {
    margin: 10px 0;
}

#epRoadmapRendererV25 summary {
    cursor: pointer;
    font-weight: 600;
}

#epRoadmapRendererV25 .ep25-task,
#epRoadmapRendererV25 .ep25-deferred {
    margin-top: 10px;
}

#epRoadmapRendererV25 .ep25-task-title {
    font-weight: 600;
    margin-bottom: 8px;
}

#epRoadmapRendererV25 .ep25-meta,
#epRoadmapRendererV25 .ep25-subtitle {
    font-size: 13px;
    opacity: .9;
    margin: 5px 0;
}

#epRoadmapRendererV25 .ep25-notice {
    padding: 10px;
    border: 1px solid rgba(148,163,184,.35);
    border-radius: 8px;
    font-size: 13px;
}

#epRoadmapRendererV25 .ep25-track {
    height: 7px;
    border-radius: 10px;
    overflow: hidden;
    background: rgba(148,163,184,.20);
    margin: 6px 0 14px;
}

#epRoadmapRendererV25 .ep25-fill {
    height: 100%;
    border-radius: 10px;
    background: #3b82f6;
}

#epRoadmapRendererV25 button {
    cursor: pointer;
    padding: 8px 14px;
    border: 1px solid #94a3b8;
    border-radius: 8px;
    color: inherit;
    background: transparent;
    font: inherit;
}

@media (max-width: 600px) {

    #epRoadmapRendererV25 {
        padding: 12px;
    }

    #epRoadmapRendererV25 .ep25-grid {
        grid-template-columns:
            repeat(auto-fit,minmax(100px,1fr));
    }
}
""".strip() + "\n"

tests = []
originals = {}
started = False
rollback_ok = None

def sha(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def check(name, ok):

    tests.append({
        "Test": name,
        "Status": "PASS" if ok else "FAIL"
    })

    print(
        f"{'PASS' if ok else 'FAIL'}: {name}"
    )

    if not ok:
        raise RuntimeError(name)

def register(text, begin, end, anchor, content):

    check(
        "Managed markers " + begin,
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
        "Unique anchor " + anchor,
        text.count(anchor) == 1
    )

    return text.replace(
        anchor,
        begin + "\n"
        + content + "\n"
        + end + "\n"
        + anchor,
        1
    )

try:

    print("===== V25.02.G.5.C =====")

    check("HTML exists", HTML.is_file())

    protected = [

        "06_Backend/main.py",

        "06_Backend/eaut_unified_roadmap_router_v25.py",

        "06_Backend/eaut_roadmap_duration_v25.py",

        "06_Backend/eaut_skill_task_allocation_v25.py",

        "07_Frontend/js/eaut_unified_assessment_v2350.js",

        "07_Frontend/js/eaut_multimajor_ui_v1.js",

        "07_Frontend/js/eaut_it_form.js",

        "07_Frontend/js/eaut_form.js",

        "07_Frontend/js/eaut_roadmap_store.js",

        "07_Frontend/js/eaut_multimajor_roadmap_bridge_v1.js",

        "07_Frontend/js/eaut_unified_roadmap_api_v25.js",

        "07_Frontend/js/eaut_assessment_bridge_v25.js",

        "07_Frontend/js/eaut_roadmap_duration_ui_v25.js",

        "07_Frontend/css/eaut_roadmap_duration_ui_v25.css",

        "08_Database/edupath_k14.sqlite3",

        "Start_EduPath_AI_EAUT.bat"
    ]

    manifest = {
        name: sha(ROOT / name)
        for name in protected
    }

    check(
        "Protected source manifest",
        len(manifest) == len(protected)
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
            "Unified API ready",
            response.status_code == 200
            and response.json().get("status") == "ready"
            and response.json().get("major_count") == 20
        )

    print("\n===== BACKUP =====")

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

    print("\n===== PREPARE =====")

    text = originals[HTML].decode("utf-8")

    js_ref = "js/" + JS_TARGET.name
    css_ref = "css/" + CSS_TARGET.name

    check(
        "Duration module registration",
        text.count(
            "<!-- EP_DURATION_UI_V25_END -->"
        ) == 1
    )

    text = register(
        text,
        "<!-- EP_ROADMAP_RENDERER_V25_BEGIN -->",
        "<!-- EP_ROADMAP_RENDERER_V25_END -->",
        "</body>",
        '<script src="' + js_ref
        + '?v=2502G5C"></script>'
    )

    text = register(
        text,
        "<!-- EP_ROADMAP_RENDERER_CSS_V25_BEGIN -->",
        "<!-- EP_ROADMAP_RENDERER_CSS_V25_END -->",
        "</head>",
        '<link rel="stylesheet" href="'
        + css_ref + '?v=2502G5C">'
    )

    check(
        "Unique renderer JS",
        text.count(js_ref) == 1
    )

    check(
        "Unique renderer CSS",
        text.count(css_ref) == 1
    )

    check(
        "Correct module order",
        text.index(
            "<!-- EP_DURATION_UI_V25_END -->"
        ) < text.index(
            "<!-- EP_ROADMAP_RENDERER_V25_BEGIN -->"
        )
    )

    check(
        "Dark and light theme",
        'data-ep-theme="dark"' in CSS
        and 'data-ep-theme="light"' in CSS
    )

    check(
        "No storage writes",
        "localStorage" not in JS
        and "sessionStorage" not in JS
    )

    check(
        "No API calls",
        "fetch(" not in JS
        and ".generate(" not in JS
    )

    check(
        "No legacy event interception",
        "stopImmediatePropagation" not in JS
        and "preventDefault" not in JS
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
            "INFO: Syntax requires browser verification"
        )

    print("\n===== INSTALL =====")

    started = True

    for target in (
        JS_TARGET,
        CSS_TARGET,
        HTML
    ):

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

    print("\n===== VERIFY =====")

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
        "Test": "Installation gate",
        "Status": "FAIL",
        "Detail": repr(error)
    })

    print("FAIL:", repr(error))

    if started:

        rollback_ok = True

        for path, data in originals.items():

            try:

                if data is None:

                    path.unlink(missing_ok=True)

                    rollback_ok &= not path.exists()

                else:

                    path.write_bytes(data)

                    rollback_ok &= (
                        path.read_bytes() == data
                    )

            except Exception as rollback_error:

                rollback_ok = False

                print(
                    "ROLLBACK ERROR:",
                    repr(rollback_error)
                )

        print(
            "ROLLBACK VERIFIED:",
            rollback_ok
        )

finally:

    passed = sum(
        row["Status"] == "PASS"
        for row in tests
    )

    failed = len(tests) - passed

    report = {

        "Version": "25.02.G.5.C",

        "Status": "PASS" if failed == 0 else "FAIL",

        "Pass": passed,

        "Warn": 0,

        "Fail": failed,

        "Total": len(tests),

        "RendererInstalled": failed == 0,

        "BrowserRuntimeVerified": False,

        "LegacyHandlersReplaced": False,

        "ProgressConnected": False,

        "RollbackVerified": rollback_ok,

        "BackupPath": str(BACKUP),

        "OutputPath": str(OUTPUT),

        "Tests": tests
    }

    (OUTPUT / "V25_02_G5C_AUDIT.json").write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n===== FINAL REPORT =====")

    for key, value in report.items():

        if key != "Tests":
            print(f"{key}: {value}")

    raise SystemExit(
        0 if failed == 0 else 1
    )