/* EDUPATH ADVISOR HISTORY 1P4K13.1
   Demo only. Independent from K10, K11 and K12.
*/
(() => {
  "use strict";

  const ADVISOR_KEY = "edupath_advisor_demo_v1";
  const STUDENT_KEY = "edupath_active_student_v1";
  const PANEL_ID = "epAdvisorHistory1P4K13";
  const PREFIX = "edupath_k13_demo_history_v1:";

  const students = Array.from({ length: 12 }, (_, i) => {
    const number = String(i + 1).padStart(2, "0");
    return {
      id: "SV-DEMO-" + number,
      name: "Sinh viên mẫu " + number
    };
  });

  const statuses = [
    "Đã liên hệ",
    "Đang theo dõi",
    "Đã hoàn thành"
  ];

  function currentAdvisor() {
    const id = sessionStorage.getItem(ADVISOR_KEY);
    return /^gv\d{8}$/i.test(id || "") ? id : null;
  }

  function storageKey(studentId) {
    return PREFIX + currentAdvisor() + ":" + studentId;
  }

  function readHistory(studentId) {
    try {
      const data = JSON.parse(
        sessionStorage.getItem(storageKey(studentId)) || "[]"
      );
      return Array.isArray(data) ? data : [];
    } catch {
      return [];
    }
  }

  function writeHistory(studentId, entries) {
    sessionStorage.setItem(
      storageKey(studentId),
      JSON.stringify(entries)
    );
  }

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function installStyles() {
    if (document.getElementById("epK13Styles")) return;

    const style = element("style");
    style.id = "epK13Styles";
    style.textContent = `
      html:not(.ep-k107-profile) #${PANEL_ID} {
        display: none !important;
      }

      #${PANEL_ID} {
        margin: 20px 0;
        padding: 20px;
        border: 1px solid rgba(150,140,220,.35);
        border-radius: 16px;
        background: rgba(130,140,180,.08);
        box-sizing: border-box;
        min-width: 0;
      }

      #${PANEL_ID} h3 {
        margin: 0 0 8px;
      }

      #${PANEL_ID} .ep-k13-subtitle {
        font-size: 13px;
        opacity: .75;
        margin: 0 0 18px;
      }

      #${PANEL_ID} .ep-k13-field {
        margin-bottom: 14px;
      }

      #${PANEL_ID} label {
        display: block;
        margin-bottom: 7px;
        font-weight: 600;
      }

      #${PANEL_ID} select,
      #${PANEL_ID} textarea {
        display: block;
        width: 100%;
        box-sizing: border-box;
        padding: 11px;
        border: 1px solid rgba(150,140,220,.45);
        border-radius: 10px;
        background: transparent;
        color: inherit;
        font: inherit;
      }

      #${PANEL_ID} select option {
        background: white;
        color: #202a4d;
      }

      #${PANEL_ID} textarea {
        min-height: 100px;
        resize: vertical;
      }

      #${PANEL_ID} button {
        padding: 10px 14px;
        border: 1px solid #9581ff;
        border-radius: 10px;
        background: rgba(149,129,255,.12);
        color: inherit;
        cursor: pointer;
      }

      #${PANEL_ID} button:hover {
        background: rgba(149,129,255,.22);
      }

      #${PANEL_ID} .ep-k13-list {
        display: grid;
        gap: 12px;
        margin-top: 14px;
      }

      #${PANEL_ID} .ep-k13-entry {
        border: 1px solid rgba(150,140,220,.3);
        border-radius: 12px;
        padding: 14px;
        min-width: 0;
      }

      #${PANEL_ID} .ep-k13-entry p {
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }

      #${PANEL_ID} .ep-k13-date {
        opacity: .7;
        font-size: 12px;
      }

      #${PANEL_ID} .ep-k13-message {
        min-height: 20px;
        font-size: 13px;
        margin-top: 10px;
      }

      @media(max-width:650px) {
        #${PANEL_ID} {
          padding: 14px;
        }
      }
    `;

    document.head.appendChild(style);
  }

  function init() {
    if (!currentAdvisor()) return;
    if (sessionStorage.getItem(STUDENT_KEY)) return;
    if (document.getElementById(PANEL_ID)) return;

    const dashboard = document.getElementById(
      "epAdvisorDashboard1P4K10"
    );
    const alerts = document.getElementById(
      "epAdvisorAlerts1P4K12"
    );
    const management = document.getElementById(
      "epAdvisorSearch1P4K11"
    );

    if (!dashboard || !alerts || !management) return;

    installStyles();

    const panel = element("section");
    panel.id = PANEL_ID;

    panel.append(
      element("h3", "", "Lịch sử tư vấn sinh viên"),
      element(
        "p",
        "ep-k13-subtitle",
        "Theo dõi các lần hỗ trợ sinh viên mẫu. " +
        "Dữ liệu được lưu trong phiên trình duyệt."
      )
    );

    const studentField = element("div", "ep-k13-field");
    const studentLabel = element(
      "label",
      "",
      "Chọn sinh viên mẫu"
    );
    studentLabel.htmlFor = "epK13StudentSelect";

    const studentSelect = element("select");
    studentSelect.id = "epK13StudentSelect";

    students.forEach(student => {
      const option = element(
        "option",
        "",
        student.id + " — " + student.name
      );
      option.value = student.id;
      studentSelect.appendChild(option);
    });

    studentField.append(studentLabel, studentSelect);

    const noteField = element("div", "ep-k13-field");
    const noteLabel = element(
      "label",
      "",
      "Nội dung tư vấn"
    );
    noteLabel.htmlFor = "epK13Note";

    const note = element("textarea");
    note.id = "epK13Note";
    note.maxLength = 500;
    note.placeholder =
      "Nhập nội dung tư vấn Demo (tối đa 500 ký tự)...";

    noteField.append(noteLabel, note);

    const statusField = element("div", "ep-k13-field");
    const statusLabel = element(
      "label",
      "",
      "Trạng thái theo dõi"
    );
    statusLabel.htmlFor = "epK13Status";

    const statusSelect = element("select");
    statusSelect.id = "epK13Status";

    statuses.forEach(status => {
      const option = element("option", "", status);
      option.value = status;
      statusSelect.appendChild(option);
    });

    statusField.append(statusLabel, statusSelect);

    const saveButton = element(
      "button",
      "",
      "Lưu lần tư vấn"
    );
    saveButton.id = "epK13Save";
    saveButton.type = "button";

    const message = element("p", "ep-k13-message");
    message.id = "epK13Message";
    message.setAttribute("role", "status");

    const historyTitle = element(
      "h4",
      "",
      "Lịch sử tư vấn"
    );

    const count = element("p");
    count.id = "epK13HistoryCount";

    const list = element("div", "ep-k13-list");
    list.id = "epK13HistoryList";

    function render() {
      const studentId = studentSelect.value;
      const entries = readHistory(studentId);

      list.replaceChildren();

      count.textContent =
        "Số lần tư vấn đã lưu: " + entries.length;

      if (!entries.length) {
        list.appendChild(
          element(
            "p",
            "",
            "Chưa có lịch sử tư vấn cho sinh viên này."
          )
        );
        return;
      }

      entries.slice().reverse().forEach(entry => {
        const card = element("article", "ep-k13-entry");

        const date = element(
          "div",
          "ep-k13-date",
          new Date(entry.createdAt).toLocaleString("vi-VN")
        );

        const status = element(
          "strong",
          "",
          entry.status
        );

        const content = element("p", "", entry.note);

        const remove = element(
          "button",
          "",
          "Xóa bản ghi"
        );
        remove.type = "button";
        remove.dataset.epK13Delete = entry.id;

        card.append(date, status, content, remove);
        list.appendChild(card);
      });
    }

    saveButton.addEventListener("click", () => {
      const studentId = studentSelect.value;
      const content = note.value.trim();

      if (!currentAdvisor()) {
        message.textContent =
          "Phiên Cố vấn không còn hợp lệ.";
        return;
      }

      if (!content) {
        message.textContent =
          "Vui lòng nhập nội dung tư vấn.";
        return;
      }

      const entries = readHistory(studentId);

      entries.push({
        id: Date.now() + "-" +
          Math.random().toString(36).slice(2),
        createdAt: new Date().toISOString(),
        status: statusSelect.value,
        note: content
      });

      try {
        writeHistory(studentId, entries);
      } catch (error) {
        message.textContent =
          "Không thể lưu vào bộ nhớ phiên.";
        console.error(error);
        return;
      }

      note.value = "";
      message.textContent =
        "Đã lưu lần tư vấn Demo.";
      render();
    });

    studentSelect.addEventListener("change", () => {
      message.textContent = "";
      render();
    });

    list.addEventListener("click", event => {
      const button = event.target.closest(
        "button[data-ep-k13-delete]"
      );
      if (!button) return;

      if (!currentAdvisor()) return;

      if (!confirm("Xóa bản ghi tư vấn Demo này?")) {
        return;
      }

      const studentId = studentSelect.value;
      const entries = readHistory(studentId);

      const updated = entries.filter(
        entry => entry.id !== button.dataset.epK13Delete
      );

      try {
        writeHistory(studentId, updated);
        message.textContent = "Đã xóa bản ghi.";
        render();
      } catch (error) {
        message.textContent = "Không thể xóa bản ghi.";
        console.error(error);
      }
    });

    panel.append(
      studentField,
      noteField,
      statusField,
      saveButton,
      message,
      historyTitle,
      count,
      list
    );

    alerts.insertAdjacentElement("afterend", panel);

    render();

    console.log(
      "EduPath Advisor History 1P4K13.1 loaded"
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

  window.EduPathAdvisorHistory1P4K13 =
    Object.freeze({ refresh: init });
})();