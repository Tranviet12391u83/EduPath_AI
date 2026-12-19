/* EDUPATH ADVISOR MANAGEMENT 1P4K11.1
   Demo data only. No real student records.
*/
(() => {
  "use strict";

  const ADVISOR_KEY = "edupath_advisor_demo_v1";
  const STUDENT_KEY = "edupath_active_student_v1";
  const DASH_ID = "epAdvisorDashboard1P4K10";

  const statuses = [
    "Cần hỗ trợ",
    "Đang theo dõi",
    "Đã hoàn thành",
    "Đang theo dõi",
    "Cần hỗ trợ",
    "Đang theo dõi",
    "Đã hoàn thành",
    "Đang theo dõi",
    "Cần hỗ trợ",
    "Đang theo dõi",
    "Đã hoàn thành",
    "Đã hoàn thành"
  ];

  const progressValues = [
    35, 60, 100, 65, 40, 70,
    100, 72, 48, 82, 100, 100
  ];

  const students = Array.from(
    { length: 12 },
    (_, index) => {
      const number = String(index + 1).padStart(2, "0");

      return {
        id: "SV-DEMO-" + number,
        name: "Sinh viên mẫu " + number,
        status: statuses[index],
        progress: progressValues[index]
      };
    }
  );

  const byId = new Map(
    students.map(student => [student.id, student])
  );

  function make(tag, text, className) {
    const el = document.createElement(tag);

    if (text !== undefined && text !== null) {
      el.textContent = text;
    }

    if (className) el.className = className;

    return el;
  }

  function addStyles() {
    if (document.getElementById("epK11Styles")) return;

    const style = document.createElement("style");
    style.id = "epK11Styles";

    style.textContent = `
      #${DASH_ID} .ep-k11-search {
        margin: 14px 0;
      }

      #${DASH_ID} .ep-k11-search input {
        display: block;
        width: 100%;
        box-sizing: border-box;
        padding: 12px;
        border: 1px solid rgba(140,130,220,.45);
        border-radius: 10px;
        background: transparent;
        color: inherit;
        font: inherit;
      }

      #${DASH_ID} .ep-k11-count {
        margin-top: 8px;
        font-size: 13px;
        opacity: .75;
      }

      #${DASH_ID} #epAdvisorTableBody1P4K10 tr {
        cursor: pointer;
      }

      #${DASH_ID} #epAdvisorTableBody1P4K10 tr:hover {
        background: rgba(140,130,220,.12);
      }

      #${DASH_ID} #epAdvisorTableBody1P4K10 tr:focus-visible {
        outline: 2px solid #9581ff;
        outline-offset: -2px;
      }

      #${DASH_ID} .ep-k11-detail {
        margin-top: 18px;
        padding: 20px;
        border: 1px solid rgba(150,140,220,.3);
        border-radius: 14px;
        background: rgba(130,140,180,.09);
        min-width: 0;
      }

      #${DASH_ID} .ep-k11-detail[hidden] {
        display: none !important;
      }

      #${DASH_ID} .ep-k11-detail p {
        margin: 10px 0;
      }

      #${DASH_ID} .ep-k11-detail progress {
        width: 100%;
        height: 16px;
        accent-color: #9581ff;
      }

      #${DASH_ID} .ep-k11-detail textarea {
        display: block;
        width: 100%;
        min-height: 110px;
        box-sizing: border-box;
        margin: 12px 0;
        padding: 12px;
        border-radius: 10px;
        border: 1px solid rgba(150,140,220,.45);
        background: transparent;
        color: inherit;
        font: inherit;
      }

      #${DASH_ID} .ep-k11-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
      }

      #${DASH_ID} .ep-k11-actions button {
        padding: 9px 14px;
        border: 1px solid #9581ff;
        border-radius: 9px;
        background: transparent;
        color: inherit;
        cursor: pointer;
      }

      #${DASH_ID} .ep-k11-feedback {
        font-size: 13px;
        margin-top: 10px;
      }
    `;

    document.head.appendChild(style);
  }

  function normalize(text) {
    return String(text || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/đ/g, "d");
  }

  function init() {
    const advisor = sessionStorage.getItem(ADVISOR_KEY);

    if (!/^gv\d{8}$/i.test(advisor || "")) return;
    if (sessionStorage.getItem(STUDENT_KEY)) return;

    const dashboard = document.getElementById(DASH_ID);
    const tbody = document.getElementById(
      "epAdvisorTableBody1P4K10"
    );
    const filter = document.getElementById(
      "epAdvisorFilter1P4K10"
    );

    if (!dashboard || !tbody || !filter) return;

    if (document.getElementById("epAdvisorSearch1P4K11")) {
      return;
    }

    addStyles();

    const tableSection = tbody.closest(".ep-k10-section");

    if (!tableSection) return;

    const searchWrap = make("div", null, "ep-k11-search");

    const searchLabel = make(
      "label",
      "Tìm kiếm sinh viên mẫu"
    );

    searchLabel.htmlFor = "epAdvisorSearch1P4K11";

    const search = document.createElement("input");
    search.id = "epAdvisorSearch1P4K11";
    search.type = "search";
    search.placeholder = "Nhập mã hoặc tên sinh viên mẫu";

    const count = make(
      "p",
      "",
      "ep-k11-count"
    );

    count.id = "epAdvisorSearchCount1P4K11";

    searchWrap.append(searchLabel, search, count);

    const tableWrap = tbody.closest(".ep-k10-table-wrap");

    if (tableWrap) {
      tableSection.insertBefore(searchWrap, tableWrap);
    } else {
      tableSection.append(searchWrap);
    }

    const detail = make(
      "section",
      null,
      "ep-k11-detail"
    );

    detail.id = "epAdvisorDetail1P4K11";
    detail.hidden = true;

    const notesSection = [...dashboard.querySelectorAll(
      ".ep-k10-section"
    )].find(section => section.querySelector("textarea"));

    dashboard.insertBefore(detail, notesSection || null);

    function applySearch() {
      const query = normalize(search.value);
      let visibleCount = 0;

      tbody.querySelectorAll("tr").forEach(row => {
        const id = row.cells[0]?.textContent || "";
        const name = row.cells[1]?.textContent || "";

        const matches = normalize(id + " " + name)
          .includes(query);

        row.style.display = matches ? "" : "none";
        row.tabIndex = 0;
        row.title = "Chọn để xem hồ sơ sinh viên mẫu";

        if (matches) visibleCount++;
      });

      count.textContent =
        "Đang hiển thị " + visibleCount +
        " sinh viên mẫu trong bộ lọc hiện tại.";
    }

    function showStudent(id) {
      const student = byId.get(id);

      if (!student) return;

      detail.replaceChildren();
      detail.hidden = false;

      detail.append(
        make("h3", "Hồ sơ chi tiết — " + student.name),
        make("p", "Mã: " + student.id),
        make("p", "Trạng thái: " + student.status),
        make("p", "Tiến độ học tập minh họa: " +
          student.progress + "%")
      );

      const progress = document.createElement("progress");
      progress.max = 100;
      progress.value = student.progress;

      detail.append(progress);

      const suggestion = {
        "Cần hỗ trợ":
          "Đề xuất mẫu: trao đổi về khó khăn học tập.",
        "Đang theo dõi":
          "Đề xuất mẫu: tiếp tục theo dõi tiến độ.",
        "Đã hoàn thành":
          "Đề xuất mẫu: đánh giá kết quả và mục tiêu tiếp theo."
      };

      detail.append(
        make("p", suggestion[student.status])
      );

      const noteLabel = make(
        "label",
        "Ghi chú tư vấn cho " + student.name
      );

      const textarea = document.createElement("textarea");
      textarea.id = "epK11StudentNote";
      textarea.maxLength = 1000;
      textarea.placeholder =
        "Chỉ nhập nội dung thử nghiệm, không nhập dữ liệu cá nhân thật.";

      noteLabel.htmlFor = textarea.id;

      const noteKey =
        "edupath_k11_demo_note_v1:" +
        advisor + ":" + student.id;

      textarea.value =
        sessionStorage.getItem(noteKey) || "";

      const actions = make("div", null, "ep-k11-actions");

      const save = make("button", "Lưu ghi chú Demo");
      save.type = "button";

      const clear = make("button", "Xóa ghi chú Demo");
      clear.type = "button";

      const feedback = make(
        "p",
        "",
        "ep-k11-feedback"
      );

      save.addEventListener("click", () => {
        sessionStorage.setItem(
          noteKey,
          textarea.value
        );

        feedback.textContent =
          "Đã lưu ghi chú demo trong phiên tab hiện tại.";
      });

      clear.addEventListener("click", () => {
        sessionStorage.removeItem(noteKey);
        textarea.value = "";

        feedback.textContent =
          "Đã xóa ghi chú demo.";
      });

      actions.append(save, clear);

      detail.append(
        noteLabel,
        textarea,
        actions,
        feedback
      );
    }

    search.addEventListener("input", applySearch);

    filter.addEventListener("change", () => {
      applySearch();
      detail.hidden = true;
    });

    tbody.addEventListener("click", event => {
      const row = event.target.closest("tr");

      if (!row || row.style.display === "none") return;

      showStudent(row.cells[0]?.textContent?.trim());
    });

    tbody.addEventListener("keydown", event => {
      if (event.key !== "Enter" && event.key !== " ") {
        return;
      }

      const row = event.target.closest("tr");

      if (!row || row.style.display === "none") return;

      event.preventDefault();
      showStudent(row.cells[0]?.textContent?.trim());
    });

    applySearch();

    console.log(
      "EduPath Advisor Management 1P4K11.1 loaded"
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

  window.EduPathAdvisorManagement1P4K11 =
    Object.freeze({ refresh: init });
})();