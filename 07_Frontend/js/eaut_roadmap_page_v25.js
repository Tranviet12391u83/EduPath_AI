
(() => {
    "use strict";

    const VERSION = "25.02.G.5.E4";

    const EVENT = "edupath:v25:roadmap-generated";

    const ANCHOR_ID = "epRoadmapPageAnchorV25";

    const PANEL_ID = "epRoadmapRendererV25";

    window.EduPathRoadmapPagePreviewV25?.destroy?.();

    window.EduPathRoadmapPreviewStateV25?.destroy?.();

    window.EduPathRoadmapPageV25?.destroy?.();

    let record = null;
    let marker = null;
    let destroyed = false;
    let scheduled = false;
    let mountedFingerprint = null;
    let dismissed = false;
    let lastRoute = location.hash;

    const stats = {
        Captured: 0,
        Rendered: 0,
        Rejected: 0,
        OwnershipCleared: 0,
        Errors: 0
    };

    const renderer = () =>
        window.EduPathRoadmapRendererV25;

    const controller = () =>
        window.EduPathRoadmapControllerV25;

    const owner = () =>
        sessionStorage.getItem(
            "edupath_active_student_v1"
        );

    const profileMajor = () =>
        window.EduPathStudentProfile?.load?.()?.major;

    function visible(node) {
        if (!node?.isConnected) return false;

        if (!node.getClientRects().length)
            return false;

        for (let p = node; p; p = p.parentElement) {
            const style = getComputedStyle(p);

            if (
                p.hidden ||
                style.display === "none" ||
                style.visibility === "hidden"
            ) return false;
        }

        return true;
    }

    function valid() {
        return !!record &&
            !!owner() &&
            record.owner === owner() &&
            record.major === profileMajor();
    }

    function getPlan() {
        return valid()
            ? structuredClone(record.plan)
            : null;
    }

    function findAnchor() {
        return [
            document.getElementById(
                "epRoadmapDashboardV24"
            ),

            document.getElementById(
                "epLegacyRoadmapRendererV1"
            )
        ].find(visible) || null;
    }

    function unmount() {
        if (!marker) return;

        const panel = document.getElementById(PANEL_ID);

        if (
            panel &&
            panel.previousElementSibling === marker
        ) {
            renderer()?.unmount();
        }

        marker.remove();

        marker = null;
        mountedFingerprint = null;
    }

    function clear() {
        record = null;
        dismissed = false;
        unmount();
    }

    function capture(event) {
        if (destroyed) return;

        if (
            !["#analysis", "#ai"].includes(location.hash)
        ) return;

        try {
            const R = renderer();
            const C = controller();

            const plan = R?.getPlan();
            const status = C?.getStatus();

            const student = owner();
            const major = profileMajor();

            if (
                !R ||
                !C ||
                !plan ||
                !student ||
                !major ||
                plan.major_id !== major ||
                status?.Major !== major ||
                status?.LastResult?.Major !== major ||
                status?.LastResult?.StudentDataSaved !== false ||
                plan.roadmap_fingerprint !==
                    event.detail?.fingerprint
            ) {
                stats.Rejected++;
                return;
            }

            R.validatePlan(plan);

            const select = document.getElementById(
                "ep2350MajorSelect"
            );

            record = {
                owner: student,
                major,
                majorName:
                    select?.selectedOptions[0]?.textContent
                    || major,
                fingerprint: plan.roadmap_fingerprint,
                plan: structuredClone(plan)
            };

            dismissed = false;

            stats.Captured++;

        } catch (error) {
            stats.Errors++;

            console.error(
                "[EP25 Preview Capture]",
                error
            );
        }
    }

    function sync() {
        if (destroyed) return false;

        if (record && !valid()) {
            stats.OwnershipCleared++;
            clear();
        }

        if (location.hash !== "#roadmap") {
            unmount();
            return false;
        }

        if (!valid() || dismissed) {
            unmount();
            return false;
        }

        const R = renderer();

        const anchor = findAnchor();

        if (!R || !anchor) {
            unmount();
            return false;
        }

        const existing =
            document.getElementById(PANEL_ID);

        if (
            marker?.isConnected &&
            mountedFingerprint === record.fingerprint
        ) {
            if (
                existing &&
                existing.previousElementSibling === marker &&
                visible(existing)
            ) return true;

            // Renderer was closed by the user.
            if (!existing) {
                dismissed = true;
                unmount();
                return false;
            }
        }

        unmount();

        marker = document.createElement("div");

        marker.id = ANCHOR_ID;

        marker.className = "ep25-roadmap-page-anchor";

        anchor.before(marker);

        try {
            R.render(
                structuredClone(record.plan),
                {
                    anchor: marker,
                    majorName: record.majorName,
                    synthetic: false
                }
            );

            mountedFingerprint = record.fingerprint;

            stats.Rendered++;

            return true;

        } catch (error) {
            stats.Errors++;

            R.unmount();

            unmount();

            console.error(
                "[EP25 Roadmap Page]",
                error
            );

            return false;
        }
    }

    function schedule() {
        if (destroyed || scheduled) return;

        scheduled = true;

        requestAnimationFrame(() => {
            scheduled = false;
            sync();
        });
    }

    function onRoute() {
        const next = location.hash;

        if (next !== lastRoute) {
            dismissed = false;
            lastRoute = next;

            unmount();
        }

        schedule();
    }

    const observer = new MutationObserver(schedule);

    observer.observe(document.documentElement, {
        childList: true,
        subtree: true,
        attributes: true,
        attributeFilter: ["hidden", "style", "class"]
    });

    window.addEventListener(EVENT, capture);

    // EP_PERSONAL_FIX01C1
    window.addEventListener(
        "edupath:v25:roadmap-saved", schedule
    );

    window.addEventListener("hashchange", onRoute);

    window.addEventListener("storage", schedule);

    const timer = setInterval(schedule, 500);

    window.EduPathRoadmapPageV25 = Object.freeze({
        version: VERSION,

        sync,

        getPlan,

        clear,

        getStatus() {
            const plan = getPlan();

            const panel = document.getElementById(PANEL_ID);

            return {
                Version: VERSION,
                Ready: !destroyed,
                Route: location.hash,
                HasPreview: !!plan,
                Mounted:
                    location.hash === "#roadmap" &&
                    !!marker &&
                    panel?.previousElementSibling === marker &&
                    visible(panel),
                Major: plan?.major_id || null,
                Weeks: plan?.duration_weeks ?? null,
                WeeklyHours: plan?.weekly_hours ?? null,
                TotalHours: plan?.total_hours ?? null,
                Tasks: plan?.total_tasks ?? null,
                ...stats,
                MemoryOnly: true,
                AutoSave: false,
                ProgressConnected: false
            };
        },

        destroy() {
            destroyed = true;

            observer.disconnect();

            clearInterval(timer);

            window.removeEventListener(EVENT, capture);

            window.removeEventListener(
                "edupath:v25:roadmap-saved", schedule
            );

            window.removeEventListener(
                "hashchange", onRoute
            );

            window.removeEventListener(
                "storage", schedule
            );

            clear();

            delete window.EduPathRoadmapPageV25;
        }
    });

    schedule();

    console.log(
        "[EP25] Roadmap Page READY",
        VERSION
    );
})();
