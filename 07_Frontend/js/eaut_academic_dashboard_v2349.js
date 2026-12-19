(() => {
  "use strict";

  const FORM_ID = "epStudentAcademicDataForm";
  const PANEL_ID = "ep-academic-dashboard-v2349";
  const API = "http://127.0.0.1:8000/eaut/cluster";

  const groups = [
    {
      title: "01 — Thông tin học kỳ",
      fields: [
        ["semester", "Học kỳ hiện tại"],
        ["academic_year", "Năm học"]
      ]
    },
    {
      title: "02 — Kết quả học tập",
      fields: [
        ["gpa", "GPA tích lũy (hệ 4)"],
        ["credits", "Số tín chỉ tích lũy"],
        ["credits_expected", "Tín chỉ theo kế hoạch"],
        ["failed_courses", "Số học phần chưa đạt"]
      ]
    },
    {
      title: "03 — Thói quen học tập",
      fields: [
        ["study_hours_per_week", "Giờ tự học mỗi tuần"],
        ["attendance_rate", "Tỷ lệ chuyên cần (%)"],
        ["academic_warning", "Trạng thái cảnh báo học vụ"]
      ]
    },
    {
      title: "04 — Quản lý dữ liệu",
      fields: [
        ["data_source", "Nguồn dữ liệu"],
        ["consent_status", "Quyền sử dụng dữ liệu"]
      ]
    }
  ];

  function element(tag, cls, text) {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text !== undefined) el.textContent = text;
    return el;
  }

  function field(form, name) {
    return form.elements.namedItem(name);
  }

  function number(form, name, min, max, integer = false) {
    const el = field(form, name);

    if (!el || el.value.trim() === "") {
      throw new Error("Vui lòng nhập: " + name);
    }

    const n = Number(el.value);

    if (!Number.isFinite(n) ||
        n < min ||
        n > max ||
        (integer && !Number.isInteger(n))) {
      throw new Error("Giá trị không hợp lệ: " + name);
    }

    return n;
  }

  function getPayload(form) {
    return {
      gpa_4: number(form, "gpa", 0, 4),
      credits_earned: number(form, "credits", 0, 300, true),
      credits_expected: number(
        form, "credits_expected", 1, 300, true
      ),
      failed_courses: number(
        form, "failed_courses", 0, 100, true
      ),
      study_hours_per_week: number(
        form, "study_hours_per_week", 0, 168
      ),
      attendance_rate: number(
        form, "attendance_rate", 0, 100
      ) / 100
    };
  }

  function addBar(parent, label, value, percent) {
    const row = element("div", "ep2349-bar-row");

    const heading = element("div", "ep2349-bar-heading");
    heading.append(
      element("span", "", label),
      element("strong", "", value)
    );

    const track = element("div", "ep2349-bar-track");
    const fill = element("div", "ep2349-bar-fill");

    fill.style.width =
      Math.max(0, Math.min(100, percent)) + "%";

    track.append(fill);
    row.append(heading, track);
    parent.append(row);
  }

  function renderResult(target, data, result) {
    target.replaceChildren();

    const creditPercent =
      data.credits_earned / data.credits_expected * 100;

    target.append(
      element("h3", "", "Kết quả phân tích học tập"),
      element(
        "p",
        "ep2349-note",
        "Các biểu đồ được tính trực tiếp từ dữ liệu bạn nhập."
      )
    );

    addBar(
      target,
      "GPA tích lũy",
      data.gpa_4.toFixed(2) + "/4.00",
      data.gpa_4 / 4 * 100
    );

    addBar(
      target,
      "Tiến độ tín chỉ",
      creditPercent.toFixed(1) + "%",
      creditPercent
    );

    addBar(
      target,
      "Tỷ lệ chuyên cần",
      (data.attendance_rate * 100).toFixed(1) + "%",
      data.attendance_rate * 100
    );

    const notes = element("div", "ep2349-insights");

    notes.append(
      element("h4", "", "Nhận xét dựa trên số liệu")
    );

    const remaining = Math.max(
      0,
      data.credits_expected - data.credits_earned
    );

    const messages = [
      remaining > 0
        ? `Còn ${remaining} tín chỉ so với kế hoạch đã nhập.`
        : "Đã đạt hoặc vượt số tín chỉ theo kế hoạch.",

      data.failed_courses > 0
        ? `Có ${data.failed_courses} học phần chưa đạt. ` +
          "Nên kiểm tra kế hoạch học lại hoặc cải thiện."
        : "Không có học phần chưa đạt theo dữ liệu đã nhập.",

      `Thời gian tự học: ${data.study_hours_per_week} giờ/tuần.`
    ];

    for (const message of messages) {
      notes.append(element("p", "", message));
    }

    target.append(notes);

    const model = element("div", "ep2349-model");

    model.append(
      element("h4", "", "EAUT K-Means Clustering"),
      element(
        "p",
        "",
        "Nhóm học tập: " +
        String(result.cluster_id ?? "Chưa xác định")
      ),
      element(
        "p",
        "",
        "Mô hình: " +
        String(result.model ?? "EAUT K-Means")
      ),
      element(
        "p",
        "ep2349-note",
        "Mô hình thử nghiệm trên dữ liệu tổng hợp, " +
        "chưa được xác thực cho sinh viên EAUT thực tế. " +
        "Không sử dụng kết quả này để kết luận nguy cơ " +
        "bỏ học hoặc cảnh báo học vụ."
      )
    );

    target.append(model);

    target.hidden = false;
  }

  function mount() {
    const form = document.getElementById(FORM_ID);

    if (!form || document.getElementById(PANEL_ID)) {
      return;
    }

    const allFields = groups.flatMap(g => g.fields);

    if (!allFields.every(([name]) => field(form, name))) {
      return;
    }

    const panel = element("section", "ep2349-panel");
    panel.id = PANEL_ID;

    panel.append(
      element("h2", "", "Dữ liệu học thuật EAUT"),
      element(
        "p",
        "ep2349-note",
        "Nhập thông tin học tập để phân tích kết quả và tiến độ."
      )
    );

    for (const group of groups) {
      const section = element("section", "ep2349-group");
      section.append(element("h3", "", group.title));

      const grid = element("div", "ep2349-grid");

      for (const [name, title] of group.fields) {
        const original = field(form, name);

        const wrapper = element("div", "ep2349-field");
        const label = element("label", "", title);

        if (!original.id) {
          original.id = "ep2349-field-" + name;
        }

        label.htmlFor = original.id;

        // Preserve original DOM control and its listeners.
        const oldParent = original.parentElement;

        const previousLabels = [...form.querySelectorAll("label")]
          .filter(l =>
            l.control === original ||
            l.contains(original)
          );

        wrapper.append(label, original);

        for (const oldLabel of previousLabels) {
          if (oldLabel !== label) {
            oldLabel.hidden = true;
          }
        }

        if (
          oldParent &&
          oldParent !== form &&
          oldParent.children.length === 0 &&
          !oldParent.textContent.trim()
        ) {
          oldParent.hidden = true;
        }

        grid.append(wrapper);
      }

      section.append(grid);
      panel.append(section);
    }

    const button = element(
      "button",
      "ep2349-analyze",
      "Phân tích học tập EAUT"
    );

    button.type = "button";

    const status = element("p", "ep2349-status");
    status.setAttribute("role", "status");

    const output = element("section", "ep2349-result");
    output.id = "ep2349-analysis-result";
    output.hidden = true;

    button.addEventListener("click", async () => {
      status.textContent = "";
      output.hidden = true;
      button.disabled = true;
      button.textContent = "Đang phân tích...";

      try {
        const payload = getPayload(form);

        const response = await fetch(API, {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify(payload)
        });

        const result = await response.json();

        if (!response.ok) {
          throw new Error(
            "API HTTP " + response.status
          );
        }

        renderResult(output, payload, result);

        status.textContent =
          "Hoàn thành phân tích thử nghiệm EAUT.";

      } catch (error) {
        status.textContent = error.message;
      } finally {
        button.disabled = false;
        button.textContent = "Phân tích học tập EAUT";
      }
    });

    panel.append(button, status, output);
    form.prepend(panel);

    console.log("PASS - Academic Dashboard V23.49.B2");
  }

  let scheduled = false;

  function schedule() {
    if (scheduled) return;
    scheduled = true;

    queueMicrotask(() => {
      scheduled = false;
      mount();
    });
  }

  function init() {
    mount();

    new MutationObserver(schedule).observe(document.body, {
      childList: true,
      subtree: true
    });

    window.addEventListener("hashchange", schedule);

    window.EduPathAcademicDashboardV2349 = {
      mount,
      getPayload: () => {
        const form = document.getElementById(FORM_ID);
        if (!form) throw new Error("Missing academic form");
        return getPayload(form);
      }
    };
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, {
      once: true
    });
  } else {
    init();
  }
})();