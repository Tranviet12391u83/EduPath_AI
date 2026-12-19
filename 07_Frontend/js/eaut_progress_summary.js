/* EDUPATH EAUT PROGRESS SUMMARY V1 */
(function () {
    "use strict";

    function summarize(major) {
        const store = window.EduPathRoadmapStore;
        const progressManager = window.EduPathProgress;

        if (!store || !progressManager) {
            return null;
        }

        if (!["IT", "THERMAL"].includes(major)) {
            return null;
        }

        const saved = store.load(major);

        if (!saved) {
            return null;
        }

        const roadmap = saved.roadmap;
        const progress = progressManager.load(saved.planId);

        let total = 0;
        let completed = 0;
        let nextWeek = null;

        const weeks = [];

        for (const week of roadmap.weeks) {
            const weekNumber = week.week ?? week.week_number;
            const activities = Array.isArray(week.activities)
                ? week.activities
                : [];

            let weekCompleted = 0;

            for (let i = 0; i < activities.length; i++) {
                const activityId =
                    "W" + weekNumber + "_A" + (i + 1);

                total++;

                if (progress[activityId] === true) {
                    completed++;
                    weekCompleted++;
                } else if (nextWeek === null) {
                    nextWeek = weekNumber;
                }
            }

            weeks.push({
                week: weekNumber,
                total: activities.length,
                completed: weekCompleted,
                percent: progressManager.calculate(
                    weekCompleted,
                    activities.length
                )
            });
        }

        return {
            major: major,
            planId: saved.planId,
            savedAt: saved.savedAt,
            total: total,
            completed: completed,
            remaining: total - completed,
            percent: progressManager.calculate(
                completed,
                total
            ),
            nextWeek: nextWeek,
            weeks: weeks
        };
    }

    function summarizeAll() {
        return ["IT", "THERMAL"]
            .map(summarize)
            .filter(Boolean);
    }

    window.EduPathProgressSummary = Object.freeze({
        summarize,
        summarizeAll
    });
})();