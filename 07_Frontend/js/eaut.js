
document.addEventListener("DOMContentLoaded", async () => {
    const select = document.getElementById("majorSelect");
    const button = document.getElementById("continueButton");
    const status = document.getElementById("statusMessage");

    if (!select || !button || !status) {
        console.error("EAUT interface elements missing.");
        return;
    }

    button.disabled = true;
    status.textContent = "Đang tải danh sách ngành học...";

    let majors = [];

    try {
        const response = await fetch(
            "data/eaut_majors.json",
            { cache: "no-store" }
        );

        if (!response.ok) {
            throw new Error("HTTP " + response.status);
        }

        const data = await response.json();

        if (!Array.isArray(data)) {
            throw new Error("Invalid majors data");
        }

        majors = data.filter(
            item => item.active === true
        );

        select.innerHTML = "";

        const placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent = "-- Chọn ngành học --";
        select.appendChild(placeholder);

        for (const major of majors) {
            const option = document.createElement("option");
            option.value = major.id;
            option.textContent = major.name;
            select.appendChild(option);
        }

        button.disabled = false;
        status.textContent =
            "Đã tải " + majors.length + " ngành đang hoạt động.";

        // Apply the student's primary major.
        const profileController = window.EduPathProfileController;

        if (profileController) {
            const profileResult = profileController.applyProfile();

            if (!profileResult.success) {
                console.warn(
                    "Student profile synchronization failed:",
                    profileResult.reason
                );

                if (profileResult.reason === "MAJOR_NOT_AVAILABLE") {
                    button.disabled = true;
                    status.textContent =
                        "Ngành chính trong hồ sơ chưa được hỗ trợ.";
                }
            }
        }

        // Render the student profile after loading majors.
        const profileContainer =
            document.getElementById("studentProfileSection");

        const profileUI = window.EduPathProfileUI;

        if (profileContainer && profileUI) {
            profileUI.render(profileContainer, {
                majors: majors,

                onCreated: function () {
                    const controller =
                        window.EduPathProfileController;

                    if (controller) {
                        controller.applyProfile();
                    }
                }
            });
            // EDUPATH_PROFILE_UPDATE_INIT_V1
            const updateController =
                window.EduPathProfileUpdateController;

            if (
                updateController &&
                typeof updateController.initialize === "function"
            ) {
                const updateResult = updateController.initialize({
                    majors: majors
                });

                if (!updateResult.success) {
                    console.warn(
                        "Profile update initialization:",
                        updateResult.reason
                    );
                }
            }
        }

    } catch (error) {
        status.textContent =
            "Không thể tải danh sách ngành: " + error.message;
        console.error(error);
        return;
    }

    button.addEventListener("click", () => {
        const major = majors.find(
            item => item.id === select.value
        );

        if (!major) {
            status.textContent =
                "Vui lòng chọn ngành học.";
            return;
        }

        if (major.id === "THERMAL") {
            status.textContent =
                "Đã chọn " + major.name +
                ". Biểu mẫu đánh giá T01-T12 sẽ được " +
                "hiển thị khi nhấn Tiếp tục.";
        } else {
            status.textContent =
                "Đã chọn " + major.name +
                ". Chức năng đánh giá chuyên ngành " +
                "đang được phát triển.";
        }
    });
});
