/* ===== EDUPATH_LEARNING_ANALYTICS_1I4_FINAL =====
 * Read-only Home learning analytics. No synthetic data or date inference.
 * Sources: EduPathStudentProfile, EduPathRoadmapStore, EduPathProgress.
 */
(() => {
    "use strict";

    const ID = "epLearningAnalytics";
    const SVG_NS = "http://www.w3.org/2000/svg";
    const MAJORS = { IT: "Công nghệ thông tin", THERMAL: "Công nghệ kỹ thuật nhiệt" };

    function element(tag, className, text) {
        const result = document.createElement(tag);
        if (className) result.className = className;
        if (text !== undefined) result.textContent = String(text);
        return result;
    }

    function svgElement(tag, attrs = {}, text) {
        const node = document.createElementNS(SVG_NS, tag);
        Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, String(value)));
        if (text !== undefined) node.textContent = String(text);
        return node;
    }

    const format = value => new Intl.NumberFormat("vi-VN", {
        maximumFractionDigits: 1
    }).format(value);

    function getData() {
        const major = window.EduPathStudentProfile?.getMajor?.();
        if (!Object.prototype.hasOwnProperty.call(MAJORS, major)) {
            return { status: "NO_PROFILE" };
        }
        const store = window.EduPathRoadmapStore;
        const progressAPI = window.EduPathProgress;
        if (typeof store?.load !== "function" || typeof progressAPI?.load !== "function") {
            return { status: "UNAVAILABLE", major };
        }
        const record = store.load(major);
        if (!record || typeof record.planId !== "string" ||
            !Array.isArray(record.roadmap?.weeks) || !record.roadmap.weeks.length) {
            return { status: "NO_ROADMAP", major };
        }
        const progress = progressAPI.load(record.planId);
        const weeks = [];
        const usedWeeks = new Set();
        let total = 0;
        let completed = 0;
        let plannedHours = 0;
        let donePlannedHours = 0;
        let missingHours = false;

        for (const week of record.roadmap.weeks) {
            const weekId = Number(week?.week ?? week?.week_number);
            const activities = week?.activities;
            if (!Number.isInteger(weekId) || weekId < 1 || usedWeeks.has(weekId) ||
                !Array.isArray(activities)) {
                return { status: "INVALID_ROADMAP", major };
            }
            usedWeeks.add(weekId);
            let weekCompleted = 0;
            for (let i = 0; i < activities.length; i++) {
                const item = activities[i];
                const isDone = progress[`W${weekId}_A${i + 1}`] === true;
                total++;
                if (isDone) { completed++; weekCompleted++; }

                const raw = item?.hours;
                const hours = raw === null || raw === undefined || raw === "" ? NaN : Number(raw);
                if (!Number.isFinite(hours) || hours < 0) {
                    missingHours = true;
                } else {
                    plannedHours += hours;
                    if (isDone) donePlannedHours += hours;
                }
            }
            weeks.push({ week: weekId, completed: weekCompleted, total: activities.length });
        }

        if (!total) return { status: "INVALID_ROADMAP", major };
        weeks.sort((a, b) => a.week - b.week);
        let accumulated = 0;
        for (const week of weeks) {
            accumulated += week.completed;
            week.cumulative = accumulated;
            week.cumulativePercent = accumulated / total * 100;
        }
        return {
            status: "READY", major, planId: record.planId, weeks, total, completed,
            plannedHours: missingHours ? null : plannedHours,
            donePlannedHours: missingHours ? null : donePlannedHours,
            activeWeeks: weeks.filter(week => week.completed > 0).length
        };
    }

    function ensureWidget() {
        const dashboard = document.getElementById("personalDashboardSection");
        if (!dashboard) return null;
        let widget = document.getElementById(ID);
        if (widget) return dashboard.contains(widget) ? widget : null;
        widget = element("section", "ep-learning-analytics");
        widget.id = ID;
        widget.setAttribute("aria-labelledby", "epAnalyticsTitle");
        // Insert after the completed feature 01, without changing its contents.
        const daily = document.getElementById("epDailyTasks");
        if (daily && dashboard.contains(daily)) {
            daily.insertAdjacentElement("afterend", widget);
        } else {
            dashboard.appendChild(widget);
        }
        return widget;
    }

    function metric(label, value, caption) {
        const card = element("article", "ep-la-metric");
        card.appendChild(element("span", "ep-la-metric-label", label));
        card.appendChild(element("strong", "ep-la-metric-number", value));
        card.appendChild(element("small", "ep-la-metric-detail", caption));
        return card;
    }

    function sectionHeading(title, description) {
        const group = element("div", "ep-la-chart-head");
        group.appendChild(element("h4", "", title));
        group.appendChild(element("p", "", description));
        return group;
    }

    function renderBars(data) {
        const panel = element("div", "ep-la-chart-panel ep-la-week-panel");
        panel.appendChild(sectionHeading("Nhiệm vụ theo tuần", "Mỗi cột thể hiện nhiệm vụ đã hoàn thành và còn lại trong tuần tương ứng."));
        const legend = element("div", "ep-la-legend");
        for (const [kind, name] of [["completed", "Đã hoàn thành"], ["remaining", "Chưa hoàn thành"]]) {
            const item = element("span", "ep-la-legend-item");
            item.appendChild(element("i", `ep-la-swatch ep-la-swatch-${kind}`));
            item.appendChild(document.createTextNode(name));
            legend.appendChild(item);
        }
        panel.appendChild(legend);

        const scroller = element("div", "ep-la-bars-scroll");
        scroller.setAttribute("tabindex", "0");
        scroller.setAttribute("role", "region");
        scroller.setAttribute("aria-label", "Biểu đồ nhiệm vụ theo tuần, cuộn ngang nếu cần");
        const bars = element("div", "ep-la-bars");
        bars.style.setProperty("--ep-week-count", data.weeks.length);
        bars.style.setProperty("--ep-bars-min", `${Math.max(480, data.weeks.length * 65)}px`);
        const maxTasks = Math.max(1, ...data.weeks.map(week => week.total));

        for (const week of data.weeks) {
            const col = element("div", "ep-la-bar-column");
            col.setAttribute("aria-label", `Tuần ${week.week}: ${week.completed}/${week.total} nhiệm vụ`);
            col.appendChild(element("span", "ep-la-bar-count", `${week.completed}/${week.total}`));
            const track = element("div", "ep-la-bar-track");
            const stack = element("div", "ep-la-bar-stack");
            stack.style.height = `${Math.max(week.total ? 4 : 0, week.total / maxTasks * 100)}%`;
            if (week.total) {
                const remain = element("div", "ep-la-bar-remaining");
                remain.style.height = `${(week.total - week.completed) / week.total * 100}%`;
                const done = element("div", "ep-la-bar-completed");
                done.style.height = `${week.completed / week.total * 100}%`;
                stack.append(remain, done);
            }
            track.appendChild(stack);
            col.append(track, element("span", "ep-la-week-label", `T${week.week}`));
            bars.appendChild(col);
        }
        scroller.appendChild(bars);
        panel.appendChild(scroller);
        return panel;
    }

    function renderCumulative(data) {
        const panel = element("div", "ep-la-chart-panel ep-la-cumulative-panel");
        panel.appendChild(sectionHeading("Tiến độ tích lũy", "So sánh số nhiệm vụ hoàn thành với mục tiêu tích lũy của lộ trình."));
        const legend = element("div", "ep-la-legend ep-la-line-legend");
        for (const [kind, name] of [["actual", "Đã hoàn thành"], ["target", "Mục tiêu theo lộ trình"]]) {
            const item = element("span", "ep-la-legend-item");
            item.appendChild(element("i", `ep-la-line-swatch ep-la-line-swatch-${kind}`));
            item.appendChild(document.createTextNode(name));
            legend.appendChild(item);
        }
        panel.appendChild(legend);
        const plot = element("div", "ep-la-line-wrap");
        const svg = svgElement("svg", {
            viewBox: "0 0 720 220", preserveAspectRatio: "xMidYMid meet", role: "img",
            "aria-label": `Tiến độ tích lũy ${data.completed}/${data.total} nhiệm vụ; đường thực tế chỉ tới tuần có nhiệm vụ hoàn thành, đường mục tiêu thể hiện phân bổ theo lộ trình`
        });
        svg.appendChild(svgElement("title", {}, "So sánh tiến độ thực tế và mục tiêu theo tuần"));
        const left = 48, right = 696, top = 16, bottom = 182;
        const y = percent => bottom - percent / 100 * (bottom - top);
        const x = index => data.weeks.length === 1 ? (left + right) / 2 : left + (right - left) * index / (data.weeks.length - 1);
        for (const tick of [0, 25, 50, 75, 100]) {
            svg.appendChild(svgElement("line", {x1:left,y1:y(tick),x2:right,y2:y(tick),class:"ep-la-gridline"}));
            svg.appendChild(svgElement("text", {x:left-9,y:y(tick)+4,"text-anchor":"end",class:"ep-la-axis-label"}, `${tick}%`));
        }
        const makePath = points => points.map(([px,py],i) => `${i ? "L" : "M"}${px.toFixed(2)},${py.toFixed(2)}`).join(" ");
        let planned = 0;
        const targets = data.weeks.map((week,i) => {
            planned += week.total;
            return [x(i), y(planned / data.total * 100)];
        });
        svg.appendChild(svgElement("path", {d:makePath(targets),class:"ep-la-target-line"}));
        // A saved completion is not a timestamp: do not claim a calendar-based learning history.
        const lastActiveIndex = data.weeks.reduce((last,week,i) => week.completed > 0 ? i : last, -1);
        const actual = data.weeks.slice(0,lastActiveIndex+1).map((week,i) => [x(i),y(week.cumulativePercent)]);
        if (actual.length) {
            const line = makePath(actual);
            const area = line + ` L${actual[actual.length-1][0].toFixed(2)},${bottom} L${actual[0][0].toFixed(2)},${bottom} Z`;
            svg.appendChild(svgElement("path", {d:area,class:"ep-la-area"}));
            svg.appendChild(svgElement("path", {d:line,class:"ep-la-line"}));
        }
        data.weeks.forEach((week,i) => {
            const target = svgElement("circle", {cx:x(i),cy:targets[i][1],r:3.5,class:"ep-la-target-dot"});
            target.appendChild(svgElement("title", {}, `Tuần ${week.week}: mục tiêu ${format(targets[i] && data.weeks.slice(0,i+1).reduce((s,w)=>s+w.total,0) / data.total * 100)}%`));
            svg.appendChild(target);
            if (i <= lastActiveIndex) {
                const dot = svgElement("circle", {cx:x(i),cy:y(week.cumulativePercent),r:5,class:"ep-la-dot"});
                dot.appendChild(svgElement("title", {}, `Tuần ${week.week}: hoàn thành ${week.completed}/${week.total} nhiệm vụ; lũy kế ${week.cumulative}/${data.total} (${format(week.cumulativePercent)}%)`));
                svg.appendChild(dot);
            }
            svg.appendChild(svgElement("text", {x:x(i),y:203,"text-anchor":"middle",class:"ep-la-axis-label"}, `T${week.week}`));
        });
        plot.appendChild(svg);
        panel.appendChild(plot);
        panel.appendChild(element("p", "ep-la-footnote", lastActiveIndex < 0
            ? "Chưa có nhiệm vụ hoàn thành. Đường nét đứt là mục tiêu theo lộ trình, không phải tiến độ thực tế."
            : "Đường liền chỉ hiển thị đến tuần cuối có nhiệm vụ hoàn thành; các điểm trước đó là lũy kế theo thứ tự tuần, không phải lịch sử học theo ngày. Di chuột vào điểm để xem chi tiết."));
        return panel;
    }

    function renderTable(data) {
        const details = element("details", "ep-la-details");
        details.appendChild(element("summary", "", "Xem bảng số liệu từng tuần"));
        const scroller = element("div", "ep-la-table-scroll");
        const table = element("table", "ep-la-table");
        const thead = element("thead");
        const headRow = element("tr");
        for (const heading of ["Tuần", "Hoàn thành", "Tổng", "Lũy kế", "Tiến độ toàn lộ trình"]) {
            headRow.appendChild(element("th", "", heading));
        }
        thead.appendChild(headRow);
        const body = element("tbody");
        for (const week of data.weeks) {
            const row = element("tr");
            for (const content of [
                `Tuần ${week.week}`, String(week.completed), String(week.total),
                String(week.cumulative), `${format(week.cumulativePercent)}%`
            ]) row.appendChild(element("td", "", content));
            body.appendChild(row);
        }
        table.append(thead, body);
        scroller.appendChild(table);
        details.appendChild(scroller);
        return details;
    }

    function render() {
        const widget = ensureWidget();
        if (!widget) return false;
        // Only replace nodes managed by this module.
        widget.replaceChildren();
        const heading = element("div", "ep-la-heading");
        const titleGroup = element("div");
        const title = element("h3", "ep-la-title", "Hoạt động học tập");
        title.id = "epAnalyticsTitle";
        titleGroup.append(title, element("p", "ep-la-subtitle", "Phân tích tiến độ theo tuần học trong lộ trình của bạn"));
        heading.appendChild(titleGroup);
        widget.appendChild(heading);

        const data = getData();
        widget.dataset.status = data.status;
        if (data.status !== "READY") {
            const messages = {
                NO_PROFILE: "Hãy tạo hồ sơ để xem phân tích học tập phù hợp với ngành của bạn.",
                NO_ROADMAP: "Chưa có lộ trình đã lưu. Tạo lộ trình IT hoặc Nhiệt để bắt đầu theo dõi.",
                INVALID_ROADMAP: "Dữ liệu lộ trình chưa hợp lệ. Vui lòng kiểm tra lại lộ trình đã lưu.",
                UNAVAILABLE: "Chưa thể đọc dữ liệu tiến độ. Hãy tải lại trang và thử lại."
            };
            widget.appendChild(element("p", "ep-la-empty", messages[data.status] || "Chưa có dữ liệu hợp lệ."));
            return true;
        }

        widget.dataset.major = data.major;
        widget.dataset.planId = data.planId;
        heading.appendChild(element("span", "ep-la-major-badge",
            `${data.major === "IT" ? "IT" : "NHIỆT"} · ${data.weeks.length} tuần`));

        const metrics = element("div", "ep-la-metrics");
        metrics.appendChild(metric("Nhiệm vụ hoàn thành", `${data.completed}/${data.total}`,
            `${format(data.completed / data.total * 100)}% lộ trình`));
        metrics.appendChild(metric("Tuần có tiến độ", `${data.activeWeeks}/${data.weeks.length}`,
            "Tuần có ít nhất một nhiệm vụ hoàn thành"));
        metrics.appendChild(metric("Giờ dự kiến của nhiệm vụ đã xong",
            data.plannedHours === null ? "—" : `${format(data.donePlannedHours)}/${format(data.plannedHours)} giờ`,
            "Khối lượng theo kế hoạch, không phải giờ học thực tế"));
        widget.appendChild(metrics);

        const charts = element("div", "ep-la-charts");
        charts.append(renderBars(data), renderCumulative(data));
        widget.append(charts, renderTable(data));
        const footer = element("div", "ep-la-footer");
        footer.appendChild(element("p", "", `Nguồn: lộ trình ${MAJORS[data.major]} hiện tại · cập nhật theo trạng thái nhiệm vụ đã lưu.`));
        const link = element("a", "ep-la-link", "Xem toàn bộ tiến độ");
        link.href = "#progress";
        footer.appendChild(link);
        widget.appendChild(footer);
        return true;
    }

    let started = false;
    function init() {
        if (started) return;
        started = true;
        render();
        for (const eventName of ["edupath:progress-updated", "hashchange", "pageshow", "focus", "storage"]) {
            window.addEventListener(eventName, render);
        }
        document.getElementById("epMainNav")?.addEventListener("click", event => {
            if (event.target.closest?.('a[data-page="home"]')) render();
        });
    }

    window.EduPathLearningAnalytics = Object.freeze({ getData, render });
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init, { once: true });
    } else {
        init();
    }
})();
/* ===== END EDUPATH_LEARNING_ANALYTICS_1I4B_V1 ===== */
