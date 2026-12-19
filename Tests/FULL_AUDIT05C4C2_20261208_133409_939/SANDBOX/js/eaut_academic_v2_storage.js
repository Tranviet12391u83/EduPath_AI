/* EP2349_READY_WRAPPER */
(() => {
    "use strict";

    let initialized = false;
    let observer = null;
    let timer = null;

    function ready() {
        try {
            const form = document.getElementById(
                "epStudentAcademicDataForm"
            );

            const profile =
                window.EduPathStudentProfile?.load?.();

            const fields = [
                "academic_year",
                "credits_expected",
                "failed_courses",
                "academic_warning",
                "study_hours_per_week",
                "attendance_rate",
                "data_source",
                "consent_status"
            ];

            return !!(
                form &&
                profile?.studentId &&
                profile?.major &&
                fields.every(
                    name => form.elements.namedItem(name)
                )
            );
        } catch {
            return false;
        }
    }

    function run() {
        if (initialized || !ready()) return;

        initialized = true;

        observer?.disconnect();

        if (timer !== null) {
            clearInterval(timer);
        }

        window.removeEventListener("hashchange", run);

        try {

(() => {
    "use strict";

    const form = document.getElementById(
        "epStudentAcademicDataForm"
    );
    const fields = document.getElementById(
        "epAcademicV2Fields"
    );
    const manager = window.EduPathStudentProfile;

    // EDUPATH_ACADEMIC_V2_STORAGE_20_MAJORS

    const catalog = window.EduPathProfileCatalogV25;

    const initialProfile = manager?.load?.();

    const initialScope = initialProfile
        ? Object.freeze({
            studentId: initialProfile.studentId,
            major: initialProfile.major
        })
        : null;

    function validAcademicMajor(majorId) {

        const item = catalog?.getMajor?.(majorId);

        return !!(
            item &&
            item.id === majorId &&
            item.active === true &&
            item.profileSupported === true
        );
    }

    function validAcademicScope(profile) {

        return !!(
            profile &&
            initialScope &&
            profile.studentId === initialScope.studentId &&
            profile.major === initialScope.major &&
            profile.studentId === sessionStorage.getItem(
                "edupath_active_student_v1"
            ) &&
            form.isConnected &&
            document.getElementById(
                "epStudentAcademicDataForm"
            ) === form &&
            window.EduPathStudentAcademicForm?.major
                === profile.major
        );
    }

    window.EduPathAcademicV2StorageContract = Object.freeze({
        version: "25.02.AUDIT05C4A",

        supportsMajor(majorId) {
            return validAcademicMajor(majorId);
        },

        getStatus() {

            const majors = (
                catalog?.getMajors?.() || []
            ).filter(item =>
                validAcademicMajor(item.id)
            );

            return {
                version: "25.02.AUDIT05C4A",
                totalMajors: majors.length,
                accountScopeGuard: true,
                storageSchemaChanged: false,
                automaticDataMigration: false
            };
        }
    });


    if (!form || !fields || !manager) {
        console.warn("[EAUT V2] Storage dependencies missing");
        return;
    }

    const button = document.createElement("button");
    button.type = "button";
    button.id = "epAcademicV2Save";
    button.textContent = "Lưu dữ liệu học thuật EAUT v2";

    const status = document.createElement("p");
    status.id = "epAcademicV2SaveStatus";
    status.setAttribute("role", "status");

    fields.after(button, status);

    const read = name =>
        form.elements.namedItem(name)?.value.trim() ?? "";

    const integer = value =>
        /^\d+$/.test(value) ? Number(value) : NaN;

    const decimal = value =>
        value !== "" ? Number(value) : NaN;

    const validYear = value => {
        const m = /^(\d{4})-(\d{4})$/.exec(value);
        return !!m && Number(m[2]) === Number(m[1]) + 1;
    };

    button.addEventListener("click", () => {
        const profile = manager.load();

        if (!profile?.studentId ||
            !validAcademicMajor(profile.major) ||
            !validAcademicScope(profile)) {
            status.textContent = "Hồ sơ sinh viên không hợp lệ.";
            return;
        }

        const data = {
            student_id: profile.studentId,
            major: profile.major,
            semester: integer(read("semester")),
            academic_year: read("academic_year"),
            assessment_date: (() => {
                const d = new Date();
                const y = d.getFullYear();
                const m = String(d.getMonth() + 1).padStart(2, "0");
                const day = String(d.getDate()).padStart(2, "0");
                return `${y}-${m}-${day}`;
            })(),
            gpa_4: decimal(read("gpa")),
            credits_earned: integer(read("credits")),
            credits_expected: integer(read("credits_expected")),
            failed_courses: integer(read("failed_courses")),
            academic_warning: read("academic_warning"),
            study_hours_per_week: decimal(
                read("study_hours_per_week")
            ),
            attendance_rate: decimal(read("attendance_rate")),
            data_source: read("data_source"),
            consent_status: read("consent_status")
        };

        const valid =
            Number.isInteger(data.semester) &&
            data.semester >= 1 && data.semester <= 20 &&
            validYear(data.academic_year) &&
            Number.isFinite(data.gpa_4) &&
            data.gpa_4 >= 0 && data.gpa_4 <= 4 &&
            Number.isInteger(data.credits_earned) &&
            data.credits_earned >= 0 &&
            data.credits_earned <= 300 &&
            Number.isInteger(data.credits_expected) &&
            data.credits_expected >= 1 &&
            data.credits_expected <= 300 &&
            Number.isInteger(data.failed_courses) &&
            data.failed_courses >= 0 &&
            data.failed_courses <= 100 &&
            ["none", "warning", "probation", "unknown"]
                .includes(data.academic_warning) &&
            Number.isFinite(data.study_hours_per_week) &&
            data.study_hours_per_week >= 0 &&
            data.study_hours_per_week <= 168 &&
            Number.isFinite(data.attendance_rate) &&
            data.attendance_rate >= 0 &&
            data.attendance_rate <= 100 &&
            ["real", "synthetic", "unknown"]
                .includes(data.data_source) &&
            ["yes", "no", "unknown"]
                .includes(data.consent_status);

        if (!valid) {
            status.textContent =
                "Dữ liệu v2 chưa hợp lệ hoặc còn thiếu.";
            return;
        }

        const key =
            "edupath_academic_v2_" +
            encodeURIComponent(profile.studentId) +
            "_" + profile.major;

        try {
            localStorage.setItem(key, JSON.stringify(data));
            status.textContent =
                "Đã lưu dữ liệu EAUT v2 trên trình duyệt.";
            console.log("[EAUT V2] Saved locally");
        } catch (error) {
            status.textContent = "Không thể lưu dữ liệu v2.";
            console.error(error);
        }
    });

    console.log("[EAUT V2] Storage ready");
})();


            console.log("[EP2349] Deferred initialization completed");

        } catch (error) {
            console.error("[EP2349] Initialization failed", error);
        }
    }

    function start() {
        observer = new MutationObserver(run);

        observer.observe(document.body, {
            childList: true,
            subtree: true
        });

        timer = setInterval(run, 300);

        window.addEventListener("hashchange", run);

        run();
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