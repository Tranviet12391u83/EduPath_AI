/* EDUPATH HEADER FINAL 1P3H */
(() => {
  "use strict";

  function applyLayout() {
    const header = document.querySelector(".eaut-header");
    const brand = header?.querySelector(".ep-brand");
    const account = document.getElementById(
      "epAccountHeader1P3E"
    );

    if (!header || !brand) return;

    let group = document.getElementById(
      "epBrandAccountGroup"
    );

    if (!group) {
      group = document.createElement("div");
      group.id = "epBrandAccountGroup";
      brand.parentNode.insertBefore(group, brand);
      group.appendChild(brand);
    }

    if (account && account.parentElement !== group) {
      group.appendChild(account);
    }

  if (account) {
    const logout = account.querySelector("button");
    if (logout) {
      const accessibleName = logout.textContent.trim();
      if (accessibleName) {
        logout.title = accessibleName;
        logout.setAttribute("aria-label", accessibleName);
      }
    }
  }

  }

  if (document.readyState === "loading") {
    document.addEventListener(
      "DOMContentLoaded", applyLayout, { once: true }
    );
  } else {
    applyLayout();
  }
})();
