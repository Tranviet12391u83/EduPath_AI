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

TARGET = (
    FRONTEND / "js"
    / "eaut_assessment_bridge_v25.js"
)

REFERENCE = "js/" + TARGET.name

BEGIN = "<!-- EP_ASSESSMENT_BRIDGE_V25_BEGIN -->"
END = "<!-- EP_ASSESSMENT_BRIDGE_V25_END -->"

BLOCK = (
    BEGIN + "\n"
    + '<script src="' + REFERENCE
    + '?v=2502G3D"></script>\n'
    + END
)

JS = r"""
(function () {

    "use strict";

    const VERSION = "25.02.G.3.D";

    const api = window.EduPathUnifiedRoadmapAPIV25;

    if (!api) {
        throw new Error("Roadmap API Client missing");
    }

    const configs = {

        IT: {
            prefix: "it_",
            hours: "itWeeklyHours",
            duration: "itRoadmapDuration"
        },

        THERMAL: {
            prefix: "question_",
            hours: "weeklyHours",
            duration: "roadmapDuration"
        }
    };

    function require(ok, message) {

        if (!ok) {
            throw new Error(message);
        }
    }

    function findControl(scope, id) {

        const matches = [
            ...scope.querySelectorAll(
                "input, select, textarea"
            )
        ].filter(el => el.id === id);

        require(
            matches.length === 1,
            "Expected one control: " + id
        );

        return matches[0];
    }

    function findQuestion(scope, major, id) {

        const config = configs[major];

        if (config) {

            return findControl(
                scope,
                config.prefix + id
            );
        }

        const control = findControl(
            scope,
            "ep-mm-" + id
        );

        require(
            control.dataset.questionId === id,
            "Question mapping mismatch: " + id
        );

        return control;
    }

    async function getDefinition(major) {

        const [contract, goals] =
            await Promise.all([

                api.getContract(major),

                api.getGoals(major)

            ]);

        require(
            contract.contract.major_id === major,
            "Major contract mismatch"
        );

        require(
            contract.contract.required_score_ids
                .length === 9,
            "Expected nine skill questions"
        );

        return {
            contract: contract.contract,
            goals: goals.goal_options
        };
    }

    function collect(
        scope,
        major,
        definition,
        settings = {}
    ) {

        require(
            definition.contract.major_id === major,
            "Definition mismatch"
        );

        const config = configs[major];

        const scores = {};
        const goalChoices = {};

        for (
            const id of
            definition.contract.required_score_ids
        ) {

            const control = findQuestion(
                scope, major, id
            );

            require(
                /^[1-5]$/.test(control.value),
                "Invalid skill score: " + id
            );

            scores[id] = Number(control.value);
        }

        for (
            const [id, options] of
            Object.entries(definition.goals)
        ) {

            const control = findQuestion(
                scope, major, id
            );

            require(
                options.includes(control.value),
                "Invalid goal: " + id
            );

            goalChoices[id] = control.value;
        }

        const duration = Number(

            findControl(
                scope,
                config
                    ? config.duration
                    : "epMultiMajorDuration"
            ).value

        );

        const hours = config

            ? Number(
                findControl(
                    scope,
                    config.hours
                ).value
            )

            : settings.weeklyHours;

        require(
            [4, 8, 12].includes(duration),
            "Invalid duration"
        );

        require(
            typeof hours === "number" &&
            Number.isFinite(hours) &&
            hours >= 1 &&
            hours <= 40 &&
            Number.isInteger(hours * 2),
            "Invalid or missing weekly hours"
        );

        return {

            major_id: major,

            scores,

            duration_weeks: duration,

            weekly_hours: hours,

            goal_choices: goalChoices
        };
    }

    async function collectCurrent(settings = {}) {

        require(
            ["#analysis", "#ai"].includes(
                location.hash
            ),
            "Open AI Analysis page first"
        );

        const root = document.getElementById(
            "epUnifiedAssessmentV2350"
        );

        require(root, "Assessment form missing");

        const selector = findControl(
            root,
            "ep2350MajorSelect"
        );

        const major = selector.value;

        const definition =
            await getDefinition(major);

        require(
            root.isConnected &&
            selector.isConnected &&
            selector.value === major &&
            ["#analysis", "#ai"].includes(
                location.hash
            ),
            "Assessment changed during request"
        );

        if (!configs[major]) {

            const originalSelector = findControl(
                root,
                "epMultiMajorSelect"
            );

            require(
                originalSelector.value === major,
                "Major selectors not synchronized"
            );
        }

        return collect(
            root,
            major,
            definition,
            settings
        );
    }

    window.EduPathAssessmentBridgeV25 =
        Object.freeze({

            version: VERSION,

            getDefinition,

            collect,

            collectCurrent,

            async validateCurrent(settings = {}) {

                const payload =
                    await collectCurrent(settings);

                return api.validate(payload);
            },

            getInfo() {

                return {

                    version: VERSION,

                    autoGenerate: false,

                    autoSave: false,

                    legacyHandlersReplaced: false,

                    progressConnected: false
                };
            }
        });

})();
""".strip() + "\n"

tests = []
started = False
original_html = None
original_js = None

