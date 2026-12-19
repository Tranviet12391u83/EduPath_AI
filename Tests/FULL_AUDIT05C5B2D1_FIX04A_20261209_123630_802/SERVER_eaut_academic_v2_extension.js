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
        <legend>ThÃ´ng tin há»c thuáº­t bá» sung</legend>

        <label>
            NÄm há»c
            <input name="academic_year"
                   placeholder="2026-2027"
                   pattern="[0-9]{4}-[0-9]{4}">
        </label>

        <label>
            TÃ­n chá» tÃ­ch lÅ©y dá»± kiáº¿n Äáº¿n há»c ká»³ hiá»n táº¡i
            <input name="credits_expected"
                   type="number" min="1" max="300"
                   step="1">
        </label>

        <label>
            Sá» há»c pháº§n chÆ°a Äáº¡t
            <input name="failed_courses"
                   type="number" min="0" max="100"
                   step="1">
        </label>

        <label>
            Tráº¡ng thÃ¡i cáº£nh bÃ¡o há»c vá»¥ chÃ­nh thá»©c
            <select name="academic_warning">
                <option value="">Chá»n tráº¡ng thÃ¡i</option>
                <option value="none">KhÃ´ng bá» cáº£nh bÃ¡o</option>
                <option value="warning">Cáº£nh bÃ¡o há»c vá»¥</option>
                <option value="probation">Theo dÃµi há»c vá»¥ Äáº·c biá»t</option>
                <option value="unknown">ChÆ°a xÃ¡c minh</option>
            </select>
        </label>

        <label>
            Sá» giá» tá»± há»c má»i tuáº§n
            <input name="study_hours_per_week"
                   type="number" min="0" max="168"
                   step="0.5">
        </label>

        <label>
            Tá»· lá» tham gia há»c táº­p (%)
            <input name="attendance_rate"
                   type="number" min="0" max="100"
                   step="0.1">
        </label>

        <label>
            Nguá»n dá»¯ liá»u
            <select name="data_source">
                <option value="">Chá»n nguá»n</option>
                <option value="real">Dá»¯ liá»u thá»±c</option>
                <option value="synthetic">Dá»¯ liá»u giáº£ láº­p</option>
                <option value="unknown">ChÆ°a xÃ¡c Äá»nh</option>
            </select>
        </label>

        <label>
            Äá»ng Ã½ sá»­ dá»¥ng dá»¯ liá»u cho nghiÃªn cá»©u
            <select name="consent_status">
                <option value="">Chá»n tráº¡ng thÃ¡i</option>
                <option value="yes">Äá»ng Ã½</option>
                <option value="no">KhÃ´ng Äá»ng Ã½</option>
                <option value="unknown">ChÆ°a xÃ¡c Äá»nh</option>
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