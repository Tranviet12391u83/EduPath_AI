import os
import re
import json
import shutil
import hashlib
import subprocess
from pathlib import Path

VERSION = "25.02.H.3.B"

root = Path(os.environ["EP_ROOT"])
backup = Path(os.environ["EP_BACKUP"])
output = Path(os.environ["EP_OUTPUT"])

front = root / "07_Frontend"
html = front / "eaut.html"

module = front / "js" / "eaut_roadmap_store_v25.js"

targets = {html, module}

BEGIN = "<!-- EP_ROADMAP_STORE_V25_BEGIN -->"
END = "<!-- EP_ROADMAP_STORE_V25_END -->"
ANCHOR = "<!-- EP_ACCOUNT_ISOLATION_V25_END -->"

JS = r"""
(() => {
    "use strict";

    const VERSION = "25.02.H.3.B";

    const I = window.EduPathAccountIsolationV25;
    const R = window.EduPathRoadmapRendererV25;

    if (!I || !R) {
        console.error(
            "[EduPath] Roadmap Store dependencies missing"
        );
        return;
    }

    const clone = value => structuredClone(value);

    function canonical(value) {
        if (Array.isArray(value)) {
            return "[" + value.map(canonical).join(",") + "]";
        }

        if (value !== null && typeof value === "object") {
            return "{" + Object.keys(value).sort().map(
                key => JSON.stringify(key) + ":" +
                    canonical(value[key])
            ).join(",") + "}";
        }

        return JSON.stringify(value);
    }

    const equal = (a, b) =>
        canonical(a) === canonical(b);

    // =========================================
    // 1. STORAGE CORE
    // =========================================

    function createStore(storage, contextProvider) {

        function requireContext(context) {
            const active = contextProvider();

            if (!I.validContext(context) ||
                !I.validContext(active) ||
                active.studentId !== context.studentId ||
                active.majorId !== context.majorId) {
                throw new Error("Inactive student context");
            }

            return context;
        }

        function context() {
            return requireContext(contextProvider());
        }

        function validateRecord(ctx, record) {

            if (!I.ownsRecord(ctx, record)) {
                throw new Error("Invalid record owner");
            }

            const plan = record.roadmap;

            if (!plan ||
                plan.major_id !== ctx.majorId ||
                plan.roadmap_fingerprint !== record.planId) {
                throw new Error("Invalid roadmap identity");
            }

            if (typeof record.savedAt !== "string" ||
                !Number.isFinite(Date.parse(record.savedAt))) {
                throw new Error("Invalid saved timestamp");
            }

            R.validatePlan(plan);

            return true;
        }

        function readRecord(ctx, key) {

            requireContext(ctx);

            if (!key) {
                throw new Error("Invalid storage key");
            }

            const raw = storage.getItem(key);

            if (raw === null) return null;

            const record = JSON.parse(raw);

            validateRecord(ctx, record);

            return clone(record);
        }

        function load(ctx = context()) {

            return readRecord(
                ctx,
                I.makeKey("current", ctx)
            );
        }

        function loadHistory(planId, ctx = context()) {

            const record = readRecord(
                ctx,
                I.makeKey("history", ctx, planId)
            );

            if (record && record.planId !== planId) {
                throw new Error("History identity mismatch");
            }

            return record;
        }

        // =====================================
        // 2. SAVE AND ROLLBACK
        // =====================================

        function save(plan, ctx = context()) {

            requireContext(ctx);

            if (!plan ||
                plan.major_id !== ctx.majorId ||
                !I.validPlanId(plan.roadmap_fingerprint)) {
                throw new Error("Invalid roadmap identity");
            }

            R.validatePlan(plan);

            const currentKey =
                I.makeKey("current", ctx);

            const previous = load(ctx);

            if (previous &&
                previous.planId === plan.roadmap_fingerprint) {

                if (!equal(previous.roadmap, plan)) {
                    throw new Error("Fingerprint collision");
                }

                return {
                    changed: false,
                    record: clone(previous)
                };
            }

            const historical = loadHistory(
                plan.roadmap_fingerprint, ctx
            );

            if (historical &&
                !equal(historical.roadmap, plan)) {
                throw new Error(
                    "Historical fingerprint collision"
                );
            }

            const record = {
                version: 25,
                schemaVersion: 1,
                studentId: ctx.studentId,
                majorId: ctx.majorId,
                planId: plan.roadmap_fingerprint,
                fingerprint: plan.roadmap_fingerprint,
                savedAt: new Date().toISOString(),
                roadmap: clone(plan)
            };

            validateRecord(ctx, record);

            const writes = [];

            if (previous) {

                const historyKey = I.makeKey(
                    "history", ctx, previous.planId
                );

                const existing = loadHistory(
                    previous.planId, ctx
                );

                if (existing &&
                    !equal(
                        existing.roadmap,
                        previous.roadmap
                    )) {
                    throw new Error(
                        "History fingerprint collision"
                    );
                }

                if (!existing) {
                    writes.push([
                        historyKey,
                        JSON.stringify(previous)
                    ]);
                }
            }

            writes.push([
                currentKey,
                JSON.stringify(record)
            ]);

            const originals = writes.map(
                ([key]) => [key, storage.getItem(key)]
            );

            const applied = [];

            try {

                requireContext(ctx);

                for (const [key, value] of writes) {

                    requireContext(ctx);

                    storage.setItem(key, value);

                    applied.push(key);

                    if (storage.getItem(key) !== value) {
                        throw new Error(
                            "Storage verification failed"
                        );
                    }
                }

                requireContext(ctx);

                if (!equal(load(ctx), record)) {
                    throw new Error(
                        "Current record verification failed"
                    );
                }

            } catch (error) {

                const rollbackErrors = [];

                for (const [key, value] of
                    [...originals].reverse()) {

                    if (!applied.includes(key)) continue;

                    try {
                        if (value === null) {
                            storage.removeItem(key);
                        } else {
                            storage.setItem(key, value);
                        }

                        if (storage.getItem(key) !== value) {
                            throw new Error(
                                "Rollback verification failed"
                            );
                        }
                    } catch (rollbackError) {
                        rollbackErrors.push(
                            rollbackError.message
                        );
                    }
                }

                if (rollbackErrors.length) {
                    throw new Error(
                        "Storage rollback incomplete: " +
                        rollbackErrors.join("; ")
                    );
                }

                throw error;
            }

            return {
                changed: true,
                record: clone(record)
            };
        }

        // =====================================
        // 3. HISTORY MANAGEMENT
        // =====================================

        function listHistory(ctx = context()) {

            requireContext(ctx);

            const sample = I.makeKey(
                "history", ctx, "a".repeat(64)
            );

            const prefix = sample.slice(0, -64);

            const records = [];

            for (const key of storage.keys()) {

                if (!key.startsWith(prefix)) continue;

                const planId = key.slice(prefix.length);

                if (!I.validPlanId(planId)) {
                    throw new Error("Invalid history key");
                }

                const record = loadHistory(planId, ctx);

                if (record) records.push(record);
            }

            records.sort((a, b) =>
                b.savedAt.localeCompare(a.savedAt) ||
                a.planId.localeCompare(b.planId)
            );

            return clone(records);
        }

        function restore(planId, ctx = context()) {

            requireContext(ctx);

            const record = loadHistory(planId, ctx);

            if (!record) {
                throw new Error("History not found");
            }

            return save(record.roadmap, ctx);
        }

        return Object.freeze({
            load,
            save,
            loadHistory,
            listHistory,
            restore,
            validateRecord
        });
    }

    // =========================================
    // 4. PRODUCTION STORAGE ADAPTER
    // =========================================

    const adapter = {
        getItem: key => localStorage.getItem(key),

        setItem: (key, value) =>
            localStorage.setItem(key, value),

        removeItem: key =>
            localStorage.removeItem(key),

        keys: () => Object.keys(localStorage)
    };

    const store = createStore(
        adapter,
        () => I.currentContext()
    );

    // Persistent writes remain locked until H.4.
    function saveDisabled() {
        throw new Error(
            "Persistent roadmap saving is not enabled yet"
        );
    }

    function getStatus() {

        const active = I.currentContext();

        return {
            Version: VERSION,
            Ready: true,
            ActiveContext: !!active,
            Major: active?.majorId ?? null,
            SupportedMajors: I.getMajors().length,
            StorageBackend: "LOCAL_STORAGE",
            SchemaVersion: 1,
            WriteEnabled: false,
            AutoSave: false,
            ProgressConnected: false,
            LegacyModified: false
        };
    }

    // =========================================
    // 5. ISOLATED TEST STORE
    // =========================================

    function createMemoryStore(initialContext) {

        const memory = new Map();

        let active = initialContext;
        let failKey = null;

        const memoryAdapter = {
            getItem(key) {
                return memory.has(key)
                    ? memory.get(key)
                    : null;
            },

            setItem(key, value) {

                if (key === failKey) {
                    failKey = null;
                    throw new Error(
                        "Synthetic write failure"
                    );
                }

                memory.set(key, String(value));
            },

            removeItem(key) {
                memory.delete(key);
            },

            keys() {
                return [...memory.keys()];
            }
        };

        const isolated = createStore(
            memoryAdapter,
            () => active
        );

        return Object.freeze({
            ...isolated,

            setContext(ctx) {
                active = ctx;
            },

            failNextWrite(key) {
                failKey = key;
            },

            snapshot() {
                return JSON.stringify(
                    [...memory].sort(
                        (a, b) => a[0].localeCompare(b[0])
                    )
                );
            },

            count() {
                return memory.size;
            }
        });
    }

    window.EduPathRoadmapStoreV25 = Object.freeze({
        version: VERSION,

        load: () => store.load(),

        loadHistory: planId =>
            store.loadHistory(planId),

        listHistory: () =>
            store.listHistory(),

        save: saveDisabled,

        restore: saveDisabled,

        createMemoryStore,

        getStatus
    });

    console.log(
        "[EduPath] Roadmap Store V25 ready"
    );

})();
""".strip() + "\n"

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