def sha(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def check(name, ok, detail=""):

    tests.append({
        "Name": name,
        "Status": "PASS" if ok else "FAIL",
        "Detail": str(detail)
    })

    print(
        f"{'PASS' if ok else 'FAIL'}: {name}"
    )

    if not ok:
        raise RuntimeError(name + ": " + str(detail))

try:

    print("===== V25.02.G.3.D =====")

    print("\n[1/6] PREFLIGHT")

    check("Frontend exists", HTML.is_file())

    check(
        "Assessment module exists",
        (
            FRONTEND / "js"
            / "eaut_unified_assessment_v2350.js"
        ).is_file()
    )

    check(
        "API Client exists",
        (
            FRONTEND / "js"
            / "eaut_unified_roadmap_api_v25.js"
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

        response.raise_for_status()

        check(
            "Roadmap API ready",
            response.json().get("status") == "ready"
            and response.json().get("version") == "25.02.F"
        )

    print("\n[2/6] BACKUP")

    original_html = HTML.read_bytes()

    shutil.copy2(
        HTML,
        BACKUP / "eaut.html"
    )

    check(
        "HTML backup verified",
        sha(HTML) == sha(BACKUP / "eaut.html")
    )

    if TARGET.exists():

        original_js = TARGET.read_bytes()

        shutil.copy2(
            TARGET,
            BACKUP / TARGET.name
        )

        check(
            "Bridge backup verified",
            sha(TARGET) == sha(
                BACKUP / TARGET.name
            )
        )

    protected = [
        "06_Backend/main.py",
        "06_Backend/eaut_unified_roadmap_router_v25.py",
        "06_Backend/eaut_unified_roadmap_engine_v25.py",
        "06_Backend/eaut_roadmap_duration_v25.py",
        "06_Backend/eaut_skill_task_allocation_v25.py",
        "07_Frontend/js/eaut_unified_assessment_v2350.js",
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
            "TargetExisted": TARGET.exists(),
            "Protected": manifest
        }, indent=2),
        encoding="utf-8"
    )

    print("\n[3/6] PREPARE MODULE")

    text = original_html.decode("utf-8")

    check(
        "Registration markers valid",
        text.count(BEGIN) == text.count(END)
        and text.count(BEGIN) <= 1
    )

    anchor = "<!-- EP_UNIFIED_ROADMAP_API_V25_END -->"

    check(
        "API registration anchor exists",
        text.count(anchor) == 1
    )

    pattern = (
        re.escape(BEGIN)
        + r".*?"
        + re.escape(END)
    )

    base = re.sub(
        pattern, "", text, flags=re.S
    )

    check(
        "No unmanaged Bridge reference",
        REFERENCE not in base
    )

    updated = base.replace(
        anchor,
        anchor + "\n" + BLOCK,
        1
    )

    check(
        "Single Bridge reference",
        updated.count(REFERENCE) == 1
    )

    check(
        "API Client loads before Bridge",
        updated.index(anchor) <
        updated.index(BEGIN)
    )

    check(
        "No direct storage access",
        all(
            key not in JS
            for key in (
                "localStorage",
                "sessionStorage",
                "document.cookie"
            )
        )
    )

    check(
        "No automatic generation",
        "api.generate(" not in JS
    )

    check(
        "No legacy event replacement",
        "addEventListener" not in JS
        and "onclick" not in JS
    )

    staged_js = OUTPUT / TARGET.name
    staged_html = OUTPUT / "eaut.html"

    staged_js.write_text(JS, encoding="utf-8")
    staged_html.write_bytes(updated.encode("utf-8"))

    node = shutil.which("node")

    if node:

        result = subprocess.run(
            [node, "--check", str(staged_js)],
            capture_output=True,
            text=True
        )

        check(
            "JavaScript syntax",
            result.returncode == 0,
            result.stderr
        )

    else:

        print(
            "INFO: Browser syntax verification required"
        )

    print("\n[4/6] INSTALLATION")

    started = True

    for source, target in [
        (staged_js, TARGET),
        (staged_html, HTML)
    ]:

        temporary = target.with_name(
            target.name + ".installing"
        )

        shutil.copy2(source, temporary)
        os.replace(temporary, target)

    check(
        "Bridge installed",
        sha(TARGET) == sha(staged_js)
    )

    check(
        "HTML installed",
        sha(HTML) == sha(staged_html)
    )

    print("\n[5/6] HTTP AND PROTECTION")

    with httpx.Client(
        timeout=15,
        trust_env=False
    ) as client:

        for url, path in [
            ("/" + REFERENCE + "?v=2502G3D", TARGET),
            ("/eaut.html", HTML)
        ]:

            response = client.get(
                "http://127.0.0.1:5501" + url
            )

            check(
                "HTTP " + url,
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

        HTML.write_bytes(original_html)

        if original_js is None:

            TARGET.unlink(missing_ok=True)

        else:

            TARGET.write_bytes(original_js)

        print("ROLLBACK: Original files restored")

finally:

    passed = sum(
        t["Status"] == "PASS"
        for t in tests
    )

    failed = sum(
        t["Status"] == "FAIL"
        for t in tests
    )

    report = {

        "Version": "25.02.G.3.D",

        "Status": "PASS" if failed == 0 else "FAIL",

        "Pass": passed,

        "Warn": 0,

        "Fail": failed,

        "Total": len(tests),

        "BridgeInstalled": failed == 0,

        "BrowserRuntimeVerified": False,

        "AllMajorDOMVerified": False,

        "LegacyHandlersReplaced": False,

        "ProgressConnected": False,

        "BackupPath": str(BACKUP),

        "OutputPath": str(OUTPUT),

        "Tests": tests
    }

    (OUTPUT / "V25_02_G3D_AUDIT.json").write_text(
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

    raise SystemExit(0 if failed == 0 else 1)