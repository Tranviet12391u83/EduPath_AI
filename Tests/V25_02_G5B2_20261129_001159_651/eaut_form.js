
document.addEventListener("DOMContentLoaded", async () => {
    const section = document.getElementById(
        "thermalAssessment"
    );
    const container = document.getElementById(
        "thermalQuestions"
    );
    const form = document.getElementById(
        "thermalForm"
    );
    const status = document.getElementById(
        "thermalFormStatus"
    );
    const majorSelect = document.getElementById(
        "majorSelect"
    );
    const continueButton = document.getElementById(
        "continueButton"
    );

    if (
        !section || !container || !form ||
        !status || !majorSelect || !continueButton
    ) {
        console.error("Thermal form elements missing");
        return;
    }

    let questions = [];

    try {
        const response = await fetch(
            "data/eaut_thermal_questions.json",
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
            throw new Error("Invalid question configuration");
        }

        for (const question of questions) {
            const wrapper = document.createElement("div");
            wrapper.className = "thermal-question";
            wrapper.style.marginTop = "22px";

            const label = document.createElement("label");
            label.htmlFor = "question_" + question.id;
            label.textContent =
                question.id + ". " + question.label;

            const select = document.createElement("select");
            select.id = "question_" + question.id;
            select.name = question.id;
            select.required = question.required === true;

            const placeholder = document.createElement("option");
            placeholder.value = "";
            placeholder.textContent = "-- Chọn câu trả lời --";
            select.appendChild(placeholder);

            let values = [];

            if (question.type === "rating") {
                for (
                    let value = question.min;
                    value <= question.max;
                    value++
                ) {
                    values.push({
                        value: String(value),
                        label: String(value)
                    });
                }
            } else if (question.type === "select") {
                values = question.options.map(
                    option => ({
                        value: option,
                        label: option
                    })
                );
            } else {
                throw new Error(
                    "Unsupported question type: " +
                    question.type
                );
            }

            for (const item of values) {
                const option = document.createElement("option");
                option.value = item.value;
                option.textContent = item.label;
                select.appendChild(option);
            }

            wrapper.appendChild(label);
            wrapper.appendChild(select);
            container.appendChild(wrapper);
        }

    } catch (error) {
        status.textContent =
            "Không thể tải câu hỏi: " + error.message;
        console.error(error);
        return;
    }

    continueButton.addEventListener("click", () => {
        const isThermal = majorSelect.value === "THERMAL";

        section.hidden = !isThermal;

        if (isThermal) {
            section.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        }
    });

    majorSelect.addEventListener("change", () => {
        section.hidden = true;
    });


    function renderThermalRoadmap(payload, data, options = {}) {
            const title = document.getElementById(
                "thermalResultTitle"
            );
            const summary = document.getElementById(
                "thermalResultSummary"
            );
            const skills = document.getElementById(
                "thermalSelectedSkills"
            );
            const weeks = document.getElementById(
                "thermalWeeks"
            );

            title.textContent = "Lộ trình học tập cá nhân hóa";
            summary.replaceChildren();
            skills.replaceChildren();
            weeks.replaceChildren();

            function addText(parent, tag, value) {
                const element = document.createElement(tag);
                element.textContent = String(value);
                parent.appendChild(element);
                return element;
            }

            addText(
                summary,
                "p",
                data.duration_weeks + " tuần | " +
                data.weekly_hours + " giờ/tuần"
            );

            addText(skills, "h3", "Kỹ năng ưu tiên");

            for (const skill of data.selected_skills) {
                addText(
                    skills,
                    "p",
                    skill.skill_id +
                    " | Điểm ưu tiên: " +
                    skill.priority_score +
                    " | " + skill.reason
                );
            }

            addText(weeks, "h3", "Kế hoạch từng tuần");

            
            const progressManager = window.EduPathProgress;

            if (!progressManager) {
                throw new Error("Progress manager unavailable");
            }

            const progressPlanId = options.planId ||
                progressManager.createPlanId(
                    payload,
                    data
                );

            
            const overallContainer = document.createElement("div");
            overallContainer.className = "thermal-overall-progress";
            overallContainer.style.padding = "20px";
            overallContainer.style.margin = "20px 0";
            overallContainer.style.border = "1px solid #dbeafe";
            overallContainer.style.borderRadius = "18px";
            overallContainer.style.backgroundColor = "#f8fbff";

            const overallHeading = document.createElement("h3");
            overallHeading.textContent =
                "Tiến độ toàn bộ lộ trình";

            const overallInfo = document.createElement("div");
            overallInfo.style.display = "flex";
            overallInfo.style.justifyContent = "space-between";
            overallInfo.style.marginBottom = "10px";

            const overallCount = document.createElement("span");
            const overallPercent = document.createElement("strong");

            overallInfo.appendChild(overallCount);
            overallInfo.appendChild(overallPercent);

            const overallTrack = document.createElement("div");
            overallTrack.style.height = "12px";
            overallTrack.style.borderRadius = "999px";
            overallTrack.style.backgroundColor = "#dbeafe";
            overallTrack.style.overflow = "hidden";

            const overallFill = document.createElement("div");
            overallFill.style.height = "100%";
            overallFill.style.width = "0%";
            overallFill.style.backgroundColor = "#2563eb";
            overallFill.style.borderRadius = "999px";
            overallFill.style.transition = "width 0.2s ease";

            overallTrack.appendChild(overallFill);
            overallContainer.appendChild(overallHeading);
            overallContainer.appendChild(overallInfo);
            overallContainer.appendChild(overallTrack);

            weeks.appendChild(overallContainer);

            const allActivityIds = [];

            function updateOverallProgress() {
                const total = allActivityIds.length;

                const completed = allActivityIds.filter(
                    id => progressManager.isCompleted(
                        progressPlanId,
                        id
                    )
                ).length;

                const percent = progressManager.calculate(
                    completed,
                    total
                );

                overallCount.textContent =
                    completed + "/" + total +
                    " hoạt động hoàn thành";

                overallPercent.textContent = percent + "%";
                overallFill.style.width = percent + "%";
            }

            for (const week of data.weeks) {
                const card = document.createElement("div");
                card.className = "thermal-week-card";
                card.style.padding = "20px";
                card.style.marginTop = "16px";
                card.style.border = "1px solid #e7eaf0";
                card.style.borderRadius = "16px";

                addText(
                    card,
                    "h3",
                    "Tuần " + week.week +
                    " - " + week.total_hours + " giờ"
                );

                
                const progressContainer =
                    document.createElement("div");
                progressContainer.className = "thermal-week-progress";
                progressContainer.style.marginTop = "14px";
                progressContainer.style.marginBottom = "18px";

                const progressInfo = document.createElement("div");
                progressInfo.style.display = "flex";
                progressInfo.style.justifyContent = "space-between";
                progressInfo.style.alignItems = "center";
                progressInfo.style.marginBottom = "8px";

                const progressCount = document.createElement("span");
                const progressPercent = document.createElement("strong");

                progressInfo.appendChild(progressCount);
                progressInfo.appendChild(progressPercent);

                const progressTrack = document.createElement("div");
                progressTrack.style.height = "10px";
                progressTrack.style.borderRadius = "999px";
                progressTrack.style.backgroundColor = "#e5e7eb";
                progressTrack.style.overflow = "hidden";

                const progressFill = document.createElement("div");
                progressFill.style.height = "100%";
                progressFill.style.width = "0%";
                progressFill.style.backgroundColor = "#2563eb";
                progressFill.style.borderRadius = "999px";
                progressFill.style.transition = "width 0.2s ease";

                progressTrack.appendChild(progressFill);
                progressContainer.appendChild(progressInfo);
                progressContainer.appendChild(progressTrack);

                card.appendChild(progressContainer);

                const weekActivityIds = [];

                function updateWeekProgress() {
                    const total = weekActivityIds.length;
                    const completed = weekActivityIds.filter(
                        id => progressManager.isCompleted(
                            progressPlanId,
                            id
                        )
                    ).length;

                    const percent = progressManager.calculate(
                        completed,
                        total
                    );

                    progressCount.textContent =
                        completed + "/" + total +
                        " ho\u1ea1t \u0111\u1ed9ng ho\u00e0n th\u00e0nh";

                    progressPercent.textContent = percent + "%";
                    progressFill.style.width = percent + "%";
                }

                for (const [activityIndex, activity] of
                    week.activities.entries()) {
                    const item = document.createElement("div");
                    item.style.marginTop = "16px";

                    addText(
                        item,
                        "h4",
                        activity.skill_name +
                        " (" + activity.hours + " giờ)"
                    );

                    addText(
                        item,
                        "p",
                        "Chủ đề: " + activity.topic
                    );

                    addText(
                        item,
                        "p",
                        "Hoạt động: " + activity.activity
                    );

                    addText(
                        item,
                        "p",
                        "Sản phẩm: " + activity.deliverable
                    );

                    // Assessment details from the roadmap API.
                    const assessmentFields = [
                        ["Mục tiêu học tập", "learning_objective"],
                        ["Hoạt động học tập chi tiết", "learning_activity"],
                        ["Sản phẩm đánh giá", "assessment_deliverable"],
                        ["Tiêu chí đánh giá", "assessment_criteria"]
                    ];

                    const assessmentBox = document.createElement("div");
                    assessmentBox.className = "thermal-assessment-box";
                    assessmentBox.style.marginTop = "12px";
                    assessmentBox.style.padding = "16px";
                    assessmentBox.style.borderRadius = "14px";
                    assessmentBox.style.backgroundColor = "#f8fafc";
                    assessmentBox.style.border = "1px solid #e7eaf0";

                    for (const [label, key] of assessmentFields) {
                        const value = activity[key];

                        if (typeof value !== "string" || !value.trim()) {
                            continue;
                        }

                        const detail = document.createElement("div");
                        detail.className = "thermal-assessment-detail";
                        detail.style.marginBottom = "12px";

                        const heading = document.createElement("strong");
                        heading.textContent = label;
                        heading.style.display = "block";
                        heading.style.marginBottom = "5px";

                        const content = document.createElement("p");
                        content.textContent = value;
                        content.style.margin = "0";
                        content.style.lineHeight = "1.6";
                        content.style.overflowWrap = "anywhere";

                        detail.appendChild(heading);
                        detail.appendChild(content);
                        assessmentBox.appendChild(detail);
                    }

                    if (assessmentBox.childElementCount > 0) {
                        item.appendChild(assessmentBox);
                    }

                    
                    const activityId =
                        "W" + week.week + "_A" + (activityIndex + 1);

                    weekActivityIds.push(activityId);
                    allActivityIds.push(activityId);

                    const progressLabel = document.createElement("label");
                    progressLabel.className = "thermal-progress-label";
                    progressLabel.style.display = "flex";
                    progressLabel.style.alignItems = "center";
                    progressLabel.style.gap = "10px";
                    progressLabel.style.marginTop = "14px";
                    progressLabel.style.cursor = "pointer";

                    const progressCheckbox = document.createElement("input");
                    progressCheckbox.type = "checkbox";
                    progressCheckbox.className = "thermal-progress-checkbox";

                    progressCheckbox.checked =
                        progressManager.isCompleted(
                            progressPlanId,
                            activityId
                        );

                    const progressText = document.createElement("span");
                    progressText.textContent =
                        "\u0110\u00e1nh d\u1ea5u \u0111\u00e3 ho\u00e0n th\u00e0nh";

                    progressLabel.appendChild(progressCheckbox);
                    progressLabel.appendChild(progressText);

                    progressCheckbox.addEventListener("change", () => {
                        const saved = progressManager.setCompleted(
                            progressPlanId,
                            activityId,
                            progressCheckbox.checked
                        );

                        if (saved) {
                            updateWeekProgress();
                            updateOverallProgress();
                        }

                        if (!saved) {
                            progressCheckbox.checked =
                                !progressCheckbox.checked;

                            window.alert(
                                "Kh\u00f4ng th\u1ec3 l\u01b0u ti\u1ebfn \u0111\u1ed9."
                            );
                        }
                    });

                    item.appendChild(progressLabel);

                    card.appendChild(item);
                }

                updateWeekProgress();

                weeks.appendChild(card);
            }

            updateOverallProgress();
            return progressPlanId;



    }
    // THERMAL_RESUME_FUNCTION_V1
    function resumeThermalRoadmap() {
        const store = window.EduPathRoadmapStore;

        if (!store) {
            console.warn("Roadmap Store unavailable");
            return false;
        }

        const saved = store.load("THERMAL");

        if (!saved) {
            console.warn("No saved Thermal roadmap");
            return false;
        }

        try {
            const renderedPlanId = renderThermalRoadmap(
                saved.payload,
                saved.roadmap,
                { planId: saved.planId }
            );

            if (renderedPlanId !== saved.planId) {
                throw new Error("Plan ID mismatch");
            }

            const resultSection = document.getElementById(
                "thermalRoadmapResult"
            );

            resultSection.hidden = false;

            const status = document.getElementById(
                "thermalFormStatus"
            );

            status.textContent =
                "Da khoi phuc lo trinh NHIET da luu.";

            document.getElementById(
                "thermalRoadmapResult"
            ).scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

            return true;

        } catch (error) {
            console.error("Thermal resume failed:", error);
            return false;
        }
    }

    window.EduPathResumeThermal = resumeThermalRoadmap;
    form.addEventListener("submit", async event => {
        event.preventDefault();

        const scores = {};

        for (let i = 1; i <= 9; i++) {
            const id = "T" + String(i).padStart(2, "0");
            scores[id] = Number(
                document.getElementById("question_" + id).value
            );
        }

        const payload = {
            scores,
            t10: document.getElementById("question_T10").value,
            t11: document.getElementById("question_T11").value,
            t12: document.getElementById("question_T12").value,
            weekly_hours: Number(
                document.getElementById("weeklyHours").value
            ),
            duration: Number(
                document.getElementById("roadmapDuration").value
            )
        };

        const resultSection = document.getElementById(
            "thermalRoadmapResult"
        );

        resultSection.hidden = true;
        status.textContent = "Đang tạo lộ trình học tập...";

        const submitButton = form.querySelector(
            'button[type="submit"]'
        );

        submitButton.disabled = true;

        try {
            const response = await fetch(
                "http://127.0.0.1:8000/eaut/thermal/roadmap",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(payload)
                }
            );

            if (!response.ok) {
                const detail = await response.text();
                throw new Error(
                    "HTTP " + response.status + ": " +
                    detail.slice(0, 400)
                );
            }

            const data = await response.json();

            if (
                !Array.isArray(data.weeks) ||
                !Array.isArray(data.selected_skills)
            ) {
                throw new Error("Invalid API response");
            }

            const progressPlanId = renderThermalRoadmap(payload, data);

            // THERMAL_ROADMAP_AUTOSAVE_V1
            const roadmapStore = window.EduPathRoadmapStore;

            if (!roadmapStore) {
                console.warn("Roadmap store unavailable");
            } else {
                const roadmapSaved = roadmapStore.save(
                    "THERMAL",
                    progressPlanId,
                    payload,
                    data
                );

                if (!roadmapSaved) {
                    console.warn("Thermal roadmap autosave failed");
                }
            }

            resultSection.hidden = false;

            status.textContent =
                "Đã tạo lộ trình thành công.";

            resultSection.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

        } catch (error) {
            console.error(error);

            status.textContent =
                "Không thể tạo lộ trình: " + error.message;

        } finally {
            submitButton.disabled = false;
        }
    });
});
