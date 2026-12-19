(() => {
    "use strict";

    const VERSION = "25.02.H.2.B";

    const SESSION =
        "edupath_active_student_v1";

    const MAJORS = Object.freeze([
        "IT", "MECH", "AUTO", "THERMAL",
        "CONTROL", "ELECTRIC", "CIVIL",
        "FOOD", "FOOD_BUSINESS",
        "FOOD_NUTRITION", "BUSINESS",
        "MARKETING", "BANKING",
        "ACCOUNTING", "LAW", "ENGLISH",
        "HOTEL", "TOURISM",
        "PHARMACY", "NURSING"
    ]);

    const PREFIX = Object.freeze({
        current: "edupath_v25_roadmap_current:",
        history: "edupath_v25_roadmap_history:",
        progress: "edupath_v25_progress:"
    });

    function validStudentId(value) {
        return typeof value === "string" &&
            /^\d{8}$/.test(value);
    }

    function validMajor(value) {
        return MAJORS.includes(value);
    }

    function validPlanId(value) {
        return typeof value === "string" &&
            /^[a-f0-9]{64}$/.test(value);
    }

    function resolveContext(raw, profile) {
        if (!validStudentId(raw)) return null;

        if (!profile ||
            profile.studentId !== raw ||
            !validMajor(profile.major)) {
            return null;
        }

        return Object.freeze({
            studentId: raw,
            majorId: profile.major
        });
    }

    function validContext(context) {
        return !!(
            context &&
            validStudentId(context.studentId) &&
            validMajor(context.majorId)
        );
    }

    function currentContext() {
        try {
            const raw = sessionStorage.getItem(SESSION);

            const profile =
                window.EduPathStudentProfile?.load?.();

            return resolveContext(raw, profile);
        } catch {
            return null;
        }
    }

    function isCurrent(context) {
        if (!validContext(context)) return false;

        const active = currentContext();

        return !!(
            active &&
            active.studentId === context.studentId &&
            active.majorId === context.majorId
        );
    }

    function makeKey(type, context, planId) {
        if (!Object.hasOwn(PREFIX, type) ||
            !validContext(context)) {
            return null;
        }

        const base = PREFIX[type] +
            "student:" + context.studentId +
            ":" + context.majorId;

        if (type === "current") {
            return base;
        }

        if (!validPlanId(planId)) {
            return null;
        }

        return base + ":" + planId;
    }

    function ownsRecord(context, record) {
        return !!(
            validContext(context) &&
            record &&
            record.version === 25 &&
            record.schemaVersion === 1 &&
            record.studentId === context.studentId &&
            record.majorId === context.majorId &&
            validPlanId(record.planId) &&
            record.fingerprint === record.planId
        );
    }

    function getStatus() {
        const active = currentContext();

        return {
            Version: VERSION,
            Ready: true,
            SupportedMajors: MAJORS.length,
            ActiveContext: !!active,
            Major: active?.majorId ?? null,
            Namespaces: Object.keys(PREFIX),
            ReadOnly: true,
            AutoSave: false,
            ProgressConnected: false,
            LegacyModified: false
        };
    }

    window.EduPathAccountIsolationV25 =
        Object.freeze({
            version: VERSION,
            validStudentId,
            validMajor,
            validPlanId,
            validContext,
            resolveContext,
            currentContext,
            isCurrent,
            makeKey,
            ownsRecord,
            getMajors: () => [...MAJORS],
            getStatus
        });

    console.log(
        "[EduPath] Account Isolation V25 ready"
    );
})();
