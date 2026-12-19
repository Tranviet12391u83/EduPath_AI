(() => {
  "use strict";

  const VERSION = "2.0.0";
  const ROOT_ID = "epUnifiedLegacyProgressV2";
  const MULTI_ID = "epMMProgressDashboardV1";
  const LEGACY_ID = "epProgressDashboard";

  let timer = null;

  const $ = id => document.getElementById(id);

  function selected() {
    return window.EduPathUnifiedMajorSelectorV2?.selected?.() || null;
  }

  function studentId() {
    return window.EduPathUnifiedMajorSelectorV2?.studentId?.() || "";
  }

  function read(key) {
    try {
      return JSON.parse(localStorage.getItem(key) || "null");
    } catch {
      return null;
    }
  }

  function legacyRecord(record) {
    const id = studentId();

    if (!id || !record || record.type !== "LEGACY") {
      return null;
    }

    const key =
      `edupath_eaut_roadmap_v1:student:${id}:${record.major}`;

    const data = read(key);

    if (
      !data ||
      data.planId !== record.planId ||
      !Array.isArray(data.roadmap?.weeks)
    ) {
      return null;
    }

    return data;
  }

  function progressMap(planId) {
    // V1.8.8.19.5: Prefer student-scoped V2 progress.
    // Read only; never create or overwrite progress.
    const id = studentId();

    if (!id || !planId) {
      return {};
    }

    const v2Key =
      `edupath_eaut_progress_v2:student:${id}:${planId}`;

    const v2Raw = localStorage.getItem(v2Key);

    if (v2Raw !== null) {
      const v2 = read(v2Key);

      return v2 &&
        typeof v2 === "object" &&
        !Array.isArray(v2)
          ? v2
          : {};
    }

    // Legacy compatibility: use V1 only when V2 is absent.
    const v1 = read(`edupath_eaut_progress_v1:${planId}`);

    if (!v1 || typeof v1 !== "object" || Array.isArray(v1)) {
      return {};
    }

    return v1;
  }
  function make(tag, text, className) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = String(text);
    if (className) el.className = className;
    return el;
  }

  function renderLegacy(record) {
    const data = legacyRecord(record);
    if (!data) return false;

    const host = document.querySelector(
      '[data-ep-page="progress"].ep-spa-placeholder'
    );

    if (!host) return false;

    let root = $(ROOT_ID);

    if (!root) {
      root = make("section");
      root.id = ROOT_ID;
      host.appendChild(root);
    } else if (root.parentElement !== host) {
      host.appendChild(root);
    }

    const weeks = data.roadmap.weeks;
    const progress = progressMap(data.planId);

    const tasks = weeks.flatMap((week, wi) =>
      (Array.isArray(week.activities) ? week.activities : [])
        .map((activity, ai) => ({
          id: `W${week.week ?? wi + 1}_A${ai + 1}`,
          week: week.week ?? wi + 1,
          name: activity.skill_name ||
                activity.skill_id ||
                `Hoạt động ${ai + 1}`
        }))
    );

    const total = tasks.length;
    const completed = tasks.filter(t => progress[t.id] === true).length;
    const percent = total ? completed / total * 100 : 0;

    root.replaceChildren();

    root.dataset.major = record.major;
    root.dataset.planId = record.planId;
    root.dataset.total = String(total);
    root.dataset.completed = String(completed);

    root.appendChild(make("h2", "Tiến độ học tập"));
    root.appendChild(
      make("p", `Ngành ${record.major} · ${weeks.length} tuần`)
    );

    const stats = make("div", undefined, "ep-progress-stats");

    [
      ["Tổng nhiệm vụ", total],
      ["Đã hoàn thành", completed],
      ["Còn lại", total - completed],
      ["Tiến độ", `${percent.toFixed(1)}%`]
    ].forEach(([label, value]) => {
      const card = make("div", undefined, "ep-progress-stat");
      card.append(make("span", label), make("strong", value));
      stats.appendChild(card);
    });

    root.appendChild(stats);

    const panel = make("section", undefined, "ep-progress-panel");
    panel.appendChild(make("h3", "Tiến độ tổng thể"));

    const track = make("div", undefined, "ep-progress-track");
    const fill = make("div", undefined, "ep-progress-fill");

    fill.style.width = `${percent}%`;
    track.appendChild(fill);
    panel.appendChild(track);

    panel.appendChild(make("h3", "Tiến độ theo tuần"));

    weeks.forEach((week, wi) => {
      const number = week.week ?? wi + 1;
      const items = tasks.filter(t => t.week === number);
      const done = items.filter(t => progress[t.id] === true).length;

      const row = make("div", undefined, "ep-progress-week");
      row.appendChild(
        make("span", `Tuần ${number}: ${done}/${items.length}`)
      );

      const weekTrack = make("div", undefined, "ep-progress-track");
      const weekFill = make("div", undefined, "ep-progress-fill");

      weekFill.style.width = items.length
        ? `${done / items.length * 100}%`
        : "0%";

      weekTrack.appendChild(weekFill);
      row.appendChild(weekTrack);
      panel.appendChild(row);
    });

    root.appendChild(panel);
    return true;
  }

  function apply() {
    if (location.hash !== "#progress") return false;

    const record = selected();
    const multi = $(MULTI_ID);
    const legacy = $(LEGACY_ID);
    const thermal = $(ROOT_ID);

    if (!record) {
      if (multi) multi.style.display = "none";
      if (legacy) legacy.style.display = "none";
      if (thermal) thermal.style.display = "none";
      return false;
    }

    if (record.type === "MULTI_MAJOR") {
      if (thermal) thermal.style.display = "none";
      if (legacy) legacy.style.display = "none";

      const bridgeRecord =
        window.EduPathMultiMajorRoadmapBridge?.load?.(record.major);

      if (
        !bridgeRecord ||
        bridgeRecord.planId !== record.planId
      ) {
        if (multi) multi.style.display = "none";
        return false;
      }

      // The existing Multi-Major renderer is known to work
      // for ELECTRIC. Do not claim other majors are supported
      // until their renderer has been tested.
      if (record.major !== "ELECTRIC") {
        if (multi) multi.style.display = "none";
        console.warn(
          "[Unified V2] Multi-Major renderer not verified:",
          record.major
        );
        return false;
      }

      window.EduPathProgressUnifiedV1?.refresh?.();

      const current = $(MULTI_ID);

      if (current) {
        const valid =
          current.dataset.planId === record.planId;

        current.style.display = valid ? "" : "none";
        return valid;
      }

      return false;
    }

    if (record.type === "LEGACY") {
      const ok = renderLegacy(record);

      if (!ok) return false;

      if (multi) multi.style.display = "none";
      if (legacy) legacy.style.display = "none";

      const root = $(ROOT_ID);
      if (root) root.style.display = "";

      return true;
    }

    return false;
  }

  function schedule() {
    if (timer !== null) clearTimeout(timer);

    timer = setTimeout(() => {
      timer = null;
      try {
        apply();
      } catch (error) {
        console.error("[Unified V2] Render failed:", error);
      }
    }, 400);
  }

  window.EduPathProgressControllerV2 = {
    version: VERSION,
    selected,
    legacyRecord,
    progressMap,
    apply,
    schedule
  };

  window.addEventListener("hashchange", schedule);
  window.addEventListener("pageshow", schedule);
  window.addEventListener("edupath:major-selected", schedule);
  window.addEventListener("edupath:progress-updated", schedule);

  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) schedule();
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", schedule);
  } else {
    schedule();
  }

  console.log("[EduPath] Unified Progress Controller V2 ready");
})();