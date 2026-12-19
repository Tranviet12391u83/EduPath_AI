import os
import re
import json
import shutil
import hashlib
import subprocess
from pathlib import Path

VERSION = "25.02.H.4.C3"

root = Path(os.environ["EP_ROOT"])
backup = Path(os.environ["EP_BACKUP"])
output = Path(os.environ["EP_OUTPUT"])

front = root / "07_Frontend"

module = front / "js/eaut_roadmap_store_v25.js"
css = front / "css/eaut_roadmap_save_v25.css"
html = front / "eaut.html"

targets = [module, css, html]

results = []
originals = {}
changed = False
rolled_back = False

def check(name, condition):
    results.append({
        "Test": name,
        "Status": "PASS" if condition else "FAIL"
    })

    if not condition:
        raise RuntimeError(name)

def digest(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

def protected_inventory():
    result = {}

    for folder in [
        front,
        root / "06_Backend",
        root / "08_Database"
    ]:
        if not folder.exists():
            continue

        for path in folder.rglob("*"):
            if not path.is_file():
                continue

            if path in targets:
                continue

            if path.suffix.lower() in {
                ".js", ".css", ".html", ".py",
                ".sqlite", ".sqlite3", ".db"
            } or path.name.endswith(("-wal", "-shm")):

                result[str(path)] = digest(path)

    launcher = root / "Start_EduPath_AI_EAUT.bat"

    if launcher.exists():
        result[str(launcher)] = digest(launcher)

    return result

def replace_once(text, old, new, name):
    check(name, text.count(old) == 1)
    return text.replace(old, new, 1)

def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".h4c3.tmp")
    temp.write_bytes(data)
    os.replace(temp, path)

