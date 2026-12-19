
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

    form.addEventListener("submit", event => {
        event.preventDefault();

        const scores = {};

        for (let i = 1; i <= 9; i++) {
            const id = "T" + String(i).padStart(2, "0");
            scores[id] = Number(
                document.getElementById(
                    "question_" + id
                ).value
            );
        }

        const payload = {
            scores: scores,
            t10: document.getElementById(
                "question_T10"
            ).value,
            t11: document.getElementById(
                "question_T11"
            ).value,
            t12: document.getElementById(
                "question_T12"
            ).value,
            weekly_hours: Number(
                document.getElementById(
                    "weeklyHours"
                ).value
            ),
            duration: Number(
                document.getElementById(
                    "roadmapDuration"
                ).value
            )
        };

        console.log("Thermal assessment payload:", payload);

        status.textContent =
            "?? ki?m tra bi?u m?u th?nh c?ng. " +
            "D? li?u s?n s?ng g?i ??n Backend.";
    });
});
