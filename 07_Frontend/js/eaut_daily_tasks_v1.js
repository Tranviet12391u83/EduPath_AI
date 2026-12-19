/* ===== EDUPATH_DAILY_TASKS_V1 ===== */
(() => {
    "use strict";

    const WIDGET_ID = "epDailyTasks";
    const MAX_VISIBLE = 5;

    function getSource() {
        const profile = window.EduPathStudentProfile;
        const store = window.EduPathRoadmapStore;
        const progressApi = window.EduPathProgress;

        const major = profile?.getMajor?.();
        if (major !== "IT" && major !== "THERMAL") {
            return { state: "NO_PROFILE" };
        }

        if (!store?.load || !progressApi?.load) {
            return { state: "UNAVAILABLE", major };
        }

        const plan = store.load(major);
        if (!plan || !Array.isArray(plan.roadmap?.weeks)) {
            return { state: "NO_ROADMAP", major };
        }

        const progress = progressApi.load(plan.planId);
        const pending = [];
        let total = 0;
        let completed = 0;

        for (const week of plan.roadmap.weeks) {
            const weekNumber = week.week ?? week.week_number;
            if (weekNumber === undefined || weekNumber === null) continue;
            const activities = Array.isArray(week.activities)
                ? week.activities : [];

            activities.forEach((activity, index) => {
                const activityId = `W${weekNumber}_A${index + 1}`;
                total++;
                if (progress[activityId] === true) {
                    completed++;
                } else {
                    pending.push({
                        activityId,
                        week: weekNumber,
                        topic: activity.topic || activity.skill_name || "Nhiệm vụ học tập",
                        skill: activity.skill_name || "",
                        hours: activity.hours
                    });
                }
            });
        }

        return {
            state: "READY", major,
            planId: plan.planId,
            total, completed, pending
        };
    }

    function node(tag, className, text) {
        const el = document.createElement(tag);
        if (className) el.className = className;
        if (text !== undefined) el.textContent = String(text);
        return el;
    }

    function link(label, href) {
        const el = node("a", "ep-daily-link", label);
        el.setAttribute("href", href);
        return el;
    }

    function ensureWidget() {
        const dashboard = document.getElementById("personalDashboardSection");
        if (!dashboard) return null;

        const existing = document.getElementById(WIDGET_ID);
        if (existing) return existing;

        const widget = node("section", "ep-daily-tasks");
        widget.id = WIDGET_ID;
        widget.setAttribute("aria-labelledby", "epDailyTasksTitle");
        const status = document.getElementById("dashboardStatusMessage");
        if (status && dashboard.contains(status)) {
            status.insertAdjacentElement("afterend", widget);
        } else {
            dashboard.appendChild(widget);
        }
        return widget;
    }

    function render() {
        const widget = ensureWidget();
        if (!widget) return false;

        // The header stays the same; only this module's content is replaced.
        widget.replaceChildren();

        const header = node("div", "ep-daily-header");
        const heading = node("div", "ep-daily-heading");
        const h3 = node("h3", "ep-daily-title", "Việc cần làm tiếp theo");
        h3.id = "epDailyTasksTitle";
        heading.appendChild(h3);
        heading.appendChild(node("p", "ep-daily-subtitle",
            "Nhiệm vụ nên làm tiếp theo trong lộ trình của bạn"));
        header.appendChild(heading);

        const source = getSource();
        header.appendChild(link("Xem lộ trình", "#roadmap"));
        widget.appendChild(header);

        if (source.state !== "READY") {
            const messages = {
                NO_PROFILE: "Hãy tạo hồ sơ để xem nhiệm vụ phù hợp với ngành học.",
                NO_ROADMAP: "Bạn chưa có lộ trình đã lưu. Hãy tạo lộ trình để nhận danh sách nhiệm vụ.",
                UNAVAILABLE: "Không thể đọc dữ liệu lộ trình ở thời điểm này."
            };
            widget.appendChild(node("p", "ep-daily-empty", messages[source.state]));
            return true;
        }

        const label = source.major === "IT"
            ? "Công nghệ thông tin" : "Công nghệ kỹ thuật nhiệt";
        widget.appendChild(node("p", "ep-daily-meta",
            `${label} · Còn ${source.pending.length}/${source.total} nhiệm vụ`));

        if (source.pending.length === 0) {
            widget.appendChild(node("p", "ep-daily-empty",
                "Bạn đã hoàn thành tất cả nhiệm vụ trong lộ trình hiện tại."));
            return true;
        }

        const list = node("ol", "ep-daily-list");
        source.pending.slice(0, MAX_VISIBLE).forEach(task => {
            const item = node("li", "ep-daily-item");
            item.dataset.activityId = task.activityId;
            const left = node("div", "ep-daily-item-main");
            left.appendChild(node("span", "ep-daily-week", `Tuần ${task.week}`));
            left.appendChild(node("strong", "ep-daily-topic", task.topic));
            if (task.skill && task.skill !== task.topic) {
                left.appendChild(node("small", "ep-daily-skill", task.skill));
            }
            item.appendChild(left);

            const hours = Number(task.hours);
            if (task.hours !== null && task.hours !== undefined &&
                task.hours !== "" && Number.isFinite(hours) && hours > 0) {
                item.appendChild(node("span", "ep-daily-hours", `${hours} giờ`));
            }
            list.appendChild(item);
        });
        widget.appendChild(list);
        widget.appendChild(node("p", "ep-daily-note",
            "Danh sách được lấy từ lộ trình hiện tại, không phải lịch có hạn nộp."));
        return true;
    }

    let initialized = false;
    function start() {
        if (initialized) return;
        initialized = true;
        render();

        window.addEventListener("edupath:progress-updated", render);
        window.addEventListener("hashchange", render);
        window.addEventListener("pageshow", render);
        window.addEventListener("focus", render);
        window.addEventListener("storage", render);

        const nav = document.getElementById("epMainNav");
        nav?.addEventListener("click", event => {
            const target = event.target.closest?.('a[data-page="home"]');
            if (target) render();
        });
    }

    window.EduPathDailyTasks = Object.freeze({ getSource, render });
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", start, { once: true });
    } else {
        start();
    }
})();
/* ===== END EDUPATH_DAILY_TASKS_V1 ===== */
