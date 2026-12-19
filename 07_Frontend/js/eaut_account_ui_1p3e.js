/* EDUPATH_ACCOUNT_UI_1P3E */
(() => {
    "use strict";

    const SESSION = "edupath_active_student_v1";
    const NAME_PREFIX = "edupath_student_identity_v1:";

    const chooser = document.getElementById(
        "epRoleChooser1P2"
    );

    const brand = document.querySelector(".ep-brand");

    if (!chooser || !brand) {
        console.warn("EduPath 1P3.E: Missing UI");
        return;
    }

    const form = document.getElementById("epRoleForm1P2");
    const idInput = document.getElementById("epRoleId1P2");
    const nameInput = document.getElementById("epRoleName1P2");
    const majorInput = document.getElementById("epRoleMajor1P2");
    const status = document.getElementById("epRoleStatus1P2");

    const majors = {
        IT: "Công nghệ thông tin",
        THERMAL: "Công nghệ kỹ thuật nhiệt"
    };

    const panel = document.createElement("div");
    panel.id = "epAccountHeader1P3E";

    brand.insertAdjacentElement("afterend", panel);

    const style = document.createElement("style");
    style.textContent = `
      #epAccountHeader1P3E {
        display: flex;
        align-items: center;
        gap: 12px;
        flex-wrap: wrap;
        margin: 0 14px;
        color: var(--text-primary, inherit);
      }
      #epAccountHeader1P3E .ep-account-info {
        display: flex;
        flex-direction: column;
        gap: 3px;
        font-size: 12px;
      }
      #epAccountHeader1P3E strong {
        font-size: 13px;
        color: inherit;
      }
      #epAccountHeader1P3E button {
        border: 1px solid currentColor;
        border-radius: 9px;
        padding: 7px 10px;
        background: transparent;
        color: inherit;
        cursor: pointer;
        font-size: 12px;
      }
      html[data-ep-theme="dark"]
      #epAccountHeader1P3E {
        color: #f2f4ff;
      }
      html[data-ep-theme="light"]
      #epAccountHeader1P3E {
        color: #202a4d;
      }
    `;

    document.head.appendChild(style);

    function currentStudent() {
        const id = sessionStorage.getItem(SESSION);
        return /^\d{8}$/.test(id || "") ? id : null;
    }

    function readIdentity(id) {
        try {
            return JSON.parse(
                localStorage.getItem(NAME_PREFIX + id)
            );
        } catch {
            return null;
        }
    }

    function render() {
        const id = currentStudent();
        if (!id) return;

        const profile = window.EduPathStudentProfile?.load();
        const identity = readIdentity(id);

        if (!profile || profile.studentId !== id) return;

        const info = document.createElement("div");
        info.className = "ep-account-info";

        const title = document.createElement("strong");
        title.textContent = identity?.name || "Sinh viên";

        const subtitle = document.createElement("span");
        subtitle.textContent =
            id + " · " + (majors[profile.major] || profile.major);

        info.append(title, subtitle);

        const logout = document.createElement("button");
        logout.type = "button";
        logout.textContent = "Thoát hồ sơ";

        logout.addEventListener("click", () => {
            sessionStorage.removeItem(SESSION);
            location.reload();
        });

        panel.append(info, logout);
    }

    form.addEventListener("submit", event => {
        // EDUPATH_FINAL02B_PORTAL_DELEGATION
        // Modern portal owns student and advisor submission.
        // Preserve legacy UI without intercepting modern auth.
        if (window.EduPathSimplePortalV1) {
            return;
        }

        event.preventDefault();
        event.stopImmediatePropagation();

        const id = idInput.value.trim();
        const name = nameInput.value.trim();
        const major = majorInput.value;

        const studentFields = document.getElementById(
            "epStudentFields1P2"
        );

        if (studentFields.hidden) {
            status.textContent =
                "Cố vấn cần xác thực từ máy chủ. " +
                "Chức năng này chưa được kích hoạt.";
            return;
        }

        if (!/^\d{8}$/.test(id)) {
            status.textContent =
                "Mã sinh viên phải có đúng 8 chữ số.";
            return;
        }

        if (!name || !majors[major]) {
            status.textContent =
                "Vui lòng nhập họ tên và chọn ngành.";
            return;
        }

        const previousSession = sessionStorage.getItem(SESSION);
        sessionStorage.setItem(SESSION, id);

        const existing = window.EduPathStudentProfile?.load();
        const existingIdentity = readIdentity(id);

        if (existing &&
            (existing.major !== major ||
             (existingIdentity &&
              existingIdentity.name !== name))) {
            if (previousSession === null) {
                sessionStorage.removeItem(SESSION);
            } else {
                sessionStorage.setItem(SESSION, previousSession);
            }

            status.textContent =
                "Thông tin không khớp hồ sơ đã lưu. " +
                "Không thể mở hồ sơ này.";
            return;
        }

        if (!existing) {
            const created = window.EduPathStudentProfile?.create(
                id, major
            );

            if (!created) {
                if (previousSession === null) {
                    sessionStorage.removeItem(SESSION);
                } else {
                    sessionStorage.setItem(SESSION, previousSession);
                }

                status.textContent =
                    "Không thể tạo hồ sơ. Hãy kiểm tra Console.";
                return;
            }
        }

        try {
            if (!existingIdentity) {
                localStorage.setItem(
                    NAME_PREFIX + id,
                    JSON.stringify({ name })
                );
            }
        } catch (error) {
            console.warn("Identity save failed:", error);
            status.textContent =
                "Không thể lưu tên hiển thị.";
            return;
        }

        status.textContent =
            "Đã mở hồ sơ cục bộ. Đang tải lại trang.";

        location.reload();
    }, true);

    render();

    console.log("EduPath Account UI 1P3.E loaded");
})();


/* EDUPATH_HEADER_UNIQUE_FIX4 */
(() => {
    "use strict";

    function cleanup() {
        const primary = document.querySelector(
            "#epBrandAccountGroup > #epAccountHeader1P3E"
        );

        if (!primary) return false;

        const duplicates = [
            ...document.querySelectorAll(
                '.eaut-header > [id="epAccountHeader1P3E"]'
            )
        ];

        for (const element of duplicates) {
            if (element !== primary) {
                element.remove();
            }
        }

        return document.querySelectorAll(
            '[id="epAccountHeader1P3E"]'
        ).length === 1;
    }

    function start() {
        cleanup();

        window.addEventListener("pageshow", cleanup);
        window.addEventListener("hashchange", cleanup);

        const header = document.querySelector(".eaut-header");

        if (header) {
            const observer = new MutationObserver(() => {
                cleanup();
            });

            observer.observe(header, {
                childList: true
            });
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            start,
            { once: true }
        );
    } else {
        start();
    }
})();