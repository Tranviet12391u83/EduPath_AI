(function () {
    "use strict";

    const VERSION = "25.02.H.5.E2";

    const I = window.EduPathAccountIsolationV25;
    const S = window.EduPathRoadmapStoreV25;
    const C = window.EduPathProgressContractV25;
    const P = window.EduPathProgressStoreV25;
    const T = window.EduPathTaskCompletionV25;
    const A = window.EduPathProgressAnalyticsV25;

    if (![I,S,C,P,T,A].every(Boolean)) {
        throw new Error("Scope Guard dependencies missing");
    }

    const clone = x => structuredClone(x);

    function createGuard(provider) {

        if (typeof provider !== "function") {
            throw new Error("Invalid scope provider");
        }

        let revision = 0;
        let lastReason = "INITIAL";
        let observed = null;

        const tokens = new WeakMap();

        const stats = {
            Captured: 0,
            Validated: 0,
            Rejected: 0,
            Invalidated: 0,
            ScopeChanges: 0
        };

        function invalidate(reason = "MANUAL") {
            revision++;
            lastReason = String(reason);
            stats.Invalidated++;
        }

        function readScope() {
            const source = provider();

            if (!source) {
                return null;
            }

            const ctx = source.context;
            const record = source.record;

            if (
                !I.validContext(ctx) ||
                !I.ownsRecord(ctx,record)
            ) {
                return null;
            }

            const key = C.makeKey(
                ctx,
                record.planId
            );

            if (!key) {
                return null;
            }

            return {
                StudentId: ctx.studentId,
                MajorId: ctx.majorId,
                PlanId: record.planId,
                Fingerprint: record.fingerprint,
                StorageKey: key,
                Route: String(source.route || ""),
                RecordSignature: JSON.stringify(record)
            };
        }

        function observe() {

            let scope;

            try {
                scope = readScope();
            } catch {
                scope = null;
            }

            const signature = JSON.stringify(scope);

            if (observed === null) {
                observed = signature;
            } else if (observed !== signature) {
                observed = signature;
                stats.ScopeChanges++;
                invalidate("SCOPE_CHANGED");
            }

            return scope;
        }

        function capture() {

            const scope = observe();

            if (!scope) {
                stats.Rejected++;
                throw new Error("Invalid active scope");
            }

            const token = Object.freeze({});

            tokens.set(token,{
                Revision: revision,
                Signature: JSON.stringify(scope)
            });

            stats.Captured++;

            return token;
        }

        function assertCurrent(token) {

            const scope = observe();

            const expected =
                token && typeof token === "object"
                    ? tokens.get(token)
                    : null;

            if (
                !scope ||
                !expected ||
                expected.Revision !== revision ||
                expected.Signature !== JSON.stringify(scope)
            ) {
                stats.Rejected++;
                throw new Error("Stale or invalid scope");
            }

            stats.Validated++;

            return true;
        }

        function getScope() {
            const scope = observe();

            if (!scope) {
                return null;
            }

            const {
                RecordSignature,
                ...publicScope
            } = scope;

            return clone(publicScope);
        }

        function getStatus() {
            return {
                Revision: revision,
                LastReason: lastReason,
                ...clone(stats)
            };
        }

        return Object.freeze({
            capture,
            assertCurrent,
            invalidate,
            observe: getScope,
            getScope,
            getStatus
        });
    }

    function productionProvider() {

        const context = I.currentContext();

        if (!I.validContext(context)) {
            return null;
        }

        const record = S.load();

        if (!record) {
            return null;
        }

        return {
            context,
            record,
            route: location.hash
        };
    }

    const guard = createGuard(
        productionProvider
    );

    const eventStats = {
        RouteEvents: 0,
        ProfileEvents: 0,
        StorageEvents: 0,
        LifecycleEvents: 0
    };

    function handleRoute() {
        eventStats.RouteEvents++;
        guard.invalidate("ROUTE");
        guard.observe();
    }

    function handleProfile() {
        eventStats.ProfileEvents++;
        guard.invalidate("PROFILE");
        guard.observe();
    }

    function handleStorage(event) {

        const key = event.key;

        if (
            key === null ||
            key === "edupath_active_student_v1" ||
            /profile|roadmap|progress/i.test(key || "")
        ) {
            eventStats.StorageEvents++;
            guard.invalidate("STORAGE");
            guard.observe();
        }
    }

    function handlePageHide() {
        eventStats.LifecycleEvents++;
        guard.invalidate("PAGE_HIDE");
    }

    function handleVisibility() {

        if (document.visibilityState === "hidden") {
            eventStats.LifecycleEvents++;
            guard.invalidate("PAGE_HIDDEN");
        }
    }

    window.addEventListener(
        "hashchange",
        handleRoute
    );

    window.addEventListener(
        "edupath:profile-updated",
        handleProfile
    );

    window.addEventListener(
        "storage",
        handleStorage
    );

    window.addEventListener(
        "pagehide",
        handlePageHide
    );

    document.addEventListener(
        "visibilitychange",
        handleVisibility
    );

    guard.observe();

    window.setInterval(
        () => guard.observe(),
        100
    );

    function getStatus() {
        return {
            Version: VERSION,
            Ready: true,
            Enabled: true,

            SupportedMajors:
                C.getStatus().SupportedMajors,

            PollIntervalMs: 100,
            AccountProtection: true,
            MajorProtection: true,
            RoadmapProtection: true,
            RevisionProtection: true,
            RouteProtection: true,
            ProfileProtection: true,
            LifecycleProtection: true,

            TokenForgeryProtection: true,
            ProductionWriteEnabled: false,
            WriteGuardIntegrated: false,
            AutoSave: false,
            ProgressConnected: false,

            ...guard.getStatus(),
            ...clone(eventStats)
        };
    }

    window.EduPathProgressScopeGuardV25 =
        Object.freeze({
            version: VERSION,
            createGuard,
            capture: guard.capture,
            assertCurrent: guard.assertCurrent,
            getScope: guard.getScope,
            getStatus
        });

})();