(() => {
  "use strict";

  if (window.EduPathUnifiedMajorSelectorV2?.version === "2.0.0") {
    return;
  }

  const VERSION = "2.0.0";
  const HOST_ID = "epUnifiedMajorSelectorV2";

  function studentId() {
    const raw = sessionStorage.getItem(
      "edupath_active_student_v1"
    );

    if (!raw) return "";

    let value;

    try {
      value = JSON.parse(raw);
    } catch {
      value = raw;
    }

    return String(
      value && typeof value === "object"
        ? value.studentId ??
          value.student_id ??
          value.id ??
          ""
        : value ?? ""
    );
  }

  function storageKey() {
    const id = studentId();

    return id
      ? `edupath_unified_selected_major_v2:student:${id}`
      : null;
  }

  function discover() {
    const id = studentId();

    if (!id) return [];

    const results = [];

    const sources = [
      {
        prefix: `edupath_mm_roadmap_v1:student:${id}:`,
        type: "MULTI_MAJOR"
      },
      {
        prefix: `edupath_eaut_roadmap_v1:student:${id}:`,
        type: "LEGACY"
      }
    ];

    for (const source of sources) {
      for (const key of Object.keys(localStorage)) {
        if (!key.startsWith(source.prefix)) continue;

        try {
          const data = JSON.parse(localStorage.getItem(key));

          if (!data?.planId || !Array.isArray(data?.roadmap?.weeks)) {
            continue;
          }

          results.push({
            major: key.slice(source.prefix.length),
            type: source.type,
            planId: data.planId,
            weeks: data.roadmap.weeks.length
          });
        } catch (error) {
          console.warn("[Major Selector] Invalid record:", key);
        }
      }
    }

    return results;
  }

  function selected() {
    const key = storageKey();

    if (!key) return null;

    const value = sessionStorage.getItem(key);
    const records = discover();

    return records.find(record =>
      record.major === value
    ) || records[0] || null;
  }

  function select(major) {
    const key = storageKey();
    const records = discover();

    if (!key) return false;

    const record = records.find(item =>
      item.major === major
    );

    if (!record) return false;

    sessionStorage.setItem(key, major);

    render();

    window.dispatchEvent(
      new CustomEvent("edupath:major-selected", {
        detail: {
          major: record.major,
          type: record.type,
          planId: record.planId
        }
      })
    );

    return true;
  }

  function render() {
    if (location.hash !== "#progress") return false;

    const dashboard = document.getElementById(
      "epMMProgressDashboardV1"
    );

    const legacy = document.getElementById(
      "epProgressDashboard"
    );

    const anchor = dashboard || legacy;

    if (!anchor?.parentElement) return false;

    let host = document.getElementById(HOST_ID);

    if (!host) {
      host = document.createElement("div");
      host.id = HOST_ID;
      anchor.parentElement.insertBefore(host, anchor);
    }

    const records = discover();
    const current = selected();

    host.replaceChildren();

    const label = document.createElement("label");
    label.textContent = "Ngành học: ";
    label.setAttribute("for", "epUnifiedMajorSelect");

    const selectElement = document.createElement("select");
    selectElement.id = "epUnifiedMajorSelect";

    for (const record of records) {
      const option = document.createElement("option");

      option.value = record.major;
      option.textContent =
        `${record.major} (${record.type})`;

      selectElement.appendChild(option);
    }

    if (current) {
      selectElement.value = current.major;
    }

    selectElement.addEventListener("change", event => {
      select(event.target.value);
    });

    host.append(label, selectElement);

    return true;
  }

  window.EduPathUnifiedMajorSelectorV2 = {
    version: VERSION,
    studentId,
    discover,
    selected,
    select,
    render
  };

  window.addEventListener("hashchange", () => {
    setTimeout(render, 250);
  });

  window.addEventListener("pageshow", () => {
    setTimeout(render, 250);
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => {
      setTimeout(render, 300);
    });
  } else {
    setTimeout(render, 300);
  }

  console.log("[EduPath] Unified Major Selector V2 ready");
})();