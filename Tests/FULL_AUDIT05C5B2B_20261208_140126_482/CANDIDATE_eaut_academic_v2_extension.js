(() => {
    "use strict";

    // EDUPATH_ACADEMIC_EXTENSION_LIFECYCLE

    function mount() {

    "use strict";

    const form = document.getElementById(
        "epStudentAcademicDataForm"
    );

    const manager = window.EduPathStudentProfile;
    const profile = manager?.load?.();

    if (!form || !profile?.studentId || !profile?.major) {
        console.warn("[EAUT V2] Dependencies unavailable");
        return;
    }

    if (document.getElementById("epAcademicV2Fields")) {
        return;
    }

    const container = document.createElement("fieldset");
    container.id = "epAcademicV2Fields";

    container.innerHTML = `
        <legend>Thông tin học thuật bổ sung</legend>

        <label>
            Năm học
            <input name="academic_year"
                   placeholder="2026-2027"
                   pattern="[0-9]{4}-[0-9]{4}">
        </label>

        <label>
            Tín chỉ tích lũy dự kiến đến học kỳ hiện tại
            <input name="credits_expected"
                   type="number" min="1" max="300"
                   step="1">
        </label>

        <label>
            Số học phần chưa đạt
            <input name="failed_courses"
                   type="number" min="0" max="100"
                   step="1">
        </label>

        <label>
            Trạng thái cảnh báo học vụ chính thức
            <select name="academic_warning">
                <option value="">Chọn trạng thái</option>
                <option value="none">Không bị cảnh báo</option>
                <option value="warning">Cảnh báo học vụ</option>
                <option value="probation">Theo dõi học vụ đặc biệt</option>
                <option value="unknown">Chưa xác minh</option>
            </select>
        </label>

        <label>
            Số giờ tự học mỗi tuần
            <input name="study_hours_per_week"
                   type="number" min="0" max="168"
                   step="0.5">
        </label>

        <label>
            Tỷ lệ tham gia học tập (%)
            <input name="attendance_rate"
                   type="number" min="0" max="100"
                   step="0.1">
        </label>

        <label>
            Nguồn dữ liệu
            <select name="data_source">
                <option value="">Chọn nguồn</option>
                <option value="real">Dữ liệu thực</option>
                <option value="synthetic">Dữ liệu giả lập</option>
                <option value="unknown">Chưa xác định</option>
            </select>
        </label>

        <label>
            Đồng ý sử dụng dữ liệu cho nghiên cứu
            <select name="consent_status">
                <option value="">Chọn trạng thái</option>
                <option value="yes">Đồng ý</option>
                <option value="no">Không đồng ý</option>
                <option value="unknown">Chưa xác định</option>
            </select>
        </label>
    `;

    const submitButton = form.querySelector(
        'button[type="submit"]'
    );

    if (!submitButton) {
        console.warn("[EAUT V2] Submit button unavailable");
        return;
    }

    submitButton.before(container);

    console.log("[EAUT V2] Extension mounted");

    }

    window.EduPathAcademicExtensionLifecycleV25 = Object.freeze({
        version: "25.02.AUDIT05C5B2B",
        mount
    });

    // Preserve original startup behavior.
    mount();

})();