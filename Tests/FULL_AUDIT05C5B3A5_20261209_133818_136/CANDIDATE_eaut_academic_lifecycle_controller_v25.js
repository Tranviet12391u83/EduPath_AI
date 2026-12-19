/* EDUPATH_ACADEMIC_CENTRAL_LIFECYCLE_V25 */
/* SANDBOX ONLY - 05.C.5.B.2.D.2.B.2 */

(() => {
    "use strict";

    if (location.origin !== "http://127.0.0.1:5520") {
        return;
    }

    if (window.EduPathAcademicLifecycleControllerV25) {
        return;
    }

    const manager = window.EduPathStudentProfile;
    const catalog = window.EduPathProfileCatalogV25;

    const formAPI =
        window.EduPathAcademicFormLifecycleV25;

    const extensionAPI =
        window.EduPathAcademicExtensionLifecycleV25;

    const storageAPI =
        window.EduPathAcademicStorageLifecycleV25;

    const restoreAPI =
        window.EduPathAcademicRestoreLifecycleV25;

    if (
        !manager || !catalog ||
        !formAPI || !extensionAPI ||
        !storageAPI || !restoreAPI
    ) {
        throw new Error("Lifecycle dependencies missing");
    }

    const VERSION = "25.02.AUDIT05C5B3A5";

    let currentScope = null;
    let currentForm = null;
    let running = false;
    let scheduled = false;
    let started = false;

    let reconcileCount = 0;
    let remountCount = 0;
    let skippedCount = 0;
    let errorCount = 0;
    let discardedDraftCount = 0;

    let baselineValues = null;

    // EDUPATH_ACADEMIC_DRAFT_STATE_V25

    let draftBaselineV1 = null;
    let draftBaselineV2 = null;

    // EDUPATH_ACADEMIC_SAVE_SYNC_V25
    let v1SaveSyncCount = 0;
    let v2SaveSyncCount = 0;
    let rejectedSaveSyncCount = 0;

    // EDUPATH_ACADEMIC_TRANSITION_GUARD_V25

    let transitionCheckCount = 0;
    let transitionPromptCount = 0;
    let transitionApprovedCount = 0;
    let transitionCancelledCount = 0;
    let transitionCleanCount = 0;
    let transitionBlockedCount = 0;
    let transitionChecking = false;

    // EDUPATH_ACADEMIC_BEFOREUNLOAD_V25

    let beforeUnloadInstalled = false;
    let beforeUnloadCheckCount = 0;
    let beforeUnloadBlockedCount = 0;
    let beforeUnloadAllowedCount = 0;
    let beforeUnloadErrorCount = 0;
    let lastBeforeUnloadDecision = "NOT_CHECKED";
    let lastTransitionDecision = "NOT_CHECKED";

    const SHARED_FIELDS = Object.freeze([
        "semester",
        "gpa",
        "credits"
    ]);

    const V2_FIELDS = Object.freeze([
        "academic_year",
        "credits_expected",
        "failed_courses",
        "academic_warning",
        "study_hours_per_week",
        "attendance_rate",
        "data_source",
        "consent_status"
    ]);
    let lastReason = "NOT_STARTED";

    function readScope() {
        const profile = manager.load();

        if (!profile) return null;

        const active = sessionStorage.getItem(
            "edupath_active_student_v1"
        );

        const major = catalog.getMajor(profile.major);

        if (
            !/^980000\d{2}$/.test(profile.studentId) ||
            profile.studentId !== active ||
            !major ||
            major.id !== profile.major ||
            major.active !== true ||
            major.profileSupported !== true
        ) {
            return null;
        }

        return {
            studentId: profile.studentId,
            major: profile.major,
            key: JSON.stringify([
                profile.studentId,
                profile.major
            ])
        };
    }

    function values(form) {
        if (!form) return null;

        return JSON.stringify(
            Array.from(form.elements)
                .filter(el => el.name)
                .map(el => [el.name, el.value])
        );
    }

    function draftSnapshot(form, group) {

        if (!form) return null;

        const fields = Array.from(form.elements)
            .filter(el => {

                if (!el.name) return false;

                if (SHARED_FIELDS.includes(el.name)) {
                    return true;
                }

                if (group === "V1") {
                    return el.name.startsWith("skill_");
                }

                if (group === "V2") {
                    return V2_FIELDS.includes(el.name);
                }

                return false;
            });

        return JSON.stringify(
            fields.map(el => [
                el.name,
                String(el.value)
            ]).sort((a, b) =>
                a[0].localeCompare(b[0])
            )
        );
    }

    function captureDraftBaseline(form) {

        draftBaselineV1 = draftSnapshot(form, "V1");
        draftBaselineV2 = draftSnapshot(form, "V2");
    }

    function resetDraftBaseline() {

        draftBaselineV1 = null;
        draftBaselineV2 = null;
    }

    function onAcademicSaveSuccess(event) {

        try {
            const detail = event?.detail;
            const scope = readScope();

            const valid = !!(
                started &&
                scope &&
                currentScope &&
                scope.key === currentScope.key &&
                healthy(currentScope) &&
                detail &&
                ["V1", "V2"].includes(detail.group) &&
                detail.form === currentForm &&
                detail.studentId === scope.studentId &&
                detail.major === scope.major &&
                currentForm?.isConnected &&
                draftBaselineV1 !== null &&
                draftBaselineV2 !== null
            );

            if (!valid) {
                rejectedSaveSyncCount++;
                return;
            }

            const expectedKey =
                (
                    detail.group === "V1"
                        ? "edupath_academic_form_v1_"
                        : "edupath_academic_v2_"
                ) +
                encodeURIComponent(scope.studentId) +
                "_" + scope.major;

            if (detail.key !== expectedKey) {
                rejectedSaveSyncCount++;
                return;
            }

            const raw = localStorage.getItem(expectedKey);

            if (!raw) {
                rejectedSaveSyncCount++;
                return;
            }

            const saved = JSON.parse(raw);

            const read = name =>
                currentForm.elements.namedItem(name)
                    ?.value ?? "";

            const sharedMatch =
                read("semester") !== "" &&
                read("gpa") !== "" &&
                read("credits") !== "" &&
                saved.major === scope.major &&
                Number(read("semester")) === saved.semester;

            let matched = false;

            if (detail.group === "V1") {

                const skills = Array.from(
                    currentForm.elements
                ).filter(el =>
                    el.name?.startsWith("skill_")
                );

                matched =
                    sharedMatch &&
                    saved.version === 1 &&
                    saved.studentId === scope.studentId &&
                    Number(read("gpa")) === saved.gpa &&
                    Number(read("credits")) === saved.credits &&
                    skills.length > 0 &&
                    skills.every(el =>
                        el.value !== "" &&
                        Number(el.value) ===
                            saved.skills?.[
                                el.name.slice(6)
                            ]
                    );

            } else {

                const numericFields = [
                    "credits_expected",
                    "failed_courses",
                    "study_hours_per_week",
                    "attendance_rate"
                ];

                const textFields = [
                    "academic_year",
                    "academic_warning",
                    "data_source",
                    "consent_status"
                ];

                matched =
                    sharedMatch &&
                    saved.student_id === scope.studentId &&
                    Number(read("gpa")) === saved.gpa_4 &&
                    Number(read("credits")) ===
                        saved.credits_earned &&
                    numericFields.every(name =>
                        read(name).trim() !== "" &&
                        Number(read(name)) === saved[name]
                    ) &&
                    textFields.every(name =>
                        read(name).trim() === saved[name]
                    );
            }

            if (!matched) {
                rejectedSaveSyncCount++;
                return;
            }

            if (detail.group === "V1") {

                draftBaselineV1 =
                    draftSnapshot(currentForm, "V1");

                v1SaveSyncCount++;

            } else {

                draftBaselineV2 =
                    draftSnapshot(currentForm, "V2");

                v2SaveSyncCount++;
            }

            // Do not mark the other group as saved.
            if (!getDraftState().dirty) {
                baselineValues = values(currentForm);
            }

        } catch (error) {

            rejectedSaveSyncCount++;

            console.warn(
                "[Academic Lifecycle] Save sync rejected",
                error
            );
        }
    }

    function onAcademicBeforeUnload(event) {

        beforeUnloadCheckCount++;

        try {

            if (!started) {
                beforeUnloadAllowedCount++;
                lastBeforeUnloadDecision = "NOT_STARTED";
                return;
            }

            const state = getDraftState();

            // Check the mounted form directly as a fallback
            // if the active profile scope is unavailable.

            const mountedDirty = !!(
                currentForm &&
                currentForm.isConnected &&
                (
                    (
                        draftBaselineV1 !== null &&
                        draftSnapshot(currentForm, "V1") !==
                            draftBaselineV1
                    ) ||
                    (
                        draftBaselineV2 !== null &&
                        draftSnapshot(currentForm, "V2") !==
                            draftBaselineV2
                    )
                )
            );

            if (state.dirty || mountedDirty) {

                beforeUnloadBlockedCount++;
                lastBeforeUnloadDecision = "DIRTY";

                event.preventDefault();
                event.returnValue = "";

                return;
            }

            beforeUnloadAllowedCount++;
            lastBeforeUnloadDecision = "CLEAN";

        } catch (error) {

            beforeUnloadErrorCount++;
            lastBeforeUnloadDecision = "ERROR";

            // Fail closed if a mounted form cannot be checked.

            if (currentForm?.isConnected) {

                beforeUnloadBlockedCount++;

                event.preventDefault();
                event.returnValue = "";
            } else {

                beforeUnloadAllowedCount++;
            }
        }
    }

    function installBeforeUnloadProtection() {

        if (beforeUnloadInstalled) {
            return true;
        }

        window.addEventListener(
            "beforeunload",
            onAcademicBeforeUnload
        );

        beforeUnloadInstalled = true;

        return true;
    }

    function getBeforeUnloadStatus() {

        return Object.freeze({
            enabled: true,
            installed: beforeUnloadInstalled,
            beforeUnloadCheckCount,
            beforeUnloadBlockedCount,
            beforeUnloadAllowedCount,
            beforeUnloadErrorCount,
            lastBeforeUnloadDecision,
            automaticSave: false,
            automaticStorageWrites: false
        });
    }

    function confirmTransition(reason) {

        transitionCheckCount++;

        if (
            !["MAJOR_UPDATED", "ACCOUNT_CHANGED", "LOGOUT"]
                .includes(reason)
        ) {
            transitionBlockedCount++;
            lastTransitionDecision = "INVALID_REASON";
            return false;
        }

        if (transitionChecking || running) {
            transitionBlockedCount++;
            lastTransitionDecision = "BUSY";
            return false;
        }

        transitionChecking = true;

        try {

            if (!started) {

                // Do not adopt an edited form as a clean baseline.
                transitionBlockedCount++;
                lastTransitionDecision = "NOT_STARTED";
                return false;
            }

            const state = getDraftState();

            if (
                !state.available ||
                !healthy(currentScope)
            ) {
                transitionBlockedCount++;
                lastTransitionDecision = "STATE_UNAVAILABLE";
                return false;
            }

            if (!state.dirty) {

                transitionCleanCount++;
                lastTransitionDecision = "CLEAN";

                return true;
            }

            transitionPromptCount++;

            const message =
                "B\u1EA1n c\u00F3 d\u1EEF li\u1EC7u h\u1ECDc thu\u1EADt ch\u01B0a l\u01B0u.\n\n" +
                "N\u1EBFu ti\u1EBFp t\u1EE5c, nh\u1EEFng thay \u0111\u1ED5i ch\u01B0a l\u01B0u s\u1EBD b\u1ECB m\u1EA5t.\n\n" +
                "B\u1EA1n c\u00F3 mu\u1ED1n ti\u1EBFp t\u1EE5c kh\u00F4ng?";

            const accepted =
                window.confirm(message) === true;

            if (!accepted) {

                transitionCancelledCount++;
                lastTransitionDecision = "CANCELLED";

                return false;
            }

            transitionApprovedCount++;
            lastTransitionDecision = "APPROVED";

            return true;

        } catch (error) {

            transitionBlockedCount++;
            lastTransitionDecision = "GUARD_ERROR";

            console.warn(
                "[Academic Lifecycle] Transition blocked",
                error
            );

            return false;

        } finally {

            transitionChecking = false;
        }
    }

    function getTransitionGuardStatus() {

        return Object.freeze({
            enabled: true,
            transitionCheckCount,
            transitionPromptCount,
            transitionApprovedCount,
            transitionCancelledCount,
            transitionCleanCount,
            transitionBlockedCount,
            lastTransitionDecision,
            automaticStorageWrites: false,
            automaticSave: false
        });
    }

    function getDraftState() {

        const scope = readScope();

        const available = !!(
            started &&
            scope &&
            currentScope &&
            scope.key === currentScope.key &&
            currentForm &&
            currentForm.isConnected &&
            document.getElementById(
                "epStudentAcademicDataForm"
            ) === currentForm &&
            draftBaselineV1 !== null &&
            draftBaselineV2 !== null
        );

        const v1Dirty = available &&
            draftSnapshot(currentForm, "V1")
                !== draftBaselineV1;

        const v2Dirty = available &&
            draftSnapshot(currentForm, "V2")
                !== draftBaselineV2;

        return Object.freeze({
            version: "25.02.AUDIT05C5B3A5",
            available,
            major: available ? currentScope.major : null,
            v1Dirty,
            v2Dirty,
            dirty: v1Dirty || v2Dirty,
            trackingMode: "INDEPENDENT_BASELINES",
            saveSynchronizationEnabled: true,
            v1SaveSyncCount,
            v2SaveSyncCount,
            rejectedSaveSyncCount,
            transitionGuardEnabled: true,
            beforeUnloadProtectionEnabled: true,
            automaticStorageWrites: false
        });
    }

    function healthy(scope) {
        if (!scope || !currentForm) return false;

        const storage = storageAPI.getStatus();
        const restore = restoreAPI.getStatus();

        return (
            currentForm.isConnected &&
            document.getElementById(
                "epStudentAcademicDataForm"
            ) === currentForm &&

            document.querySelectorAll(
                "#epStudentAcademicForm"
            ).length === 1 &&

            document.querySelectorAll(
                "#epStudentAcademicDataForm"
            ).length === 1 &&

            document.querySelectorAll(
                "#epAcademicV2Fields"
            ).length === 1 &&

            document.querySelectorAll(
                "#epAcademicV2Save"
            ).length === 1 &&

            window.EduPathStudentAcademicForm?.major
                === scope.major &&

            storage.initialized &&
            storage.currentFormMatched &&
            !storage.observerActive &&
            !storage.timerActive &&

            restore.initialized &&
            restore.currentFormMatched &&
            !restore.observerActive &&
            !restore.timerActive
        );
    }

    function clearAcademicPanel() {
        restoreAPI.unmount();
        storageAPI.unmount();

        document.querySelectorAll(
            "#epStudentAcademicForm"
        ).forEach(panel => panel.remove());

        currentForm = null;
        currentScope = null;
        baselineValues = null;
        resetDraftBaseline();
    }

    function reconcile(reason = "MANUAL") {
        if (running) return false;

        running = true;
        reconcileCount++;

        try {
            const next = readScope();

            if (
                next &&
                currentScope?.key === next.key &&
                healthy(next)
            ) {
                skippedCount++;
                lastReason = "SAME_SCOPE";
                return true;
            }

            // Never silently replace a damaged form
            // within the same account and major.
            if (
                next &&
                currentScope?.key === next.key &&
                currentForm?.isConnected
            ) {
                lastReason = "SAME_SCOPE_REPAIR_REQUIRED";
                return false;
            }

            // Drafts are never transferred between scopes.
            if (
                currentForm &&
                (
                    (
                        draftBaselineV1 !== null &&
                        draftSnapshot(currentForm, "V1") !==
                            draftBaselineV1
                    ) ||
                    (
                        draftBaselineV2 !== null &&
                        draftSnapshot(currentForm, "V2") !==
                            draftBaselineV2
                    )
                )
            ) {
                discardedDraftCount++;
            }

            clearAcademicPanel();

            formAPI.mount();

            if (!next) {
                lastReason = "NO_ACTIVE_PROFILE";

                return !document.getElementById(
                    "epStudentAcademicDataForm"
                );
            }

            extensionAPI.mount();

            if (!storageAPI.mount()) {
                throw new Error("Storage mount failed");
            }

            if (!restoreAPI.mount()) {
                throw new Error("Restore mount failed");
            }

            currentForm = document.getElementById(
                "epStudentAcademicDataForm"
            );

            if (!healthy(next)) {
                throw new Error("Academic health check failed");
            }

            if (readScope()?.key !== next.key) {
                throw new Error("Scope changed during mount");
            }

            currentScope = next;
            baselineValues = values(currentForm);
            captureDraftBaseline(currentForm);

            remountCount++;
            lastReason = reason;

            return true;

        } catch (error) {
            errorCount++;

            lastReason = "ERROR";

            clearAcademicPanel();

            console.error(
                "[Academic Lifecycle]",
                error
            );

            return false;

        } finally {
            running = false;
        }
    }

    function schedule() {
        if (scheduled) return;

        scheduled = true;

        queueMicrotask(() => {
            scheduled = false;
            reconcile("PROFILE_EVENT");
        });
    }

    function start() {
        if (started) return true;

        started = true;

        installBeforeUnloadProtection();

        window.addEventListener(
            "edupath:v25:academic-save-success",
            onAcademicSaveSuccess
        );

        currentScope = readScope();

        currentForm = document.getElementById(
            "epStudentAcademicDataForm"
        );

        window.addEventListener(
            "edupath:v25:profile-changed",
            schedule
        );

        window.addEventListener(
            "hashchange",
            schedule
        );

        window.addEventListener(
            "pageshow",
            schedule
        );

        if (healthy(currentScope)) {
            baselineValues = values(currentForm);
            captureDraftBaseline(currentForm);
            lastReason = "INITIAL_FORM_ADOPTED";
            return true;
        }

        currentScope = null;

        return reconcile("INITIAL_MOUNT");
    }

    window.EduPathAcademicLifecycleControllerV25 =
        Object.freeze({

            version: VERSION,

            start,
            reconcile,
            getDraftState,
            confirmTransition,
            getTransitionGuardStatus,
            getBeforeUnloadStatus,

            getStatus() {
                return {
                    version: VERSION,
                    started,
                    sandboxOnly: true,
                    major: currentScope?.major || null,
                    scopeAvailable: !!currentScope,
                    healthy: healthy(currentScope),
                    reconcileCount,
                    remountCount,
                    skippedCount,
                    errorCount,
                    discardedDraftCount,
                    draftState: getDraftState(),
                    transitionGuard: getTransitionGuardStatus(),
                    beforeUnload: getBeforeUnloadStatus(),
                    lastReason,
                    automaticStorageWrites: false
                };
            }
        });

    // Explicit activation after original modules finish.
    // No automatic startup during installation.
})();