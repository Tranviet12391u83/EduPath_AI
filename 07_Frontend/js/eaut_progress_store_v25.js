(function () {
    "use strict";

    const VERSION = "25.02.H.5.B";

    const C = window.EduPathProgressContractV25;
    const I = window.EduPathAccountIsolationV25;
    const S = window.EduPathRoadmapStoreV25;

    if (!C || !I || !S) {
        throw new Error("Progress dependencies missing");
    }

    const clone = value => structuredClone(value);

    function canonical(value) {
        if (Array.isArray(value)) {
            return value.map(canonical);
        }

        if (value && typeof value === "object") {
            return Object.fromEntries(
                Object.keys(value).sort().map(
                    key => [key, canonical(value[key])]
                )
            );
        }

        return value;
    }

    const equal = (a, b) =>
        JSON.stringify(canonical(a)) ===
        JSON.stringify(canonical(b));

    function sameContext(a, b) {
        return I.validContext(a) &&
            I.validContext(b) &&
            a.studentId === b.studentId &&
            a.majorId === b.majorId;
    }

    function createStore(
        storage,
        contextProvider,
        roadmapProvider
    ) {
        function requireContext(expected) {
            const active = contextProvider();

            if (!sameContext(active, expected)) {
                throw new Error("Account context changed");
            }

            return clone(active);
        }

        function resolve() {
            const ctx = requireContext(contextProvider());
            const record = roadmapProvider();

            if (!record || !I.ownsRecord(ctx, record)) {
                throw new Error("Saved roadmap required");
            }

            C.getTasks(ctx, record);

            const key = C.makeKey(ctx, record.planId);

            if (!key) {
                throw new Error("Invalid progress key");
            }

            return {
                ctx,
                record: clone(record),
                key
            };
        }

        function assertCurrent(expected) {
            const latest = resolve();

            if (
                !sameContext(latest.ctx, expected.ctx) ||
                latest.key !== expected.key ||
                !equal(latest.record, expected.record)
            ) {
                throw new Error("Active roadmap changed");
            }

            return latest;
        }

        function read(scope) {
            assertCurrent(scope);

            const raw = storage.getItem(scope.key);

            if (raw === null) {
                return null;
            }

            let progress;

            try {
                progress = JSON.parse(raw);
            } catch {
                throw new Error("Corrupt progress JSON");
            }

            C.validateProgress(
                scope.ctx,
                scope.record,
                progress
            );

            assertCurrent(scope);

            return clone(progress);
        }

        function load() {
            return read(resolve());
        }

        function getProgress() {
            const scope = resolve();
            const existing = read(scope);

            return existing || C.createProgress(
                scope.ctx,
                scope.record
            );
        }

        function calculate() {
            const scope = resolve();

            const progress = read(scope) ||
                C.createProgress(
                    scope.ctx,
                    scope.record
                );

            return C.calculate(
                scope.ctx,
                scope.record,
                progress
            );
        }

        function save(progress) {
            const scope = resolve();
            const next = clone(progress);

            C.validateProgress(
                scope.ctx,
                scope.record,
                next
            );

            const previous = read(scope);

            if (previous && equal(previous, next)) {
                return {
                    changed: false,
                    record: clone(previous)
                };
            }

            if (previous) {
                if (next.createdAt !== previous.createdAt) {
                    throw new Error(
                        "Creation timestamp changed"
                    );
                }

                if (
                    Date.parse(next.updatedAt) <
                    Date.parse(previous.updatedAt)
                ) {
                    throw new Error("Stale progress timestamp");
                }
            }

            const original = storage.getItem(scope.key);
            const encoded = JSON.stringify(next);

            assertCurrent(scope);

            try {
                storage.setItem(scope.key, encoded);

                if (
                    storage.getItem(scope.key) !== encoded
                ) {
                    throw new Error("Write verification failed");
                }

                assertCurrent(scope);

                const verified = read(scope);

                if (!equal(verified, next)) {
                    throw new Error("Progress verification failed");
                }

                return {
                    changed: true,
                    record: clone(verified)
                };

            } catch (error) {
                try {
                    if (
                        storage.getItem(scope.key) !== original
                    ) {
                        if (original === null) {
                            storage.removeItem(scope.key);
                        } else {
                            storage.setItem(
                                scope.key,
                                original
                            );
                        }
                    }

                    if (
                        storage.getItem(scope.key) !== original
                    ) {
                        throw new Error("Rollback verification failed");
                    }

                } catch (rollbackError) {
                    throw new Error(
                        "Progress rollback failed: " +
                        rollbackError.message
                    );
                }

                throw error;
            }
        }

        return Object.freeze({
            load,
            getProgress,
            calculate,
            save
        });
    }

    function createMemoryStore(
        initialContext,
        initialRoadmap
    ) {
        const data = new Map();

        let active = clone(initialContext);
        let roadmap = clone(initialRoadmap);

        let failure = null;
        let writes = 0;

        const adapter = {
            getItem(key) {
                return data.has(key)
                    ? data.get(key)
                    : null;
            },

            setItem(key, value) {
                const mode = failure;
                failure = null;

                if (mode === "BEFORE_WRITE") {
                    throw new Error("Simulated write failure");
                }

                data.set(key, String(value));
                writes++;

                if (mode === "AFTER_WRITE") {
                    throw new Error(
                        "Simulated post-write failure"
                    );
                }
            },

            removeItem(key) {
                data.delete(key);
            }
        };

        const engine = createStore(
            adapter,
            () => clone(active),
            () => clone(roadmap)
        );

        return Object.freeze({
            ...engine,

            setContext(ctx, record) {
                active = clone(ctx);
                roadmap = clone(record);
            },

            failNextWrite(mode = "BEFORE_WRITE") {
                if (![
                    "BEFORE_WRITE",
                    "AFTER_WRITE"
                ].includes(mode)) {
                    throw new Error("Invalid failure mode");
                }

                failure = mode;
            },

            injectRawForTest(key, raw) {
                data.set(key, String(raw));
            },

            snapshot() {
                return clone(
                    Array.from(data.entries()).sort(
                        (a,b) => a[0].localeCompare(b[0])
                    )
                );
            },

            count() {
                return data.size;
            },

            getWriteCount() {
                return writes;
            }
        });
    }

    // Production adapter: read-only.

    const production = createStore(
        {
            getItem: key => localStorage.getItem(key),

            setItem() {
                throw new Error(
                    "Production progress writes disabled"
                );
            },

            removeItem() {
                throw new Error(
                    "Production progress writes disabled"
                );
            }
        },
        () => I.currentContext(),
        () => S.load()
    );

    function saveDisabled() {
        throw new Error(
            "Production progress writes disabled"
        );
    }

    function getStatus() {
        return {
            Version: VERSION,
            Ready: true,
            SupportedMajors: C.getStatus().SupportedMajors,
            StorageBackend: "LOCAL_STORAGE",
            MemoryStoreAvailable: true,
            OwnershipScoped: true,
            RoadmapScoped: true,
            WriteEnabled: false,
            ProductionReadOnly: true,
            AutoSave: false,
            ProgressConnected: false,
            LegacyModified: false
        };
    }

    window.EduPathProgressStoreV25 = Object.freeze({
        version: VERSION,
        load: production.load,
        getProgress: production.getProgress,
        calculate: production.calculate,
        save: saveDisabled,
        createMemoryStore,
        getStatus
    });

})();