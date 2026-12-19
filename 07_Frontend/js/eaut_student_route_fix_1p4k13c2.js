/* EduPath AI - 1P4.K13.C2
   Student profile route visibility fix
*/
(() => {
  "use strict";

  if (window.EduPathStudentRouteFix1P4K13C2) {
    return;
  }

  const STUDENT = "edupath_active_student_v1";
  const ADVISOR = "edupath_advisor_demo_v1";
  const ROUTE_CLASS = "ep-k13c2-profile-route";

  function validStudent() {
    const id = sessionStorage.getItem(STUDENT);

    return /^\d{8}$/.test(id || "") &&
      !sessionStorage.getItem(ADVISOR);
  }

  function sync() {
    const isProfile = location.hash === "#profile";
    const show = isProfile && validStudent();

    document.documentElement.classList.toggle(
      ROUTE_CLASS,
      show
    );
  }

  function installStyle() {
    if (document.getElementById("epK13C2Style")) {
      return;
    }

    const style = document.createElement("style");
    style.id = "epK13C2Style";

    style.textContent = `
      html:not(.ep-k13c2-profile-route)
      #epProfileView1P4A {
        display: none !important;
      }
    `;

    document.head.appendChild(style);
  }

  function install() {
    installStyle();
    sync();

    window.addEventListener("hashchange", sync);
    window.addEventListener("pageshow", sync);
    window.addEventListener("popstate", sync);

    document.addEventListener("click", () => {
      setTimeout(sync, 0);
      setTimeout(sync, 150);
    });

    console.log(
      "EduPath 1P4.K13.C2 route fix loaded"
    );
  }

  window.EduPathStudentRouteFix1P4K13C2 =
    Object.freeze({ refresh: sync });

  if (document.readyState === "loading") {
    document.addEventListener(
      "DOMContentLoaded",
      install,
      { once: true }
    );
  } else {
    install();
  }
})();