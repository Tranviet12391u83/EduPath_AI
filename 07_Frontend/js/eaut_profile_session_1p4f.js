(() => {
  "use strict";

  if (window.EduPathProfileSession1P4F) return;

  const SESSION = "edupath_active_student_v1";
  const CHOOSER = "epRoleChooser1P2";
  const CARD = "epProfileView1P4A";

  const majors = {
    IT: "Công nghệ thông tin",
    THERMAL: "Công nghệ kỹ thuật nhiệt"
  };

  function student() {
    const id = sessionStorage.getItem(SESSION);
    if (!/^\d{8}$/.test(id || "")) return null;

    const profile = window.EduPathStudentProfile?.load();

    if (!profile || profile.studentId !== id) {
      return null;
    }

    return { id, profile };
  }

  function field(label, value) {
    const item = document.createElement("div");
    item.className = "ep-1p4f-field";

    const caption = document.createElement("span");
    caption.textContent = label;

    const text = document.createElement("strong");
    text.textContent = String(value ?? "");

    item.append(caption, text);
    return item;
  }

  function getName(id) {
    try {
      const saved = JSON.parse(
        localStorage.getItem(
          "edupath_student_identity_v1:" + id
        ) || "{}"
      );

      if (saved.name) return saved.name;
    } catch {}

    const headerName = document.querySelector(
      "#epAccountHeader1P3E .ep-account-info strong"
    );

    return headerName?.textContent?.trim()
      || "Chưa cập nhật";
  }

  // SIMPLIFY A4.7: non-destructive student profile rendering.
  // Preserve the sharing panel and button listeners during refreshes.
  function render(data, chooser) {
    let card = document.getElementById(CARD);

    if (!card) {
      card = document.createElement("section");
      card.id = CARD;
    }

    // Only insert the card when it is not already on the page.
    // Repeated moves can cause visible layout jumps.
    if (!card.isConnected) {
      chooser.insertAdjacentElement("afterend", card);
    }

    const major = data.profile.major;

    const wanted = [
      ["Họ và tên", getName(data.id)],
      ["Mã sinh viên", data.id],
      [
        "Ngành học",
        window.EduPathProfileCatalogV25
          ?.getMajor?.(major)?.name
          || majors[major] || major
          || "Ch\u01b0a c\u1eadp nh\u1eadt" 
      ]
    ];

    // Prevent data from a different student being retained.
    const oldGrid = card.querySelector(
      ":scope > .ep-1p4f-grid"
    );

    const idField = oldGrid
      ? Array.from(oldGrid.children).find(item =>
          item.classList.contains("ep-1p4f-field") &&
          item.querySelector(":scope > span")?.textContent ===
            "Mã sinh viên"
        )
      : null;

    const previousId =
      card.dataset.epProfileSessionStudent ||
      idField?.querySelector(":scope > strong")?.textContent;

    if (previousId && previousId !== data.id) {
      // Rebuild only when switching to another student.
      card.replaceChildren();
    }

    card.dataset.epProfileSessionStudent = data.id;

    let title = Array.from(card.children).find(
      node => node.tagName === "H2"
    );

    if (!title) {
      title = document.createElement("h2");
      card.prepend(title);
    }

    if (title.textContent !== "Hồ sơ sinh viên") {
      title.textContent = "Hồ sơ sinh viên";
    }

    let grid = Array.from(card.children).find(
      node => node.classList.contains("ep-1p4f-grid")
    );

    if (!grid) {
      grid = document.createElement("div");
      grid.className = "ep-1p4f-grid";
      title.insertAdjacentElement("afterend", grid);
    }

    // Update only changed values.
    // Never delete the cohort field or the sharing panel.
    for (const [label, value] of wanted) {
      let item = Array.from(grid.children).find(
        node =>
          node.classList.contains("ep-1p4f-field") &&
          node.querySelector(":scope > span")?.textContent ===
            label
      );

      if (!item) {
        item = field(label, value);
        grid.append(item);
      }
      else {
        const text = item.querySelector(
          ":scope > strong"
        );

        if (text && text.textContent !== String(value)) {
          text.textContent = String(value);
        }
      }
    }

    if (card.hidden) {
      card.hidden = false;
    }

    if (
      location.hash === "#profile" &&
      card.style.getPropertyValue("display") === "none"
    ) {
      card.style.removeProperty("display");
    }
  }
  function refresh() {
    const chooser = document.getElementById(CHOOSER);
    if (!chooser) return;

    const data = student();

    document.documentElement.classList.toggle(
      "ep-1p4f-student",
      !!data
    );

    chooser.hidden = !!data;

    if (data) {
      chooser.style.setProperty(
        "display", "none", "important"
      );
      render(data, chooser);
    } else {
      chooser.style.removeProperty("display");
      document.getElementById(CARD)?.remove();
    }
  }

  function installStyles() {
    if (document.getElementById("epStyle1P4F")) return;

    const style = document.createElement("style");
    style.id = "epStyle1P4F";

    style.textContent = `
      html.ep-1p4f-student #epRoleChooser1P2 {
        display: none !important;
      }

      html.ep-1p4f-student #studentProfileSection,
      html.ep-1p4f-student #profileUpdateSection,
      html.ep-1p4f-student #profileUpdateActions {
        display: none !important;
      }

      #epProfileView1P4A {
        box-sizing: border-box;
        width: min(925px, calc(100% - 32px));
        margin: 32px auto;
        padding: 30px;
        border: 1px solid #9581ff;
        border-radius: 20px;
        background: #242a3b;
        color: #f2f4ff;
      }

      #epProfileView1P4A h2 {
        margin: 0 0 22px;
        color: inherit;
      }

      .ep-1p4f-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 16px;
      }

      .ep-1p4f-field {
        display: flex;
        flex-direction: column;
        gap: 8px;
        padding: 20px;
        border-radius: 14px;
        background: #303850;
      }

      .ep-1p4f-field span {
        font-size: 13px;
        opacity: .8;
      }

      .ep-1p4f-field strong {
        font-size: 16px;
        overflow-wrap: anywhere;
      }

      html[data-ep-theme="light"] #epProfileView1P4A {
        background: #fff;
        color: #202a4d;
        border-color: #ded8ff;
      }

      html[data-ep-theme="light"] .ep-1p4f-field {
        background: #f5f3ff;
      }

      @media (max-width: 650px) {
        .ep-1p4f-grid {
          grid-template-columns: 1fr;
        }
      }
    `;

    document.head.appendChild(style);
  }

  function install() {
    installStyles();
    refresh();

    // Recheck after login/logout interactions.
    document.addEventListener("click", () => {
      setTimeout(refresh, 0);
      setTimeout(refresh, 150);
    });

    window.addEventListener("hashchange", refresh);
    window.addEventListener("pageshow", refresh);

    window.EduPathProfileSession1P4F =
      Object.freeze({ refresh });
  }

  if (document.readyState === "loading") {
    document.addEventListener(
      "DOMContentLoaded", install, { once: true }
    );
  } else {
    install();
  }
})();