NEW_UI = r"""
    // EP_SAVE_THEME_UI_V25_BEGIN

    const saveViews = new WeakMap();

    function updateSaveView(view, state, message) {

        view.actions.dataset.state = state;

        const labels = {
            idle: "Ch\u01b0a l\u01b0u",
            busy: "\u0110ang l\u01b0u",
            saved: "\u0110\u00e3 l\u01b0u",
            error: "L\u1ed7i l\u01b0u",
            cancelled: "Ch\u01b0a l\u01b0u",
            blocked: "Ch\u01b0a s\u1eb5n s\u00e0ng"
        };

        const text = labels[state] || labels.idle;

        if (view.badge.textContent !== text) {
            view.badge.textContent = text;
        }

        if (view.status.textContent !== message) {
            view.status.textContent = message;
        }

        const buttonText = state === "busy"
            ? "\u0110ang l\u01b0u..."
            : state === "saved"
                ? "L\u1ed9 tr\u00ecnh \u0111\u00e3 l\u01b0u"
                : "L\u01b0u l\u1ed9 tr\u00ecnh h\u1ecdc t\u1eadp";

        if (view.button.textContent !== buttonText) {
            view.button.textContent = buttonText;
        }

        view.button.disabled =
            saving ||
            state === "busy" ||
            state === "saved" ||
            state === "blocked" ||
            !lockSupported();

        view.actions.setAttribute(
            "aria-busy",
            state === "busy" ? "true" : "false"
        );
    }

    function refreshSaveView(view, current) {

        if (saving) {
            updateSaveView(
                view,
                "busy",
                "\u0110ang ch\u1edd x\u1eed l\u00fd y\u00eau c\u1ea7u l\u01b0u."
            );

            return;
        }

        if (!lockSupported()) {
            updateSaveView(
                view,
                "blocked",
                "Tr\u00ecnh duy\u1ec7t ch\u01b0a h\u1ed7 tr\u1ee3 Web Locks."
            );

            return;
        }

        try {
            const saved = store.load(current.ctx);

            const alreadySaved = !!saved &&
                saved.planId === current.plan.roadmap_fingerprint &&
                equal(saved.roadmap, current.plan);

            if (alreadySaved) {
                updateSaveView(
                    view,
                    "saved",
                    "L\u1ed9 tr\u00ecnh \u0111\u00e3 \u0111\u01b0\u1ee3c l\u01b0u tr\u00ean tr\u00ecnh duy\u1ec7t n\u00e0y."
                );

                return;
            }

            if (Date.now() < view.feedbackUntil) {
                view.button.disabled = false;
                return;
            }

            updateSaveView(
                view,
                "idle",
                "Ch\u1ec9 l\u01b0u khi b\u1ea1n x\u00e1c nh\u1eadn."
            );

        } catch (error) {

            updateSaveView(
                view,
                "blocked",
                "Kh\u00f4ng th\u1ec3 \u0111\u1ecdc d\u1eef li\u1ec7u l\u1ed9 tr\u00ecnh hi\u1ec7n t\u1ea1i."
            );

            console.warn("[EP25 Save UI]", error);
        }
    }

    function mountSaveButton() {

        const current = previewContext();

        const existing = document.getElementById(
            "epSaveRoadmapActionsV25"
        );

        if (!current) {
            existing?.remove();
            return false;
        }

        const fingerprint =
            current.plan.roadmap_fingerprint;

        const existingView = existing
            ? saveViews.get(existing)
            : null;

        if (
            existingView &&
            existing.parentElement === current.panel &&
            existing.dataset.fingerprint === fingerprint &&
            sameContext(existingView.ctx, current.ctx)
        ) {
            refreshSaveView(existingView, current);
            return true;
        }

        existing?.remove();

        const actions = document.createElement("div");

        actions.id = "epSaveRoadmapActionsV25";
        actions.className = "ep25-save-card";
        actions.dataset.fingerprint = fingerprint;

        const heading = document.createElement("div");
        heading.className = "ep25-save-heading";

        const information = document.createElement("div");

        const title = document.createElement("strong");

        title.textContent =
            "L\u01b0u k\u1ebf ho\u1ea1ch h\u1ecdc t\u1eadp";

        const subtitle = document.createElement("p");

        subtitle.textContent =
            "L\u01b0u l\u1ed9 tr\u00ecnh c\u00e1 nh\u00e2n tr\u00ean tr\u00ecnh duy\u1ec7t n\u00e0y.";

        information.append(title, subtitle);

        const badge = document.createElement("span");
        badge.className = "ep25-save-badge";

        heading.append(information, badge);

        const button = document.createElement("button");

        button.id = "epSaveRoadmapV25";
        button.className = "ep25-save-button";
        button.type = "button";

        const status = document.createElement("p");

        status.className = "ep25-save-status";
        status.setAttribute("role", "status");
        status.setAttribute("aria-live", "polite");

        const view = {
            actions,
            button,
            badge,
            status,
            ctx: clone(current.ctx),
            feedbackUntil: 0
        };

        saveViews.set(actions, view);

        button.addEventListener("click", async event => {

            if (!event.isTrusted || saving ||
                button.disabled) return;

            updateSaveView(
                view,
                "busy",
                "\u0110ang x\u1eed l\u00fd..."
            );

            try {
                const result = await confirmAndSave(event);

                view.feedbackUntil = Date.now() + 5000;

                if (result.cancelled) {

                    updateSaveView(
                        view,
                        "cancelled",
                        "\u0110\u00e3 h\u1ee7y. Ch\u01b0a ghi d\u1eef li\u1ec7u."
                    );

                } else {

                    updateSaveView(
                        view,
                        "saved",
                        result.changed
                            ? "\u0110\u00e3 l\u01b0u l\u1ed9 tr\u00ecnh th\u00e0nh c\u00f4ng."
                            : "L\u1ed9 tr\u00ecnh n\u00e0y \u0111\u00e3 \u0111\u01b0\u1ee3c l\u01b0u."
                    );
                }

            } catch (error) {

                view.feedbackUntil = Date.now() + 5000;

                updateSaveView(
                    view,
                    "error",
                    "Kh\u00f4ng th\u1ec3 l\u01b0u. Vui l\u00f2ng th\u1eed l\u1ea1i."
                );

                console.error("[EP25 Save]", error);

            } finally {
                scheduleSaveUI();
            }
        });

        actions.append(heading, button, status);

        current.panel.prepend(actions);

        refreshSaveView(view, current);

        return true;
    }

    // EP_SAVE_THEME_UI_V25_END

"""

