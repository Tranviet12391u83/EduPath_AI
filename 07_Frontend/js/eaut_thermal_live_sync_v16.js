(() => {
  "use strict";

  const VERSION = "1.6.0";

  let timer = null;
  let running = false;
  let lastSignature = "";
  let lastResult = null;

  function context() {
    const selector = window.EduPathUnifiedMajorSelectorV2;
    const progress = window.EduPathProgress;

    if (
      !selector ||
      !progress ||
      typeof progress.load !== "function"
    ) return null;

    const studentId = String(selector.studentId?.() || "");
    const selected = selector.selected?.();

    if (
      !studentId ||
      selected?.major !== "THERMAL" ||
      !selected.planId
    ) return null;

    const plans = selector.discover?.() || [];

    const valid = plans.some(plan =>
      plan.major === "THERMAL" &&
      plan.type === "LEGACY" &&
      plan.planId === selected.planId
    );

    if (!valid) return null;

    return {
      studentId,
      planId: selected.planId,
      progress
    };
  }

  function snapshot(ctx) {
    const saved = ctx.progress.load(ctx.planId);

    const completedIds = Object.keys(saved)
      .filter(id =>
        /^W[1-8]_A[1-3]$/.test(id) &&
        saved[id] === true
      )
      .sort();

    return {
      completedIds,
      completed: completedIds.length,
      total: 24,
      percent: Math.round(
        completedIds.length / 24 * 100
      )
    };
  }

  function sync() {
    if (running) return lastResult;

    const ctx = context();

    if (!ctx) {
      lastSignature = "";
      lastResult = {
        status: "SKIP",
        reason: "NO_VALID_THERMAL_SELECTION"
      };
      return lastResult;
    }

    running = true;

    try {
      const state = snapshot(ctx);

      const signature = [
        ctx.studentId,
        ctx.planId,
        ...state.completedIds
      ].join("|");

      const changed = signature !== lastSignature;
      lastSignature = signature;

      if (location.hash === "#roadmap") {
        const renderer =
          window.EduPathLegacyRoadmapRendererV1;

        const stats =
          window.EduPathLegacyRoadmapStatsV14;

        if (changed) {
          const host = document.getElementById(
            "epLegacyRoadmapRendererV1"
          );

          const samePlan =
            host &&
            host.dataset.studentId === ctx.studentId &&
            host.dataset.major === "THERMAL" &&
            host.dataset.planId === ctx.planId;

          if (!samePlan) {
            renderer?.render?.();
          }
        }

        stats?.render?.();
      }

      if (location.hash === "#progress" && changed) {
        const controller =
          window.EduPathProgressControllerV2;

        if (typeof controller?.render === "function") {
          controller.render();
        }
      }

      lastResult = {
        status: "PASS",
        major: "THERMAL",
        planId: ctx.planId,
        studentId: ctx.studentId,
        completed: state.completed,
        total: state.total,
        percent: state.percent,
        changed
      };

      return lastResult;
    } catch (error) {
      lastResult = {
        status: "FAIL",
        reason: String(error.message || error)
      };

      console.error("[EduPath Thermal V1.6]", error);
      return lastResult;
    } finally {
      running = false;
    }
  }

  function schedule() {
    if (timer !== null) clearTimeout(timer);

    timer = setTimeout(() => {
      timer = null;
      sync();
    }, 100);
  }

  [
    "hashchange",
    "pageshow",
    "focus",
    "edupath:major-selected",
    "edupath:roadmap-updated",
    "edupath:progress-updated"
  ].forEach(name =>
    window.addEventListener(name, schedule)
  );

  window.addEventListener("storage", event => {
    if (
      event.key?.startsWith("edupath_eaut_progress_v1:") ||
      event.key?.startsWith("edupath_active_student")
    ) schedule();
  });

  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) schedule();
  });

  window.EduPathThermalLiveSyncV16 = {
    version: VERSION,
    sync,
    schedule,
    status: () => lastResult
  };

  schedule();
})();