/* EDUPATH ADVISOR ROUTE GUARD 1P4K107 */
(() => {
  "use strict";

  const KEY = "edupath_advisor_demo_v1";
  const CARD = "epAdvisorDemoCard1P4K8";

  function sync() {
    const isProfile =
      location.hash.replace(/^#/, "").split("?")[0]
        === "profile";

    const advisor = /^gv\d{8}$/i.test(
      sessionStorage.getItem(KEY) || ""
    );

    document.documentElement.classList.toggle(
      "ep-k107-profile",
      isProfile && advisor
    );

    const card = document.getElementById(CARD);

    if (!card) return;

    card.style.setProperty(
      "display",
      isProfile && advisor ? "block" : "none",
      "important"
    );
  }

  window.addEventListener("hashchange", sync);

  if (document.readyState === "loading") {
    document.addEventListener(
      "DOMContentLoaded",
      sync,
      { once: true }
    );
  } else {
    sync();
  }

  window.EduPathAdvisorRouteGuard1P4K107 =
    Object.freeze({ refresh: sync });
})();