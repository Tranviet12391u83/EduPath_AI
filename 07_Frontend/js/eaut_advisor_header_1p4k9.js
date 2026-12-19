/* EDUPATH ADVISOR HEADER 1P4K9
   Local demo UI only. No advisor permissions.
*/
(() => {
  "use strict";

  const ADVISOR_KEY = "edupath_advisor_demo_v1";
  const STUDENT_KEY = "edupath_active_student_v1";
  const PANEL_ID = "epAccountHeader1P3E";

  function advisorId() {
    const id = sessionStorage.getItem(ADVISOR_KEY);
    return /^gv\d{8}$/i.test(id || "") ? id : null;
  }

  function renderAdvisorHeader() {
    const id = advisorId();
    const panel = document.getElementById(PANEL_ID);

    if (!panel || !id) return;
    if (sessionStorage.getItem(STUDENT_KEY)) return;

    panel.replaceChildren();

    const info = document.createElement("div");
    info.className = "ep-account-info";

    const name = document.createElement("strong");
    name.textContent = "Cố vấn học tập";

    const detail = document.createElement("span");
    detail.textContent = "Demo · " + id;

    info.append(name, detail);

    const logout = document.createElement("button");
    logout.type = "button";
    logout.textContent = "Thoát hồ sơ";
    logout.title = "Thoát chế độ Cố vấn thử nghiệm";

    logout.addEventListener("click", () => {
      sessionStorage.removeItem(ADVISOR_KEY);
      location.hash = "#profile";
      location.reload();
    });

    panel.append(info, logout);
  }

  function init() {
    renderAdvisorHeader();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, {
      once: true
    });
  } else {
    init();
  }

  window.EduPathAdvisorHeader1P4K9 = Object.freeze({
    refresh: renderAdvisorHeader
  });
})();