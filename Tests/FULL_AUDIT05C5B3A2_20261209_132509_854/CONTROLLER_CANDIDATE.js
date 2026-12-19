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

    const VERSION = "25.02.AUDIT05C5B3A2";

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
            version: "25.02.AUDIT05C5B3A2",
            available,
            major: available ? currentScope.major : null,
            v1Dirty,
            v2Dirty,
            dirty: v1Dirty || v2Dirty,
            trackingMode: "INDEPENDENT_BASELINES",
            saveSynchronizationEnabled: false,
            transitionGuardEnabled: false,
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
                baselineValues !== null &&
                values(currentForm) !== baselineValues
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
                    lastReason,
                    automaticStorageWrites: false
                };
            }
        });

    // Explicit activation after original modules finish.
    // No automatic startup during installation.
})();