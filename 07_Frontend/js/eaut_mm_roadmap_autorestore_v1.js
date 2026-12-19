(function () {
  "use strict";

  if (window.EduPathMMAutoRestoreV1) return;

  const SESSION_KEY = "edupath_active_student_v1";
  const STORAGE_PREFIX = "edupath_mm_roadmap_v1:student:";
  const HOST_ID = "epMMRoadmapAutoRestore";

  let lastSignature = "";
  let busy = false;

  function student() {
    const raw = sessionStorage.getItem(SESSION_KEY);
    if (!raw) return "";

    try {
      const parsed = JSON.parse(raw);

      if (
        typeof parsed === "string" ||
        typeof parsed === "number"
      ) return String(parsed);

      if (parsed && typeof parsed === "object") {
        return String(
          parsed.studentId ||
          parsed.student_id ||
          parsed.id ||
          ""
        );
      }
    } catch (_) {
      return raw;
    }

    return "";
  }

  function savedMajors(studentId) {
    const prefix = STORAGE_PREFIX + studentId + ":";

    return Object.keys(localStorage)
      .filter(key => key.startsWith(prefix))
      .map(key => key.slice(prefix.length))
      .filter(Boolean);
  }

  function target() {
    const main = document.querySelector(
      "main.eaut-container"
    );

    if (!main) return null;

    const matches = [...main.children].filter(el =>
      el.tagName === "SECTION" &&
      el.classList.contains("eaut-card") &&
      !!el.getClientRects().length &&
      el.textContent.includes("Chọn ngành học")
    );

    return matches.length === 1 ? matches[0] : null;
  }

  function restore() {
    if (busy || location.hash !== "#roadmap") return false;

    const bridge = window.EduPathMultiMajorRoadmapBridge;
    if (!bridge?.load || !bridge?.restore) return false;

    const studentId = student();
    if (!/^\d{8}$/.test(studentId)) return false;

    const page = target();
    if (!page) return false;

    const majors = savedMajors(studentId);

    const records = majors
      .map(major => ({
        major,
        record: bridge.load(major)
      }))
      .filter(item => item.record);

    if (!records.length) return false;

    records.sort((a, b) =>
      String(b.record.savedAt || "").localeCompare(
        String(a.record.savedAt || "")
      )
    );

    const unified = window.EduPathUnifiedMajorSelectorV2;
    const chosen = unified?.selected?.();

    const chosenRecord = records.find(item =>
      item.major === chosen?.major &&
      item.record?.planId === chosen?.planId
    );

    const selected = chosenRecord || records[0];

    // A Legacy selection must not display another major's
    // Multi-Major roadmap.
    if (chosen?.type === "LEGACY") {
      const previousHost = document.getElementById(HOST_ID);
      if (previousHost) {
        previousHost.hidden = true;
        previousHost.style.display = "none";
      }
      return false;
    }
    const signature = [
      studentId,
      selected.major,
      selected.record.planId,
      selected.record.savedAt
    ].join("|");

    let host = document.getElementById(HOST_ID);

    if (
      signature === lastSignature &&
      host &&
      host.isConnected &&
      host.getClientRects().length
    ) return true;

    busy = true;

    try {
      if (!host) {
        host = document.createElement("div");
        host.id = HOST_ID;
        host.style.marginTop = "24px";
      }

      if (host.parentElement !== page) {
        page.appendChild(host);
      }

      host.replaceChildren();

      const ok = bridge.restore(selected.major, host);

      if (!ok) {
        host.remove();
        lastSignature = "";
        return false;
      }

      const boxes = host.querySelectorAll(
        '#epMMTaskTracker input[type="checkbox"]'
      );

      if (
        boxes.length !==
        Number(selected.record.roadmap.total_tasks)
      ) {
        host.remove();
        lastSignature = "";
        return false;
      }

      host.dataset.major = selected.major;
      host.dataset.planId = selected.record.planId;
      host.dataset.studentId = studentId;
      host.hidden = false;
      host.style.display = "";
      lastSignature = signature;

      console.info(
        "[EduPath MM AutoRestore] PASS",
        selected.major,
        boxes.length
      );

      return true;
    } catch (error) {
      console.error(
        "[EduPath MM AutoRestore] FAIL",
        error
      );
      return false;
    } finally {
      busy = false;
    }
  }

  function schedule() {
    setTimeout(restore, 100);
    setTimeout(restore, 500);
  }

  window.addEventListener("hashchange", schedule);

  document.addEventListener(
    "DOMContentLoaded",
    schedule
  );

  window.addEventListener("pageshow", schedule);

  window.EduPathMMAutoRestoreV1 = {
    version: "1.0",
    restore
  };

  if (document.readyState !== "loading") {
    schedule();
  }
})();