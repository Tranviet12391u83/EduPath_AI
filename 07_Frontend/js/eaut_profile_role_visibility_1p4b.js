/* EDUPATH PROFILE ROLE VISIBILITY 1P4B */
(() => {
    "use strict";

    function update() {
        const id = sessionStorage.getItem(
            "edupath_active_student_v1"
        );

        const profile = window.EduPathStudentProfile?.load();

        const active =
            /^\d{8}$/.test(id || "") &&
            profile?.studentId === id;

        document.documentElement.classList.toggle(
            "ep-student-session",
            active
        );
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded", update, { once: true }
        );
    } else {
        update();
    }

    window.EduPathRoleVisibility1P4B =
        Object.freeze({ refresh: update });
})();