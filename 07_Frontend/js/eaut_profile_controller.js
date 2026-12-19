/* EDUPATH EAUT PROFILE CONTROLLER V1 */
(function () {
    "use strict";

    function applyProfile() {
        const manager = window.EduPathStudentProfile;
        const select = document.getElementById("majorSelect");
        const status = document.getElementById("statusMessage");

        if (!manager || !select) {
            return {
                success: false,
                reason: "DEPENDENCY_MISSING"
            };
        }

        const profile = manager.load();

        if (!profile) {
            return {
                success: true,
                mode: "SETUP",
                major: null
            };
        }

        const option = Array.from(select.options).find(
            item => item.value === profile.major
        );

        if (!option) {
            return {
                success: false,
                reason: "MAJOR_NOT_AVAILABLE"
            };
        }

        select.value = profile.major;
        select.disabled = true;

        select.dispatchEvent(
            new Event("change", { bubbles: true })
        );

        if (status) {
            status.textContent =
                "Chuyên ngành chính: " + option.textContent.trim();
        }

        return {
            success: true,
            mode: "LOCKED",
            major: profile.major
        };
    }

    window.EduPathProfileController = Object.freeze({
        applyProfile
    });
})();