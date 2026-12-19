/* EP2349_READY_WRAPPER */
(() => {
    "use strict";


    // EDUPATH_ACADEMIC_V2_RESTORE_20_MAJORS

    function validRestoreMajor(majorId) {

        const item =
            window.EduPathProfileCatalogV25
                ?.getMajor?.(majorId);

        return !!(
            item &&
            item.id === majorId &&
            item.active === true &&
            item.profileSupported === true
        );
    }

    function validRestoreScope(profile, form) {

        return !!(
            profile?.studentId &&
            validRestoreMajor(profile.major) &&
            profile.studentId ===
                sessionStorage.getItem(
                    "edupath_active_student_v1"
                ) &&
            form?.isConnected &&
            document.getElementById(
                "epStudentAcademicDataForm"
            ) === form &&
            window.EduPathStudentAcademicForm
                ?.major === profile.major
        );
    }

    window.EduPathAcademicV2RestoreContract =
        Object.freeze({

            version: "25.02.AUDIT05C4B",

            supportsMajor(majorId) {
                return validRestoreMajor(majorId);
            },

            getStatus() {

                const majors = (
                    window.EduPathProfileCatalogV25
                        ?.getMajors?.() || []
                ).filter(item =>
                    validRestoreMajor(item.id)
                );

                return {
                    version: "25.02.AUDIT05C4B",
                    totalMajors: majors.length,
                    accountScopeGuard: true,
                    readOnly: true,
                    storageSchemaChanged: false
                };
            }
        });

    let initialized = false;
    let observer = null;
    let timer = null;

    let mountedForm = null;
    let lifecycleEnabled = true;
    let lifecycleGeneration = 0;
    let mountCount = 0;
    let unmountCount = 0;

    function ready() {
        try {
            const form = document.getElementById(
                "epStudentAcademicDataForm"
            );

            const profile =
                window.EduPathStudentProfile?.load?.();

            const fields = [
                "academic_year",
                "credits_expected",
                "failed_courses",
                "academic_warning",
                "study_hours_per_week",
                "attendance_rate",
                "data_source",
                "consent_status"
            ];

            return !!(
                validRestoreScope(profile, form) &&
                document.getElementById("epAcademicV2Save") &&
                fields.every(
                    name => form.elements.namedItem(name)
                )
            );
        } catch {
            return false;
        }
    }

    function run() {
        if (
            !lifecycleEnabled ||
            initialized ||
            !ready()
        ) return;

        mountedForm = document.getElementById(
            "epStudentAcademicDataForm"
        );

        initialized = true;
        mountCount++;

        stopWaiting();

        try {

(() => {
    "use strict";

    const form = document.getElementById(
        "epStudentAcademicDataForm"
    );

    const manager = window.EduPathStudentProfile;
    const profile = manager?.load?.();

    if (!validRestoreScope(profile, form)) {
        console.warn("[EAUT V2] Restore dependencies missing");
        return;
    }

    const key =
        "edupath_academic_v2_" +
        encodeURIComponent(profile.studentId) +
        "_" + profile.major;

    let data;

    try {
        const raw = localStorage.getItem(key);

        if (!raw) {
            console.log("[EAUT V2] No saved record to restore");
            return;
        }

        data = JSON.parse(raw);
    } catch (error) {
        console.warn("[EAUT V2] Invalid saved data", error);
        return;
    }

    if (
        !data ||
        data.student_id !== profile.studentId ||
        data.major !== profile.major
    ) {
        console.warn("[EAUT V2] Profile mismatch");
        return;
    }

    const fields = [
        "academic_year",
        "credits_expected",
        "failed_courses",
        "academic_warning",
        "study_hours_per_week",
        "attendance_rate",
        "data_source",
        "consent_status"
    ];

    let restored = 0;

    for (const name of fields) {
        const element = form.elements.namedItem(name);

        if (
            element &&
            Object.prototype.hasOwnProperty.call(data, name) &&
            data[name] !== null &&
            data[name] !== undefined
        ) {
            element.value = String(data[name]);
            restored++;
        }
    }

    console.log(
        "[EAUT V2] Restored fields:",
        restored,
        "/",
        fields.length
    );
})();


            console.log("[EP2349] Deferred initialization completed");

        } catch (error) {
            console.error("[EP2349] Initialization failed", error);
        }
    }

    function start() {
        if (
            !lifecycleEnabled ||
            initialized ||
            observer !== null
        ) return;

        observer = new MutationObserver(run);

        observer.observe(document.body, {
            childList: true,
            subtree: true
        });

        timer = setInterval(run, 300);

        window.addEventListener("hashchange", run);

        run();
    }

    // EDUPATH_ACADEMIC_RESTORE_LIFECYCLE

    function stopWaiting() {

        observer?.disconnect();
        observer = null;

        if (timer !== null) {
            clearInterval(timer);
            timer = null;
        }

        window.removeEventListener("hashchange", run);

        document.removeEventListener(
            "DOMContentLoaded",
            start
        );
    }

    function unmount() {

        lifecycleEnabled = false;
        lifecycleGeneration++;

        stopWaiting();



        initialized = false;
        mountedForm = null;
        unmountCount++;

        return true;
    }

    function mount() {

        const currentForm = document.getElementById(
            "epStudentAcademicDataForm"
        );

        if (
            initialized &&
            mountedForm === currentForm &&
            currentForm?.isConnected &&
            lifecycleEnabled
        ) {
            return true;
        }

        unmount();

        lifecycleEnabled = true;

        // Explicit mounts are synchronous.
        // No new polling timer is started here.
        run();

        return initialized;
    }

    window.EduPathAcademicRestoreLifecycleV25 = Object.freeze({

        version: "25.02.AUDIT05C5B2C",

        mount,
        unmount,

        getStatus() {
            return {
                initialized,
                enabled: lifecycleEnabled,
                generation: lifecycleGeneration,
                mountCount,
                unmountCount,
                formConnected:
                    !!mountedForm?.isConnected,
                currentFormMatched:
                    !!mountedForm &&
                    mountedForm === document.getElementById(
                        "epStudentAcademicDataForm"
                    ),
                observerActive: observer !== null,
                timerActive: timer !== null
            };
        }
    });

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            start,
            { once: true }
        );
    } else {
        start();
    }
})();