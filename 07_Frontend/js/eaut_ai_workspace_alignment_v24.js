(() => {
    "use strict";

    const W = window;
    const D = document;

    W.EduPathAIWorkspaceAlignmentV24?.destroy?.();

    D.getElementById(
        "epAIWorkspaceAlignmentStyleV24"
    )?.remove();

    D.getElementById(
        "epAIWorkspaceTitleFixV24"
    )?.remove();

    const VERSION = "24.06.UI.C";

    const active = () =>
        /^#\/?(ai|analysis)(?:[/?]|$)/i.test(
            location.hash
        );

    const sidebar = () =>
        D.getElementById("ep-ai-shortcuts-v2348");

    function host() {

        const page =
            D.getElementById("epAIAnalysisPage");

        const dashboard =
            D.getElementById("ep-ai-dashboard-v2348");

        return dashboard?.closest(".eaut-card") ||
               page?.closest(".eaut-card") ||
               page;
    }

    function headerBottom() {

        const headers = [
            ...D.querySelectorAll(
                "header,.eaut-header,.eaut-topbar"
            )
        ];

        const values = headers
            .map(n => n.getBoundingClientRect())
            .filter(r =>
                r.width > 0 &&
                r.height > 0 &&
                r.top <= 30 &&
                r.bottom > 0
            )
            .map(r => r.bottom);

        return values.length
            ? Math.max(...values)
            : 110;
    }

    function findTitle() {

        const node = sidebar();

        if (!node) return null;

        return [...node.querySelectorAll("*")]
            .find(n =>
                n.children.length === 0 &&
                n.textContent.trim() === "AI Workspace"
            ) || null;
    }

    const properties = [
        "--ep-ai-left",
        "--ep-ai-top",
        "--ep-ai-width",
        "--ep-ai-height"
    ];

    let frame = 0;
    let last = null;
    let running = false;

    function cleanup() {

        const node = sidebar();

        if (!node) return;

        node.classList.remove("ep24-ai-aligned");

        properties.forEach(key =>
            node.style.removeProperty(key)
        );
    }

    function sync() {

        if (running) return false;

        running = true;

        try {

            const node = sidebar();
            const content = host();

            if (!active() || !node || !content) {
                cleanup();
                return false;
            }

            findTitle()?.classList.add(
                "ep24-ai-workspace-title"
            );

            const rect =
                content.getBoundingClientRect();

            if (!rect.width || !rect.height) {
                cleanup();
                return false;
            }

            const available = rect.left - 36;

            if (
                W.innerWidth < 1050 ||
                available < 210
            ) {
                cleanup();
                return false;
            }

            const width = Math.min(270,available);

            const left = Math.max(
                12,rect.left-width-20
            );

            const top = Math.max(
                headerBottom()+20,rect.top
            );

            const height = Math.max(
                100,W.innerHeight-top-20
            );

            const values = {
                "--ep-ai-left":`${left}px`,
                "--ep-ai-top":`${top}px`,
                "--ep-ai-width":`${width}px`,
                "--ep-ai-height":`${height}px`
            };

            for (const [key,value] of
                Object.entries(values)) {

                if (
                    node.style.getPropertyValue(key)
                    !== value
                ) {
                    node.style.setProperty(key,value);
                }
            }

            node.classList.add("ep24-ai-aligned");

            last = {width,left,top,height};

            return true;

        } finally {
            running = false;
        }
    }

    function schedule() {

        if (frame) return;

        frame = requestAnimationFrame(() => {
            frame = 0;
            sync();
        });
    }

    W.addEventListener("scroll",schedule,{
        passive:true,
        capture:true
    });

    W.addEventListener("resize",schedule);
    W.addEventListener("hashchange",schedule);
    W.addEventListener("pageshow",schedule);

    const observer = new MutationObserver(schedule);

    observer.observe(D.body,{
        childList:true,
        subtree:true
    });

    const watcher = setInterval(sync,1000);

    W.EduPathAIWorkspaceAlignmentV24 = {

        version:VERSION,
        preview:false,
        sync,

        getStatus() {

            const node = sidebar();
            const title = findTitle();

            const s = node?.getBoundingClientRect();
            const c = host()?.getBoundingClientRect();

            const css = title
                ? getComputedStyle(title)
                : null;

            return {
                version:VERSION,
                preview:false,
                active:active(),

                aligned:node?.classList.contains(
                    "ep24-ai-aligned"
                ) ?? false,

                sidebarWidth:s?.width,
                sidebarLeft:s?.left,
                sidebarTop:s?.top,
                contentTop:c?.top,
                contentLeft:c?.left,

                gap:s && c
                    ? c.left-s.right:null,

                expectedTop:c
                    ? Math.max(
                        headerBottom()+20,c.top
                    ):null,

                items:node?.querySelectorAll(
                    "button[data-target]"
                ).length,

                titleColor:css?.color,
                titleSize:css?.fontSize,
                titleWeight:css?.fontWeight,

                theme:D.documentElement
                    .getAttribute("data-ep-theme"),

                layout:last
            };
        },

        destroy() {

            clearInterval(watcher);
            cancelAnimationFrame(frame);

            observer.disconnect();

            W.removeEventListener(
                "scroll",schedule,true
            );

            W.removeEventListener("resize",schedule);
            W.removeEventListener("hashchange",schedule);
            W.removeEventListener("pageshow",schedule);

            cleanup();

            D.querySelectorAll(
                ".ep24-ai-workspace-title"
            ).forEach(n =>
                n.classList.remove(
                    "ep24-ai-workspace-title"
                )
            );

            delete W.EduPathAIWorkspaceAlignmentV24;
        }
    };

    sync();

})();

