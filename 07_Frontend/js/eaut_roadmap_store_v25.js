(() => {
    "use strict";

    const VERSION = "25.02.H.4.C4";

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
            WriteEnabled: lockSupported(),
            ExplicitSaveOnly: true,
            SaveThemeIntegrated: true,
            SessionProtectionIntegrated: true,
            SaveCount: saveCount,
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

    // EP_EXPLICIT_SAVE_V25_BEGIN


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


    let saving = false;
    let saveCount = 0;

    function previewContext() {
        const ctx = I.currentContext();
        const P = window.EduPathRoadmapPageV25;
        const plan = P?.getPlan();
        const rendered = R.getPlan();
        const panel = document.getElementById(
            "epRoadmapRendererV25"
        );

        if (!ctx || !plan || !rendered || !panel ||
            !panel.getClientRects().length ||
            !["#analysis", "#ai", "#roadmap"].includes(location.hash) ||
            plan.major_id !== ctx.majorId ||
            !I.validPlanId(plan.roadmap_fingerprint) ||
            !equal(plan, rendered)) {
            return null;
        }

        R.validatePlan(plan);

        return {
            ctx: clone(ctx),
            plan: clone(plan),
            panel,
            route: location.hash
        };
    }

    async function confirmAndSave(event) {

        if (!(event instanceof MouseEvent) ||
            !event.isTrusted ||
            event.currentTarget?.id !== "epSaveRoadmapV25") {
            throw new Error("Trusted save action required");
        }

        if (saving) {
            throw new Error("Save already running");
        }

        const expectedRevision = observeSaveContext();
        const captured = previewContext();

        if (!captured) {
            throw new Error("No valid roadmap preview");
        }

        if (!lockSupported()) {
            throw new Error("Web Locks unavailable");
        }

        const previous = store.load(captured.ctx);

        const accepted = window.confirm(
            "L\u01b0u l\u1ed9 tr\u00ecnh " +
            captured.plan.duration_weeks +
            " tu\u1ea7n, " +
            captured.plan.total_tasks +
            " nhi\u1ec7m v\u1ee5?\n\n" +
            "L\u1ed9 tr\u00ecnh V25 c\u0169 s\u1ebd \u0111\u01b0\u1ee3c gi\u1eef trong l\u1ecbch s\u1eed."
        );

        if (!accepted) {
            return { cancelled: true };
        }

        observeSaveContext();
        saveRevision.assert(expectedRevision);

        saving = true;

        try {
            const result = await withWriteLock(
                captured.ctx,
                () => I.currentContext(),
                ctx => {
                    observeSaveContext();
                    saveRevision.assert(expectedRevision);

                    const latest = previewContext();

                    if (!latest ||
                        latest.panel !== captured.panel ||
                        latest.route !== captured.route ||
                        !sameContext(ctx, latest.ctx) ||
                        !equal(latest.plan, captured.plan)) {
                        throw new Error("Preview changed");
                    }

                    if (!equal(store.load(ctx), previous)) {
                        throw new Error("Saved roadmap changed in another tab");
                    }

                    saveRevision.assert(expectedRevision);
                    return store.save(captured.plan, ctx);
                }
            );

            if (result.changed) saveCount++;

            // EP_PERSONAL_FIX01C1
            window.dispatchEvent(new CustomEvent(
                "edupath:v25:roadmap-saved"
            ));

            return result;

        } finally {
            saving = false;
        }
    }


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

    let uiScheduled = false;

    function scheduleSaveUI() {
        if (uiScheduled) return;

        uiScheduled = true;

        requestAnimationFrame(() => {
            uiScheduled = false;

            try {
                mountSaveButton();
            } catch (error) {
                document.getElementById(
                    "epSaveRoadmapActionsV25"
                )?.remove();
            }
        });
    }

    const saveObserver = new MutationObserver(scheduleSaveUI);

    saveObserver.observe(document.documentElement, {
        childList: true,
        subtree: true
    });

    window.addEventListener("hashchange", scheduleSaveUI);
    window.addEventListener("storage", scheduleSaveUI);

    setInterval(scheduleSaveUI, 500);

    scheduleSaveUI();

    // EP_EXPLICIT_SAVE_V25_END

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
        mountSaveButton,
        createRevisionGuard,
        getProtectionStatus,

        getStatus
    });

    console.log(
        "[EduPath] Roadmap Store V25 ready"
    );

})();
