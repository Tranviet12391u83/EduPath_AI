import os
import json
import shutil
import hashlib
import subprocess
from pathlib import Path

VERSION = "25.02.H.4.B"

root = Path(os.environ["EP_ROOT"])
backup = Path(os.environ["EP_BACKUP"])
output = Path(os.environ["EP_OUTPUT"])

front = root / "07_Frontend"
html = front / "eaut.html"
module = front / "js" / "eaut_roadmap_store_v25.js"

targets = {html, module}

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
            if not path.is_file() or path in targets:
                continue

            if path.suffix.lower() in {
                ".py", ".js", ".css", ".html",
                ".sqlite", ".sqlite3", ".db"
            } or path.name.endswith(("-wal", "-shm")):

                result[str(path)] = sha(path)

    launcher = root / "Start_EduPath_AI_EAUT.bat"

    if launcher.exists():
        result[str(launcher)] = sha(launcher)

    return result

def atomic_write(path, data):
    temp = path.with_name(path.name + ".h4b.tmp")
    temp.write_bytes(data)
    os.replace(temp, path)

def replace_once(text, old, new, name):
    check(name, text.count(old) == 1)
    return text.replace(old, new, 1)

LOCK_CORE = r"""
    // EP_WEB_LOCKS_V25_BEGIN

    const LOCK_PREFIX =
        "edupath_v25_roadmap_write:";

    const lockStats = {
        Requested: 0,
        Acquired: 0,
        Completed: 0,
        Rejected: 0,
        Active: 0
    };

    function lockSupported() {
        return !!navigator.locks?.request;
    }

    function lockName(ctx) {
        if (!I.validContext(ctx)) {
            throw new Error("Invalid lock context");
        }

        return LOCK_PREFIX +
            I.makeKey("current", ctx);
    }

    function sameContext(a, b) {
        return !!(
            I.validContext(a) &&
            I.validContext(b) &&
            a.studentId === b.studentId &&
            a.majorId === b.majorId
        );
    }

    async function withWriteLock(
        ctx,
        contextProvider,
        operation,
        namespace = ""
    ) {
        lockStats.Requested++;

        try {
            if (!lockSupported()) {
                throw new Error(
                    "Web Locks unavailable"
                );
            }

            if (!I.validContext(ctx) ||
                !sameContext(ctx, contextProvider())) {
                throw new Error(
                    "Inactive lock context"
                );
            }

            const expected = clone(ctx);

            const name = namespace +
                lockName(expected);

            return await navigator.locks.request(
                name,
                { mode: "exclusive" },
                async () => {

                    lockStats.Acquired++;
                    lockStats.Active++;

                    try {
                        if (!sameContext(
                            expected,
                            contextProvider()
                        )) {
                            throw new Error(
                                "Context changed while waiting"
                            );
                        }

                        const result = await operation(
                            expected
                        );

                        lockStats.Completed++;

                        return result;

                    } finally {
                        lockStats.Active--;
                    }
                }
            );

        } catch (error) {
            lockStats.Rejected++;
            throw error;
        }
    }

    function getLockStatus() {
        return {
            Supported: lockSupported(),
            Strategy: "EXCLUSIVE",
            Scope: "STUDENT_AND_MAJOR",
            ...lockStats
        };
    }

    // Production wrappers remain private
    // until the confirmation UI is installed.

    async function saveWithLock(
        plan,
        expectedContext
    ) {
        const capturedPlan = clone(plan);

        return withWriteLock(
            expectedContext,
            () => I.currentContext(),
            ctx => store.save(capturedPlan, ctx)
        );
    }

    async function restoreWithLock(
        planId,
        expectedContext
    ) {
        return withWriteLock(
            expectedContext,
            () => I.currentContext(),
            ctx => store.restore(planId, ctx)
        );
    }

    function createLockedMemoryStore(initialContext) {

        const memory = createMemoryStore(
            initialContext
        );

        let active = clone(initialContext);
        let revision = 0;

        const namespace =
            "edupath_test_v25:" +
            crypto.randomUUID() + ":";

        function setContext(ctx) {
            revision++;
            active = clone(ctx);
            memory.setContext(active);
        }

        async function runLocked(operation) {
            const expected = clone(active);
            const expectedRevision = revision;

            return withWriteLock(
                expected,
                () => active,
                ctx => {
                    if (revision !== expectedRevision) {
                        throw new Error(
                            "Context revision changed"
                        );
                    }

                    return operation(ctx);
                },
                namespace
            );
        }

        async function save(plan) {
            const captured = clone(plan);

            return runLocked(
                ctx => memory.save(captured, ctx)
            );
        }

        async function restore(planId) {
            return runLocked(
                ctx => memory.restore(planId, ctx)
            );
        }

        async function holdLock(operation) {
            if (typeof operation !== "function") {
                throw new Error(
                    "Invalid test operation"
                );
            }

            return runLocked(operation);
        }

        return Object.freeze({
            load: () => memory.load(),
            listHistory: () => memory.listHistory(),
            loadHistory: id => memory.loadHistory(id),
            snapshot: () => memory.snapshot(),
            count: () => memory.count(),
            failNextWrite: key =>
                memory.failNextWrite(key),
            setContext,
            save,
            restore,
            holdLock
        });
    }

    // EP_WEB_LOCKS_V25_END

"""

