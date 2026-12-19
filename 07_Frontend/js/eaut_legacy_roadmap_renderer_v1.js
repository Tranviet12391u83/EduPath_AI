(() => {
  "use strict";

  const VERSION = "1.3.0";
  const HOST_ID = "epLegacyRoadmapRendererV1";

  let timer = null;

  function selector() {
    return window.EduPathUnifiedMajorSelectorV2;
  }

  function studentId() {
    return String(selector()?.studentId?.() || "");
  }

  function selected() {
    return selector()?.selected?.() || null;
  }

  function roadmapPage() {
    return document.querySelector(
      '[data-ep-page="roadmap"]'
    );
  }

  function load() {
    const student = studentId();
    const record = selected();

    if (!/^\d{8}$/.test(student)) return null;
    if (!record || record.type !== "LEGACY") return null;

    const discovered = selector()?.discover?.() || [];

    const verified = discovered.find(item =>
      item.major === record.major &&
      item.type === "LEGACY" &&
      item.planId === record.planId
    );

    if (!verified) return null;

    const key =
      `edupath_eaut_roadmap_v1:student:${student}:${record.major}`;

    let saved;

    try {
      saved = JSON.parse(localStorage.getItem(key));
    } catch {
      return null;
    }

    const roadmap = saved?.roadmap || saved;
    const planId = roadmap?.planId || saved?.planId;

    if (planId !== verified.planId) return null;
    if (!Array.isArray(roadmap?.weeks)) return null;

    return {
      student,
      major: verified.major,
      planId,
      roadmap
    };
  }

  function element(tag, text, className) {
    const node = document.createElement(tag);

    if (text !== undefined && text !== null) {
      node.textContent = String(text);
    }

    if (className) node.className = className;

    return node;
  }

  function activityTitle(activity, index) {
    if (typeof activity === "string") return activity;

    return String(
      activity?.title ||
      activity?.name ||
      activity?.task ||
      activity?.activity ||
      activity?.description ||
      `Hoạt động ${index + 1}`
    );
  }

  function render() {
    if (location.hash !== "#roadmap") {
      return { status: "SKIP", reason: "NOT_ROADMAP" };
    }

    const page = roadmapPage();

    if (!page) {
      return { status: "WARN", reason: "PAGE_MISSING" };
    }

    const data = load();
    let host = document.getElementById(HOST_ID);

    if (!data) {
      if (host) host.remove();

      return {
        status: "SKIP",
        reason: "NO_VERIFIED_LEGACY_SELECTION"
      };
    }

    const weeks = data.roadmap.weeks;

    const total = weeks.reduce((sum, week) => {
      return sum + (
        Array.isArray(week.activities)
          ? week.activities.length
          : 0
      );
    }, 0);

    if (!host) {
      host = document.createElement("section");
      host.id = HOST_ID;
      host.style.marginTop = "24px";
    }

    const fragment = document.createDocumentFragment();

    const heading = element(
      "h2",
      `Lộ trình học tập – ${data.major}`
    );

    fragment.appendChild(heading);

    fragment.appendChild(
      element(
        "p",
        `${weeks.length} tuần · ${total} hoạt động`
      )
    );

    const notice = element(
      "p",
      "Các hoạt động được hiển thị ở chế độ chỉ đọc. " +
      "Trạng thái hoàn thành được quản lý tại trang Tiến độ."
    );

    notice.style.opacity = "0.8";
    fragment.appendChild(notice);

    weeks.forEach((week, weekIndex) => {
      const details = document.createElement("details");
      details.style.margin = "12px 0";
      details.style.padding = "14px";
      details.style.border = "1px solid var(--ep-border, #7775)";
      details.style.borderRadius = "12px";

      if (weekIndex === 0) details.open = true;

      const summary = document.createElement("summary");
      summary.style.cursor = "pointer";
      summary.style.fontWeight = "600";

      const activities = Array.isArray(week.activities)
        ? week.activities
        : [];

      const weekNumber = week.week ?? weekIndex + 1;

      summary.textContent =
        `Tuần ${weekNumber} – ${activities.length} hoạt động`;

      details.appendChild(summary);

      const list = document.createElement("ol");
      list.style.paddingLeft = "24px";
      list.style.marginTop = "12px";

      activities.forEach((activity, index) => {
        const activityId = `W${weekNumber}_A${index + 1}`;

        const item = document.createElement("li");
        item.style.marginBottom = "12px";
        item.dataset.activityId = activityId;

        const label = document.createElement("label");
        label.style.display = "flex";
        label.style.alignItems = "flex-start";
        label.style.gap = "10px";
        label.style.cursor = "pointer";

        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.dataset.activityId = activityId;
        checkbox.style.marginTop = "4px";

        const progress = window.EduPathProgress;

        let completed = false;

        try {
          const saved = progress?.load?.(data.planId) || {};
          completed = saved[activityId] === true;
        } catch (error) {
          console.warn("[EduPath Legacy] Progress load failed", error);
        }

        checkbox.checked = completed;

        const content = document.createElement("span");
        const status = document.createElement("strong");

        status.textContent = completed
          ? "✓ Đã hoàn thành"
          : "○ Chưa hoàn thành";

        const title = document.createElement("span");
        title.textContent = " " + activityTitle(activity, index);

        content.appendChild(status);
        content.appendChild(title);

        label.appendChild(checkbox);
        label.appendChild(content);
        item.appendChild(label);

        item.dataset.completed = String(completed);

        checkbox.addEventListener("change", () => {
          const selector = window.EduPathUnifiedMajorSelectorV2;
          const selected = selector?.selected?.();
          const currentStudent = String(selector?.studentId?.() || "");

          if (
            selected?.major !== data.major ||
            selected?.planId !== data.planId ||
            currentStudent !== data.student
          ) {
            checkbox.checked = !checkbox.checked;
            console.warn("[EduPath Legacy] Student or plan changed");
            return;
          }

          const api = window.EduPathProgress;

          if (typeof api?.setCompleted !== "function") {
            checkbox.checked = !checkbox.checked;
            return;
          }

          const ok = api.setCompleted(
            data.planId,
            activityId,
            checkbox.checked
          );

          if (!ok) {
            checkbox.checked = !checkbox.checked;
            console.warn("[EduPath Legacy] Save failed");
            return;
          }

          const done = checkbox.checked;
          item.dataset.completed = String(done);

          status.textContent = done
            ? "✓ Đã hoàn thành"
            : "○ Chưa hoàn thành";
        });

        list.appendChild(item);
      });

      details.appendChild(list);
      fragment.appendChild(details);
    });

    host.replaceChildren(fragment);

    host.dataset.major = data.major;
    host.dataset.planId = data.planId;
    host.dataset.studentId = data.student;
    host.dataset.total = String(total);
    host.dataset.weeks = String(weeks.length);

    if (host.parentElement !== page) {
      page.appendChild(host);
    }

    // Legacy must not display another major's Multi-Major plan.
    const multiMajor = document.getElementById(
      "epMMRoadmapAutoRestore"
    );

    if (multiMajor) {
      multiMajor.hidden = true;
      multiMajor.style.display = "none";
    }

    return {
      status: "PASS",
      major: data.major,
      planId: data.planId,
      weeks: weeks.length,
      activities: total
    };
  }

  function schedule() {
    if (timer !== null) clearTimeout(timer);

    timer = setTimeout(() => {
      timer = null;

      try {
        const result = render();

        if (result.status === "WARN") {
          console.warn(
            "[EduPath Legacy Roadmap]",
            result
          );
        }
      } catch (error) {
        console.error(
          "[EduPath Legacy Roadmap]",
          error
        );
      }
    }, 450);
  }

  window.EduPathLegacyRoadmapRendererV1 = {
    version: VERSION,
    load,
    render,
    schedule
  };

  window.addEventListener("hashchange", schedule);

  window.addEventListener("edupath:progress-updated", () => {
    // Progress changes are handled by the checkbox and stats modules.
    // Preserve existing checkbox DOM, focus and scroll position.
    const host = document.getElementById(HOST_ID);
    const data = load();

    if (
        location.hash === "#roadmap" &&
        host &&
        data &&
        host.dataset.studentId === data.student &&
        host.dataset.major === data.major &&
        host.dataset.planId === data.planId
    ) {
        const progress = window.EduPathProgress;
        const saved = progress?.load?.(data.planId) || {};

        host.querySelectorAll('input[type="checkbox"][data-activity-id]')
            .forEach(checkbox => {
                const id = checkbox.dataset.activityId;
                const done = saved[id] === true;
                const item = checkbox.closest("li");
                const status = item?.querySelector("label strong");

                checkbox.checked = done;

                if (item) item.dataset.completed = String(done);

                if (status) {
                    status.textContent = done
                        ? "✓ Đã hoàn thành"
                        : "○ Chưa hoàn thành";
                }
            });

        return;
    }

    schedule();
});

  window.addEventListener("storage", event => {
    const data = load();

    if (!data) return;

    const key = `edupath_eaut_progress_v1:${data.planId}`;

    if (event.key === key) schedule();
  });

  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) schedule();
  });

  window.addEventListener("focus", schedule);
  window.addEventListener("pageshow", schedule);
  window.addEventListener("edupath:major-selected", schedule);
  window.addEventListener("edupath:roadmap-updated", schedule);

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", schedule);
  } else {
    schedule();
  }

  console.info(
    "[EduPath] Legacy Roadmap Renderer V1 ready"
  );
})();