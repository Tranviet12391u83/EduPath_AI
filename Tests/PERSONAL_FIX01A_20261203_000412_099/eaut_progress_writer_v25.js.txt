(function () {
    "use strict";

    const VERSION = "25.02.H.6.A2";

    const I = window.EduPathAccountIsolationV25;
    const S = window.EduPathRoadmapStoreV25;
    const C = window.EduPathProgressContractV25;
    const P = window.EduPathProgressStoreV25;
    const T = window.EduPathTaskCompletionV25;
    const A = window.EduPathProgressAnalyticsV25;
    const G = window.EduPathProgressScopeGuardV25;

    if (![I,S,C,P,T,A,G].every(Boolean)) {
        throw new Error("Writer dependencies missing");
    }

    const clone = x => structuredClone(x);

    const bindings = new WeakMap();
    const consumedEvents = new WeakSet();

    const stats = {
        Requested: 0,
        Acquired: 0,
        Active: 0,
        Changed: 0,
        Unchanged: 0,
        Rejected: 0,
        SyntheticRejected: 0,
        GuardChecksInsideLock: 0,
        Rollbacks: 0,
        BoundControls: 0
    };

    function lockSupported() {
        return typeof navigator.locks?.request === "function";
    }

    function routeAllowed() {
        return ["#roadmap","#progress"].includes(
            location.hash
        );
    }

    function sameScope(a,b) {
        return !!a && !!b &&
            a.StudentId === b.StudentId &&
            a.MajorId === b.MajorId &&
            a.PlanId === b.PlanId &&
            a.Fingerprint === b.Fingerprint &&
            a.StorageKey === b.StorageKey &&
            a.Route === b.Route;
    }

    function getCurrent() {

        const context = I.currentContext();

        if (!I.validContext(context)) {
            throw new Error("Invalid student context");
        }

        const record = S.load();

        if (!record || !I.ownsRecord(context,record)) {
            throw new Error("Saved roadmap required");
        }

        C.getTasks(context,record);

        const scope = G.getScope();

        if (
            !scope ||
            scope.StudentId !== context.studentId ||
            scope.MajorId !== context.majorId ||
            scope.PlanId !== record.planId
        ) {
            throw new Error("Scope mismatch");
        }

        return {
            context,
            record,
            scope
        };
    }

    function requireControl(control) {

        if (
            !(control instanceof HTMLInputElement) ||
            control.type !== "checkbox" ||
            !control.isConnected ||
            control.disabled ||
            control.getClientRects().length === 0
        ) {
            throw new Error("Invalid task control");
        }
    }

    function assertTransaction(token,expected) {

        G.assertCurrent(token);

        if (!routeAllowed()) {
            throw new Error("Route not allowed");
        }

        if (document.visibilityState !== "visible") {
            throw new Error("Page not visible");
        }

        const current = getCurrent();

        if (!sameScope(current.scope,expected)) {
            throw new Error("Transaction scope changed");
        }

        stats.GuardChecksInsideLock++;

        return current;
    }

    function persist(
        context,
        record,
        key,
        previousRaw,
        next
    ) {
        C.validateProgress(context,record,next);

        if (
            key !== C.makeKey(context,record.planId)
        ) {
            throw new Error("Invalid storage namespace");
        }

        if (localStorage.getItem(key) !== previousRaw) {
            throw new Error("Progress changed concurrently");
        }

        const encoded = JSON.stringify(next);

        let written = false;

        try {

            localStorage.setItem(key,encoded);
            written = true;

            const actual = localStorage.getItem(key);

            if (actual !== encoded) {
                throw new Error("Write verification failed");
            }

            const verified = JSON.parse(actual);

            C.validateProgress(
                context,
                record,
                verified
            );

            return clone(verified);

        } catch (error) {

            // Roll back only our own verified value.
            // Never overwrite a different concurrent value.

            if (
                written &&
                localStorage.getItem(key) === encoded
            ) {

                if (previousRaw === null) {
                    localStorage.removeItem(key);
                } else {
                    localStorage.setItem(
                        key,
                        previousRaw
                    );
                }

                if (
                    localStorage.getItem(key) !== previousRaw
                ) {
                    throw new Error("Progress rollback failed");
                }

                stats.Rollbacks++;
            }

            throw error;
        }
    }

    async function commit(
        control,
        binding,
        completed,
        token,
        expected,
        lockName
    ) {

        stats.Requested++;

        return navigator.locks.request(
            lockName,
            {mode:"exclusive"},
            () => {

                stats.Acquired++;
                stats.Active++;

                try {

                    if (
                        bindings.get(control) !== binding ||
                        !control.isConnected
                    ) {
                        throw new Error("Task control removed");
                    }

                    const current =
                        assertTransaction(token,expected);

                    const {context,record,scope} = current;

                    const key = scope.StorageKey;

                    const previousRaw =
                        localStorage.getItem(key);

                    const progress = previousRaw === null
                        ? C.createProgress(context,record)
                        : JSON.parse(previousRaw);

                    C.validateProgress(
                        context,
                        record,
                        progress
                    );

                    const next = T.applyCompletion(
                        context,
                        record,
                        progress,
                        binding.taskUid,
                        completed
                    );

                    assertTransaction(token,expected);

                    if (!next.changed) {

                        stats.Unchanged++;

                        return {
                            changed:false,
                            completed,
                            record:clone(progress)
                        };
                    }

                    const saved = persist(
                        context,
                        record,
                        key,
                        previousRaw,
                        next.record
                    );

                    stats.Changed++;

                    return {
                        changed:true,
                        completed,
                        record:saved
                    };

                } finally {
                    stats.Active--;
                }
            }
        );
    }

    function refresh(control) {

        const binding = bindings.get(control);

        if (!binding) {
            return false;
        }

        const current = getCurrent();

        if (!sameScope(
            current.scope,
            binding.scope
        )) {
            throw new Error("Stale task control");
        }

        const progress = P.getProgress();

        control.checked =
            progress.completedTasks.some(
                item => item.taskUid === binding.taskUid
            );

        return control.checked;
    }

    async function handleChange(event) {

        const control = event.currentTarget;
        const binding = bindings.get(control);

        if (!binding) {
            return;
        }

        if (
            !event.isTrusted ||
            consumedEvents.has(event)
        ) {

            stats.SyntheticRejected++;

            try {
                refresh(control);
            } catch {}

            return;
        }

        consumedEvents.add(event);

        if (binding.busy) {
            return;
        }

        let result = null;
        let error = null;

        try {

            requireControl(control);

            if (!routeAllowed() || !lockSupported()) {
                throw new Error("Progress writing unavailable");
            }

            if (document.visibilityState !== "visible") {
                throw new Error("Page not visible");
            }

            const current = getCurrent();

            if (!sameScope(
                current.scope,
                binding.scope
            )) {
                throw new Error("Stale task control");
            }

            const token = G.capture();
            const completed = control.checked;

            // Share the existing roadmap write lock.
            // This serializes roadmap replacement and
            // progress writes for the same student/major.

            const lockName =
                "edupath_v25_roadmap_write:" +
                I.makeKey("current",current.context);

            binding.busy = true;
            control.disabled = true;

            result = await commit(
                control,
                binding,
                completed,
                token,
                current.scope,
                lockName
            );

        } catch (err) {

            stats.Rejected++;
            error = err;

        } finally {

            binding.busy = false;

            if (
                bindings.get(control) === binding &&
                control.isConnected
            ) {

                try {
                    refresh(control);
                    control.disabled = false;
                } catch {
                    control.disabled = true;
                }
            }
        }

        if (result?.changed) {

            window.dispatchEvent(
                new CustomEvent(
                    "edupath:v25:progress-updated",
                    {
                        detail:{
                            planId:binding.scope.PlanId,
                            taskUid:binding.taskUid,
                            completed:result.completed
                        }
                    }
                )
            );
        }

        if (typeof binding.onResult === "function") {

            try {
                binding.onResult({
                    success:!error,
                    changed:!!result?.changed,
                    completed:result?.completed ?? null,
                    error:error ? error.message : null
                });
            } catch (callbackError) {
                console.error(
                    "Progress UI callback failed",
                    callbackError
                );
            }
        }
    }

    function unbindCheckbox(control) {

        const binding = bindings.get(control);

        if (!binding) {
            return false;
        }

        control.removeEventListener(
            "change",
            handleChange
        );

        bindings.delete(control);

        stats.BoundControls--;

        return true;
    }

    function bindCheckbox(
        control,
        taskUid,
        onResult = null
    ) {

        requireControl(control);

        if (!routeAllowed() || !lockSupported()) {
            throw new Error("Task route unavailable");
        }

        const current = getCurrent();

        if (!C.getTasks(
            current.context,
            current.record
        ).some(task => task.task_uid === taskUid)) {
            throw new Error("Unknown task UID");
        }

        unbindCheckbox(control);

        const binding = {
            taskUid,
            scope:clone(current.scope),
            onResult,
            busy:false
        };

        bindings.set(control,binding);

        try {
            refresh(control);

            control.addEventListener(
                "change",
                handleChange
            );

            stats.BoundControls++;

        } catch (error) {
            bindings.delete(control);
            throw error;
        }

        return () => unbindCheckbox(control);
    }

    function getStatus() {

        return {
            Version:VERSION,
            Ready:true,

            SupportedMajors:
                C.getStatus().SupportedMajors,

            TrustedEventRequired:true,
            ScopeGuardIntegrated:true,
            GuardInsideLock:true,
            SharedRoadmapLock:true,

            WebLocksSupported:lockSupported(),

            StorageBackend:"LOCAL_STORAGE",
            ProductionWriteEnabled:lockSupported(),

            PublicSaveAvailable:false,
            PublicSetCompletedAvailable:false,

            Idempotent:true,
            RollbackProtection:true,
            AutoSave:false,

            ProgressUIInstalled:false,
            LegacyModified:false,

            ...clone(stats)
        };
    }

    window.EduPathProgressWriterV25 =
        Object.freeze({
            version:VERSION,
            bindCheckbox,
            unbindCheckbox,
            refresh,
            getStatus
        });

})();