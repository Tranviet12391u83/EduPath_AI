import os
import re
import json
import shutil
import hashlib

from pathlib import Path
from html.parser import HTMLParser

import httpx

ROOT = Path(os.environ["EP_ROOT"])
BACKUP = Path(os.environ["EP_BACKUP"])
OUTPUT = Path(os.environ["EP_OUTPUT"])

HTML = ROOT / "07_Frontend/eaut.html"

TARGET = (
    ROOT / "07_Frontend/js"
    / "eaut_unified_roadmap_api_v25.js"
)

BEGIN = "<!-- EP_UNIFIED_ROADMAP_API_V25_BEGIN -->"
END = "<!-- EP_UNIFIED_ROADMAP_API_V25_END -->"

REFERENCE = "js/eaut_unified_roadmap_api_v25.js"

BLOCK = (
    BEGIN + "\n"
    + '<script src="' + REFERENCE
    + '?v=2502G2"></script>\n'
    + END
)

JS = r"""
(function () {
    "use strict";

    const VERSION = "25.02.G.2";
    const BASE = "/api/eaut/v25/roadmap";

    class RoadmapAPIError extends Error {

        constructor(message, status, detail) {

            super(message);

            this.name = "RoadmapAPIError";
            this.status = status;
            this.detail = detail;
        }
    }

    async function request(path, method, payload) {

        const controller = new AbortController();

        const timer = setTimeout(
            () => controller.abort(),
            30000
        );

        try {

            const options = {
                method: method || "GET",
                signal: controller.signal,
                cache: "no-store",
                credentials: "same-origin",
                headers: {
                    "Accept": "application/json"
                }
            };

            if (payload !== undefined) {

                options.headers["Content-Type"] =
                    "application/json";

                options.body =
                    JSON.stringify(payload);
            }

            const response = await fetch(
                BASE + path,
                options
            );

            let data;

            try {

                data = await response.json();

            } catch (error) {

                throw new RoadmapAPIError(
                    "API returned invalid JSON",
                    response.status,
                    null
                );
            }

            if (!response.ok) {

                throw new RoadmapAPIError(
                    "Roadmap API HTTP "
                    + response.status,
                    response.status,
                    data.detail || data
                );
            }

            return data;

        } catch (error) {

            if (error.name === "AbortError") {

                throw new RoadmapAPIError(
                    "Roadmap API request timed out",
                    0,
                    null
                );
            }

            throw error;

        } finally {

            clearTimeout(timer);
        }
    }

    function identifier(value) {

        if (
            typeof value !== "string"
            || !value.trim()
        ) {

            throw new TypeError(
                "Major identifier is required"
            );
        }

        return encodeURIComponent(
            value.trim().toUpperCase()
        );
    }

    function payload(value) {

        if (
            !value
            || typeof value !== "object"
            || Array.isArray(value)
        ) {

            throw new TypeError(
                "Roadmap payload must be an object"
            );
        }

        return value;
    }

    const api = Object.freeze({

        version: VERSION,

        basePath: BASE,

        getStatus() {

            return request("/status");
        },

        getMajors() {

            return request("/majors");
        },

        getContract(majorId) {

            return request(
                "/contract/" + identifier(majorId)
            );
        },

        getGoals(majorId) {

            return request(
                "/goals/" + identifier(majorId)
            );
        },

        validate(input) {

            return request(
                "/validate",
                "POST",
                payload(input)
            );
        },

        generate(input) {

            return request(
                "/generate",
                "POST",
                payload(input)
            );
        },

        getInfo() {

            return {
                version: VERSION,
                basePath: BASE,
                autoGenerate: false,
                autoSave: false,
                storageModified: false,
                legacyFunctionsReplaced: false
            };
        },

        RoadmapAPIError
    });

    if (
        window.EduPathUnifiedRoadmapAPIV25
        && window.EduPathUnifiedRoadmapAPIV25.version
            !== VERSION
    ) {

        throw new Error(
            "Unified Roadmap API version conflict"
        );
    }

    window.EduPathUnifiedRoadmapAPIV25 = api;

})();
""".strip() + "\n"

tests = []
original_html = None
original_js = None
installation_started = False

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
        f"{'PASS' if ok else 'FAIL'}: "
        f"{name} | {detail}"
    )

    return bool(ok)


def require(ok, message):

    if not ok:
        raise RuntimeError(message)


class Assets(HTMLParser):

    def __init__(self):

        super().__init__()
        self.items = []

    def handle_starttag(self, tag, attrs):

        attrs = dict(attrs)

        if tag == "script" and attrs.get("src"):

            self.items.append(
                ("script", attrs["src"])
            )

        if tag == "link" and attrs.get("href"):

            self.items.append(
                ("link", attrs["href"])
            )


def assets(text):

    parser = Assets()
    parser.feed(text)

    return parser.items