/* EP_WORKSPACE_SMOOTH_BEGIN */

(() => {
    "use strict";

    const W = window;
    const D = document;
    const ROOT = D.documentElement;

    W.EduPathWorkspaceTransitionV24?.destroy?.();
    W.EduPathWorkspaceSmoothV24?.destroy?.();

    D.getElementById(
        "epWorkspaceSmoothStyleV24"
    )?.remove();

    const VERSION = "24.06.UI.D";

    let frame = 0;
    let timer = 0;
    let generation = 0;
    let transitions = 0;
    let animated = 0;
    let skipped = 0;

    function route() {
        const hash = location.hash.toLowerCase();

        if (/^#\/?(ai|analysis)(?:[/?]|$)/.test(hash))
            return "analysis";

        if (/^#\/?roadmap(?:[/?]|$)/.test(hash))
            return "roadmap";

        return "other";
    }

    function sidebar(current) {
        return D.getElementById(
            current === "analysis"
                ? "ep-ai-shortcuts-v2348"
                : "epRoadmapWorkspaceV24"
        );
    }

    function visible(node) {
        if (!node?.isConnected) return false;

        const css = getComputedStyle(node);
        const rect = node.getBoundingClientRect();

        return rect.width > 0 &&
               rect.height > 0 &&
               css.display !== "none" &&
               css.visibility === "visible" &&
               Number(css.opacity) > 0;
    }

    function clearAnimation() {
        D.querySelectorAll(".ep24-ws-smooth")
            .forEach(n =>
                n.classList.remove("ep24-ws-smooth")
            );
    }

    function transition() {
        const token = ++generation;
        const current = route();

        cancelAnimationFrame(frame);
        clearTimeout(timer);

        clearAnimation();

        ROOT.setAttribute(
            "data-ep-ws-active",current
        );

        if (current === "other") return;

        transitions++;

        const started = performance.now();

        function check() {
            if (token !== generation) return;

            const node = sidebar(current);

            if (visible(node)) {
                node.classList.add(
                    "ep24-ws-smooth"
                );

                animated++;

                timer = setTimeout(() => {
                    if (token === generation)
                        clearAnimation();
                },180);

                return;
            }

            if (performance.now()-started > 800) {
                skipped++;
                return;
            }

            frame = requestAnimationFrame(check);
        }

        frame = requestAnimationFrame(check);
    }

    W.addEventListener(
        "hashchange",transition,true
    );

    ROOT.setAttribute(
        "data-ep-ws-active",route()
    );

    W.EduPathWorkspaceSmoothV24 = {
        version:VERSION,
        preview:false,

        getStatus() {
            return {
                version:VERSION,
                preview:false,
                route:route(),
                transitions,
                animated,
                skipped,
                aiVisible:visible(sidebar("analysis")),
                roadmapVisible:visible(sidebar("roadmap"))
            };
        },

        destroy() {
            generation++;

            cancelAnimationFrame(frame);
            clearTimeout(timer);

            W.removeEventListener(
                "hashchange",transition,true
            );

            clearAnimation();

            ROOT.removeAttribute(
                "data-ep-ws-active"
            );

            delete W.EduPathWorkspaceSmoothV24;
        }
    };

})();

/* EP_WORKSPACE_SMOOTH_END */

/* EP_WORKSPACE_ROUTE_FIX_BEGIN */

(() => {
    "use strict";

    const W = window;
    const D = document;
    const ROOT = D.documentElement;

    W.EduPathWorkspaceRouteFixV24?.destroy?.();

    const VERSION = "24.07.FIX3";

    let corrections = 0;
    let checks = 0;

    function route() {
        const hash = location.hash.toLowerCase();

        if (/^#\/?(ai|analysis)(?:[/?]|$)/.test(hash))
            return "analysis";

        if (/^#\/?roadmap(?:[/?]|$)/.test(hash))
            return "roadmap";

        return "other";
    }

    function sync() {

        checks++;

        const expected = route();

        const actual = ROOT.getAttribute(
            "data-ep-ws-active"
        );

        if (actual !== expected) {

            ROOT.setAttribute(
                "data-ep-ws-active",
                expected
            );

            corrections++;
        }
    }

    const observer = new MutationObserver(sync);

    observer.observe(ROOT,{
        attributes:true,
        attributeFilter:["data-ep-ws-active"]
    });

    W.addEventListener("hashchange",sync,true);
    W.addEventListener("pageshow",sync);

    D.addEventListener("DOMContentLoaded",sync);

    const timer = setInterval(sync,500);

    sync();

    W.EduPathWorkspaceRouteFixV24 = {
        version:VERSION,
        preview:false,
        sync,

        getStatus() {
            return {
                version:VERSION,
                route:route(),

                workspaceRoute:ROOT.getAttribute(
                    "data-ep-ws-active"
                ),

                consistent:
                    ROOT.getAttribute(
                        "data-ep-ws-active"
                    ) === route(),

                checks,
                corrections
            };
        },

        destroy() {

            clearInterval(timer);
            observer.disconnect();

            W.removeEventListener(
                "hashchange",sync,true
            );

            W.removeEventListener("pageshow",sync);

            D.removeEventListener(
                "DOMContentLoaded",sync
            );

            delete W.EduPathWorkspaceRouteFixV24;
        }
    };

})();

/* EP_WORKSPACE_ROUTE_FIX_END */