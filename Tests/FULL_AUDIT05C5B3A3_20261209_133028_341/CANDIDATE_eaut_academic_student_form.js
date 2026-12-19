(() => {
    "use strict";

    // EDUPATH_ACADEMIC_FORM_LIFECYCLE

    function mount() {

    "use strict";

    const manager = window.EduPathStudentProfile;
    const section = document.getElementById("academicSection");

    if (!manager || !section) {
        console.error("[Student Academic Form] Dependencies missing");
        return;
    }

    const profile = manager.load();

    const major = manager.getMajor();

    const subjects = {
        IT: [
            ["programming", "Lập trình"],
            ["database", "Cơ sở dữ liệu"],
            ["network", "Mạng máy tính"],
            ["analysis", "Phân tích hệ thống"]
        ],
        THERMAL: [
            ["thermodynamics", "Nhiệt động lực học"],
            ["refrigeration", "Kỹ thuật lạnh"],
            ["hvac", "Hệ thống HVAC"],
            ["control", "Điều khiển và tự động hóa"]
        ]
    };

    const names = {
        IT: "Công nghệ thông tin",
        THERMAL: "Công nghệ kỹ thuật nhiệt"
    };


    // EDUPATH_ACADEMIC_PROFILE_20_MAJORS
    const catalog = window.EduPathProfileCatalogV25;

    const configuredMajors =
        catalog?.getMajors?.() || [];

    for (const item of configuredMajors) {

        if (
            item.active !== true ||
            item.profileSupported !== true ||
            Object.prototype.hasOwnProperty.call(
                subjects, item.id
            )
        ) {
            continue;
        }

        const skills = catalog.getSkills(item.id);

        if (
            !Array.isArray(skills) ||
            skills.length !== 9 ||
            !skills.every(skill =>
                typeof skill.id === "string" &&
                typeof skill.name === "string" &&
                skill.min === 1 &&
                skill.max === 5
            )
        ) {
            continue;
        }

        subjects[item.id] = skills.map(
            skill => [skill.id, skill.name]
        );

        names[item.id] = item.name;
    }

    const configuration = Object.freeze({
        version: "25.02.AUDIT05C3B",

        // EDUPATH_ACADEMIC_CANONICAL_V25

        getCanonicalSkills(majorId) {

            const item = catalog?.getMajor?.(majorId);

            if (
                !item ||
                item.active !== true ||
                item.profileSupported !== true
            ) {
                return [];
            }

            return (
                catalog.getSkills(item.id) || []
            ).map(skill => ({
                id: skill.id,
                name: skill.name,
                min: skill.min,
                max: skill.max
            }));
        },

        getSkillContract(majorId) {

            const item = catalog?.getMajor?.(majorId);

            if (
                !item ||
                item.active !== true ||
                item.profileSupported !== true
            ) {
                return null;
            }

            const canonical = (
                catalog.getSkills(item.id) || []
            ).map(skill => ({
                id: skill.id,
                name: skill.name,
                min: skill.min,
                max: skill.max
            }));

            const existing = (
                subjects[item.id] || []
            ).map(([id, name]) => ({
                id,
                name
            }));

            const legacy =
                item.id === "IT" ||
                item.id === "THERMAL";

            return {
                majorId: item.id,
                programCode: item.code,
                majorName: item.name,

                canonicalSkills: canonical,
                academicSkills: existing,

                canonicalCount: canonical.length,
                academicCount: existing.length,

                legacyCompatibility: legacy,
                automaticScoreConversion: false,

                scoreMin: 1,
                scoreMax: 5,

                source: "V25_PROFILE_CATALOG"
            };
        },

        getCanonicalStatus() {

            const majors = (
                catalog?.getMajors?.() || []
            ).filter(item =>
                item.active === true &&
                item.profileSupported === true
            );

            return {
                version: "25.02.AUDIT05C3B",
                totalMajors: majors.length,

                totalCanonicalSkills:
                    majors.reduce(
                        (sum, item) =>
                            sum +
                            catalog.getSkills(
                                item.id
                            ).length,
                        0
                    ),

                totalAcademicSkills:
                    Object.values(subjects).reduce(
                        (sum, skills) =>
                            sum + skills.length,
                        0
                    ),

                legacyCompatibility: true,
                automaticScoreConversion: false
            };
        },

        getMajors() {
            return Object.keys(subjects);
        },

        getSkills(majorId) {
            return (subjects[majorId] || []).map(
                ([id, name]) => ({id, name})
            );
        },

        getMajorName(majorId) {
            return names[majorId] || null;
        }
    });

    window.EduPathAcademicConfigV25 = configuration;

    const key = profile && major
        ? "edupath_academic_form_v1_" +
          encodeURIComponent(profile.studentId) +
          "_" + major
        : null;

    const panel = document.createElement("div");
    panel.id = "epStudentAcademicForm";
    panel.className = "ep-academic-panel academic-box";

    if (!key || !subjects[major]) {
        panel.innerHTML = `
            <h3>Thông tin học tập cá nhân</h3>
            <p>Vui lòng tạo hồ sơ và chọn ngành chính
            trước khi thực hiện đánh giá.</p>
        `;
    } else {
        panel.innerHTML = `
            <h3>Thông tin học tập cá nhân</h3>
            <p>Biểu mẫu dành cho sinh viên EAUT.</p>

            <div class="ep-student-major">
                <strong>Ngành học chính</strong>
                <p id="epStudentMajorName"></p>
                <small>Được lấy từ hồ sơ sinh viên.</small>
            </div>

            <form id="epStudentAcademicDataForm">
                <div class="ep-student-fields">
                    <label>
                        Học kỳ hiện tại
                        <select name="semester" required>
                            <option value="">Chọn học kỳ</option>
                        </select>
                    </label>

                    <label>
                        GPA tích lũy (hệ 4)
                        <input name="gpa" type="number"
                            min="0" max="4" step="0.01"
                            placeholder="Ví dụ: 2.80" required>
                    </label>

                    <label>
                        Tín chỉ đã tích lũy
                        <input name="credits" type="number"
                            min="0" max="300" step="1"
                            placeholder="Ví dụ: 81" required>
                    </label>
                </div>

                <h4>Tự đánh giá kỹ năng chuyên ngành</h4>
                <p>1 = Cần hỗ trợ, 5 = Thành thạo</p>

                <div id="epStudentSkillFields"></div>

                <button type="submit" class="ep-student-save">
                    Lưu thông tin học tập
                </button>

                <p id="epStudentFormStatus"
                   role="status" aria-live="polite"></p>
            </form>
        `;
    }

    const firstPanel = section.querySelector(".ep-academic-panel");

    if (firstPanel) {
        firstPanel.before(panel);
    } else {
        section.appendChild(panel);
    }

    if (!key || !subjects[major]) return;

    document.getElementById("epStudentMajorName").textContent =
        names[major];

    const form = document.getElementById(
        "epStudentAcademicDataForm"
    );

    const semester = form.elements.namedItem("semester");

    for (let i = 1; i <= 12; i++) {
        const option = document.createElement("option");
        option.value = String(i);
        option.textContent = "Học kỳ " + i;
        semester.appendChild(option);
    }

    const skillContainer = document.getElementById(
        "epStudentSkillFields"
    );

    subjects[major].forEach(([id, label]) => {
        const wrapper = document.createElement("label");
        wrapper.className = "ep-student-skill";

        const title = document.createElement("span");
        title.textContent = label;

        const select = document.createElement("select");
        select.name = "skill_" + id;
        select.required = true;

        const placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent = "Chọn mức độ";
        select.appendChild(placeholder);

        for (let i = 1; i <= 5; i++) {
            const option = document.createElement("option");
            option.value = String(i);
            option.textContent = i + "/5";
            select.appendChild(option);
        }

        wrapper.append(title, select);
        skillContainer.appendChild(wrapper);
    });

    try {
        const raw = localStorage.getItem(key);

        if (raw) {
            const saved = JSON.parse(raw);

            if (
                saved &&
                saved.version === 1 &&
                saved.major === major &&
                saved.studentId === profile.studentId
            ) {
                const values = {
                    semester: saved.semester,
                    gpa: saved.gpa,
                    credits: saved.credits
                };

                for (const [name, value] of Object.entries(values)) {
                    const field = form.elements.namedItem(name);

                    if (field && value !== null && value !== undefined) {
                        field.value = String(value);
                    }
                }

                for (const [id] of subjects[major]) {
                    const field = form.elements.namedItem("skill_" + id);
                    const value = saved.skills?.[id];

                    if (field && value != null) {
                        field.value = String(value);
                    }
                }
            }
        }
    } catch (error) {
        console.warn("Cannot restore academic form:", error);
    }

    form.addEventListener("submit", event => {
        event.preventDefault();
        // EDUPATH_ACADEMIC_STALE_FORM_GUARD

        if (
            event.currentTarget !== form ||
            !form.isConnected ||
            document.getElementById(
                "epStudentAcademicDataForm"
            ) !== form ||
            sessionStorage.getItem(
                "edupath_active_student_v1"
            ) !== profile.studentId
        ) {
            return;
        }


        const status = document.getElementById(
            "epStudentFormStatus"
        );

        const currentProfile = manager.load();

        if (
            !currentProfile ||
            currentProfile.studentId !== profile.studentId ||
            currentProfile.major !== major
        ) {
            status.textContent =
                "Hồ sơ đã thay đổi. Vui lòng tải lại trang.";
            return;
        }

        const gpa = Number(form.elements.namedItem("gpa").value);
        const credits = Number(
            form.elements.namedItem("credits").value
        );
        const semesterValue = Number(
            form.elements.namedItem("semester").value
        );

        const skills = {};

        for (const [id] of subjects[major]) {
            skills[id] = Number(
                form.elements.namedItem("skill_" + id).value
            );
        }

        const valid =
            form.checkValidity() &&
            Number.isFinite(gpa) &&
            gpa >= 0 && gpa <= 4 &&
            Number.isInteger(credits) &&
            credits >= 0 && credits <= 300 &&
            Number.isInteger(semesterValue) &&
            semesterValue >= 1 && semesterValue <= 12 &&
            Object.values(skills).every(
                value => Number.isInteger(value) &&
                         value >= 1 && value <= 5
            );

        if (!valid) {
            status.textContent = "Vui lòng kiểm tra dữ liệu nhập.";
            form.reportValidity();
            return;
        }

        const data = {
            version: 1,
            studentId: profile.studentId,
            major,
            semester: semesterValue,
            gpa,
            credits,
            skills,
            updatedAt: new Date().toISOString()
        };

        try {
            localStorage.setItem(key, JSON.stringify(data));

            // EDUPATH_ACADEMIC_SAVE_SYNC_V25
            try {
                window.dispatchEvent(
                    new CustomEvent(
                        "edupath:v25:academic-save-success",
                        {
                            detail: Object.freeze({
                                group: "V1",
                                form,
                                studentId: profile.studentId,
                                major,
                                key
                            })
                        }
                    )
                );
            } catch (syncError) {
                console.warn(
                    "[Academic V1] Save sync event failed",
                    syncError
                );
            }
            status.textContent = "Đã lưu thông tin học tập.";
        } catch (error) {
            status.textContent =
                "Không thể lưu dữ liệu trên trình duyệt.";
            console.error(error);
        }
    });

    const style = document.createElement("style");
    style.id = "epStudentAcademicFormStyle";

    style.textContent = `
        #epStudentAcademicForm {
            color: inherit;
        }

        #epStudentAcademicForm .ep-student-major {
            padding: 16px;
            border-radius: 14px;
            background: rgba(120,130,150,.09);
            margin: 16px 0;
        }

        #epStudentAcademicForm .ep-student-fields {
            display: grid;
            grid-template-columns:
                repeat(auto-fit, minmax(190px, 1fr));
            gap: 14px;
        }

        #epStudentAcademicForm label {
            display: flex;
            flex-direction: column;
            gap: 7px;
            margin: 12px 0;
        }

        #epStudentAcademicForm input,
        #epStudentAcademicForm select {
            width: 100%;
            box-sizing: border-box;
            padding: 11px;
            border-radius: 11px;
            border: 1px solid #94a3b8;
            background: var(--ep-input-bg, #fff);
            color: var(--ep-text, #111827);
            font: inherit;
        }

        #epStudentAcademicForm .ep-student-save {
            margin-top: 18px;
            padding: 12px 20px;
            border: none;
            border-radius: 12px;
            background: #635bdb;
            color: white;
            cursor: pointer;
        }

        #epStudentFormStatus {
            margin-top: 12px;
        }
    `;

    style.id = "epStudentAcademicLifecycleStyle";

    if (!document.getElementById(style.id)) {
        document.head.appendChild(style);
    }

    window.EduPathStudentAcademicForm = Object.freeze({
        ready: true,
        version: "21E.1M.5D.3C.3A",
        major
    });

    console.log("[Student Academic Form] READY", major);

    }

    window.EduPathAcademicFormLifecycleV25 = Object.freeze({
        version: "25.02.AUDIT05C5B2B",
        mount
    });

    // Preserve original startup behavior.
    mount();

})();