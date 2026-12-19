(function () {
    "use strict";

    const labels = {
        home: "Trang chủ",
        profile: "Hồ sơ",
        analysis: "Phân tích",
        roadmap: "Lộ trình",
        progress: "Tiến độ",
        about: "Giới thiệu"
    };

    function getRoute() {
        const raw = (window.location.hash || "#home")
            .slice(1)
            .split(/[/?]/)[0]
            .toLowerCase();

        return Object.prototype.hasOwnProperty.call(
            labels, raw
        ) ? raw : null;
    }

    function updateNavigation() {
        const route = getRoute();

        document.querySelectorAll(
            'nav, [role="navigation"]'
        ).forEach(function (nav) {

            const links = Array.from(
                nav.querySelectorAll('a[href^="#"]')
            ).filter(function (link) {
                const target = link.getAttribute("href").slice(1);
                return Object.prototype.hasOwnProperty.call(
                    labels, target
                );
            });

            if (!links.length) return;

            nav.setAttribute(
                "data-a4-nav-enhanced", "true"
            );

            links.forEach(function (link) {
                const target = link.getAttribute("href").slice(1);

                link.setAttribute(
                    "data-a4-route-link", "true"
                );

                if (target === route) {
                    link.setAttribute("aria-current", "page");
                } else if (
                    link.getAttribute("aria-current") === "page"
                ) {
                    link.removeAttribute("aria-current");
                }
            });
        });

        const status = document.getElementById(
            "edupath-a4-route-status"
        );

        if (status && route) {
            const message = "Đang ở trang " + labels[route];

            if (status.textContent !== message) {
                status.textContent = message;
            }
        }
    }

    function start() {
        if (!document.body) return;

        if (!document.getElementById(
            "edupath-a4-route-status"
        )) {
            const status = document.createElement("div");

            status.id = "edupath-a4-route-status";
            status.className = "edupath-a4-sr-only";
            status.setAttribute("role", "status");
            status.setAttribute("aria-live", "polite");
            status.setAttribute("aria-atomic", "true");

            document.body.appendChild(status);
        }

        updateNavigation();

        window.addEventListener(
            "hashchange", updateNavigation
        );

        if (typeof MutationObserver !== "undefined") {
            const observer = new MutationObserver(
                updateNavigation
            );

            observer.observe(document.body, {
                childList: true,
                subtree: true
            });
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded", start, { once: true }
        );
    } else {
        start();
    }
})();