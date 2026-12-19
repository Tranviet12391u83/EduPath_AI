(() => {
    "use strict";

    const VERSION = "25.02.H.4.B";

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
            WebLocksIntegrated: true,
            WebLocksSupported: lockSupported(),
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
        createLockedMemoryStore,
        getLockStatus,

        getStatus
    });

    console.log(
        "[EduPath] Roadmap Store V25 ready"
    );

})();
