(() => {
    "use strict";

    function init() {
        const saveButton =
            document.getElementById("epAcademicV2Save");

        const controller =
            window.EduPathV2CSVExportController;

        if (!saveButton || !controller) {
            return false;
        }

        if (document.getElementById("epAcademicV2Export")) {
            return true;
        }

        const button = document.createElement("button");
        button.type = "button";
        button.id = "epAcademicV2Export";
        button.textContent = "Xuất CSV v2";

        button.className = saveButton.className;

        button.style.marginLeft = "8px";

        button.addEventListener("click", () => {
            try {
                controller.downloadCSV();
            } catch (error) {
                alert(
                    "Không thể xuất CSV: " +
                    error.message
                );
            }
        });

        saveButton.insertAdjacentElement(
            "afterend",
            button
        );

        return true;
    }

    function start() {
        if (init()) return;

        const observer = new MutationObserver(() => {
            if (init()) observer.disconnect();
        });

        observer.observe(document.body, {
            childList: true,
            subtree: true
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            start,
            { once: true }
        );
    } else {
        start();
    }

    window.EduPathV2CSVExportUI = Object.freeze({
        init
    });
})();
