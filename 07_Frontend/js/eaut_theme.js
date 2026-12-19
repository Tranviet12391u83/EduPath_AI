/* ===== EDUPATH_THEME_CONTROLLER_V1 ===== */
(() => {
    "use strict";

    const STORAGE_KEY = "edupath_eaut_theme_v1";
    const BUTTON_ID = "epThemeToggle";
    const root = document.documentElement;

    function readTheme() {
        try {
            return localStorage.getItem(STORAGE_KEY) === "dark"
                ? "dark"
                : "light";
        } catch (error) {
            return "light";
        }
    }

    function saveTheme(theme) {
        try {
            localStorage.setItem(STORAGE_KEY, theme);
        } catch (error) {
            console.warn("[EduPath Theme] Storage unavailable");
        }
    }

    function updateButton() {
        const button = document.getElementById(BUTTON_ID);
        if (!button) return;

        const dark = root.getAttribute("data-ep-theme") === "dark";

        button.textContent = dark
            ? "\u2600 Light Mode"
            : "\u263E Dark Mode";

        button.setAttribute("aria-pressed", String(dark));
        button.setAttribute(
            "aria-label",
            dark ? "Chuyển sang giao diện sáng"
                 : "Chuyển sang giao diện tối"
        );
    }

    function applyTheme(theme, persist = true) {
        const normalized = theme === "dark" ? "dark" : "light";

        root.setAttribute("data-ep-theme", normalized);

        if (persist) {
            saveTheme(normalized);
        }

        updateButton();
        return normalized;
    }

    function toggleTheme() {
        const current = root.getAttribute("data-ep-theme");
        return applyTheme(current === "dark" ? "light" : "dark");
    }

    function createButton() {
        const header = document.querySelector("header");

        if (!header) {
            console.warn("[EduPath Theme] Header not found");
            return false;
        }

        if (document.getElementById(BUTTON_ID)) {
            updateButton();
            return true;
        }

        const button = document.createElement("button");
        button.id = BUTTON_ID;
        button.type = "button";
        button.className = "ep-theme-toggle";

        button.addEventListener("click", toggleTheme);

        header.appendChild(button);
        updateButton();

        return true;
    }

    function init() {
        applyTheme(readTheme(), false);
        createButton();
    }

    window.EduPathTheme = Object.freeze({
        getTheme: () =>
            root.getAttribute("data-ep-theme") || "light",
        setTheme: applyTheme,
        toggle: toggleTheme
    });

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init, {
            once: true
        });
    } else {
        init();
    }
})();
/* ===== END EDUPATH_THEME_CONTROLLER_V1 ===== */