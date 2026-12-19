(function () {
    "use strict";

    const UI = {
        render() {
            const controller =
                window.EduPathDashboardController;

            const section = document.getElementById(
                "personalDashboardSection"
            );

            if (!controller || !section) {
                return false;
            }

            const data = controller.getDashboardData();

            const elements = {
                major: document.getElementById(
                    "dashboardMajorBadge"
                ),
                total: document.getElementById(
                    "dashboardTotalTasks"
                ),
                completed: document.getElementById(
                    "dashboardCompletedTasks"
                ),
                percent: document.getElementById(
                    "dashboardProgressPercent"
                ),
                nextWeek: document.getElementById(
                    "dashboardNextWeek"
                ),
                progressBar: document.getElementById(
                    "dashboardProgressBar"
                ),
                status: document.getElementById(
                    "dashboardStatusMessage"
                )
            };

            if (Object.values(elements).some(el => !el)) {
                return false;
            }

            const setText = (el, value) => {
                el.textContent = String(value);
            };

            setText(elements.major, data.major || "--");

            if (data.status !== "READY" || !data.summary) {
                setText(elements.total, "--");
                setText(elements.completed, "--");
                setText(elements.percent, "--%");
                setText(elements.nextWeek, "--");

                elements.progressBar.style.width = "0%";
                elements.progressBar.setAttribute(
                    "aria-valuenow", "0"
                );

                setText(
                    elements.status,
                    "Chưa có dữ liệu lộ trình hợp lệ."
                );

                return true;
            }

            const summary = data.summary;

            const total = Number(summary.total);
            const completed = Number(summary.completed);
            const percent = Number(summary.percent);

            if (
                !Number.isFinite(total) ||
                !Number.isFinite(completed) ||
                !Number.isFinite(percent) ||
                total < 0 ||
                completed < 0 ||
                completed > total
            ) {
                setText(
                    elements.status,
                    "Dữ liệu tiến độ không hợp lệ."
                );
                return false;
            }

            const safePercent = Math.max(
                0, Math.min(100, percent)
            );

            const nextWeek = summary.nextWeek;

            let nextWeekText = "--";

            if (
                typeof nextWeek === "number" ||
                typeof nextWeek === "string"
            ) {
                nextWeekText = String(nextWeek);
            } else if (
                nextWeek &&
                typeof nextWeek === "object"
            ) {
                nextWeekText = String(
                    nextWeek.week ??
                    nextWeek.weekNumber ??
                    nextWeek.title ??
                    "--"
                );
            }

            setText(elements.total, total);
            setText(elements.completed, completed);
            setText(
                elements.percent,
                safePercent.toFixed(1) + "%"
            );
            setText(elements.nextWeek, nextWeekText);

            elements.progressBar.style.width =
                safePercent + "%";

            elements.progressBar.setAttribute(
                "aria-valuenow",
                String(safePercent)
            );

            setText(
                elements.status,
                "Dữ liệu được đồng bộ từ lộ trình " +
                data.major + "."
            );

            return true;
        }
    };

    window.EduPathDashboardUI = UI;

    // EDUPATH_DASHBOARD_PROGRESS_SYNC_V1
    window.addEventListener(
        "edupath:progress-updated",
        function (event) {
            try {
                const controller =
                    window.EduPathDashboardController;

                if (
                    !controller ||
                    typeof controller.getDashboardData !== "function"
                ) {
                    return;
                }

                const data = controller.getDashboardData();

                if (
                    data.status !== "READY" ||
                    !data.summary ||
                    !event.detail ||
                    event.detail.planId !== data.summary.planId
                ) {
                    return;
                }

                const updated = UI.render();

                if (!updated) {
                    console.warn(
                        "[EduPath Dashboard] Progress sync incomplete"
                    );
                }
            } catch (error) {
                console.error(
                    "[EduPath Dashboard] Progress sync failed:",
                    error
                );
            }
        }
    );

    // EDUPATH_DASHBOARD_AUTO_INIT_V1
    function initializeDashboard() {
        const ui = window.EduPathDashboardUI;

        if (!ui || typeof ui.render !== "function") {
            console.warn(
                "[EduPath Dashboard] Renderer unavailable"
            );
            return;
        }

        try {
            const success = ui.render();

            if (!success) {
                console.warn(
                    "[EduPath Dashboard] Render not completed"
                );
            }
        } catch (error) {
            console.error(
                "[EduPath Dashboard] Auto init failed",
                error
            );
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initializeDashboard,
            { once: true }
        );
    } else {
        initializeDashboard();
    }
})();