try:

    print("===== V25.02.G.2 =====")

    print("\n[1/6] PREFLIGHT")

    require(
        HTML.is_file(),
        "Frontend entry missing"
    )

    with httpx.Client(
        timeout=10,
        trust_env=False
    ) as client:

        for port in (8000, 5501):

            response = client.get(
                f"http://127.0.0.1:{port}"
                "/api/eaut/v25/roadmap/status"
            )

            response.raise_for_status()

            data = response.json()

            require(
                check(
                    f"Service {port} ready",
                    data.get("status") == "ready"
                    and data.get("version") == "25.02.F"
                    and data.get("major_count") == 20
                ),
                f"Service {port} not ready"
            )

    print("\n[2/6] BACKUP")

    original_html = HTML.read_bytes()

    shutil.copy2(
        HTML,
        BACKUP / "eaut.html"
    )

    require(
        check(
            "HTML backup verified",
            sha(HTML) == sha(
                BACKUP / "eaut.html"
            )
        ),
        "Backup verification failed"
    )

    if TARGET.exists():

        original_js = TARGET.read_bytes()

        shutil.copy2(
            TARGET,
            BACKUP / TARGET.name
        )

        require(
            check(
                "Existing JS backup verified",
                sha(TARGET) == sha(
                    BACKUP / TARGET.name
                )
            ),
            "JS backup verification failed"
        )

    protected = [
        "06_Backend/main.py",
        "06_Backend/eaut_unified_roadmap_router_v25.py",
        "06_Backend/eaut_unified_roadmap_engine_v25.py",
        "06_Backend/eaut_roadmap_duration_v25.py",
        "06_Backend/eaut_skill_task_allocation_v25.py",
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

    print("\n[3/6] PREPARE FRONTEND MODULE")

    text = original_html.decode("utf-8")

    old_assets = assets(text)

    require(
        text.count(BEGIN) == text.count(END)
        and text.count(BEGIN) <= 1,
        "Invalid registration markers"
    )

    if BEGIN in text:

        pattern = (
            re.escape(BEGIN)
            + r".*?"
            + re.escape(END)
        )

        updated = re.sub(
            pattern,
            lambda match: BLOCK,
            text,
            count=1,
            flags=re.S
        )

    else:

        require(
            REFERENCE not in text,
            "Unexpected existing API reference"
        )

        require(
            len(re.findall(
                r"</body\s*>",
                text,
                flags=re.I
            )) == 1,
            "Expected one closing body tag"
        )

        updated = re.sub(
            r"</body\s*>",
            lambda match:
                BLOCK + "\n" + match.group(0),
            text,
            count=1,
            flags=re.I
        )

    new_assets = assets(updated)

    def without_new(items):

        return [
            item for item in items
            if item[1].split("?")[0] != REFERENCE
        ]

    require(
        check(
            "Existing asset order preserved",
            without_new(old_assets)
            == without_new(new_assets)
        ),
        "Existing assets changed"
    )

    require(
        check(
            "Single API module reference",
            sum(
                item[1].split("?")[0] == REFERENCE
                for item in new_assets
            ) == 1
        ),
        "Duplicate module reference"
    )

    require(
        check(
            "No automatic storage writes",
            all(
                key not in JS
                for key in (
                    "localStorage",
                    "sessionStorage",
                    "document.cookie"
                )
            )
        ),
        "Unexpected storage access"
    )

    require(
        check(
            "No DOM or theme modification",
            "document." not in JS
        ),
        "Unexpected DOM access"
    )

    print("\n[4/6] STAGE AND INSTALL")

    staged_js = OUTPUT / TARGET.name
    staged_html = OUTPUT / "eaut.html"

    staged_js.write_text(
        JS,
        encoding="utf-8"
    )

    staged_html.write_bytes(
        updated.encode("utf-8")
    )

    node = shutil.which("node")

    if node:

        import subprocess

        result = subprocess.run(
            [node, "--check", str(staged_js)],
            capture_output=True,
            text=True
        )

        require(
            check(
                "JavaScript syntax",
                result.returncode == 0,
                result.stderr
            ),
            "JavaScript syntax error"
        )

    else:

        print(
            "INFO: Node.js unavailable; "
            "browser runtime test required"
        )

    installation_started = True

    for source, target in [
        (staged_js, TARGET),
        (staged_html, HTML)
    ]:

        temporary = target.with_name(
            target.name + ".installing"
        )

        shutil.copy2(source, temporary)

        os.replace(temporary, target)

    print("\n[5/6] INSTALLATION VERIFICATION")

    require(
        check(
            "Installed JavaScript matches stage",
            sha(TARGET) == sha(staged_js)
        ),
        "JS installation mismatch"
    )

    require(
        check(
            "Installed HTML matches stage",
            sha(HTML) == sha(staged_html)
        ),
        "HTML installation mismatch"
    )

    with httpx.Client(
        timeout=15,
        trust_env=False
    ) as client:

        for url, path in [
            (
                "/js/" + TARGET.name + "?v=2502G2",
                TARGET
            ),
            ("/eaut.html", HTML)
        ]:

            response = client.get(
                "http://127.0.0.1:5501" + url
            )

            require(
                check(
                    "HTTP source verification " + url,
                    response.status_code == 200
                    and hashlib.sha256(
                        response.content
                    ).hexdigest() == sha(path)
                ),
                "Frontend HTTP mismatch"
            )

    for name, digest in manifest.items():

        require(
            check(
                "Protected " + name,
                sha(ROOT / name) == digest
            ),
            "Protected file changed"
        )

except Exception as error:

    check(
        "Installation gate",
        False,
        repr(error)
    )

    if installation_started:

        HTML.write_bytes(original_html)

        if original_js is None:

            TARGET.unlink(missing_ok=True)

        else:

            TARGET.write_bytes(original_js)

        print("ROLLBACK: Original frontend restored")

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
        "Version": "25.02.G.2",
        "Status": "PASS" if failed == 0 else "FAIL",
        "Pass": passed,
        "Warn": 0,
        "Fail": failed,
        "Total": len(tests),
        "APIClientInstalled": failed == 0,
        "BrowserRuntimeVerified": False,
        "AssessmentFormConnected": False,
        "ProgressConnected": False,
        "BackupPath": str(BACKUP),
        "OutputPath": str(OUTPUT),
        "Tests": tests
    }

    (OUTPUT / "V25_02_G2_AUDIT.json").write_text(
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