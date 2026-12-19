/* ===== EDUPATH_TIMELINE_PROGRESS_SYNC_V1 ===== */
(() => {
    "use strict";

    const EVENT_NAME = "edupath:progress-updated";
    const MAJORS = ["IT", "THERMAL"];

    let listening = false;

    function findMajor(planId) {
        if (!planId) return null;

        const store = window.EduPathRoadmapStore;

        if (!store || typeof store.load !== "function") {
            return null;
        }

        for (const major of MAJORS) {
            const plan = store.load(major);

            if (plan?.planId === planId) {
                return major;
            }
        }

        return null;
    }

    function sync(major) {
        if (!MAJORS.includes(major)) return false;

        const timeline = window.EduPathRoadmapTimeline;
        const auto = window.EduPathRoadmapTimelineAuto;

        const targetId = major === "IT"
            ? "itRoadmapResult"
            : "thermalRoadmapResult";

        const target = document.getElementById(targetId);

        if (!target || !timeline) return false;

        // Không tự mở Roadmap đang ẩn.
        if (!auto?.isVisible?.(target)) {
            return false;
        }

        // Luu trang thai cac tuan dang mo truoc khi render.
        const selector =
            `.ep-roadmap-timeline[data-major="${major}"]`;

        const existing = target.querySelector(selector);

        const openStates = existing
            ? Array.from(
                existing.querySelectorAll(
                    "details.ep-timeline-week"
                ),
                week => week.open
            )
            : [];

        // Chi cap nhat Timeline, khong ghi Progress.
        const result = timeline.render(major);

        // Khoi phuc trang thai tuan tren Timeline moi.
        const refreshed = target.querySelector(selector);

        if (refreshed && existing) {
            const weeks = refreshed.querySelectorAll(
                "details.ep-timeline-week"
            );

            weeks.forEach((week, index) => {
                if (index < openStates.length) {
                    week.open = openStates[index];
                }
            });
        }

        return result;
    }

    function onProgressUpdated(event) {
        const planId = event?.detail?.planId;
        const major = findMajor(planId);

        if (!major) return;

        sync(major);
    }

    function start() {
        if (listening) return true;

        window.addEventListener(
            EVENT_NAME,
            onProgressUpdated
        );

        listening = true;
        return true;
    }

    function stop() {
        if (!listening) return false;

        window.removeEventListener(
            EVENT_NAME,
            onProgressUpdated
        );

        listening = false;
        return true;
    }

    function getStatus() {
        return {
            listening,
            eventName: EVENT_NAME,
            majors: [...MAJORS]
        };
    }

    window.EduPathTimelineProgressSync = Object.freeze({
        start,
        stop,
        sync,
        findMajor,
        getStatus
    });

    start();
})();
/* ===== END EDUPATH_TIMELINE_PROGRESS_SYNC_V1 ===== */