/* EDUPATH ADVISOR ALERTS 1P4K12.1
   Demo alerts only. No real student data.
*/
(() => {
  "use strict";

  const ADVISOR_KEY = "edupath_advisor_demo_v1";
  const STUDENT_KEY = "edupath_active_student_v1";
  const DASH_ID = "epAdvisorDashboard1P4K10";
  const PANEL_ID = "epAdvisorAlerts1P4K12";

  // Matches the existing K11 demo dataset.
  const alerts = [
    {
      id: "SV-DEMO-01",
      name: "Sinh viên mẫu 01",
      progress: 35
    },
    {
      id: "SV-DEMO-05",
      name: "Sinh viên mẫu 05",
      progress: 40
    },
    {
      id: "SV-DEMO-09",
      name: "Sinh viên mẫu 09",
      progress: 48
    }
  ].map(student => ({
    ...student,
    priority: student.progress < 40
      ? "high"
      : "medium"
  }));

  function create(tag, className, content) {
    const element = document.createElement(tag);

    if (className) element.className = className;

    if (content !== undefined) {
      element.textContent = content;
    }

    return element;
  }

  function installStyles() {
    if (document.getElementById("epK12Styles")) return;

    const style = document.createElement("style");
    style.id = "epK12Styles";

    style.textContent = `
      #${PANEL_ID} {
        margin: 20px 0;
        padding: 20px;
        border: 1px solid rgba(150,140,220,.35);
        border-radius: 16px;
        background: rgba(130,140,180,.08);
        box-sizing: border-box;
        min-width: 0;
      }

      #${PANEL_ID} .ep-k12-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        flex-wrap: wrap;
        gap: 12px;
        margin-bottom: 16px;
      }

      #${PANEL_ID} .ep-k12-header h3 {
        margin: 0 0 6px;
      }

      #${PANEL_ID} .ep-k12-description {
        margin: 0;
        font-size: 13px;
        opacity: .75;
      }

      #${PANEL_ID} .ep-k12-count {
        padding: 8px 12px;
        border-radius: 999px;
        border: 1px solid rgba(220,165,75,.5);
        font-size: 13px;
        font-weight: 700;
      }

      #${PANEL_ID} .ep-k12-filter {
        margin: 14px 0;
      }

      #${PANEL_ID} .ep-k12-filter label {
        display: block;
        margin-bottom: 8px;
      }

      #${PANEL_ID} .ep-k12-filter select {
        width: 100%;
        box-sizing: border-box;
        padding: 10px;
        border: 1px solid rgba(150,140,220,.45);
        border-radius: 10px;
        background: transparent;
        color: inherit;
        font: inherit;
      }

      #${PANEL_ID} .ep-k12-filter option {
        color: #202a4d;
        background: white;
      }

      #${PANEL_ID} .ep-k12-list {
        display: grid;
        grid-template-columns:
          repeat(auto-fit, minmax(min(100%,220px),1fr));
        gap: 12px;
      }

      #${PANEL_ID} .ep-k12-alert {
        min-width: 0;
        padding: 16px;
        border: 1px solid rgba(150,140,220,.3);
        border-radius: 12px;
        background: rgba(130,140,180,.08);
      }

      #${PANEL_ID} .ep-k12-alert[data-priority="high"] {
        border-left: 4px solid #dc726b;
      }

      #${PANEL_ID} .ep-k12-alert[data-priority="medium"] {
        border-left: 4px solid #d5a34e;
      }

      #${PANEL_ID} .ep-k12-alert h4 {
        margin: 0 0 6px;
      }

      #${PANEL_ID} .ep-k12-alert p {
        margin: 8px 0;
        font-size: 13px;
      }

      #${PANEL_ID} .ep-k12-priority {
        display: inline-block;
        margin: 8px 0;
        font-weight: 700;
        font-size: 13px;
      }

      #${PANEL_ID} .ep-k12-progress {
        width: 100%;
        height: 12px;
        accent-color: #9581ff;
      }

      #${PANEL_ID} .ep-k12-open {
        margin-top: 10px;
        padding: 10px 14px;
        border: 1px solid #9581ff;
        border-radius: 10px;
        background: transparent;
        color: inherit;
        cursor: pointer;
      }

      #${PANEL_ID} .ep-k12-open:hover {
        background: rgba(149,129,255,.14);
      }

      #${PANEL_ID} .ep-k12-notice {
        margin-top: 14px;
        font-size: 13px;
        opacity: .8;
      }

      @media (max-width: 650px) {
        #${PANEL_ID} {
          padding: 14px;
        }
      }
    `;

    document.head.appendChild(style);
  }

  function openStudent(id) {
    const filter = document.getElementById(
      "epAdvisorFilter1P4K10"
    );

    const search = document.getElementById(
      "epAdvisorSearch1P4K11"
    );

    const tbody = document.getElementById(
      "epAdvisorTableBody1P4K10"
    );

    if (!filter || !search || !tbody) return;

    filter.value = "Tất cả";
    filter.dispatchEvent(
      new Event("change", { bubbles: true })
    );

    search.value = id;
    search.dispatchEvent(
      new Event("input", { bubbles: true })
    );

    const row = [...tbody.querySelectorAll("tr")]
      .find(item =>
        item.cells[0]?.textContent.trim() === id
      );

    if (!row) return;

    row.click();

    const detail = document.getElementById(
      "epAdvisorDetail1P4K11"
    );

    if (detail && !detail.hidden) {
      detail.scrollIntoView({
        behavior: "smooth",
        block: "nearest"
      });
    }
  }

  function init() {
    const advisor = sessionStorage.getItem(ADVISOR_KEY);

    if (!/^gv\d{8}$/i.test(advisor || "")) return;
    if (sessionStorage.getItem(STUDENT_KEY)) return;

    const dashboard = document.getElementById(DASH_ID);

    if (!dashboard) return;
    if (document.getElementById(PANEL_ID)) return;

    // K11 must already be initialized.
    if (!document.getElementById(
      "epAdvisorSearch1P4K11"
    )) {
      return;
    }

    installStyles();

    const panel = create("section");
    panel.id = PANEL_ID;

    const header = create("div", "ep-k12-header");

    const heading = create("div");
    heading.append(
      create("h3", "", "Cảnh báo sinh viên cần hỗ trợ"),
      create(
        "p",
        "ep-k12-description",
        "Cảnh báo minh họa dựa trên dữ liệu K11."
      )
    );

    const count = create(
      "span",
      "ep-k12-count",
      alerts.length + " cần hỗ trợ"
    );

    count.id = "epK12AlertCount";

    header.append(heading, count);

    const filterBox = create(
      "div",
      "ep-k12-filter"
    );

    const label = create(
      "label",
      "",
      "Lọc mức độ cảnh báo"
    );

    label.htmlFor = "epK12PriorityFilter";

    const filter = document.createElement("select");
    filter.id = "epK12PriorityFilter";

    [
      ["all", "Tất cả cảnh báo"],
      ["high", "Ưu tiên cao"],
      ["medium", "Cần theo dõi"]
    ].forEach(([value, text]) => {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = text;
      filter.append(option);
    });

    filterBox.append(label, filter);

    const list = create("div", "ep-k12-list");
    list.id = "epK12AlertList";

    function renderAlerts() {
      list.replaceChildren();

      const selected = alerts.filter(student =>
        filter.value === "all" ||
        student.priority === filter.value
      );

      selected.forEach(student => {
        const card = create("article", "ep-k12-alert");
        card.dataset.priority = student.priority;

        const priorityText =
          student.priority === "high"
            ? "Ưu tiên cao"
            : "Cần theo dõi";

        const suggestion =
          student.priority === "high"
            ? "Đề xuất Demo: ưu tiên trao đổi về kế hoạch học tập."
            : "Đề xuất Demo: theo dõi và hỗ trợ học tập.";

        const progress = document.createElement("progress");
        progress.className = "ep-k12-progress";
        progress.max = 100;
        progress.value = student.progress;

        const button = create(
          "button",
          "ep-k12-open",
          "Xem hồ sơ"
        );

        button.type = "button";
        button.dataset.epK12Open = student.id;

        button.addEventListener("click", () => {
          openStudent(student.id);
        });

        card.append(
          create("h4", "", student.name),
          create("p", "", "Mã: " + student.id),
          create("p", "ep-k12-priority", priorityText),
          create(
            "p",
            "",
            "Tiến độ Demo: " + student.progress + "%"
          ),
          progress,
          create("p", "", suggestion),
          button
        );

        list.append(card);
      });

      count.textContent =
        selected.length + " cảnh báo";
    }

    filter.addEventListener("change", renderAlerts);
    renderAlerts();

    const notice = create(
      "p",
      "ep-k12-notice",
      "Chỉ sử dụng dữ liệu giả lập. " +
      "Cảnh báo không phản ánh kết quả học tập thực tế."
    );

    panel.append(header, filterBox, list, notice);

    const stats = dashboard.querySelector(".ep-k10-stats");

    if (stats) {
      stats.insertAdjacentElement("afterend", panel);
    } else {
      dashboard.append(panel);
    }

    console.log(
      "EduPath Advisor Alerts 1P4K12.1 loaded"
    );
  }

  if (document.readyState === "loading") {
    document.addEventListener(
      "DOMContentLoaded",
      init,
      { once: true }
    );
  } else {
    init();
  }

  window.EduPathAdvisorAlerts1P4K12 =
    Object.freeze({ refresh: init });
})();