(() => {
    "use strict";

    const VERSION = "1.2";
    const MULTI_ID = "epMMProgressDashboardV1";
    const LEGACY_ID = "epProgressDashboard";

    let timer = null;
    let observer = null;
    let refreshing = false;

    function active() {
        return location.hash === "#progress";
    }

    function hasSession() {
        return !!sessionStorage.getItem(
            "edupath_active_student_v1"
        );
    }

    function getRecord() {
        if (!hasSession()) return null;

        return window.EduPathMultiMajorRoadmapBridge
            ?.load?.("ELECTRIC") || null;
    }

    function sync() {
        if (!active()) return false;

        const legacy = document.getElementById(LEGACY_ID);
        const multi = document.getElementById(MULTI_ID);
        const record = getRecord();

        const valid = !!(
            record?.planId &&
            multi &&
            multi.dataset.planId === record.planId &&
            Number(multi.dataset.total) > 0
        );

        if (legacy) {
            legacy.style.display = valid ? "none" : "";
        }

        if (multi) {
            multi.style.display = valid ? "" : "none";
        }

        return valid;
    }

    function refresh() {
        if (!active() || refreshing) return false;

        const record = getRecord();
        const renderer = window.EduPathMMProgressV1;

        if (!record?.planId || !renderer?.render) {
            sync();
            return false;
        }

        refreshing = true;

        try {
            renderer.render();
            return sync();
        } catch (error) {
            console.warn(
                "[EduPath Unified V1.2] Render error:",
                error
            );
            return false;
        } finally {
            refreshing = false;
        }
    }

    function schedule() {
        if (!active()) {
            if (timer !== null) {
                clearTimeout(timer);
                timer = null;
            }
            return;
        }

        if (timer !== null) clearTimeout(timer);

        timer = setTimeout(() => {
            timer = null;
            refresh();
        }, 100);
    }

    function watchDOM() {
        if (observer) return;

        observer = new MutationObserver(() => {
            if (!active() || refreshing) return;

            const record = getRecord();
            const multi = document.getElementById(MULTI_ID);

            if (
                record?.planId &&
                (!multi || multi.dataset.planId !== record.planId)
            ) {
                schedule();
            }
        });

        observer.observe(document.documentElement, {
            childList: true,
            subtree: true
        });
    }

    window.EduPathProgressUnifiedV1 = {
        version: VERSION,
        sync,
        refresh,
        schedule
    };

    window.addEventListener("hashchange", schedule);
    window.addEventListener("pageshow", schedule);
    window.addEventListener("edupath:progress-updated", schedule);

    document.addEventListener("visibilitychange", () => {
        if (!document.hidden) schedule();
    });

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", () => {
            watchDOM();
            schedule();
        });
    } else {
        watchDOM();
        schedule();
    }

    console.log("[EduPath Unified] V1.2 initialized");
})();