def atomic_write(path, content):

    path.parent.mkdir(parents=True, exist_ok=True)

    temp = path.with_name(path.name + ".h3b.tmp")

    temp.write_bytes(content)

    os.replace(temp, path)

try:
    check("Frontend HTML exists", html.is_file())

    required = [
        "eaut_account_isolation_v25.js",
        "eaut_roadmap_renderer_v25.js",
        "eaut_roadmap_controller_v25.js",
        "eaut_roadmap_page_v25.js",
        "eaut_roadmap_store.js",
        "eaut_progress.js"
    ]

    check(
        "Required modules available",
        all(
            (front / "js" / name).is_file()
            for name in required
        )
    )

    protected_before = inventory()

    text = html.read_text(encoding="utf-8-sig")

    check(
        "Unique insertion anchor",
        text.count(ANCHOR) == 1
    )

    for path in targets:

        originals[path] = (
            path.read_bytes()
            if path.exists() else None
        )

        if path.exists():

            destination = backup / path.relative_to(root)

            destination.parent.mkdir(
                parents=True,
                exist_ok=True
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
        '<script src="js/eaut_roadmap_store_v25.js'
        '?v=2502H3B"></script>\n'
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
        text.count("js/eaut_roadmap_store_v25.js") == 1
    )

    check(
        "Persistent save locked",
        "save: saveDisabled" in JS and
        "restore: saveDisabled" in JS and
        "WriteEnabled: false" in JS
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

    atomic_write(module, JS.encode("utf-8"))
    atomic_write(html, text.encode("utf-8"))

    check(
        "Installed module integrity",
        module.read_bytes() == JS.encode("utf-8")
    )

    installed_html = html.read_text(encoding="utf-8")

    check(
        "HTML registration verified",
        installed_html.count(BEGIN) == 1 and
        installed_html.count(END) == 1 and
        installed_html.index(ANCHOR) <
        installed_html.index(BEGIN)
    )

    check(
        "Protected source and database integrity",
        inventory() == protected_before
    )

except Exception as error:

    print("ERROR:", str(error))

    if changed:

        for path, data in originals.items():

            if data is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, data)

        rolled_back = True

        print("ROLLBACK COMPLETED")

    if not any(
        item["Status"] == "FAIL"
        for item in results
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
    "SupportedMajors": 20,
    "WriteEnabled": False,
    "AutoSave": False,
    "ProgressConnected": False,
    "DatabaseWriteRequested": False,
    "BackupPath": str(backup),
    "OutputPath": str(output),
    "Tests": results
}

(output / "H3B_INSTALL_REPORT.json").write_text(
    json.dumps(report, indent=2),
    encoding="utf-8"
)

for item in results:
    print(item["Status"], "-", item["Test"])

print(json.dumps(report, indent=2))

raise SystemExit(1 if fails else 0)
