/* EDUPATH STUDENT PROFILE ROUTE GUARD 1P4K115 */
(() => {
    "use strict";

    const CARD_ID = "epProfileView1P4A";
    const ROUTE_CLASS = "ep-k115-profile-route";

    const previousStyles = new WeakMap();

    function syncStudentProfileRoute() {
        const route = location.hash
            .replace(/^#/, "")
            .split("?")[0];

        const isProfile = route === "profile";

        document.documentElement.classList.toggle(
            ROUTE_CLASS,
            isProfile
        );

        const card = document.getElementById(CARD_ID);

        if (!card) return;

        if (!isProfile) {
            if (!previousStyles.has(card)) {
                previousStyles.set(card, {
                    value: card.style.getPropertyValue(
                        "display"
                    ),
                    priority: card.style.getPropertyPriority(
                        "display"
                    )
                });
            }

            card.style.setProperty(
                "display",
                "none",
                "important"
            );

            return;
        }

        if (previousStyles.has(card)) {
            const old = previousStyles.get(card);

            if (old.value) {
                card.style.setProperty(
                    "display",
                    old.value,
                    old.priority
                );
            } else {
                card.style.removeProperty("display");
            }

            previousStyles.delete(card);
        }
    }

    window.addEventListener(
        "hashchange",
        syncStudentProfileRoute
    );

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            syncStudentProfileRoute,
            { once: true }
        );
    }

    syncStudentProfileRoute();

    window.EduPathStudentProfileRoute1P4K115 =
        Object.freeze({
            refresh: syncStudentProfileRoute
        });

    console.log(
        "EduPath Student Profile Route 1P4K115 loaded"
    );
})();