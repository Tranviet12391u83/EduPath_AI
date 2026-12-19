/* EDUPATH ROADMAP STORE V1 */
(function () {
    "use strict";

    const PREFIX = "edupath_eaut_roadmap_v1:";
    const MAJORS = ["IT", "THERMAL"];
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

    function validMajor(major) {
        return MAJORS.includes(major);
    }

    function storageKey(major) {
        return scopedKey(PREFIX, major);
    }

    function validRecord(record, major) {
        return !!(
            record &&
            typeof record === "object" &&
            record.version === 1 &&
            record.major === major &&
            typeof record.planId === "string" &&
            record.planId.length > 0 &&
            record.roadmap &&
            typeof record.roadmap === "object" &&
            Array.isArray(record.roadmap.weeks) &&
            record.roadmap.weeks.length > 0 &&
            record.payload &&
            typeof record.payload === "object"
        );
    }

    // ROADMAP_HISTORY_V2
    const HISTORY_PREFIX = "edupath_eaut_roadmap_history_v2:";

    function historyKey(major, planId) {
        return scopedKey(HISTORY_PREFIX, major + ":" + planId);
    }

    function saveHistory(record) {
        if (!activeStudentId() || !record || !validMajor(record.major) ||
            !validRecord(record, record.major)) {
            return false;
        }

        try {
            localStorage.setItem(
                historyKey(record.major, record.planId),
                JSON.stringify(record)
            );
            return true;
        } catch (error) {
            console.warn("Roadmap history save failed:", error);
            return false;
        }
    }

    function loadHistory(major, planId) {
        if (!activeStudentId() || !validMajor(major) || !planId) {
            return null;
        }

        try {
            const raw = localStorage.getItem(
                historyKey(major, planId)
            );

            if (!raw) return null;

            const record = JSON.parse(raw);

            return validRecord(record, major)
                ? record
                : null;
        } catch (error) {
            console.warn("Roadmap history load failed:", error);
            return null;
        }
    }
    function save(major, planId, payload, roadmap) {
        if (!activeStudentId() || !validMajor(major)) {
            return false;
        }

        const record = {
            version: 1,
            major: major,
            planId: planId,
            savedAt: new Date().toISOString(),
            payload: payload,
            roadmap: roadmap
        };

        if (!validRecord(record, major)) {
            return false;
        }

        try {
            const previous = load(major);
            
                        if (previous && previous.planId !== planId) {
                            if (!saveHistory(previous)) {
                                console.warn("Previous roadmap history save failed");
                                return false;
                            }
                        }
            
                        if (!saveHistory(record)) {
                            console.warn("Current roadmap history save failed");
                            return false;
                        }
            
                        localStorage.setItem(
                            storageKey(major),
                            JSON.stringify(record)
                        );
            return true;
        } catch (error) {
            console.warn("Roadmap save failed:", error);
            return false;
        }
    }

    function load(major) {
        if (!activeStudentId() || !validMajor(major)) {
            return null;
        }

        if (!activeStudentId()) return null;
        try {
            const raw = localStorage.getItem(storageKey(major));

            if (!raw) {
                return null;
            }

            const record = JSON.parse(raw);

            return validRecord(record, major)
                ? record
                : null;
        } catch (error) {
            console.warn("Roadmap load failed:", error);
            return null;
        }
    }

    function hasSaved(major) {
        return load(major) !== null;
    }

    function remove(major) {
        if (!activeStudentId() || !validMajor(major)) {
            return false;
        }

        try {
            localStorage.removeItem(storageKey(major));
            return true;
        } catch (error) {
            console.warn("Roadmap remove failed:", error);
            return false;
        }
    }

    window.EduPathRoadmapStore = Object.freeze({
        save: save,
        load: load,
        hasSaved: hasSaved,
        remove: remove
    });
})();
