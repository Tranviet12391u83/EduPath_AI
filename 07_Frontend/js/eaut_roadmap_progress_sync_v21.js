(() => {
  "use strict";

  const VERSION = "2.1.1";

  let timer = null;
  let lastResult = null;

  function selector() {
    return window.EduPathUnifiedMajorSelectorV2;
  }

  function records() {
    return selector()?.discover?.() || [];
  }

  function roadmapHost() {
    return document.querySelector(
      '[data-ep-page="roadmap"]'
    );
  }

  function validMajor(major, planId) {
    return records().find(record =>
      record.major === major &&
      record.planId === planId
    ) || null;
  }

  function detect() {
    const host = roadmapHost();

    if (!host) {
      return {
        status: "WARN",
        reason: "ROADMAP_HOST_MISSING"
      };
    }

    const candidates = [
      ...host.querySelectorAll(
        "[data-major][data-plan-id]"
      )
    ].filter(el =>
      el.getClientRects().length > 0 &&
      (
        !el.dataset.studentId ||
        el.dataset.studentId === selector()?.studentId?.()
      )
    );

    const matches = [];

    for (const element of candidates) {
      const major = element.dataset.major;
      const planId = element.dataset.planId;

      const record = validMajor(major, planId);

      if (record) {
        matches.push({
          record,
          element
        });
      }
    }

    const unique = [
      ...new Map(
        matches.map(item => [
          item.record.major + ":" + item.record.planId,
          item.record
        ])
      ).values()
    ];

    if (unique.length === 0) {
      return {
        status: "WARN",
        reason: "NO_VERIFIED_ROADMAP_MAJOR"
      };
    }

    if (unique.length > 1) {
      return {
        status: "WARN",
        reason: "AMBIGUOUS_ROADMAP_MAJOR",
        majors: unique.map(item => item.major)
      };
    }

    return {
      status: "PASS",
      record: unique[0]
    };
  }

  function sync() {
    if (location.hash !== "#roadmap") {
      return {
        status: "SKIP",
        reason: "NOT_ROADMAP_ROUTE"
      };
    }

    const result = detect();
    lastResult = result;

    if (result.status !== "PASS") {
      return result;
    }

    const current = selector()?.selected?.();

    if (
      current?.major === result.record.major &&
      current?.planId === result.record.planId
    ) {
      return {
        status: "PASS",
        reason: "ALREADY_SYNCED",
        major: current.major
      };
    }

    const available = selector()?.discover?.() || [];

    const currentValid = available.some(plan =>
      plan.major === current?.major &&
      plan.planId === current?.planId
    );

    // V1.7 FIX: Never override a valid user selection.
    if (currentValid) {
      return {
        status: "PASS",
        reason: "USER_SELECTION_PRESERVED",
        major: current.major
      };
    }

    const ok = selector()?.select?.(
      result.record.major
    );

    return {
      status: ok ? "PASS" : "FAIL",
      reason: ok ? "MAJOR_SYNCED" : "SELECTION_FAILED",
      major: result.record.major
    };
  }

  function schedule() {
    if (timer !== null) {
      clearTimeout(timer);
    }

    timer = setTimeout(() => {
      timer = null;

      try {
        const result = sync();

        if (result.status === "FAIL") {
          console.warn(
            "[EduPath Roadmap Sync V2.1]",
            result
          );
        }
      } catch (error) {
        console.error(
          "[EduPath Roadmap Sync V2.1]",
          error
        );
      }
    }, 350);
  }

  function status() {
    return {
      version: VERSION,
      route: location.hash,
      selected: selector()?.selected?.() || null,
      detected: detect(),
      lastResult
    };
  }

  window.EduPathRoadmapProgressSyncV21 = {
    version: VERSION,
    detect,
    sync,
    schedule,
    status
  };

  window.addEventListener("hashchange", schedule);
  window.addEventListener("pageshow", schedule);

  window.addEventListener(
    "edupath:roadmap-updated",
    schedule
  );

  window.addEventListener(
    "edupath:major-selected",
    () => {
      if (location.hash === "#roadmap") {
        schedule();
      }
    }
  );

  if (document.readyState === "loading") {
    document.addEventListener(
      "DOMContentLoaded",
      schedule
    );
  } else {
    schedule();
  }

  console.log(
    "[EduPath] Roadmap Progress Sync V2.1 ready"
  );
})();