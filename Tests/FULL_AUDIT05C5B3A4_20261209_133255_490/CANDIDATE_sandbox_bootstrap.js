(() => {
    "use strict";

    if (
        location.origin !==
        "http://127.0.0.1:5520"
    ) {
        throw new Error("Sandbox origin required");
    }

    const catalog =
        window.EduPathProfileCatalogV25;

    if (!catalog) {
        throw new Error("Catalog unavailable");
    }

    const allowedIds = /^980000\d{2}$/;

    const activeKey =
        "edupath_active_student_v1";

    let profile = null;

    function normalize(studentId, major) {

        if (!allowedIds.test(studentId)) {
            throw new Error("Synthetic ID required");
        }

        const record = catalog.getMajor(major);

        if (
            !record ||
            record.id !== major ||
            !record.active ||
            !record.profileSupported
        ) {
            throw new Error("Invalid major");
        }

        return Object.freeze({
            version: 1,
            studentId,
            major
        });
    }

    // EDUPATH_ACADEMIC_TRANSITION_GUARD_V25

    function allowProfileTransition(reason) {

        const controller =
            window.EduPathAcademicLifecycleControllerV25;

        if (
            typeof controller?.confirmTransition !==
                "function"
        ) {
            console.warn(
                "[Sandbox] Transition guard unavailable"
            );

            return false;
        }

        return controller.confirmTransition(reason) === true;
    }

    function transition(studentId, major) {

        const previous = profile;

        const next = normalize(
            studentId,
            major
        );

        if (
            previous?.studentId === next.studentId &&
            previous?.major === next.major
        ) {
            return false;
        }

        if (previous) {

            const reason =
                previous.studentId !== next.studentId
                    ? "ACCOUNT_CHANGED"
                    : "MAJOR_UPDATED";

            if (!allowProfileTransition(reason)) {
                return false;
            }
        }

        sessionStorage.setItem(
            activeKey,
            next.studentId
        );

        profile = next;

        window.dispatchEvent(
            new CustomEvent(
                "edupath:v25:profile-changed",
                {
                    detail: Object.freeze({
                        reason:
                            !previous
                                ? "CREATED"
                                : previous.studentId !==
                                  next.studentId
                                    ? "ACCOUNT_CHANGED"
                                    : "MAJOR_UPDATED",

                        previousMajor:
                            previous?.major || null,

                        major: next.major,

                        majorChanged:
                            previous?.major !==
                                next.major
                    })
                }
            )
        );

        return true;
    }

    function logout() {

        const previous = profile;

        if (
            previous &&
            !allowProfileTransition("LOGOUT")
        ) {
            return false;
        }

        profile = null;

        sessionStorage.removeItem(activeKey);

        window.dispatchEvent(
            new CustomEvent(
                "edupath:v25:profile-changed",
                {
                    detail: Object.freeze({
                        reason: "LOGOUT",
                        previousMajor:
                            previous?.major || null,
                        major: null,
                        majorChanged: !!previous
                    })
                }
            )
        );

        return true;
    }

    const params = new URLSearchParams(
        location.search
    );

    const initialId =
        params.get("student") || "98000001";

    const initialMajor =
        params.get("major") || "MECH";

    profile = normalize(
        initialId,
        initialMajor
    );

    sessionStorage.setItem(
        activeKey,
        profile.studentId
    );

    window.EduPathStudentProfile =
        Object.freeze({
            load() {
                return profile
                    ? { ...profile }
                    : null;
            },

            hasProfile() {
                return !!profile;
            },

            getMajor() {
                return profile?.major || null;
            }
        });

    window.EduPathLifecycleSandbox =
        Object.freeze({
            version: "25.02.AUDIT05C5B2D2A",

            ready: true,
            syntheticOnly: true,
            productionBackend: false,

            transition,
            logout,

            getStatus() {
                return {
                    ready: true,
                    authenticated: !!profile,
                    major: profile?.major || null,
                    syntheticOnly: true,
                    productionBackend: false
                };
            }
        });
})();