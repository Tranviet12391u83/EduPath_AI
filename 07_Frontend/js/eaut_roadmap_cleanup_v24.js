(() => {
    "use strict";

    const W = window;
    const D = document;

    if (W.EduPathRoadmapCleanupV24) return;

    const marker = "ep24-roadmap-redundant";

    const marked = new Set();

    const active = () =>
        /^#\/?roadmap(?:[/?]|$)/i.test(location.hash);

    const normalize = value =>
        String(value || "").trim().replace(/\s+/g," ");

    function locate() {
        const select = D.getElementById("majorSelect");
        const next = D.getElementById("continueButton");
        const resume = D.getElementById("resumeRoadmapButton");

        const dashboard = D.getElementById(
            "epRoadmapDashboardV24"
        );

        const renderer = D.getElementById(
            "epLegacyRoadmapRendererV1"
        );

        const card = select?.closest(".eaut-card");

        if (!card || !next || !resume ||
            !dashboard || !renderer ||
            !card.contains(next) ||
            !card.contains(resume) ||
            !card.contains(dashboard) ||
            !card.contains(renderer)) {
            return null;
        }

        const heading = [
            ...card.querySelectorAll("h2,h3")
        ].find(n =>
            normalize(n.textContent) === "Chọn ngành học"
        );

        const label = [
            ...card.querySelectorAll("label")
        ].find(n =>
            normalize(n.textContent) === "Ngành đào tạo"
        );

        const majorInfo = [
            ...card.querySelectorAll("*")
        ].find(n =>
            n.children.length === 0 &&
            normalize(n.textContent)
                .startsWith("Chuyên ngành chính:")
        );

        if (!heading || !label || !majorInfo) {
            return null;
        }

        return {
            card,
            heading,
            label,
            select,
            next,
            resume,
            majorInfo,
            dashboard,
            renderer
        };
    }

    function clear() {
        for (const node of marked) {
            node.classList.remove(marker);
        }

        marked.clear();
    }

    function sync() {
        D.documentElement.setAttribute(
            "data-ep-roadmap-cleanup",
            active() ? "active" : "inactive"
        );

        if (!active()) return;

        const nodes = locate();

        if (!nodes) {
            clear();
            return;
        }

        const {
            card, heading, label, select,
            next, resume, majorInfo,
            dashboard, renderer
        } = nodes;

        const profile =
            W.EduPathStudentProfile?.load?.();

        // Only hide controls when a matching roadmap exists.
        if (
            !profile?.studentId ||
            !profile?.major ||
            renderer.dataset.major !== profile.major ||
            renderer.dataset.studentId !==
                String(profile.studentId) ||
            !renderer.getClientRects().length ||
            !dashboard.getClientRects().length
        ) {
            clear();
            return;
        }

        const targets = [
            heading,label,select,next,resume
        ];

        const protectedNodes = [
            majorInfo,dashboard,renderer
        ];

        if (targets.some(n =>
            protectedNodes.some(p =>
                n === p || n.contains(p)
            )
        )) {
            clear();
            return;
        }

        const desired = new Set(targets);

        for (const node of targets) {
            let parent = node.parentElement;

            while (parent && parent !== card) {
                if (protectedNodes.some(p =>
                    parent === p || parent.contains(p)
                )) break;

                const children = [...parent.children];

                const ownText = [...parent.childNodes]
                    .filter(n => n.nodeType === 3)
                    .map(n => n.textContent)
                    .join("").trim();

                if (
                    !ownText &&
                    children.length &&
                    children.every(n => desired.has(n))
                ) {
                    desired.add(parent);
                    parent = parent.parentElement;
                } else {
                    break;
                }
            }
        }

        for (const node of marked) {
            if (!desired.has(node)) {
                node.classList.remove(marker);
                marked.delete(node);
            }
        }

        for (const node of desired) {
            if (!node.classList.contains(marker)) {
                node.classList.add(marker);
            }

            marked.add(node);
        }
    }

    function getStatus() {
        const n = locate();

        if (!n) return null;

        return {
            headingHidden:
                !n.heading.getClientRects().length,

            labelHidden:
                !n.label.getClientRects().length,

            selectHidden:
                !n.select.getClientRects().length,

            continueHidden:
                !n.next.getClientRects().length,

            resumeHidden:
                !n.resume.getClientRects().length,

            majorInfoVisible:
                !!n.majorInfo.getClientRects().length,

            dashboardVisible:
                !!n.dashboard.getClientRects().length,

            rendererVisible:
                !!n.renderer.getClientRects().length,

            originalControlsPreserved:
                [n.select,n.next,n.resume].every(
                    node => node.isConnected
                ),

            timelinePreserved:
                W.EduPathLearningTimelineV24
                    ?.version === "24.03.C",

            dashboardPreserved:
                W.EduPathRoadmapDashboardV24
                    ?.version === "24.02.B",

            themePreserved:
                ["dark","light"].includes(
                    D.documentElement.getAttribute(
                        "data-ep-theme"
                    )
                )
        };
    }

    W.addEventListener("hashchange",sync);
    W.addEventListener("pageshow",sync);

    const timer = setInterval(sync,1000);

    W.EduPathRoadmapCleanupV24 = {
        version:"24.03.D2",
        preview:false,
        sync,
        getStatus,

        destroy() {
            clearInterval(timer);

            W.removeEventListener("hashchange",sync);
            W.removeEventListener("pageshow",sync);

            clear();

            D.documentElement.removeAttribute(
                "data-ep-roadmap-cleanup"
            );

            delete W.EduPathRoadmapCleanupV24;
        }
    };

    sync();

    console.log(
        "PASS - Roadmap Cleanup V24.03.D2 loaded"
    );
})();