/* EDUPATH PROFILE UPDATE V1 */
(function () {
    "use strict";

    function render(container, options = {}) {
        const manager = window.EduPathStudentProfile;

        if (
            !container ||
            !manager ||
            typeof manager.load !== "function" ||
            typeof manager.updateMajor !== "function"
        ) {
            return {
                success: false,
                reason: "DEPENDENCY_MISSING"
            };
        }

        const profile = manager.load();

        if (!profile) {
            return {
                success: false,
                reason: "PROFILE_NOT_FOUND"
            };
        }

        // EDUPATH_PROFILE_UI_20_MAJORS
        const majors =
            window.EduPathProfileCatalogV25
                ?.getMajors()
                ?.filter(item =>
                    item.active === true &&
                    item.profileSupported === true
                )
            ?? (
                Array.isArray(options.majors)
                    ? options.majors.filter(item =>
                        item &&
                        ["IT", "THERMAL"].includes(item.id)
                    )
                    : []
            );

        container.replaceChildren();

        const title = document.createElement("h2");
        title.textContent = "Cập nhật hồ sơ sinh viên";

        const current = document.createElement("p");
        current.textContent =
            "Chuyên ngành hiện tại: " + profile.major;

        const form = document.createElement("form");

        const label = document.createElement("label");
        label.textContent = "Chuyên ngành mới";

        const select = document.createElement("select");
        select.required = true;

        const placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent = "-- Chọn chuyên ngành mới --";

        select.appendChild(placeholder);

        for (const major of majors) {
            if (major.id === profile.major) continue;

            const option = document.createElement("option");
            option.value = major.id;
            option.textContent = major.name || major.id;

            select.appendChild(option);
        }

        label.appendChild(select);

        const actions = document.createElement("div");

        const cancel = document.createElement("button");
        cancel.type = "button";
        cancel.textContent = "Hủy";

        const submit = document.createElement("button");
        submit.type = "submit";
        submit.textContent = "Xác nhận thay đổi";

        const status = document.createElement("p");
        status.setAttribute("role", "status");

        cancel.addEventListener("click", () => {
            if (typeof options.onCancel === "function") {
                options.onCancel();
            }
        });

        form.addEventListener("submit", event => {
            event.preventDefault();

            const newMajor = select.value;

            if (!newMajor || newMajor === profile.major) {
                status.textContent =
                    "Vui lòng chọn chuyên ngành mới.";
                return;
            }

            if (!majors.some(item => item.id === newMajor)) {
                status.textContent =
                    "Chuyên ngành không hợp lệ.";
                return;
            }

            // Explicit confirmation is required.
            const confirmed = window.confirm(
                "Bạn có chắc muốn đổi chuyên ngành chính từ " +
                profile.major + " sang " + newMajor + "?\n\n" +
                "Dữ liệu học tập của ngành cũ sẽ được giữ nguyên."
            );

            if (!confirmed) return;

            const updated = manager.updateMajor(newMajor);

            if (!updated) {
                status.textContent =
                    "Không thể cập nhật chuyên ngành.";
                return;
            }

            status.textContent =
                "Đã cập nhật chuyên ngành thành công.";

            if (typeof options.onUpdated === "function") {
                options.onUpdated(manager.load());
            }
        });

        actions.append(cancel, submit);
        form.append(label, actions, status);

        container.append(title, current, form);

        return {
            success: true,
            mode: "UPDATE",
            currentMajor: profile.major
        };
    }

    window.EduPathProfileUpdate = Object.freeze({
        render
    });
})();