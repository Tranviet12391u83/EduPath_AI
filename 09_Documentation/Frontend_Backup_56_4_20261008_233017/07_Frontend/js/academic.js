(() => {
    "use strict";

    const API = "http://127.0.0.1:8000/academic/analyze";

    const button = document.getElementById("academicAnalyzeButton");
    const errorBox = document.getElementById("academicError");
    const riskBox = document.getElementById("academicRiskResult");
    const probabilityBox = document.getElementById("academicProbabilityResult");
    const clusterBox = document.getElementById("academicClusterResult");

    if (!button) return;

    function showText(element, value) {
        element.textContent = value == null
            ? "Không có dữ liệu"
            : String(value);
    }

    function parseInput(id, optional = false) {
        const raw = document.getElementById(id).value.trim();

        if (optional && (!raw || raw === "null")) {
            return null;
        }

        if (!raw) {
            throw new Error("Vui lòng nhập dữ liệu JSON.");
        }

        const value = JSON.parse(raw);

        if (
            value === null ||
            typeof value !== "object" ||
            Array.isArray(value)
        ) {
            throw new Error("Dữ liệu phải là một JSON object.");
        }

        return value;
    }

    button.addEventListener("click", async () => {
        errorBox.textContent = "";
        button.disabled = true;
        button.textContent = "Đang phân tích...";

        try {
            const riskData = parseInput("academicRiskInput", true);
            const clusterData = parseInput("academicClusterInput", true);

            if (riskData === null && clusterData === null) {
                throw new Error(
                    "Cần cung cấp risk_data hoặc cluster_data."
                );
            }

            const response = await fetch(API, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    risk_data: riskData,
                    cluster_data: clusterData
                })
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    "API HTTP " + response.status + ": " +
                    JSON.stringify(result.detail ?? result)
                );
            }

            const risk = result.risk_prediction;
            const cluster = result.student_cluster;

            riskBox.textContent = risk
                ? JSON.stringify(risk, null, 2)
                : "Chưa thực hiện dự đoán Risk.";

            probabilityBox.textContent = "";

            if (risk && risk.probabilities) {
                const heading = document.createElement("h4");
                heading.textContent = "Xác suất dự đoán";
                probabilityBox.appendChild(heading);

                for (const [name, value] of Object.entries(risk.probabilities)) {
                    const p = document.createElement("p");
                    p.textContent = `${name}: ${(Number(value) * 100).toFixed(2)}%`;
                    probabilityBox.appendChild(p);
                }
            }

            showText(
                clusterBox,
                cluster
                    ? JSON.stringify(cluster, null, 2)
                    : "Chưa thực hiện phân nhóm K-Means."
            );

        } catch (error) {
            errorBox.textContent = error.message;
        } finally {
            button.disabled = false;
            button.textContent = "Phân tích học thuật";
        }
    });
})();