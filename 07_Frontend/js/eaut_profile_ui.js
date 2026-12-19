/* EDUPATH PROFILE UI V1 */
(function () {
    "use strict";

    function render(container, options = {}) {
        const manager = window.EduPathStudentProfile;

        if (!container || !manager) {
            return {
                success: false,
                reason: "DEPENDENCY_MISSING"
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

        const profile = manager.load();

        container.replaceChildren();

        const heading = document.createElement("h2");
        heading.textContent = "Hồ sơ sinh viên";
        container.appendChild(heading);

        if (profile) {
            const info = document.createElement("p");
            info.textContent =
                "Mã sinh viên: " + profile.studentId +
                " | Chuyên ngành chính: " + profile.major;

            container.appendChild(info);

            return {
                success: true,
                mode: "VIEW",
                major: profile.major
            };
        }

        const form = document.createElement("form");
        form.className = "eaut-profile-form";

        const idLabel = document.createElement("label");
        idLabel.textContent = "Mã sinh viên";

        const idInput = document.createElement("input");
        idInput.type = "text";
        idInput.required = true;
        idInput.maxLength = 100;
        idInput.placeholder = "Nhập mã sinh viên";

        idLabel.appendChild(idInput);

        const majorLabel = document.createElement("label");
        majorLabel.textContent = "Chuyên ngành chính";

        const majorInput = document.createElement("select");
        majorInput.required = true;

        const placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent = "-- Chọn ngành --";
        majorInput.appendChild(placeholder);

        for (const major of majors) {
            if (
                !major ||
                !(
                    window.EduPathProfileCatalogV25
                        ?.isSupported(major.id)
                    ?? ["IT", "THERMAL"].includes(major.id)
                )
            ) {
                continue;
            }

            const option = document.createElement("option");
            option.value = major.id;
            option.textContent = major.name || major.id;
            majorInput.appendChild(option);
        }

        majorLabel.appendChild(majorInput);

        const submit = document.createElement("button");
        submit.type = "submit";
        submit.textContent = "Lưu hồ sơ";

        const status = document.createElement("p");
        status.setAttribute("role", "status");

        form.append(
            idLabel,
            majorLabel,
            submit,
            status
        );

        form.addEventListener("submit", event => {
            event.preventDefault();

            const studentId = idInput.value.trim();
            const major = majorInput.value;

            if (!studentId || !major) {
                status.textContent =
                    "Vui lòng nhập đầy đủ thông tin.";
                return;
            }

            if (!manager.create(studentId, major)) {
                status.textContent =
                    "Không thể tạo hồ sơ. Vui lòng kiểm tra thông tin.";
                return;
            }

            render(container, options);

            if (typeof options.onCreated === "function") {
                options.onCreated(manager.load());
            }
        });

        container.appendChild(form);

        return {
            success: true,
            mode: "SETUP"
        };
    }

    window.EduPathProfileUI = Object.freeze({
        render
    });
})();