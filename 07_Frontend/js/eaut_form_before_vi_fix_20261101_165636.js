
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
            "Kh?ng th? t?i c?u h?i: " + error.message;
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
        status.textContent = "Dang tao lo trinh hoc tap...";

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

            title.textContent = "Lo trinh hoc tap ca nhan hoa";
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
                data.duration_weeks + " tuan | " +
                data.weekly_hours + " gio/ tuan"
            );

            addText(skills, "h3", "Ky nang uu tien");

            for (const skill of data.selected_skills) {
                addText(
                    skills,
                    "p",
                    skill.skill_id +
                    " | Diem uu tien: " +
                    skill.priority_score +
                    " | " + skill.reason
                );
            }

            addText(weeks, "h3", "Ke hoach tung tuan");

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
                    "Tuan " + week.week +
                    " - " + week.total_hours + " gio"
                );

                for (const activity of week.activities) {
                    const item = document.createElement("div");
                    item.style.marginTop = "16px";

                    addText(
                        item,
                        "h4",
                        activity.skill_name +
                        " (" + activity.hours + " gio)"
                    );

                    addText(
                        item,
                        "p",
                        "Chu de: " + activity.topic
                    );

                    addText(
                        item,
                        "p",
                        "Hoat dong: " + activity.activity
                    );

                    addText(
                        item,
                        "p",
                        "San pham: " + activity.deliverable
                    );

                    card.appendChild(item);
                }

                weeks.appendChild(card);
            }

            resultSection.hidden = false;

            status.textContent =
                "Da tao lo trinh thanh cong.";

            resultSection.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

        } catch (error) {
            console.error(error);

            status.textContent =
                "Khong the tao lo trinh: " + error.message;

        } finally {
            submitButton.disabled = false;
        }
    });
});
