/* EDUPATH STUDENT PROFILE V1 */
(function () {
    "use strict";

    const KEY = "edupath_eaut_student_profile_v2:";
    // EDUPATH_ACCOUNT_SCOPE_1P3C
    function activeStudentId() {
        const id = sessionStorage.getItem(
            "edupath_active_student_v1"
        );
        return /^\d{8}$/.test(id || "") ? id : null;
    }

    function scopedKey(prefix, suffix) {
        const id = activeStudentId();
        return id ? prefix + "student:" + id + ":" + suffix : null;
    }
    // EDUPATH_PROFILE_MANAGER_20_MAJORS
    const MAJORS = Object.freeze(
        window.EduPathProfileCatalogV25
            ?.getMajors()
            ?.filter(item =>
                item.active === true &&
                item.profileSupported === true
            )
            ?.map(item => item.id)
        ?? ["IT", "THERMAL"]
    );

    function validMajor(major) {
        return MAJORS.includes(major);
    }

    function validStudentId(studentId) {
        return typeof studentId === "string" &&
            studentId.trim().length > 0 &&
            studentId.trim().length <= 100;
    }

    function validProfile(profile) {
        return !!(
            profile &&
            typeof profile === "object" &&
            !Array.isArray(profile) &&
            profile.version === 1 &&
            validStudentId(profile.studentId) &&
            validMajor(profile.major)
        );
    }

    function load() {
        try {
            const raw = localStorage.getItem(scopedKey(KEY, "profile"));

            if (!raw) return null;

            const profile = JSON.parse(raw);

            return validProfile(profile)
                ? profile
                : null;
        } catch (error) {
            console.warn("Student profile load failed:", error);
            return null;
        }
    }

    function hasProfile() {
        return load() !== null;
    }

    // EDUPATH_PROFILE_LIFECYCLE_V25

    function notifyProfileChanged(reason, previous, current) {
        try {
            const detail = Object.freeze({
                reason,
                previousMajor: previous?.major || null,
                major: current?.major || null,
                majorChanged:
                    (previous?.major || null) !==
                    (current?.major || null)
            });

            window.dispatchEvent(
                new CustomEvent(
                    "edupath:v25:profile-changed",
                    { detail }
                )
            );
        } catch (error) {
            console.warn(
                "[EduPath] Profile event failed",
                error
            );
        }
    }

    function create(studentId, major) {
        if (!activeStudentId() || hasProfile()) return false;

        if (!validStudentId(studentId) ||
            !validMajor(major) ||
            studentId.trim() !== activeStudentId()) {
            return false;
        }

        const profile = {
            version: 1,
            studentId: studentId.trim(),
            major: major,
            createdAt: new Date().toISOString(),
            updatedAt: new Date().toISOString()
        };

        try {
            localStorage.setItem(
                scopedKey(KEY, "profile"),
                JSON.stringify(profile)
            );

            notifyProfileChanged(
                "CREATED",
                null,
                profile
            );

            return true;
        } catch (error) {
            console.warn("Student profile create failed:", error);
            return false;
        }
    }

    function updateMajor(newMajor) {
        if (!activeStudentId() || !validMajor(newMajor)) return false;

        const profile = load();

        if (!profile) return false;

        const updated = {
            ...profile,
            major: newMajor,
            updatedAt: new Date().toISOString()
        };

        try {
            localStorage.setItem(
                scopedKey(KEY, "profile"),
                JSON.stringify(updated)
            );

            if (profile.major !== updated.major) {
                notifyProfileChanged(
                    "MAJOR_UPDATED",
                    profile,
                    updated
                );
            }

            return true;
        } catch (error) {
            console.warn("Student profile update failed:", error);
            return false;
        }
    }

    function getMajor() {
        const profile = load();
        return profile ? profile.major : null;
    }

    window.EduPathStudentProfile = Object.freeze({
        load,
        hasProfile,
        create,
        updateMajor,
        getMajor
    });
})();