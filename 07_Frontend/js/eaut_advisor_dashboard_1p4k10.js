/* EDUPATH ADVISOR DASHBOARD 1P4K10
   Demo only. No real student data.
*/
(() => {
  "use strict";

  const KEY = "edupath_advisor_demo_v1";
  const STUDENT = "edupath_active_student_v1";
  const CARD = "epAdvisorDemoCard1P4K8";

  const demoStudents = [
    { id: "SV-DEMO-01", name: "Sinh viên mẫu 01", status: "Cần hỗ trợ" },
    { id: "SV-DEMO-02", name: "Sinh viên mẫu 02", status: "Đang theo dõi" },
    { id: "SV-DEMO-03", name: "Sinh viên mẫu 03", status: "Đã hoàn thành" },
    { id: "SV-DEMO-04", name: "Sinh viên mẫu 04", status: "Đang theo dõi" },
    { id: "SV-DEMO-05", name: "Sinh viên mẫu 05", status: "Cần hỗ trợ" },
    { id: "SV-DEMO-06", name: "Sinh viên mẫu 06", status: "Đang theo dõi" },
    { id: "SV-DEMO-07", name: "Sinh viên mẫu 07", status: "Đã hoàn thành" },
    { id: "SV-DEMO-08", name: "Sinh viên mẫu 08", status: "Đang theo dõi" },
    { id: "SV-DEMO-09", name: "Sinh viên mẫu 09", status: "Cần hỗ trợ" },
    { id: "SV-DEMO-10", name: "Sinh viên mẫu 10", status: "Đang theo dõi" },
    { id: "SV-DEMO-11", name: "Sinh viên mẫu 11", status: "Đã hoàn thành" },
    { id: "SV-DEMO-12", name: "Sinh viên mẫu 12", status: "Đã hoàn thành" }
  ];

  const style = document.createElement("style");
  style.id = "epAdvisorDashboardStyle1P4K10";
  style.textContent = `
    #${CARD} .ep-k10-heading {
      margin-bottom: 20px;
    }
    #${CARD} .ep-k10-subtitle {
      opacity: .75;
      margin-top: 6px;
    }
    #${CARD} .ep-k10-stats {
      display: grid;
      grid-template-columns: repeat(4, minmax(0,1fr));
      gap: 12px;
      margin: 20px 0;
    }
    #${CARD} .ep-k10-stat,
    #${CARD} .ep-k10-section {
      padding: 18px;
      border: 1px solid rgba(150,140,220,.25);
      border-radius: 14px;
      background: rgba(130,140,180,.09);
    }
    #${CARD} .ep-k10-stat strong {
      display: block;
      font-size: 26px;
      margin-top: 8px;
    }
    #${CARD} .ep-k10-section {
      margin-top: 16px;
    }
    #${CARD} .ep-k10-table-wrap {
      overflow-x: auto;
    }
    #${CARD} table {
      width: 100%;
      border-collapse: collapse;
      margin-top: 12px;
    }
    #${CARD} th,
    #${CARD} td {
      text-align: left;
      padding: 12px;
      border-bottom: 1px solid rgba(150,140,220,.2);
    }
    #${CARD} select,
    #${CARD} textarea {
      width: 100%;
      box-sizing: border-box;
      margin-top: 12px;
      padding: 11px;
      border-radius: 10px;
      border: 1px solid #9581ff;
      background: transparent;
      color: inherit;
      font: inherit;
    }
    #${CARD} select option {
      color: #202a4d;
      background: #fff;
    }
    #${CARD} textarea {
      min-height: 100px;
      resize: vertical;
    }
    #${CARD} .ep-k10-note {
      font-size: 13px;
      opacity: .75;
    }
    @media(max-width:750px) {
      #${CARD} .ep-k10-stats {
        grid-template-columns: repeat(2,minmax(0,1fr));
      }
    }
  `;
  document.head.appendChild(style);

  function make(tag, className, content) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (content !== undefined) el.textContent = content;
    return el;
  }

  function renderDashboard() {
    const id = sessionStorage.getItem(KEY);

    if (!/^gv\d{8}$/i.test(id || "")) return;
    if (sessionStorage.getItem(STUDENT)) return;

    const card = document.getElementById(CARD);
    if (!card) return;

    if (card.querySelector("#epAdvisorDashboard1P4K10")) {
      return;
    }

    const oldLogout = [...card.querySelectorAll("button")]
      .find(button =>
        button.textContent.includes("Thoát chế độ Cố vấn")
      );

    const dashboard = make("div");
    dashboard.id = "epAdvisorDashboard1P4K10";

    const heading = make("div", "ep-k10-heading");
    heading.append(
      make("h2", "", "Bảng điều khiển Cố vấn học tập"),
      make("p", "ep-k10-subtitle", "Mã Cố vấn: " + id),
      make("p", "ep-k10-note",
        "Chế độ Demo — chỉ sử dụng dữ liệu sinh viên giả lập.")
    );

    const stats = make("div", "ep-k10-stats");

    [
      ["Sinh viên mẫu", demoStudents.length],
      ["Cần hỗ trợ", demoStudents.filter(s =>
        s.status === "Cần hỗ trợ").length],
      ["Đang theo dõi", demoStudents.filter(s =>
        s.status === "Đang theo dõi").length],
      ["Đã hoàn thành", demoStudents.filter(s =>
        s.status === "Đã hoàn thành").length]
    ].forEach(([label, count]) => {
      const box = make("div", "ep-k10-stat");
      box.append(
        make("span", "", label),
        make("strong", "", String(count))
      );
      stats.append(box);
    });

    const section = make("section", "ep-k10-section");
    section.append(
      make("h3", "", "Danh sách sinh viên mẫu")
    );

    const filter = document.createElement("select");
    filter.id = "epAdvisorFilter1P4K10";

    ["Tất cả", "Cần hỗ trợ", "Đang theo dõi", "Đã hoàn thành"]
      .forEach(value => {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = value;
        filter.append(option);
      });

    const wrap = make("div", "ep-k10-table-wrap");
    const table = document.createElement("table");
    const thead = document.createElement("thead");
    const headerRow = document.createElement("tr");

    ["Mã", "Sinh viên", "Trạng thái"].forEach(label => {
      headerRow.append(make("th", "", label));
    });

    thead.append(headerRow);

    const tbody = document.createElement("tbody");
    tbody.id = "epAdvisorTableBody1P4K10";

    function updateRows() {
      tbody.replaceChildren();

      demoStudents
        .filter(student =>
          filter.value === "Tất cả" ||
          student.status === filter.value
        )
        .forEach(student => {
          const tr = document.createElement("tr");

          [student.id, student.name, student.status]
            .forEach(value => {
              tr.append(make("td", "", value));
            });

          tbody.append(tr);
        });
    }

    filter.addEventListener("change", updateRows);
    updateRows();

    table.append(thead, tbody);
    wrap.append(table);
    section.append(filter, wrap);

    const notes = make("section", "ep-k10-section");
    notes.append(
      make("h3", "", "Ghi chú tư vấn — Demo")
    );

    const textarea = document.createElement("textarea");
    textarea.placeholder =
      "Nhập ghi chú thử nghiệm (không lưu dữ liệu)...";

    notes.append(
      textarea,
      make("p", "ep-k10-note",
        "Ghi chú chỉ tồn tại trên giao diện hiện tại.")
    );

    dashboard.append(heading, stats, section, notes);

    if (oldLogout) {
      oldLogout.remove();
      dashboard.append(oldLogout);
    }

    card.replaceChildren(dashboard);
  }

  function init() {
    renderDashboard();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, {
      once: true
    });
  } else {
    init();
  }

  window.EduPathAdvisorDashboard1P4K10 =
    Object.freeze({ refresh: renderDashboard });
})();