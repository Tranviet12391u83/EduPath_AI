(function () {
    "use strict";

    const VERSION = "25.02.H.5.C2";

    const P = window.EduPathProgressStoreV25;
    const C = window.EduPathProgressContractV25;
    const I = window.EduPathAccountIsolationV25;
    const S = window.EduPathRoadmapStoreV25;

    if (!P || !C || !I || !S) {
        throw new Error("Task engine dependencies missing");
    }

    const clone = value => structuredClone(value);

    const equal = (a, b) =>
        JSON.stringify(a) === JSON.stringify(b);

    function lockSupported() {
        return typeof navigator.locks?.request === "function";
    }

    function requireTask(ctx, record, taskUid) {
        if (typeof taskUid !== "string" || !taskUid) {
            throw new Error("Invalid task UID");
        }

        const task = C.getTasks(ctx, record).find(
            item => item.task_uid === taskUid
        );

        if (!task) {
            throw new Error("Unknown task");
        }

        return task;
    }

    function applyCompletion(
        ctx,
        record,
        progress,
        taskUid,
        completed
    ) {
        if (typeof completed !== "boolean") {
            throw new Error("Invalid completion value");
        }

        requireTask(ctx, record, taskUid);

        C.validateProgress(ctx, record, progress);

        const next = clone(progress);

        const exists = next.completedTasks.some(
            item => item.taskUid === taskUid
        );

        if (exists === completed) {
            return {
                changed: false,
                completed,
                record: next
            };
        }

        const now = new Date(
            Math.max(
                Date.now(),
                Date.parse(next.updatedAt) + 1
            )
        ).toISOString();

        next.updatedAt = now;

        if (completed) {
            next.completedTasks.push({
                taskUid,
                completedAt: now
            });
        } else {
            next.completedTasks =
                next.completedTasks.filter(
                    item => item.taskUid !== taskUid
                );
        }

        C.validateProgress(ctx, record, next);

        return {
            changed: true,
            completed,
            record: next
        };
    }

    function createMemoryEngine(
        initialContext,
        initialRecord
    ) {
        let active = clone(initialContext);
        let roadmap = clone(initialRecord);
        let revision = 0;

        const M = P.createMemoryStore(
            active,
            roadmap
        );

        const namespace =
            "edupath_test_h5c2:" +
            crypto.randomUUID() + ":";

        const stats = {
            Requested: 0,
            Acquired: 0,
            Active: 0,
            Changed: 0,
            Unchanged: 0,
            Rejected: 0
        };

        function capture() {
            if (
                !I.validContext(active) ||
                !I.ownsRecord(active, roadmap)
            ) {
                throw new Error("Invalid active scope");
            }

            const key = C.makeKey(
                active,
                roadmap.planId
            );

            if (!key) {
                throw new Error("Invalid progress key");
            }

            return {
                ctx: clone(active),
                record: clone(roadmap),
                revision,
                key
            };
        }

        function assertScope(expected) {
            const latest = capture();

            if (
                latest.revision !== expected.revision ||
                latest.key !== expected.key ||
                !equal(latest.ctx, expected.ctx) ||
                !equal(latest.record, expected.record)
            ) {
                throw new Error("Active scope changed");
            }
        }

        async function setCompleted(
            taskUid,
            completed
        ) {
            try {
                if (!lockSupported()) {
                    throw new Error("Web Locks unavailable");
                }

                if (typeof completed !== "boolean") {
                    throw new Error("Invalid completion value");
                }

                const expected = capture();

                requireTask(
                    expected.ctx,
                    expected.record,
                    taskUid
                );

                stats.Requested++;

                return await navigator.locks.request(
                    namespace + expected.key,
                    {mode: "exclusive"},
                    async () => {
                        stats.Acquired++;
                        stats.Active++;

                        try {
                            assertScope(expected);

                            const result = applyCompletion(
                                expected.ctx,
                                expected.record,
                                M.getProgress(),
                                taskUid,
                                completed
                            );

                            if (!result.changed) {
                                stats.Unchanged++;

                                return clone(result);
                            }

                            assertScope(expected);

                            const saved = M.save(
                                result.record
                            );

                            if (saved.changed) {
                                stats.Changed++;
                            }

                            return {
                                ...saved,
                                completed
                            };

                        } finally {
                            stats.Active--;
                        }
                    }
                );

            } catch (error) {
                stats.Rejected++;
                throw error;
            }
        }

        function isCompleted(taskUid) {
            const scope = capture();

            requireTask(
                scope.ctx,
                scope.record,
                taskUid
            );

            return M.getProgress().completedTasks.some(
                item => item.taskUid === taskUid
            );
        }

        function setContext(ctx, record) {
            revision++;

            active = clone(ctx);
            roadmap = clone(record);

            M.setContext(active, roadmap);
        }

        async function holdLock(operation) {
            if (!lockSupported()) {
                throw new Error("Web Locks unavailable");
            }

            const expected = capture();

            return navigator.locks.request(
                namespace + expected.key,
                {mode: "exclusive"},
                operation
            );
        }

        return Object.freeze({
            setCompleted,
            isCompleted,
            setContext,
            holdLock,

            load: M.load,
            getProgress: M.getProgress,
            calculate: M.calculate,

            snapshot: M.snapshot,
            count: M.count,

            failNextWrite: M.failNextWrite,
            getWriteCount: M.getWriteCount,

            getStats: () => clone(stats)
        });
    }

    function isCompleted(taskUid) {
        const ctx = I.currentContext();
        const record = S.load();

        if (!I.validContext(ctx) || !record) {
            throw new Error("Saved roadmap required");
        }

        requireTask(ctx, record, taskUid);

        const progress = P.getProgress();

        C.validateProgress(ctx, record, progress);

        return progress.completedTasks.some(
            item => item.taskUid === taskUid
        );
    }

    async function writeDisabled() {
        throw new Error(
            "Production task completion disabled"
        );
    }

    function getStatus() {
        return {
            Version: VERSION,
            Ready: true,
            SupportedMajors: C.getStatus().SupportedMajors,
            WebLocksSupported: lockSupported(),
            LockStrategy: "EXCLUSIVE",
            Idempotent: true,
            RevisionProtectedMemoryEngine: true,
            MemoryEngineAvailable: true,
            ProductionReadOnly: true,
            WriteEnabled: false,
            AutoSave: false,
            ProgressConnected: false,
            LegacyModified: false
        };
    }

    window.EduPathTaskCompletionV25 = Object.freeze({
        version: VERSION,
        applyCompletion,
        createMemoryEngine,
        isCompleted,
        setCompleted: writeDisabled,
        getStatus
    });

})();