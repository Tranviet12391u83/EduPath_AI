(() => {
    "use strict";

    if (window.EduPathProgressDashboard) return;

    const rootId = "epProgressDashboard";

    function readJSON(key) {
        try {
            return JSON.parse(localStorage.getItem(key) || "null");
        } catch (error) {
            console.warn("[Progress] Invalid data:", key, error);
            return null;
        }
    }

    function create(tag, className, text) {
        const el = document.createElement(tag);
        if (className) el.className = className;
        if (text !== undefined) el.textContent = String(text);
        return el;
    }

    function render() {
        const profile = readJSON(
            "edupath_eaut_student_profile_v1"
        );

        const major = profile?.major;

        const plan = major
            ? readJSON("edupath_eaut_roadmap_v1:" + major)
            : null;

        const weeks = plan?.roadmap?.weeks;

        const progress = plan?.planId
            ? readJSON("edupath_eaut_progress_v1:" + plan.planId) || {}
            : {};

        const host = document.querySelector(
            '[data-ep-page="progress"].ep-spa-placeholder'
        );

        if (!host) return false;

        let dashboard = document.getElementById(rootId);

        if (!dashboard) {
            dashboard = create("div");
            dashboard.id = rootId;
            host.replaceChildren(dashboard);
        }

        dashboard.replaceChildren();

        const heading = create(
            "h2", "", "Tiến độ học tập"
        );
        dashboard.appendChild(heading);

        if (!Array.isArray(weeks)) {
            dashboard.appendChild(
                create("p", "",
                    "Chưa có lộ trình học tập hợp lệ.")
            );
            return true;
        }

        const tasks = weeks.flatMap((week, weekIndex) =>
            (week.activities || []).map((activity, index) => ({
                id: "W" + (week.week ?? weekIndex + 1)
                    + "_A" + (index + 1),
                week: week.week ?? weekIndex + 1,
                name: activity.skill_name ||
                    activity.skill_id ||
                    "Hoạt động " + (index + 1)
            }))
        );

        const total = tasks.length;
        const completed = tasks.filter(
            task => progress[task.id] === true
        ).length;

        const percent = total
            ? completed / total * 100
            : 0;

        dashboard.appendChild(
            create("p", "",
                "Ngành " + major +
                " · " + weeks.length + " tuần")
        );

        const stats = create("div", "ep-progress-stats");

        [
            ["Tổng nhiệm vụ", total],
            ["Đã hoàn thành", completed],
            ["Còn lại", total - completed],
            ["Tiến độ", percent.toFixed(1) + "%"]
        ].forEach(([label, value]) => {
            const card = create("div", "ep-progress-stat");
            card.append(
                create("span", "", label),
                create("strong", "", value)
            );
            stats.appendChild(card);
        });

        dashboard.appendChild(stats);

        const panel = create("section", "ep-progress-panel");
        panel.appendChild(
            create("h3", "", "Tiến độ tổng thể")
        );

        const track = create("div", "ep-progress-track");
        const fill = create("div", "ep-progress-fill");
        fill.style.width = percent + "%";
        track.appendChild(fill);
        panel.appendChild(track);

        panel.appendChild(
            create("h3", "", "Tiến độ theo tuần")
        );

        weeks.forEach((week, index) => {
            const number = week.week ?? index + 1;
            const weekTasks = tasks.filter(
                task => task.week === number
            );

            const done = weekTasks.filter(
                task => progress[task.id] === true
            ).length;

            const ratio = weekTasks.length
                ? done / weekTasks.length * 100
                : 0;

            const row = create("div", "ep-progress-week");

            row.appendChild(
                create("span", "", "Tuần " + number)
            );

            const bar = create("div", "ep-progress-track");
            const barFill = create("div", "ep-progress-fill");
            barFill.style.width = ratio + "%";
            bar.appendChild(barFill);
            row.appendChild(bar);

            row.appendChild(
                create("small", "",
                    done + "/" + weekTasks.length)
            );

            panel.appendChild(row);
        });

        dashboard.appendChild(panel);

        const completedPanel = create(
            "section", "ep-progress-panel"
        );

        completedPanel.appendChild(
            create("h3", "", "Nhiệm vụ đã hoàn thành")
        );

        const completedTasks = tasks.filter(
            task => progress[task.id] === true
        );

        if (!completedTasks.length) {
            completedPanel.appendChild(
                create("p", "", "Chưa có nhiệm vụ hoàn thành.")
            );
        } else {
            completedTasks.forEach(task => {
                completedPanel.appendChild(
                    create("div", "ep-progress-task",
                        "✓ " + task.id + " — " + task.name)
                );
            });
        }

        dashboard.appendChild(completedPanel);

        return true;
    }

    window.EduPathProgressDashboard = {
        version: "21E.UI.2E.3E",
        render
    };

    const init = () => {
        render();

        document.getElementById("epMainNav")
            ?.addEventListener("click", () => {
                setTimeout(render, 200);
            });

        window.addEventListener("storage", render);
    };

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded", init, { once: true }
        );
    } else {
        init();
    }
})();