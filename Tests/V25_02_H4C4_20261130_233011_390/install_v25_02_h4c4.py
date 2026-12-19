import os
import json
import hashlib
import shutil
import subprocess
from pathlib import Path

VERSION = "25.02.H.4.C4"

root = Path(os.environ["EP_ROOT"])
backup = Path(os.environ["EP_BACKUP"])
output = Path(os.environ["EP_OUTPUT"])

front = root / "07_Frontend"

module = front / "js/eaut_roadmap_store_v25.js"
html = front / "eaut.html"

targets = [module, html]
originals = {}
results = []
modified = False
rolled_back = False

def check(name, condition):
    results.append({
        "Test": name,
        "Status": "PASS" if condition else "FAIL"
    })

    if not condition:
        raise RuntimeError(name)

def replace_once(text, old, new, name):
    check(name, text.count(old) == 1)
    return text.replace(old, new, 1)

def atomic_write(path, data):
    temp = path.with_name(path.name + ".h4c4.tmp")
    temp.write_bytes(data)
    os.replace(temp, path)

def inventory():
    result = {}

    for folder in [
        front,
        root / "06_Backend",
        root / "08_Database"
    ]:
        if not folder.exists():
            continue

        for path in folder.rglob("*"):
            if not path.is_file() or path in targets:
                continue

            if path.suffix.lower() in {
                ".js", ".css", ".html", ".py",
                ".db", ".sqlite", ".sqlite3"
            } or path.name.endswith(("-wal", "-shm")):

                result[str(path)] = hashlib.sha256(
                    path.read_bytes()
                ).hexdigest()

    launcher = root / "Start_EduPath_AI_EAUT.bat"

    if launcher.exists():
        result[str(launcher)] = hashlib.sha256(
            launcher.read_bytes()
        ).hexdigest()

    return result

GUARD = r"""
    // EP_SESSION_LOCK_GUARD_V25_BEGIN

    function createRevisionGuard() {

        let revision = 0;
        let reason = "INITIAL";

        return Object.freeze({

            capture() {
                return revision;
            },

            invalidate(value) {
                revision++;
                reason = String(value || "CHANGE");
                return revision;
            },

            assert(expected) {
                if (expected !== revision) {
                    throw new Error(
                        "Save context revision changed"
                    );
                }

                return true;
            },

            getStatus() {
                return {
                    Revision: revision,
                    LastReason: reason
                };
            }
        });
    }

    const saveRevision = createRevisionGuard();

    let observedContext = JSON.stringify(
        I.currentContext()
    );

    const protectionStats = {
        ContextChanges: 0,
        RouteChanges: 0,
        PreviewChanges: 0,
        AssessmentChanges: 0,
        ProfileEvents: 0,
        StorageEvents: 0,
        LifecycleEvents: 0
    };

    function observeSaveContext() {

        const current = JSON.stringify(
            I.currentContext()
        );

        if (current !== observedContext) {

            observedContext = current;

            protectionStats.ContextChanges++;

            saveRevision.invalidate("CONTEXT");

            window.EduPathRoadmapPageV25
                ?.clear?.();
        }

        return saveRevision.capture();
    }

    window.addEventListener("hashchange", () => {

        protectionStats.RouteChanges++;

        saveRevision.invalidate("ROUTE");
    });

    window.addEventListener(
        "edupath:v25:roadmap-generated",
        () => {

            protectionStats.PreviewChanges++;

            saveRevision.invalidate("PREVIEW");
        }
    );

    window.addEventListener(
        "edupath:profile-updated",
        () => {

            protectionStats.ProfileEvents++;

            saveRevision.invalidate("PROFILE");

            observeSaveContext();

            window.EduPathRoadmapPageV25
                ?.clear?.();
        }
    );

    window.addEventListener("storage", event => {

        const key = event.key || "";

        if (
            event.key === null ||
            key === "edupath_active_student_v1" ||
            /profile/i.test(key)
        ) {

            protectionStats.StorageEvents++;

            saveRevision.invalidate("STORAGE");

            observeSaveContext();
        }
    });

    function onAssessmentChange(event) {

        const target = event.target;

        if (!(target instanceof Element)) return;

        if (
            !target.matches("input, select, textarea") ||
            !target.closest("#epUnifiedAssessmentV2350")
        ) return;

        protectionStats.AssessmentChanges++;

        saveRevision.invalidate("ASSESSMENT");

        window.EduPathRoadmapPageV25
            ?.clear?.();
    }

    document.addEventListener(
        "input", onAssessmentChange, true
    );

    document.addEventListener(
        "change", onAssessmentChange, true
    );

    window.addEventListener("pagehide", () => {

        protectionStats.LifecycleEvents++;

        saveRevision.invalidate("PAGE_HIDE");
    });

    document.addEventListener(
        "visibilitychange",
        () => {

            if (document.visibilityState === "hidden") {

                protectionStats.LifecycleEvents++;

                saveRevision.invalidate("PAGE_HIDDEN");
            }
        }
    );

    setInterval(observeSaveContext, 100);

    function getProtectionStatus() {

        return {
            Enabled: true,
            PollIntervalMs: 100,
            ...saveRevision.getStatus(),
            ...protectionStats,
            AutoSave: false,
            ProgressConnected: false
        };
    }

    // EP_SESSION_LOCK_GUARD_V25_END

"""

