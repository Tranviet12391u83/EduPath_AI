/* EDUPATH ADVISOR DEMO 1P4K8
   Local UI demonstration only.
   Does not grant advisor permissions.
*/
(() => {
  "use strict";

  const KEY = "edupath_advisor_demo_v1";
  const STUDENT = "edupath_active_student_v1";
  const CARD = "epAdvisorDemoCard1P4K8";

  const chooser = document.getElementById("epRoleChooser1P2");
  const form = document.getElementById("epRoleForm1P2");
  const input = document.getElementById("epRoleId1P2");
  const fields = document.getElementById("epStudentFields1P2");
  const status = document.getElementById("epRoleStatus1P2");

  if (!chooser || !form || !input || !fields || !status) {
    console.warn("Advisor demo: missing role form");
    return;
  }

  const style = document.createElement("style");
  style.id = "epAdvisorDemoStyle1P4K8";
  style.textContent = `
    html.ep-advisor-demo-active body
    main.eaut-container #epRoleChooser1P2 {
      display: none !important;
    }

    #${CARD} {
      display: none !important;
      box-sizing: border-box;
      width: min(925px, calc(100% - 32px));
      margin: 32px auto;
      padding: 30px;
      border: 1px solid #9581ff;
      border-radius: 20px;
      background: #242a3b;
      color: #f2f4ff;
    }

    main.eaut-container[data-ep-active-page="profile"]
    html.ep-advisor-demo-active body
    main.eaut-container #epRoleChooser1P2 {
      display: none !important;
    }

    #${CARD} {
      display: block !important;
    }

    #${CARD} h2 {
      margin: 0 0 18px;
      color: inherit;
    }

    #${CARD} .ep-advisor-field {
      padding: 18px;
      border-radius: 12px;
      background: #303850;
      overflow-wrap: anywhere;
    }

    #${CARD} button {
      margin-top: 22px;
      padding: 11px 18px;
      border: 0;
      border-radius: 10px;
      background: #9581ff;
      color: #101426;
      font-weight: 700;
      cursor: pointer;
    }

    html[data-ep-theme="light"] #${CARD} {
      background: #ffffff;
      color: #202a4d;
      border-color: #c7bcff;
    }

    html[data-ep-theme="light"] #${CARD} .ep-advisor-field {
      background: #f1f3fa;
    }
  `;
  document.head.appendChild(style);

  function activeAdvisor() {
    const id = sessionStorage.getItem(KEY);
    return /^gv\d{8}$/i.test(id || "") ? id : null;
  }

  function render() {
    const id = activeAdvisor();

    document.documentElement.classList.toggle(
      "ep-advisor-demo-active",
      !!id
    );

    document.getElementById(CARD)?.remove();

    if (!id) {
      chooser.style.removeProperty("display");
      return;
    }

    chooser.style.setProperty("display", "none", "important");

    // Force advisor-only role visibility.
    chooser.hidden = true;
    document.documentElement.classList.add(
      "ep-advisor-demo-active"
    );

    const card = document.createElement("section");
    card.id = CARD;

    const title = document.createElement("h2");
    title.textContent = "Hồ sơ Cố vấn học tập";

    const field = document.createElement("div");
    field.className = "ep-advisor-field";

    const label = document.createElement("strong");
    label.textContent = "Mã cố vấn thử nghiệm";

    const value = document.createElement("p");
    value.textContent = id;

    const note = document.createElement("p");
    note.textContent =
      "Chế độ trình diễn giao diện. " +
      "Chưa xác thực máy chủ và chưa cấp quyền truy cập dữ liệu sinh viên.";

    const logout = document.createElement("button");
    logout.type = "button";
    logout.textContent = "Thoát chế độ Cố vấn";

    logout.addEventListener("click", () => {
      sessionStorage.removeItem(KEY);
      location.hash = "#profile";
      location.reload();
    });

    field.append(label, value, note);
    card.append(title, field, logout);
    chooser.insertAdjacentElement("afterend", card);
  }

  document.addEventListener("submit", event => {
    if (event.target !== form) return;
    if (!fields.hidden) return;

    event.preventDefault();
    event.stopImmediatePropagation();

    const id = input.value.trim().toLowerCase();

    if (!/^gv\d{8}$/.test(id)) {
      status.textContent =
        "Mã cố vấn phải có dạng gv và 8 chữ số.";
      return;
    }

    if (sessionStorage.getItem(STUDENT)) {
      status.textContent =
        "Vui lòng đăng xuất sinh viên trước khi thử chế độ Cố vấn.";
      return;
    }

    sessionStorage.setItem(KEY, id);
    location.hash = "#profile";
    location.reload();
  }, true);

  render();

  /* EDUPATH_ADVISOR_ROUTE_FIX_1P4K88 */

  function syncAdvisorRoute() {
    const card = document.getElementById(
      "epAdvisorDemoCard1P4K8"
    );

    if (!card) return;

    const isProfile =
      location.hash.replace(/^#/, "").split("?")[0] === "profile";

    card.style.setProperty(
      "display",
      isProfile ? "block" : "none",
      "important"
    );
  }

  window.addEventListener(
    "hashchange",
    syncAdvisorRoute
  );

  syncAdvisorRoute();
  window.EduPathAdvisorDemo1P4K8 =
    Object.freeze({ refresh: render });

  console.log("EduPath Advisor Demo 1P4K8 loaded");
})();