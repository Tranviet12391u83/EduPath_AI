/* EDUPATH MULTIMAJOR ROADMAP BRIDGE V1 */
(function () {
  "use strict";

  if (window.EduPathMultiMajorRoadmapBridge) return;

  const PREFIX = "edupath_mm_roadmap_v1:";
  const HISTORY = "edupath_mm_roadmap_history_v1:";
  const SESSION = "edupath_active_student_v1";

  function student() {
    const id = sessionStorage.getItem(SESSION);
    return /^\d{8}$/.test(id || "") ? id : null;
  }

  function validMajor(major) {
    return /^[A-Z][A-Z_]*$/.test(major) &&
      major !== "IT" && major !== "THERMAL";
  }

  function key(major) {
    const id = student();
    return id && validMajor(major)
      ? PREFIX + "student:" + id + ":" + major
      : null;
  }

  function historyKey(major, planId) {
    const id = student();
    return id && validMajor(major)
      ? HISTORY + "student:" + id + ":" + major + ":" + planId
      : null;
  }

  function planId(major, answers, duration, roadmap) {
    const identity = JSON.stringify({
      major,
      answers,
      duration,
      weeks: roadmap.weeks.map(w => ({
        week: w.week,
        tasks: w.tasks.map(t => ({
          task_id: t.task_id,
          skill: t.skill,
          title: t.title,
          description: t.description
        }))
      }))
    });

    const bytes = new TextEncoder().encode(identity);
    let hash = 2166136261;

    for (const byte of bytes) {
      hash ^= byte;
      hash = Math.imul(hash, 16777619);
    }

    return "mm_" + major + "_" +
      (hash >>> 0).toString(16).padStart(8, "0");
  }

  function validRoadmap(major, duration, data) {
    if (!validMajor(major) ||
        ![4, 8, 12].includes(duration) ||
        data?.major_id !== major ||
        data?.duration_weeks !== duration ||
        !Array.isArray(data.weeks) ||
        data.weeks.length !== duration) {
      return false;
    }

    const ids = new Set();

    for (const week of data.weeks) {
      if (!Array.isArray(week.tasks) ||
          week.tasks.length !== 3) return false;

      for (const task of week.tasks) {
        if (typeof task.task_id !== "string" ||
            ids.has(task.task_id)) return false;

        ids.add(task.task_id);
      }
    }

    return ids.size === duration * 3;
  }

  function load(major) {
    const k = key(major);
    if (!k) return null;

    try {
      const record = JSON.parse(
        localStorage.getItem(k) || "null"
      );

      if (record?.version !== 1 ||
          record?.major !== major ||
          record?.studentId !== student() ||
          !record?.planId ||
          !validRoadmap(
            major,
            record.duration,
            record.roadmap
          )) return null;

      return record;
    } catch (error) {
      console.warn("[MM Bridge] Load failed:", error);
      return null;
    }
  }

  function capture(major, answers, duration, roadmap, host) {
    const id = student();
    if (!id) {
      throw new Error(
        "Can dang nhap tai khoan sinh vien de luu lo trinh."
      );
    }

    if (!validRoadmap(major, duration, roadmap)) {
      throw new Error("Invalid Multi-Major roadmap");
    }

    if (!window.EduPathProgress?.setCompleted) {
      throw new Error("Progress module unavailable");
    }

    const newPlanId = planId(
      major, answers, duration, roadmap
    );

    const record = {
      version: 1,
      studentId: id,
      major,
      planId: newPlanId,
      duration,
      answers: { ...answers },
      savedAt: new Date().toISOString(),
      roadmap
    };

    const currentKey = key(major);
    const archiveKey = historyKey(major, newPlanId);

    const previousCurrent = localStorage.getItem(currentKey);
    const previousArchive = localStorage.getItem(archiveKey);

    try {
      localStorage.setItem(
        archiveKey, JSON.stringify(record)
      );
      localStorage.setItem(
        currentKey, JSON.stringify(record)
      );
    } catch (error) {
      try {
        if (previousArchive === null) {
          localStorage.removeItem(archiveKey);
        } else {
          localStorage.setItem(
            archiveKey, previousArchive
          );
        }

        if (previousCurrent === null) {
          localStorage.removeItem(currentKey);
        } else {
          localStorage.setItem(
            currentKey, previousCurrent
          );
        }
      } catch (rollbackError) {
        console.error(
          "[MM Bridge] Storage rollback failed:",
          rollbackError
        );
      }

      throw error;
    }

    decorate(record, host);
    window.dispatchEvent(new CustomEvent(
      "edupath:mm-roadmap-saved",
      { detail: { major, planId: newPlanId } }
    ));

    return record;
  }

  function decorate(record, host) {
    if (!host) return false;

    host.querySelector("#epMMTaskTracker")?.remove();

    const progressApi = window.EduPathProgress;
    const section = document.createElement("section");
    section.id = "epMMTaskTracker";
    section.style.marginTop = "20px";

    const heading = document.createElement("h3");
    heading.textContent = "Theo dõi nhiệm vụ học tập";
    section.appendChild(heading);

    const summary = document.createElement("p");
    section.appendChild(summary);

    const tasks = record.roadmap.weeks.flatMap(
      week => week.tasks.map(task => ({
        ...task,
        week: week.week
      }))
    );

    function refresh() {
      const completed = tasks.filter(task =>
        progressApi.isCompleted(
          record.planId, task.task_id
        )
      ).length;

      summary.textContent =
        "Đã hoàn thành " + completed +
        "/" + tasks.length + " nhiệm vụ";
    }

    for (const task of tasks) {
      const label = document.createElement("label");
      label.style.display = "flex";
      label.style.gap = "10px";
      label.style.alignItems = "flex-start";
      label.style.margin = "10px 0";

      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = progressApi.isCompleted(
        record.planId, task.task_id
      );

      const description = document.createElement("span");
      description.textContent =
        "Tuần " + task.week + " - " +
        (task.skill || task.title || task.task_id);

      checkbox.addEventListener("change", () => {
        const ok = progressApi.setCompleted(
          record.planId,
          task.task_id,
          checkbox.checked
        );

        if (!ok) {
          checkbox.checked = !checkbox.checked;
          console.warn("[MM Bridge] Progress save failed");
        }

        refresh();
      });

      label.append(checkbox, description);
      section.appendChild(label);
    }

    refresh();
    host.appendChild(section);
    return true;
  }

  function restore(major, host) {
    const record = load(major);
    if (!record) return false;

    const renderer = window.EduPathMultiMajorResultsV1;
    if (!renderer?.render) return false;

    if (!renderer.render(
      "roadmap", record.roadmap, host
    )) return false;

    return decorate(record, host);
  }

  window.EduPathMultiMajorRoadmapBridge =
    Object.freeze({
      version: "1.0.0",
      load,
      capture,
      restore,
      planId
    });
})();