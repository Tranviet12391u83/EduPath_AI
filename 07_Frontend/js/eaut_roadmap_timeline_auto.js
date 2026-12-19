/* ===== EDUPATH_TIMELINE_AUTO_V1 ===== */
(() => {
    "use strict";

    const targets = {
        IT: "itRoadmapResult",
        THERMAL: "thermalRoadmapResult"
    };

    const observers = new Map();

    function isVisible(element) {
        if (!element || element.hidden) return false;

        const style = getComputedStyle(element);

        return style.display !== "none" &&
               style.visibility !== "hidden" &&
               element.getClientRects().length > 0;
    }

    function activate(major) {
        const id = targets[major];
        if (!id) return false;

        const target = document.getElementById(id);
        const api = window.EduPathRoadmapTimeline;

        if (!target || !api || !isVisible(target)) {
            return false;
        }

        const plan = window.EduPathRoadmapStore?.load?.(major);
        if (!plan?.planId) return false;

        const existing = target.querySelector(
            `.ep-roadmap-timeline[data-major="${major}"]`
        );

        if (existing) return true;

        return api.render(major);
    }

    function start() {
        for (const [major, id] of Object.entries(targets)) {
            const target = document.getElementById(id);

            if (!target || observers.has(major)) continue;

            const observer = new MutationObserver(() => {
                activate(major);
            });

            observer.observe(target, {
                attributes: true,
                attributeFilter: ["hidden", "style", "class"]
            });

            observers.set(major, observer);

            // Kiểm tra cả trường hợp Roadmap đã mở.
            activate(major);
        }

        return observers.size;
    }

    function stop() {
        for (const observer of observers.values()) {
            observer.disconnect();
        }

        observers.clear();
    }

    window.EduPathRoadmapTimelineAuto = Object.freeze({
        start,
        stop,
        activate,
        isVisible
    });

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", start, {
            once: true
        });
    } else {
        start();
    }
})();
/* ===== END EDUPATH_TIMELINE_AUTO_V1 ===== */