try:
    check(
        "Required files available",
        html.is_file() and module.is_file()
    )

    check(
        "Account Isolation available",
        (
            front / "js" /
            "eaut_account_isolation_v25.js"
        ).is_file()
    )

    protected_before = inventory()

    source = module.read_text(
        encoding="utf-8-sig"
    )

    page = html.read_text(
        encoding="utf-8-sig"
    )

    installed = (
        'const VERSION = "25.02.H.4.B";'
        in source
    )

    if installed:
        check(
            "Existing H4B marker integrity",
            source.count(
                "// EP_WEB_LOCKS_V25_BEGIN"
            ) == 1 and
            source.count(
                "// EP_WEB_LOCKS_V25_END"
            ) == 1 and
            page.count(
                "eaut_roadmap_store_v25.js?v=2502H4B"
            ) == 1
        )

    else:
        check(
            "Expected H3B source version",
            source.count(
                'const VERSION = "25.02.H.3.B";'
            ) == 1
        )

        check(
            "No conflicting lock markers",
            "EP_WEB_LOCKS_V25_BEGIN" not in source
            and
            "EP_WEB_LOCKS_V25_END" not in source
        )

    for path in targets:
        originals[path] = path.read_bytes()

        destination = (
            backup / path.relative_to(root)
        )

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        shutil.copy2(path, destination)

    check(
        "Backup integrity",
        all(
            (backup / path.relative_to(root))
            .read_bytes() == data
            for path, data in originals.items()
        )
    )

    (backup / "BACKUP_STATE.json").write_text(
        json.dumps({
            str(path.relative_to(root)): {
                "Existed": True,
                "SHA256": hashlib.sha256(data).hexdigest()
            }
            for path, data in originals.items()
        }, indent=2),
        encoding="utf-8"
    )

    if not installed:

        source = replace_once(
            source,
            'const VERSION = "25.02.H.3.B";',
            'const VERSION = "25.02.H.4.B";',
            "Version update anchor"
        )

        anchor = (
            "    window.EduPathRoadmapStoreV25 = "
            "Object.freeze({"
        )

        source = replace_once(
            source,
            anchor,
            LOCK_CORE + anchor,
            "Lock core insertion anchor"
        )

        source = replace_once(
            source,
            "        createMemoryStore,\n\n"
            "        getStatus",
            "        createMemoryStore,\n"
            "        createLockedMemoryStore,\n"
            "        getLockStatus,\n\n"
            "        getStatus",
            "Public API extension anchor"
        )

        source = replace_once(
            source,
            "            WriteEnabled: false,",
            "            WriteEnabled: false,\n"
            "            WebLocksIntegrated: true,\n"
            "            WebLocksSupported: lockSupported(),",
            "Status extension anchor"
        )

        page = replace_once(
            page,
            "eaut_roadmap_store_v25.js?v=2502H3B",
            "eaut_roadmap_store_v25.js?v=2502H4B",
            "HTML cache version anchor"
        )

    check(
        "Single lock implementation",
        source.count(
            "// EP_WEB_LOCKS_V25_BEGIN"
        ) == 1 and
        source.count(
            "// EP_WEB_LOCKS_V25_END"
        ) == 1
    )

    check(
        "Production writes remain locked",
        source.count("save: saveDisabled") == 1
        and
        source.count("restore: saveDisabled") == 1
        and
        "WriteEnabled: false" in source
    )

    check(
        "AutoSave remains disabled",
        "AutoSave: false" in source
    )

    check(
        "Single HTML module reference",
        page.count(
            "js/eaut_roadmap_store_v25.js"
        ) == 1
    )

    candidate = output / module.name
    candidate.write_text(
        source,
        encoding="utf-8"
    )

    node = shutil.which("node")

    if node:
        result = subprocess.run(
            [node, "--check", str(candidate)],
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            print(result.stderr)

        check(
            "JavaScript syntax",
            result.returncode == 0
        )

    else:
        results.append({
            "Test": "Node syntax check",
            "Status": "WARN"
        })

    changed = True

    atomic_write(
        module,
        source.encode("utf-8")
    )

    atomic_write(
        html,
        page.encode("utf-8")
    )

    check(
        "Installed source integrity",
        module.read_bytes() ==
        source.encode("utf-8")
    )

    check(
        "HTML registration integrity",
        html.read_bytes() ==
        page.encode("utf-8")
    )

    check(
        "Protected files and database integrity",
        inventory() == protected_before
    )

except Exception as error:

    print("ERROR:", str(error))

    if changed:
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

passes = sum(
    x["Status"] == "PASS" for x in results
)

warns = sum(
    x["Status"] == "WARN" for x in results
)

fails = sum(
    x["Status"] == "FAIL" for x in results
)

report = {
    "Version": VERSION,
    "Status": "FAIL" if fails else "PASS",
    "Pass": passes,
    "Warn": warns,
    "Fail": fails,
    "Total": len(results),
    "Installed": not bool(fails),
    "RolledBack": rolled_back,
    "WebLocksIntegrated": not bool(fails),
    "WriteEnabled": False,
    "AutoSave": False,
    "ProgressConnected": False,
    "DatabaseWriteRequested": False,
    "BackupPath": str(backup),
    "OutputPath": str(output),
    "Tests": results
}

(output / "H4B_INSTALL_REPORT.json").write_text(
    json.dumps(report, indent=2),
    encoding="utf-8"
)

for item in results:
    print(item["Status"], "-", item["Test"])

print(json.dumps(report, indent=2))

raise SystemExit(1 if fails else 0)