CSS = r"""
/* EP_SAVE_THEME_V25_BEGIN */

#epSaveRoadmapActionsV25 {
    --ep-save-bg: #f8fafc;
    --ep-save-border: #dbe4ef;
    --ep-save-text: #1e293b;
    --ep-save-muted: #64748b;
    --ep-save-primary: #2563eb;
    --ep-save-hover: #1d4ed8;
    --ep-save-badge-bg: #e2e8f0;
    --ep-save-badge-text: #475569;
    --ep-save-success-bg: #dcfce7;
    --ep-save-success: #166534;
    --ep-save-error: #b91c1c;

    display: grid;
    gap: 12px;
    padding: 18px;
    margin: 0 0 20px;
    border: 1px solid var(--ep-save-border);
    border-radius: 14px;
    background: var(--ep-save-bg);
    color: var(--ep-save-text);
    box-sizing: border-box;
    max-width: 100%;
    min-width: 0;
}

html[data-ep-theme="light"] #epSaveRoadmapActionsV25 {
    --ep-save-bg: #f8fafc;
    --ep-save-text: #1e293b;
}

html[data-ep-theme="dark"] #epSaveRoadmapActionsV25 {
    --ep-save-bg: #1e293b;
    --ep-save-border: #334155;
    --ep-save-text: #e2e8f0;
    --ep-save-muted: #94a3b8;
    --ep-save-primary: #2563eb;
    --ep-save-hover: #3b82f6;
    --ep-save-badge-bg: #334155;
    --ep-save-badge-text: #cbd5e1;
    --ep-save-success-bg: #14532d;
    --ep-save-success: #bbf7d0;
    --ep-save-error: #fca5a5;
}

#epSaveRoadmapActionsV25 .ep25-save-heading {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
}

#epSaveRoadmapActionsV25 strong {
    font-size: 16px;
    font-weight: 650;
    color: var(--ep-save-text);
}

#epSaveRoadmapActionsV25 p {
    margin: 5px 0 0;
    font-size: 13px;
    line-height: 1.6;
    color: var(--ep-save-muted);
}

#epSaveRoadmapActionsV25 .ep25-save-badge {
    display: inline-flex;
    padding: 5px 10px;
    border-radius: 7px;
    background: var(--ep-save-badge-bg);
    color: var(--ep-save-badge-text);
    font-size: 12px;
    font-weight: 600;
}

#epSaveRoadmapActionsV25 .ep25-save-button {
    width: fit-content;
    max-width: 100%;
    min-height: 42px;
    padding: 10px 18px;
    border: 0;
    border-radius: 9px;
    background: var(--ep-save-primary);
    color: #ffffff;
    font: inherit;
    font-weight: 600;
    white-space: normal;
    cursor: pointer;
}

#epSaveRoadmapActionsV25 .ep25-save-button:hover:not(:disabled) {
    background: var(--ep-save-hover);
}

#epSaveRoadmapActionsV25 .ep25-save-button:focus-visible {
    outline: 3px solid #60a5fa;
    outline-offset: 3px;
}

#epSaveRoadmapActionsV25 .ep25-save-button:disabled {
    opacity: .65;
    cursor: not-allowed;
}

#epSaveRoadmapActionsV25[data-state="saved"] .ep25-save-badge,
#epSaveRoadmapActionsV25[data-state="saved"] .ep25-save-button {
    background: var(--ep-save-success-bg);
    color: var(--ep-save-success);
    opacity: 1;
}

#epSaveRoadmapActionsV25[data-state="saved"] .ep25-save-status {
    color: var(--ep-save-success);
}

#epSaveRoadmapActionsV25[data-state="error"] .ep25-save-status,
#epSaveRoadmapActionsV25[data-state="blocked"] .ep25-save-status {
    color: var(--ep-save-error);
}

@media (max-width: 600px) {

    #epSaveRoadmapActionsV25 {
        padding: 14px;
        gap: 10px;
    }

    #epSaveRoadmapActionsV25 .ep25-save-button {
        width: 100%;
    }
}

/* EP_SAVE_THEME_V25_END */
"""

