(() => {
    "use strict";

    const targets = [
        "edupathRiskChart",
        "edupathClusterCard"
    ];

    const counts = {};

    targets.forEach(id => {
        counts[id] = 0;
    });

    function reveal(id) {
        const element = document.getElementById(id);
        if (!element) return false;

        element.classList.remove("ep-ai-reveal-active");

        void element.offsetWidth;

        element.classList.add("ep-ai-reveal-active");
        counts[id]++;

        return true;
    }

    function initialize() {
        const academic = document.getElementById(
            "academicSection"
        );

        if (!academic) return;

        const observer = new MutationObserver(() => {
            targets.forEach(id => {
                const element = document.getElementById(id);

                if (!element) return;

                if (!element.dataset.epRevealInitialized) {
                    element.dataset.epRevealInitialized = "1";
                    reveal(id);
                }
            });
        });

        observer.observe(academic, {
            childList: true,
            subtree: true
        });

        targets.forEach(id => reveal(id));

        window.EduPathAIReveal = {
            version: "21E.UI.2E.2C",
            getCounts: () => ({ ...counts }),
            replay: reveal
        };
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initialize,
            { once: true }
        );
    } else {
        initialize();
    }
})();
