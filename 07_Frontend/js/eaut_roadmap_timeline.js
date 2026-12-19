/* ===== EDUPATH_ROADMAP_TIMELINE_V1 ===== */
(() => {
    "use strict";

    const TARGETS = {
        IT: "itRoadmapResult",
        THERMAL: "thermalRoadmapResult"
    };

    const cssClass = "ep-roadmap-timeline";

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        }[char]));
    }

    function readData(major) {
        if (!Object.hasOwn(TARGETS, major)) return null;

        const plan = window.EduPathRoadmapStore?.load?.(major);

        if (!plan || !Array.isArray(plan.roadmap?.weeks)) {
            return null;
        }

        const progress =
            window.EduPathProgress?.load?.(plan.planId) || {};

        return { plan, progress };
    }

    function renderActivity(activity, weekNumber, index, progress) {
        const key = `W${weekNumber}_A${index + 1}`;
        const completed = progress[key] === true;

        return `
            <article class="ep-timeline-task ${completed ? "is-done" : ""}">
                <div class="ep-timeline-task-header">
                    <span class="ep-timeline-check" aria-hidden="true">
                        ${completed ? "✓" : "○"}
                    </span>
                    <div>
                        <strong>${escapeHTML(activity.topic || activity.skill_name || "Nhiệm vụ")}</strong>
                        <small>${escapeHTML(activity.skill_name || "")}</small>
                    </div>
                    <span class="ep-timeline-hours">
                        ${escapeHTML(activity.hours ?? 0)} giờ
                    </span>
                </div>

                <div class="ep-timeline-task-details">
                    <p><b>Mục tiêu:</b> ${escapeHTML(activity.learning_objective || "")}</p>
                    <p><b>Hoạt động:</b> ${escapeHTML(activity.learning_activity || activity.activity || "")}</p>
                    <p><b>Sản phẩm:</b> ${escapeHTML(activity.assessment_deliverable || activity.deliverable || "")}</p>
                    <p><b>Tiêu chí:</b> ${escapeHTML(activity.assessment_criteria || "")}</p>
                </div>
            </article>
        `;
    }

    function renderWeek(week, progress) {
        const number = Number(week.week);
        const activities = Array.isArray(week.activities)
            ? week.activities
            : [];

        const completed = activities.filter((_, index) =>
            progress[`W${number}_A${index + 1}`] === true
        ).length;

        const total = activities.length;

        const status = total > 0 && completed === total
            ? "Hoàn thành"
            : completed > 0
                ? "Đang thực hiện"
                : "Chưa bắt đầu";

        const percent = total > 0
            ? Math.round(completed / total * 100)
            : 0;

        return `
            <details class="ep-timeline-week"
                ${completed > 0 && completed < total ? "open" : ""}>
                <summary class="ep-timeline-week-summary">
                    <span class="ep-timeline-week-icon" aria-hidden="true">
                        ${completed === total && total > 0 ? "✓" : number}
                    </span>

                    <span class="ep-timeline-week-info">
                        <strong>Tuần ${escapeHTML(number)}</strong>
                        <small>${escapeHTML(status)} · ${completed}/${total} nhiệm vụ · ${escapeHTML(week.total_hours ?? 0)} giờ</small>
                    </span>

                    <span class="ep-timeline-week-percent">
                        ${percent}%
                    </span>
                </summary>

                <div class="ep-timeline-week-content">
                    <div class="ep-timeline-progress"
                        role="progressbar"
                        aria-label="Tiến độ tuần ${escapeHTML(number)}"
                        aria-valuemin="0"
                        aria-valuemax="100"
                        aria-valuenow="${percent}">
                        <span style="width:${percent}%"></span>
                    </div>

                    ${activities.map((activity, index) =>
                        renderActivity(activity, number, index, progress)
                    ).join("")}
                </div>
            </details>
        `;
    }

    function renderHTML(major) {
        const data = readData(major);
        if (!data) return null;

        const { plan, progress } = data;
        const weeks = plan.roadmap.weeks;

        const total = weeks.reduce(
            (sum, week) => sum +
                (Array.isArray(week.activities)
                    ? week.activities.length
                    : 0),
            0
        );

        const completed = weeks.reduce(
            (sum, week) => sum +
                (Array.isArray(week.activities)
                    ? week.activities.filter((_, index) =>
                        progress[`W${week.week}_A${index + 1}`] === true
                    ).length
                    : 0),
            0
        );

        const percent = total > 0
            ? Math.round(completed / total * 100)
            : 0;

        const majorLabel = major === "IT"
            ? "Công nghệ thông tin"
            : "Công nghệ kỹ thuật nhiệt";

        return `
            <div class="${cssClass}" data-major="${major}">
                <header class="ep-timeline-header">
                    <div>
                        <h2>Lộ trình học tập — ${majorLabel}</h2>
                        <p>${weeks.length} tuần · ${total} nhiệm vụ</p>
                    </div>
                    <strong class="ep-timeline-overall-percent">
                        ${percent}%
                    </strong>
                </header>

                <div class="ep-timeline-overall-progress"
                    role="progressbar"
                    aria-label="Tiến độ toàn bộ lộ trình"
                    aria-valuemin="0"
                    aria-valuemax="100"
                    aria-valuenow="${percent}">
                    <span style="width:${percent}%"></span>
                </div>

                <p class="ep-timeline-overall-count">
                    Đã hoàn thành ${completed}/${total} nhiệm vụ
                </p>

                <div class="ep-timeline-weeks">
                    ${weeks.map(week =>
                        renderWeek(week, progress)
                    ).join("")}
                </div>
            </div>
        `;
    }

    function render(major) {
        if (!Object.hasOwn(TARGETS, major)) return false;

        const target = document.getElementById(TARGETS[major]);
        const html = renderHTML(major);

        if (!target || !html) return false;

        // Chỉ thay thế Timeline do chính module tạo ra.
        // Không xóa giao diện Roadmap hiện tại.
        const existing = target.querySelector(
            "." + cssClass
        );

        if (existing) {
            existing.outerHTML = html;
        } else {
            target.insertAdjacentHTML("beforeend", html);
        }

        return true;
    }

    window.EduPathRoadmapTimeline = Object.freeze({
        render,
        renderHTML,
        readData
    });
})();
/* ===== END EDUPATH_ROADMAP_TIMELINE_V1 ===== */