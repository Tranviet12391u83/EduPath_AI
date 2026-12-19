(() => {
    "use strict";

    window.EduPathAISidebarFix?.destroy?.();

    function getRoute() {
        return location.hash
            .replace(/^#\/?/, "")
            .split(/[/?]/)[0]
            .trim()
            .toLowerCase() || "home";
    }

    function sync() {
        const route = getRoute();

        const active =
            route === "analysis" ||
            route === "ai";

        const value = active ? "active" : "inactive";

        if (
            document.documentElement.getAttribute(
                "data-ep-ai-route"
            ) !== value
        ) {
            document.documentElement.setAttribute(
                "data-ep-ai-route",
                value
            );
        }
    }

    window.addEventListener("hashchange", sync);
    window.addEventListener("popstate", sync);
    window.addEventListener("pageshow", sync);

    const timer = setInterval(sync, 200);

    sync();

    window.EduPathAISidebarFix = {
        version: "23.52.FIX2",
        preview: false,
        sync,
        getRoute,

        destroy() {
            clearInterval(timer);

            window.removeEventListener("hashchange", sync);
            window.removeEventListener("popstate", sync);
            window.removeEventListener("pageshow", sync);

            document.documentElement.removeAttribute(
                "data-ep-ai-route"
            );
        }
    };

    console.log("[EP2352] AI Sidebar Route Isolation READY");
})();