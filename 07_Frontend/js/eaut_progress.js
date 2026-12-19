(function () {
    "use strict";

    const PREFIX = "edupath_eaut_progress_v2:";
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

    function createPlanId(payload, roadmap) {
        const identity = {
            payload: payload,
            duration_weeks: roadmap.duration_weeks,
            weekly_hours: roadmap.weekly_hours,
            weeks: (roadmap.weeks || []).map(week => ({
                week: week.week,
                activities: (week.activities || []).map(activity => ({
                    skill_id: activity.skill_id,
                    skill_name: activity.skill_name,
                    topic: activity.topic,
                    activity: activity.activity,
                    hours: activity.hours
                }))
            }))
        };

        const json = JSON.stringify(identity);
        const bytes = new TextEncoder().encode(json);

        let hash = 2166136261;

        for (const byte of bytes) {
            hash ^= byte;
            hash = Math.imul(hash, 16777619);
        }

        return "plan_" + (hash >>> 0).toString(16).padStart(8, "0");
    }

    function storageKey(planId) {
        return scopedKey(PREFIX, planId);
    }

    function load(planId) {
        if (!activeStudentId()) return {};
        try {
            const raw = localStorage.getItem(storageKey(planId));

            if (!raw) {
                return {};
            }

            const value = JSON.parse(raw);

            if (!value || typeof value !== "object" ||
                Array.isArray(value)) {
                return {};
            }

            const result = {};

            for (const [key, completed] of Object.entries(value)) {
                if (completed === true) {
                    result[key] = true;
                }
            }

            return result;
        } catch (error) {
            console.warn("Progress load failed:", error);
            return {};
        }
    }

    function save(planId, progress) {
        if (!activeStudentId()) return false;
        try {
            localStorage.setItem(
                storageKey(planId),
                JSON.stringify(progress)
            );
            return true;
        } catch (error) {
            console.warn("Progress save failed:", error);
            return false;
        }
    }

    function setCompleted(planId, activityId, completed) {
        const progress = load(planId);

        if (completed === true) {
            progress[activityId] = true;
        } else {
            delete progress[activityId];
        }

        const saved = save(planId, progress);

        // EDUPATH_PROGRESS_EVENT_V1
        if (saved) {
            try {
                window.dispatchEvent(
                    new CustomEvent("edupath:progress-updated", {
                        detail: {
                            planId: planId,
                            activityId: activityId,
                            completed: completed === true
                        }
                    })
                );
            } catch (error) {
                console.warn(
                    "[EduPath] Progress event failed:",
                    error
                );
            }
        }

        return saved;
    }

    function isCompleted(planId, activityId) {
        return load(planId)[activityId] === true;
    }

    function calculate(completedCount, totalCount) {
        if (!Number.isFinite(totalCount) || totalCount <= 0) {
            return 0;
        }

        const completed = Math.max(
            0,
            Math.min(completedCount, totalCount)
        );

        return Math.round((completed / totalCount) * 100);
    }

    window.EduPathProgress = Object.freeze({
        createPlanId,
        load,
        save,
        setCompleted,
        isCompleted,
        calculate
    });
})();
