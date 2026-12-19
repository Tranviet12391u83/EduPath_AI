(() => {
    "use strict";

    const API = "http://127.0.0.1:8000/academic/analyze";

    const button = document.getElementById("riskPredictButton");
    const input = document.getElementById("academicRiskInput");
    const error = document.getElementById("academicError");
    const resultBox = document.getElementById("academicRiskResult");
    const probabilityBox = document.getElementById(
        "academicProbabilityResult"
    );

    if (!button || !input || !error ||
        !resultBox || !probabilityBox) {
        console.error("Risk page: Required HTML elements missing.");
        return;
    }

    button.addEventListener("click", async () => {
        error.textContent = "";
        button.disabled = true;
        button.textContent = "Đang dự đoán...";

        try {
            const raw = input.value.trim();

            if (!raw || raw === "null") {
                throw new Error("Vui lòng nhập JSON Risk.");
            }

            let riskData;

            try {
                riskData = JSON.parse(raw);
            } catch {
                throw new Error("JSON không hợp lệ.");
            }

            if (!riskData ||
                typeof riskData !== "object" ||
                Array.isArray(riskData)) {
                throw new Error("Risk data phải là JSON object.");
            }

            const response = await fetch(API, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    risk_data: riskData,
                    cluster_data: null
                })
            });

            const payload = await response.json();

            if (!response.ok) {
                throw new Error(
                    "API HTTP " + response.status + ": " +
                    JSON.stringify(payload.detail ?? payload)
                );
            }

            const risk = payload.risk_prediction;

            if (!risk) {
                throw new Error(
                    "API không trả về risk_prediction."
                );
            }

            resultBox.textContent = JSON.stringify(
                risk, null, 2
            );

            probabilityBox.replaceChildren();

            if (risk.probabilities) {
                const heading = document.createElement("h3");
                heading.textContent = "Xác suất dự đoán";
                probabilityBox.appendChild(heading);

                for (const [name, value] of
                    Object.entries(risk.probabilities)) {

                    const line = document.createElement("p");
                    line.textContent =
                        `${name}: ${(Number(value) * 100).toFixed(2)}%`;

                    probabilityBox.appendChild(line);
                }
            }
        } catch (err) {
            error.textContent = err.message;
        } finally {
            button.disabled = false;
            button.textContent = "Predict Academic Risk";
        }
    });
})();