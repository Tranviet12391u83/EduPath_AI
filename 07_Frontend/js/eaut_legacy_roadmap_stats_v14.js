(() => {
  "use strict";

  const VERSION = "1.4.0";
  const HOST_ID = "epLegacyRoadmapRendererV1";
  const STATS_ID = "epLegacyRoadmapStatsV14";

  let scheduled = false;
  let lastResult = null;

  function currentContext() {
    const selector = window.EduPathUnifiedMajorSelectorV2;
    const progress = window.EduPathProgress;
    const host = document.getElementById(HOST_ID);

    if (
      location.hash !== "#roadmap" ||
      !selector ||
      !progress ||
      !host
    ) return null;

    const selected = selector.selected?.();
    const studentId = String(selector.studentId?.() || "");

    if (
      !studentId ||
      selected?.major !== "THERMAL" ||
      !selected.planId ||
      host.dataset.major !== "THERMAL" ||
      host.dataset.planId !== selected.planId ||
      host.dataset.studentId !== studentId
    ) return null;

    if (typeof progress.load !== "function") return null;

    const items = [
      ...host.querySelectorAll("li[data-activity-id]")
    ];

    if (items.length !== 24) return null;

    const ids = items.map(item => item.dataset.activityId);

    if (
      new Set(ids).size !== 24 ||
      ids.some(id => !/^W[1-8]_A[1-3]$/.test(id))
    ) return null;

    return {
      host,
      items,
      planId: selected.planId,
      studentId,
      progress
    };
  }

  function calculate() {
    const ctx = currentContext();
    if (!ctx) return null;

    const saved = ctx.progress.load(ctx.planId);
    const weeks = [];

    for (let week = 1; week <= 8; week++) {
      const prefix = `W${week}_`;
      const activities = ctx.items.filter(
        item => item.dataset.activityId.startsWith(prefix)
      );

      const completed = activities.filter(
        item => saved[item.dataset.activityId] === true
      ).length;

      weeks.push({
        week,
        completed,
        total: activities.length,
        percent: activities.length
          ? Math.round(completed / activities.length * 100)
          : 0
      });
    }

    const completed = weeks.reduce(
      (sum, week) => sum + week.completed, 0
    );

    return {
      ctx,
      completed,
      total: 24,
      percent: Math.round(completed / 24 * 100),
      weeks
    };
  }

  function element(tag, styles = {}) {
    const node = document.createElement(tag);
    Object.assign(node.style, styles);
    return node;
  }

  function render() {
    const data = calculate();

    if (!data) {
      lastResult = {
        status: "SKIP",
        reason: "NO_VALID_THERMAL_ROADMAP"
      };
      return lastResult;
    }

    let panel = document.getElementById(STATS_ID);

    if (panel && panel.parentElement !== data.ctx.host) {
      panel.remove();
      panel = null;
    }

    if (!panel) {
      panel = element("section", {
        padding: "18px",
        marginBottom: "20px",
        borderRadius: "14px",
        background: "rgba(125,125,125,0.08)",
        border: "1px solid rgba(140,140,140,0.22)"
      });

      panel.id = STATS_ID;
      panel.setAttribute("aria-label", "Thống kê tiến độ THERMAL");

      data.ctx.host.prepend(panel);
    }

    const signature = [
      data.ctx.studentId,
      data.ctx.planId,
      data.completed,
      ...data.weeks.map(w => w.completed)
    ].join("|");

    if (panel.dataset.signature !== signature) {
      panel.replaceChildren();

      const heading = element("h3", {
        margin: "0 0 12px",
        fontSize: "18px"
      });
      heading.textContent = "Tiến độ học tập THERMAL";
      panel.appendChild(heading);

      const total = element("div", {
        fontWeight: "600",
        marginBottom: "10px"
      });

      total.textContent =
        `${data.completed}/${data.total} hoạt động — ${data.percent}%`;

      panel.appendChild(total);

      const mainTrack = element("div", {
        height: "10px",
        borderRadius: "999px",
        overflow: "hidden",
        background: "rgba(140,140,140,0.22)",
        marginBottom: "18px"
      });

      const mainFill = element("div", {
        height: "100%",
        width: `${data.percent}%`,
        borderRadius: "999px",
        background: "#8175e8"
      });

      mainTrack.appendChild(mainFill);
      panel.appendChild(mainTrack);

      const grid = element("div", {
        display: "grid",
        gridTemplateColumns:
          "repeat(auto-fit, minmax(150px, 1fr))",
        gap: "12px"
      });

      for (const week of data.weeks) {
        const card = element("div", {
          padding: "10px",
          borderRadius: "10px",
          background: "rgba(125,125,125,0.07)"
        });

        const label = element("div", {
          fontSize: "13px",
          marginBottom: "7px"
        });

        label.textContent =
          `Tuần ${week.week}: ${week.completed}/${week.total}`;

        const track = element("div", {
          height: "7px",
          borderRadius: "999px",
          overflow: "hidden",
          background: "rgba(140,140,140,0.22)"
        });

        const fill = element("div", {
          width: `${week.percent}%`,
          height: "100%",
          background: "#8175e8",
          borderRadius: "999px"
        });

        track.appendChild(fill);
        card.appendChild(label);
        card.appendChild(track);
        grid.appendChild(card);
      }

      panel.appendChild(grid);
      panel.dataset.signature = signature;
    }

    panel.dataset.completed = String(data.completed);
    panel.dataset.total = String(data.total);
    panel.dataset.percent = String(data.percent);
    panel.dataset.planId = data.ctx.planId;
    panel.dataset.studentId = data.ctx.studentId;

    lastResult = {
      status: "PASS",
      major: "THERMAL",
      planId: data.ctx.planId,
      completed: data.completed,
      total: data.total,
      percent: data.percent,
      weeks: data.weeks
    };

    return lastResult;
  }

  function schedule() {
    if (scheduled) return;

    scheduled = true;

    setTimeout(() => {
      scheduled = false;
      render();
    }, 60);
  }

  window.addEventListener("hashchange", schedule);
  window.addEventListener("pageshow", schedule);
  window.addEventListener("focus", schedule);
  window.addEventListener("edupath:major-selected", schedule);
  window.addEventListener("edupath:roadmap-updated", schedule);
  window.addEventListener("edupath:progress-updated", schedule);

  window.addEventListener("storage", event => {
    if (
      event.key?.startsWith("edupath_eaut_progress_v1:") ||
      event.key?.startsWith("edupath_active_student")
    ) schedule();
  });

  const observer = new MutationObserver(schedule);

  function start() {
    if (!document.body) return;

    observer.observe(document.body, {
      childList: true,
      subtree: true
    });

    schedule();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start, {
      once: true
    });
  } else {
    start();
  }

  window.EduPathLegacyRoadmapStatsV14 = {
    version: VERSION,
    render,
    calculate,
    schedule,
    status: () => lastResult
  };
})();