document.addEventListener("DOMContentLoaded", async () => {
    "use strict";

    const get = id => document.getElementById(id);

    const section = get("itAssessment");
    const form = get("itForm");
    const container = get("itQuestions");
    const status = get("itFormStatus");
    const majorSelect = get("majorSelect");
    const continueButton = get("continueButton");
    const resultSection = get("itRoadmapResult");

    const required = [
        section, form, container, status,
        majorSelect, continueButton, resultSection,
        get("itWeeklyHours"), get("itRoadmapDuration"),
        get("itResultTitle"), get("itResultSummary"),
        get("itSelectedSkills"), get("itWeeks")
    ];

    if (required.some(element => !element)) {
        console.error("IT form: required elements missing");
        return;
    }

    const addText = (parent, tag, value) => {
        const element = document.createElement(tag);
        element.textContent = String(value ?? "");
        parent.appendChild(element);
        return element;
    };

    let questions = [];

    try {
        const response = await fetch(
            "data/eaut_it_questions.json",
            { cache: "no-store" }
        );

        if (!response.ok) {
            throw new Error("HTTP " + response.status);
        }

        questions = await response.json();

        if (
            !Array.isArray(questions) ||
            questions.length !== 12
        ) {
            throw new Error("Invalid IT questions");
        }

        for (const question of questions) {
            const wrapper = document.createElement("div");
            wrapper.className = "eaut-question";

            const label = document.createElement("label");
            label.htmlFor = "it_" + question.id;
            label.textContent = question.label;
            wrapper.appendChild(label);

            const select = document.createElement("select");
            select.id = "it_" + question.id;
            select.name = question.id;
            select.required = true;

            const placeholder = document.createElement("option");
            placeholder.value = "";
            placeholder.textContent = "-- Chọn --";
            select.appendChild(placeholder);

            if (/^IT0[1-9]$/.test(question.id)) {
                for (let value = 1; value <= 5; value++) {
                    const option = document.createElement("option");
                    option.value = String(value);
                    option.textContent = String(value);
                    select.appendChild(option);
                }
            } else {
                for (const value of question.options || []) {
                    const option = document.createElement("option");
                    option.value = value;
                    option.textContent = value;
                    select.appendChild(option);
                }
            }

            wrapper.appendChild(select);
            container.appendChild(wrapper);
        }

    } catch (error) {
        status.textContent =
            "Không thể tải câu hỏi CNTT: " +
            error.message;
        console.error(error);
        return;
    }

    const hideIT = () => {
        section.hidden = true;
        resultSection.hidden = true;
    };

    continueButton.addEventListener("click", () => {
        const isIT = majorSelect.value === "IT";
        section.hidden = !isIT;
        resultSection.hidden = true;

        if (isIT) {
            status.textContent =
                "Đã sẵn sàng 12 câu hỏi CNTT.";
        }
    });

    majorSelect.addEventListener("change", hideIT);

        function renderITRoadmap(payload, roadmap, options = {}) {
            get("itResultTitle").textContent =
                "Lộ trình CNTT cá nhân hóa";

            const summary = get("itResultSummary");
            const skills = get("itSelectedSkills");
            const weeks = get("itWeeks");

            summary.replaceChildren();
            skills.replaceChildren();
            weeks.replaceChildren();

            addText(
                summary, "p",
                "Thời lượng: " +
                roadmap.duration_weeks +
                " tuần | " +
                roadmap.weekly_hours +
                " giờ/tuần"
            );

            addText(
                skills, "h3",
                "Kỹ năng ưu tiên"
            );

            const selectedSkills = Array.isArray(
                roadmap.selected_skills
            ) ? roadmap.selected_skills : [];

            const skillList = document.createElement("ul");

            const skillNames = new Map();

            for (const week of (roadmap.weeks || [])) {
                for (const activity of (week.activities || [])) {
                    if (activity.skill_id && activity.skill_name) {
                        skillNames.set(
                            activity.skill_id,
                            activity.skill_name
                        );
                    }
                }
            }

            for (const skill of selectedSkills) {
                const id = typeof skill === "string"
                    ? skill
                    : skill.skill_id || "";

                const name = typeof skill === "string"
                    ? skillNames.get(id) || id
                    : skill.skill_name || skillNames.get(id) || id;

                const label = name && name !== id
                    ? name + " (" + id + ")"
                    : id;

                addText(skillList, "li", label);
            }

            skills.appendChild(skillList);


            // IT_PROGRESS_INTEGRATION_V1
            const progressManager = window.EduPathProgress;
            if (!progressManager) {
                throw new Error("Progress manager unavailable");
            }

            const progressPlanId = options.planId || progressManager.createPlanId(
                payload, roadmap
            );

            const allActivityIds = [];
            const overallBox = document.createElement("div");
            overallBox.className = "it-overall-progress";
            overallBox.style.cssText =
                "padding:20px;margin:20px 0;border:1px solid #dbeafe;" +
                "border-radius:18px;background:#f8fbff";

            const overallTitle = document.createElement("h3");
            overallTitle.textContent =
                "\u0054i\u1ebfn \u0111\u1ed9 to\u00e0n b\u1ed9 l\u1ed9 tr\u00ecnh";
            const overallCount = document.createElement("p");
            const overallBar = document.createElement("progress");
            overallBar.max = 100;
            overallBar.value = 0;
            overallBar.style.width = "100%";

            overallBox.append(overallTitle, overallCount, overallBar);
            weeks.appendChild(overallBox);

            function updateOverallProgress() {
                const completed = allActivityIds.filter(id =>
                    progressManager.isCompleted(progressPlanId, id)
                ).length;
                const total = allActivityIds.length;
                const percent = progressManager.calculate(completed, total);
                overallCount.textContent =
                    completed + "/" + total + " ho\u1ea1t \u0111\u1ed9ng - " +
                    percent + "%";
                overallBar.value = percent;
            }

            for (const week of roadmap.weeks) {

                const weekActivityIds = [];
                const weekProgress = document.createElement("div");
                weekProgress.className = "it-week-progress";
                weekProgress.style.cssText = "margin:14px 0 18px";

                const weekCount = document.createElement("p");
                const weekBar = document.createElement("progress");
                weekBar.max = 100;
                weekBar.value = 0;
                weekBar.style.width = "100%";

                weekProgress.append(weekCount, weekBar);
                function updateWeekProgress() {
                    const completed = weekActivityIds.filter(id =>
                        progressManager.isCompleted(progressPlanId, id)
                    ).length;
                    const total = weekActivityIds.length;
                    const percent = progressManager.calculate(completed, total);
                    weekCount.textContent =
                        completed + "/" + total + " ho\u1ea1t \u0111\u1ed9ng - " +
                        percent + "%";
                    weekBar.value = percent;
                }


                const card = document.createElement("div");
                card.className = "eaut-week-card";
                card.appendChild(weekProgress);

                addText(
                    card, "h3",
                    "Tuần " +
                    (week.week ?? week.week_number ?? "")
                );

                const activities = Array.isArray(
                    week.activities
                ) ? week.activities : [];

                for (const activity of activities) {
                    const item = document.createElement("div");
                    item.className = "eaut-activity";

                    addText(
                        item, "h4",
                        activity.skill_name ||
                        activity.skill_id ||
                        "Hoạt động học tập"
                    );

                    for (const [title, field] of [
                        ["Chủ đề", "topic"],
                        ["Hoạt động", "activity"],
                        ["Mục tiêu", "learning_objective"],
                        ["Thực hành", "learning_activity"],
                        ["Sản phẩm", "deliverable"],
                        ["Đánh giá", "assessment_criteria"]
                    ]) {
                        if (activity[field]) {
                            addText(
                                item, "p",
                                title + ": " + activity[field]
                            );
                        }
                    }


                    const activityId =
                        "W" + (week.week ?? week.week_number) +
                        "_A" + (weekActivityIds.length + 1);

                    weekActivityIds.push(activityId);
                    allActivityIds.push(activityId);

                    const label = document.createElement("label");
                    label.className = "it-progress-label";
                    label.style.cssText =
                        "display:flex;align-items:center;gap:10px;" +
                        "margin-top:14px;cursor:pointer";

                    const checkbox = document.createElement("input");
                    checkbox.type = "checkbox";
                    checkbox.className = "it-progress-checkbox";
                    checkbox.checked = progressManager.isCompleted(
                        progressPlanId, activityId
                    );

                    const labelText = document.createElement("span");
                    labelText.textContent =
                        "\u0110\u00e1nh d\u1ea5u ho\u00e0n th\u00e0nh";

                    checkbox.addEventListener("change", () => {
                        const saved = progressManager.setCompleted(
                            progressPlanId, activityId, checkbox.checked
                        );
                        if (!saved) {
                            checkbox.checked = !checkbox.checked;
                            status.textContent =
                                "Kh\u00f4ng th\u1ec3 l\u01b0u ti\u1ebfn \u0111\u1ed9.";
                            return;
                        }
                        updateWeekProgress();
                        updateOverallProgress();
                    });

                    label.append(checkbox, labelText);
                    item.appendChild(label);

                    card.appendChild(item);
                }

                updateWeekProgress();
                weeks.appendChild(card);
            }

            updateOverallProgress();
            return progressPlanId;



        }
    // IT_RESUME_FUNCTION_V1
    function resumeITRoadmap() {
        const store = window.EduPathRoadmapStore;

        if (!store) {
            console.warn("Roadmap Store unavailable");
            return false;
        }

        const saved = store.load("IT");

        if (!saved) {
            status.textContent =
                "\u0043\u0068\u01b0\u0061 \u0063\u00f3 \u006c\u1ed9 \u0074\u0072\u00ec\u006e\u0068 \u0043\u004e\u0054\u0054 \u0111\u00e3 \u006c\u01b0\u0075\u002e";
            return false;
        }

        try {
            const renderedPlanId = renderITRoadmap(
                saved.payload,
                saved.roadmap,
                { planId: saved.planId }
            );

            if (renderedPlanId !== saved.planId) {
                throw new Error("Plan ID mismatch");
            }

            resultSection.hidden = false;

            status.textContent =
                "Da khoi phuc lo trinh CNTT da luu.";

            resultSection.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

            return true;
        } catch (error) {
            console.error("IT resume failed:", error);
            status.textContent =
                "Khong the khoi phuc lo trinh CNTT: " +
                error.message;
            return false;
        }
    }

    window.EduPathResumeIT = resumeITRoadmap;
    form.addEventListener("submit", async event => {
        event.preventDefault();

        if (majorSelect.value !== "IT") {
            status.textContent =
                "Vui lòng chọn ngành CNTT.";
            return;
        }

        const scores = {};

        for (let i = 1; i <= 9; i++) {
            const id = "IT" + String(i).padStart(2, "0");
            const value = Number(get("it_" + id).value);

            if (!Number.isInteger(value) ||
                value < 1 || value > 5) {
                status.textContent =
                    "Vui lòng hoàn thành " + id;
                return;
            }

            scores[id] = value;
        }

        const weeklyHours = Number(
            get("itWeeklyHours").value
        );
        const duration = Number(
            get("itRoadmapDuration").value
        );

        if (
            weeklyHours < 1 ||
            weeklyHours > 40 ||
            !Number.isFinite(weeklyHours) ||
            !Number.isInteger(weeklyHours * 2) ||
            ![4, 8, 12].includes(duration)
        ) {
            status.textContent =
                "Thời lượng học không hợp lệ.";
            return;
        }

        const payload = {
            scores,
            it10: get("it_IT10").value,
            it11: get("it_IT11").value,
            it12: get("it_IT12").value,
            weekly_hours: weeklyHours,
            duration
        };

        resultSection.hidden = true;
        status.textContent =
            "Đang tạo lộ trình CNTT...";

        try {
            const response = await fetch(
                "http://127.0.0.1:8000/eaut/it/roadmap",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(payload)
                }
            );

            if (!response.ok) {
                throw new Error("API HTTP " + response.status);
            }

            const roadmap = await response.json();

            if (
                roadmap.major_id !== "IT" ||
                !Array.isArray(roadmap.weeks)
            ) {
                throw new Error("Invalid IT roadmap response");
            }

            const progressPlanId = renderITRoadmap(payload, roadmap);

            // IT_ROADMAP_AUTOSAVE_V1
            const roadmapStore = window.EduPathRoadmapStore;

            if (!roadmapStore) {
                console.warn("Roadmap store unavailable");
            } else {
                const roadmapSaved = roadmapStore.save(
                    "IT",
                    progressPlanId,
                    payload,
                    roadmap
                );

                if (!roadmapSaved) {
                    console.warn("IT roadmap autosave failed");
                }
            }

            resultSection.hidden = false;
            status.textContent =
                "Đã tạo lộ trình CNTT thành công.";

        } catch (error) {
            status.textContent =
                "Lỗi tạo lộ trình: " +
                error.message;
            console.error(error);
        }
    });
});
