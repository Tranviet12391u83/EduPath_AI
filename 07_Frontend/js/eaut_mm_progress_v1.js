(function () {
  "use strict";

  if (window.EduPathMMProgressV1) return;

  const SESSION_KEY = "edupath_active_student_v1";
  const PREFIX = "edupath_mm_roadmap_v1:student:";
  const HOST_ID = "epMMProgressDashboardV1";

  function student() {
    const raw = sessionStorage.getItem(SESSION_KEY);
    if (!raw) return "";

    try {
      const value = JSON.parse(raw);

      if (
        typeof value === "string" ||
        typeof value === "number"
      ) {
        return String(value);
      }

      if (value && typeof value === "object") {
        return String(
          value.studentId ||
          value.student_id ||
          value.id ||
          ""
        );
      }
    } catch (_) {
      return raw;
    }

    return "";
  }

  function findRecord() {
    const bridge = window.EduPathMultiMajorRoadmapBridge;
    if (!bridge?.load) return null;

    const studentId = student();
    if (!studentId) return null;

    const prefix = PREFIX + studentId + ":";

    const records = [];

    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);

      if (!key?.startsWith(prefix)) continue;

      const major = key.slice(prefix.length);
      const record = bridge.load(major);

      if (record?.planId && record?.roadmap?.weeks) {
        records.push({ major, record });
      }
    }

    records.sort((a, b) =>
      String(b.record.savedAt || "").localeCompare(
        String(a.record.savedAt || "")
      )
    );

    return records[0] || null;
  }

  function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, char => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;"
    })[char]);
  }

  function render() {
    if (location.hash !== "#progress") return false;

    const progress = window.EduPathProgress;
    const selected = findRecord();

    if (!progress?.load || !selected) return false;

    const page = document.querySelector(
      '[data-ep-page="progress"]'
    );

    if (!page) return false;

    const { major, record } = selected;
    const weeks = record.roadmap.weeks;

    const saved = progress.load(record.planId);

    const rows = weeks.map((week, index) => {
      const tasks = Array.isArray(week.tasks)
        ? week.tasks
        : [];

      const completed = tasks.filter(task =>
        saved[task.task_id] === true
      ).length;

      return {
        week: week.week ?? index + 1,
        total: tasks.length,
        completed
      };
    });

    const total = rows.reduce(
      (sum, row) => sum + row.total, 0
    );

    const completed = rows.reduce(
      (sum, row) => sum + row.completed, 0
    );

    const remaining = total - completed;

    const percent = progress.calculate
      ? progress.calculate(completed, total)
      : total
        ? Math.round(completed / total * 100)
        : 0;

    let host = document.getElementById(HOST_ID);

    if (!host) {
      host = document.createElement("section");
      host.id = HOST_ID;
      host.className = "eaut-card";
      host.style.marginTop = "24px";
      page.appendChild(host);
    }

    if (host.parentElement !== page) {
      page.appendChild(host);
    }

    host.innerHTML = `
      <h2>Tiến độ Multi-Major</h2>
      <p>Ngành ${escapeHTML(major)} · ${rows.length} tuần</p>

      <div class="ep-progress-stats">
        <div class="ep-progress-stat">
          <span>Tổng nhiệm vụ</span>
          <strong>${total}</strong>
        </div>
        <div class="ep-progress-stat">
          <span>Đã hoàn thành</span>
          <strong>${completed}</strong>
        </div>
        <div class="ep-progress-stat">
          <span>Còn lại</span>
          <strong>${remaining}</strong>
        </div>
        <div class="ep-progress-stat">
          <span>Tiến độ</span>
          <strong>${percent}%</strong>
        </div>
      </div>

      <section class="ep-progress-panel">
        <h3>Tiến độ tổng thể</h3>

        <div class="ep-progress-track">
          <div class="ep-progress-fill"
               style="width:${percent}%"></div>
        </div>

        <h3>Tiến độ theo tuần</h3>

        ${rows.map(row => {
          const rate = row.total
            ? Math.round(
                row.completed / row.total * 100
              )
            : 0;

          return `
            <div class="ep-progress-week">
              <span>Tuần ${escapeHTML(row.week)}</span>

              <div class="ep-progress-track">
                <div class="ep-progress-fill"
                     style="width:${rate}%"></div>
              </div>

              <small>
                ${row.completed}/${row.total}
              </small>
            </div>
          `;
        }).join("")}
      </section>
    `;

    host.dataset.major = major;
    host.dataset.planId = record.planId;
    host.dataset.completed = String(completed);
    host.dataset.total = String(total);

    console.info(
      "[EduPath MM Progress] PASS",
      major,
      completed + "/" + total
    );

    return true;
  }

  function schedule() {
    setTimeout(render, 100);
    setTimeout(render, 500);
  }

  window.addEventListener("hashchange", schedule);
  window.addEventListener("pageshow", schedule);

  document.addEventListener(
    "DOMContentLoaded",
    schedule
  );

  document.addEventListener("change", event => {
    if (
      event.target?.matches?.(
        '#epMMTaskTracker input[type="checkbox"]'
      )
    ) {
      setTimeout(render, 100);
    }
  });

  window.EduPathMMProgressV1 = {
    version: "1.0",
    render
  };

  if (document.readyState !== "loading") {
    schedule();
  }
})();