try:

    check(
        "Required files",
        all(path.is_file() for path in targets)
    )

    before = inventory()

    source = module.read_text(encoding="utf-8-sig")
    page = html.read_text(encoding="utf-8-sig")

    check(
        "Expected H4C3 version",
        source.count(
            'const VERSION = "25.02.H.4.C3";'
        ) == 1
    )

    check(
        "No duplicate protection module",
        "EP_SESSION_LOCK_GUARD_V25_BEGIN"
        not in source
    )

    for path in targets:

        originals[path] = path.read_bytes()

        destination = backup / path.relative_to(root)

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        shutil.copy2(path, destination)

    check(
        "Backup verified",
        all(
            (backup / path.relative_to(root))
            .read_bytes() == data
            for path, data in originals.items()
        )
    )

    source = replace_once(
        source,
        'const VERSION = "25.02.H.4.C3";',
        'const VERSION = "25.02.H.4.C4";',
        "Version update"
    )

    source = replace_once(
        source,
        "    let saving = false;",
        GUARD + "\n    let saving = false;",
        "Protection module installed"
    )

    source = replace_once(
        source,
        "        const captured = previewContext();",
        "        const expectedRevision = observeSaveContext();\n"
        "        const captured = previewContext();",
        "Capture context revision"
    )

    source = replace_once(
        source,
        "        saving = true;",
        "        observeSaveContext();\n"
        "        saveRevision.assert(expectedRevision);\n\n"
        "        saving = true;",
        "Check revision after confirmation"
    )

    source = replace_once(
        source,
        "                    const latest = previewContext();",
        "                    observeSaveContext();\n"
        "                    saveRevision.assert(expectedRevision);\n\n"
        "                    const latest = previewContext();",
        "Check revision after acquiring lock"
    )

    source = replace_once(
        source,
        "                    return store.save(captured.plan, ctx);",
        "                    saveRevision.assert(expectedRevision);\n"
        "                    return store.save(captured.plan, ctx);",
        "Final synchronous write guard"
    )

    source = replace_once(
        source,
        "            SaveThemeIntegrated: true,",
        "            SaveThemeIntegrated: true,\n"
        "            SessionProtectionIntegrated: true,",
        "Protection status"
    )

    source = replace_once(
        source,
        "        mountSaveButton,",
        "        mountSaveButton,\n"
        "        createRevisionGuard,\n"
        "        getProtectionStatus,",
        "Read-only protection diagnostics"
    )

    page = replace_once(
        page,
        "js/eaut_roadmap_store_v25.js?v=2502H4C3",
        "js/eaut_roadmap_store_v25.js?v=2502H4C4",
        "HTML cache update"
    )

    check(
        "Public save remains locked",
        source.count("save: saveDisabled") == 1
    )

    check(
        "Public restore remains locked",
        source.count("restore: saveDisabled") == 1
    )

    check(
        "AutoSave remains disabled",
        "AutoSave: false" in source
    )

    check(
        "Progress remains disconnected",
        "ProgressConnected: false" in source
    )

    check(
        "Existing optimistic write guard preserved",
        "Saved roadmap changed in another tab" in source
    )

    check(
        "Trusted action guard preserved",
        "event.isTrusted" in source
    )

    candidate = output / module.name
    candidate.write_text(source, encoding="utf-8")

    node = shutil.which("node")

    if node:

        run = subprocess.run(
            [node, "--check", str(candidate)],
            capture_output=True,
            text=True
        )

        if run.returncode:
            print(run.stderr)

        check("JavaScript syntax", run.returncode == 0)

    else:

        results.append({
            "Test": "Node syntax unavailable",
            "Status": "WARN"
        })

    modified = True

    atomic_write(module, source.encode("utf-8"))
    atomic_write(html, page.encode("utf-8"))

    check(
        "Module installation verified",
        module.read_bytes() == source.encode("utf-8")
    )

    check(
        "HTML installation verified",
        html.read_bytes() == page.encode("utf-8")
    )

    check(
        "Protected files unchanged",
        inventory() == before
    )

except Exception as error:

    print("ERROR:", error)

    if modified:

        for path, data in originals.items():
            atomic_write(path, data)

        rolled_back = True

        print("ROLLBACK COMPLETED")

    if not any(
        x["Status"] == "FAIL" for x in results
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

(output / "H4C4_INSTALL_REPORT.json").write_text(
    json.dumps(report, indent=2),
    encoding="utf-8"
)

for item in results:
    print(item["Status"], "-", item["Test"])

print(json.dumps(report, indent=2))

raise SystemExit(1 if fails else 0)
