(() => {
  "use strict";

  const ROOT_ID = "epAIAnalysisPage";
  const SIDEBAR_ID = "ep-ai-shortcuts-v2348";
  const DASHBOARD_ID = "ep-ai-dashboard-v2348";

  const shortcuts = [
    { label: "Tổng quan", key: "dashboard" },
    { label: "Dữ liệu học thuật", key: "academic" },
    { label: "Phân tích AI", key: "analysis" },
    { label: "Biểu đồ", key: "charts" },
    { label: "Cảnh báo rủi ro", key: "risk" },
    { label: "Đánh giá kỹ năng", key: "skills" }
  ];

  function findSection(root, key) {
    if (key === "dashboard") {
      return document.getElementById(DASHBOARD_ID);
    }

    const headings = [...root.querySelectorAll(
      "h1,h2,h3,h4,h5"
    )];

    const match = {
      academic: /dữ liệu đầu vào|thông tin học thuật/i,
      analysis: /phân tích học thuật|phân tích ai/i,
      charts: /biểu đồ|k-means clustering/i,
      risk: /risk prediction|cảnh báo|rủi ro/i,
      skills: /đánh giá kỹ năng|kỹ năng đa ngành/i
    }[key];

    let heading = headings.find(h => match?.test(h.textContent));

    if (!heading && key === "analysis") {
      return root.querySelector("#academicAnalyzeButton");
    }

    if (!heading && key === "academic") {
      return root.querySelector("#form_admission_grade");
    }

    if (!heading && key === "skills") {
      return root.querySelector("#epMultiMajorSelect");
    }

    return heading;
  }

  function createElement(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
  }

  function getStats() {
    try {
      const data = window.EduPathSkillOverview?.getData?.();

      if (!Array.isArray(data?.groups)) return null;

      const total = data.groups.reduce(
        (n, g) => n + Number(g.total || 0), 0
      );

      const done = data.groups.reduce(
        (n, g) => n + Number(g.done || 0), 0
      );

      if (!Number.isFinite(total) ||
          !Number.isFinite(done) ||
          total < 0 ||
          done < 0 ||
          done > total) return null;

      return {
        major: data.major || "Chưa xác định",
        total,
        done,
        remaining: total - done,
        percent: total
          ? Math.round(done / total * 100)
          : 0
      };
    } catch {
      return null;
    }
  }

  function renderStats() {
    const dashboard = document.getElementById(DASHBOARD_ID);
    if (!dashboard) return;

    const stats = getStats();

    const values = {
      major: stats?.major ?? "Chưa có dữ liệu",
      completed: stats ? `${stats.done}/${stats.total}` : "—",
      remaining: stats ? String(stats.remaining) : "—",
      percent: stats ? `${stats.percent}%` : "—"
    };

    for (const [key, value] of Object.entries(values)) {
      const target = dashboard.querySelector(
        `[data-ep-ai-stat="${key}"]`
      );
      if (target) target.textContent = value;
    }

    const bar = dashboard.querySelector(".ep-ai-progress-fill");
    if (bar) bar.style.width = `${stats?.percent ?? 0}%`;

    const description = dashboard.querySelector(
      ".ep-ai-dashboard-description"
    );

    if (description) {
      description.textContent = stats
        ? `Đã hoàn thành ${stats.done} trong ${stats.total} nhiệm vụ của lộ trình hiện tại.`
        : "Chưa có dữ liệu tiến độ để tổng hợp.";
    }
  }

  function buildDashboard() {
    const section = createElement(
      "section", "ep-ai-dashboard-v2348"
    );

    section.id = DASHBOARD_ID;

    const title = createElement(
      "h2", "", "Tổng quan phân tích học tập"
    );

    const description = createElement(
      "p",
      "ep-ai-dashboard-description",
      "Đang đọc dữ liệu tiến độ..."
    );

    const cards = createElement("div", "ep-ai-stats-grid");

    const definitions = [
      ["major", "Ngành đang phân tích"],
      ["completed", "Nhiệm vụ hoàn thành"],
      ["remaining", "Nhiệm vụ còn lại"],
      ["percent", "Tiến độ học tập"]
    ];

    for (const [key, label] of definitions) {
      const card = createElement("div", "ep-ai-stat-card");
      const caption = createElement(
        "span", "ep-ai-stat-label", label
      );
      const value = createElement(
        "strong", "ep-ai-stat-value", "—"
      );

      value.dataset.epAiStat = key;
      card.append(caption, value);
      cards.append(card);
    }

    const progress = createElement(
      "div", "ep-ai-progress-track"
    );

    const fill = createElement(
      "div", "ep-ai-progress-fill"
    );

    progress.append(fill);

    const note = createElement(
      "p",
      "ep-ai-dashboard-note",
      "Số liệu tổng quan lấy từ tiến độ học tập hiện có. " +
      "Đánh giá AI và cảnh báo rủi ro sẽ hiển thị ở các phần phân tích bên dưới."
    );

    section.append(
      title, description, cards, progress, note
    );

    return section;
  }

  function buildSidebar(root) {
    const aside = createElement(
      "aside", "ep-ai-shortcuts-v2348"
    );

    aside.id = SIDEBAR_ID;
    aside.setAttribute("aria-label", "Lối tắt phân tích AI");

    const heading = createElement(
      "h3", "", "LỐI TẮT AI"
    );

    aside.append(heading);

    for (const item of shortcuts) {
      const button = createElement(
        "button", "ep-ai-shortcut-button", item.label
      );

      button.type = "button";

      button.addEventListener("click", () => {
        const target = findSection(root, item.key);

        if (!target) {
          console.warn(
            "EduPath AI: Chưa tìm thấy mục", item.label
          );
          return;
        }

        target.scrollIntoView({
          behavior: "smooth",
          block: "start"
        });
      });

      aside.append(button);
    }

    return aside;
  }

  function mount() {
    const root = document.getElementById(ROOT_ID);
    if (!root) return;

    if (!root.querySelector(`#${DASHBOARD_ID}`)) {
      root.prepend(buildDashboard());
    }

    if (!document.getElementById(SIDEBAR_ID)) {
      document.body.append(buildSidebar(root));
    }

    renderStats();
  }

  let queued = false;

  function scheduleMount() {
    if (queued) return;
    queued = true;

    queueMicrotask(() => {
      queued = false;

      const root = document.getElementById(ROOT_ID);
      if (!root) return;

      if (!root.querySelector(`#${DASHBOARD_ID}`) ||
          !document.getElementById(SIDEBAR_ID)) {
        mount();
      }
    });
  }

  const observer = new MutationObserver(scheduleMount);

  function init() {
    mount();

    observer.observe(document.body, {
      childList: true,
      subtree: true
    });

    document.addEventListener(
      "edupath:progress-updated", renderStats
    );

    document.addEventListener(
      "edupath:mm-roadmap-saved", renderStats
    );

    window.addEventListener("hashchange", () => {
      scheduleMount();
      renderStats();
    });

    window.EduPathAIDashboardV2348 = {
      refresh: renderStats,
      mount
    };

    console.log("PASS - EduPath AI Dashboard V23.48");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, {
      once: true
    });
  } else {
    init();
  }
})();