try:
    check(
        "Required files",
        module.is_file() and html.is_file()
    )

    protected_before = protected_inventory()

    source = module.read_text(encoding="utf-8-sig")
    page = html.read_text(encoding="utf-8-sig")

    check(
        "Expected H4C2 version",
        source.count(
            'const VERSION = "25.02.H.4.C2";'
        ) == 1
    )

    check(
        "Explicit save core available",
        source.count(
            "// EP_EXPLICIT_SAVE_V25_BEGIN"
        ) == 1
    )

    check(
        "No conflicting CSS",
        not css.exists()
    )

    for path in targets:

        originals[path] = (
            path.read_bytes()
            if path.exists()
            else None
        )

        if originals[path] is not None:

            destination = backup / path.relative_to(root)

            destination.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            shutil.copy2(path, destination)

    check(
        "Backup integrity",
        all(
            data is None or
            (backup / path.relative_to(root))
            .read_bytes() == data
            for path, data in originals.items()
        )
    )

    (backup / "BACKUP_STATE.json").write_text(
        json.dumps({
            str(path.relative_to(root)): {
                "Existed": data is not None,
                "SHA256": hashlib.sha256(data).hexdigest()
                    if data is not None else None
            }
            for path, data in originals.items()
        }, indent=2),
        encoding="utf-8"
    )

    source = replace_once(
        source,
        'const VERSION = "25.02.H.4.C2";',
        'const VERSION = "25.02.H.4.C3";',
        "Version anchor"
    )

    start_anchor = "    function mountSaveButton() {"
    end_anchor = "    let uiScheduled = false;"

    check(
        "UI replacement anchors",
        source.count(start_anchor) == 1 and
        source.count(end_anchor) == 1
    )

    start = source.index(start_anchor)
    end = source.index(end_anchor, start)

    source = (
        source[:start] +
        NEW_UI +
        source[end:]
    )

    source = replace_once(
        source,
        '"Luu lo trinh "',
        r'"L\u01b0u l\u1ed9 tr\u00ecnh "',
        "Vietnamese confirmation title"
    )

    source = replace_once(
        source,
        '" tuan, "',
        r'" tu\u1ea7n, "',
        "Vietnamese duration"
    )

    source = replace_once(
        source,
        r'" nhiem vu?\n\n"',
        r'" nhi\u1ec7m v\u1ee5?\n\n"',
        "Vietnamese task label"
    )

    source = replace_once(
        source,
        '"Lo trinh V25 cu se duoc giu trong lich su."',
        r'"L\u1ed9 tr\u00ecnh V25 c\u0169 s\u1ebd \u0111\u01b0\u1ee3c gi\u1eef trong l\u1ecbch s\u1eed."',
        "Vietnamese history message"
    )

    source = replace_once(
        source,
        "            ExplicitSaveOnly: true,",
        "            ExplicitSaveOnly: true,\n"
        "            SaveThemeIntegrated: true,",
        "Theme status"
    )

    check(
        "Single Store HTML reference",
        page.count("js/eaut_roadmap_store_v25.js") == 1
    )

    page, count = re.subn(
        r"js/eaut_roadmap_store_v25\.js(?:\?v=[A-Za-z0-9.]+)?",
        "js/eaut_roadmap_store_v25.js?v=2502H4C3",
        page
    )

    check("Cache update", count == 1)

    check(
        "No existing save stylesheet",
        "eaut_roadmap_save_v25.css" not in page
    )

    check(
        "HTML head anchor",
        page.count("</head>") == 1
    )

    page = page.replace(
        "</head>",
        '<!-- EP_SAVE_THEME_V25_BEGIN -->\n'
        '<link rel="stylesheet" '
        'href="css/eaut_roadmap_save_v25.css?v=2502H4C3">\n'
        '<!-- EP_SAVE_THEME_V25_END -->\n'
        '</head>',
        1
    )

    check(
        "Save and restore APIs remain locked",
        source.count("save: saveDisabled") == 1 and
        source.count("restore: saveDisabled") == 1
    )

    check(
        "AutoSave and Progress unchanged",
        "AutoSave: false" in source and
        "ProgressConnected: false" in source
    )

    candidate = output / module.name
    candidate.write_text(source, encoding="utf-8")

    node = shutil.which("node")

    if node:
        result = subprocess.run(
            [node, "--check", str(candidate)],
            capture_output=True,
            text=True
        )

        if result.returncode:
            print(result.stderr)

        check(
            "JavaScript syntax",
            result.returncode == 0
        )

    else:
        results.append({
            "Test": "Node syntax check unavailable",
            "Status": "WARN"
        })

    changed = True

    atomic_write(module, source.encode("utf-8"))
    atomic_write(css, CSS.encode("utf-8"))
    atomic_write(html, page.encode("utf-8"))

    check(
        "Installed module integrity",
        module.read_bytes() == source.encode("utf-8")
    )

    check(
        "Installed CSS integrity",
        css.read_bytes() == CSS.encode("utf-8")
    )

    check(
        "HTML integrity",
        html.read_bytes() == page.encode("utf-8")
    )

    check(
        "Dark and Light selectors",
        'html[data-ep-theme="dark"]' in CSS and
        'html[data-ep-theme="light"]' in CSS
    )

    check(
        "Protected files unchanged",
        protected_inventory() == protected_before
    )

except Exception as error:

    print("ERROR:", error)

    if changed:

        for path, data in originals.items():

            if data is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, data)

        rolled_back = True
        print("ROLLBACK COMPLETED")

    if not any(
        x["Status"] == "FAIL"
        for x in results
    ):
        results.append({
            "Test": str(error),
            "Status": "FAIL"
        })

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
    "RolledBack": rolled_back,
    "AutoSave": False,
    "ProgressConnected": False,
    "DatabaseWriteRequested": False,
    "BackupPath": str(backup),
    "OutputPath": str(output),
    "Tests": results
}

(output / "H4C3_INSTALL_REPORT.json").write_text(
    json.dumps(report, indent=2),
    encoding="utf-8"
)

for item in results:
    print(item["Status"], "-", item["Test"])

print(json.dumps(report, indent=2))

raise SystemExit(1 if fails else 0)
