(() => {
    "use strict";

    const resultElement = document.getElementById("academicRiskResult");
    const probabilityElement = document.getElementById(
        "academicProbabilityResult"
    );

    if (!resultElement || !probabilityElement) {
        console.warn("EduPath Risk Chart: Missing result elements.");
        return;
    }

    if (document.getElementById("edupathRiskChart")) {
        return;
    }

    const wrapper = document.createElement("section");
    wrapper.id = "edupathRiskChart";
    wrapper.style.cssText = [
        "margin-top:18px",
        "padding:20px",
        "background:#fff",
        "border:1px solid #dbe3ef",
        "border-radius:12px"
    ].join(";");

    wrapper.innerHTML = `
        <h3 style="margin:0 0 8px">
            Biểu đồ xác suất học thuật
        </h3>
        <p id="riskChartMessage" style="color:#64748b">
            Chưa có kết quả dự đoán Risk.
        </p>
        <div id="riskChartBars"></div>
        <p id="riskChartExplanation"
           style="line-height:1.7;margin-top:14px"></p>
        <details style="margin-top:14px">
            <summary style="cursor:pointer">
                Xem dữ liệu xác suất gốc
            </summary>
            <pre id="riskChartRaw"
                 style="white-space:pre-wrap;overflow-wrap:anywhere"></pre>
        </details>
    `;

    probabilityElement.insertAdjacentElement("afterend", wrapper);

    const labels = {
        Dropout: "Nguy cơ bỏ học",
        Enrolled: "Đang theo học",
        Graduate: "Hoàn thành chương trình"
    };

    const colors = {
        Dropout: "#e16b69",
        Enrolled: "#e3a340",
        Graduate: "#24967b"
    };

    function parseJson(value) {
        if (!value) return null;

        try {
            return JSON.parse(value);
        } catch {
            return null;
        }
    }

    function extractProbabilities() {
        const candidates = [
            parseJson(probabilityElement.textContent.trim()),
            parseJson(resultElement.textContent.trim())
        ];

        for (const candidate of candidates) {
            if (!candidate || typeof candidate !== "object") {
                continue;
            }

            const probabilities =
                candidate.probabilities ||
                candidate.class_probabilities ||
                candidate.prediction_probabilities ||
                candidate;

            if (!probabilities ||
                typeof probabilities !== "object") {
                continue;
            }

            const keys = ["Dropout", "Enrolled", "Graduate"];

            if (!keys.every(key =>
                Object.prototype.hasOwnProperty.call(
                    probabilities, key
                )
            )) {
                continue;
            }

            const values = keys.map(key => probabilities[key]);

            if (!values.every(value =>
                typeof value === "number" &&
                Number.isFinite(value) &&
                value >= 0 &&
                value <= 1
            )) {
                continue;
            }

            const sum = values.reduce((a, b) => a + b, 0);

            if (Math.abs(sum - 1) > 0.02) {
                continue;
            }

            return probabilities;
        }

        return null;
    }

    function render() {
        const probabilities = extractProbabilities();

        if (!probabilities) {
            document.getElementById("riskChartMessage").textContent =
                "Chưa có dữ liệu xác suất hợp lệ để hiển thị.";

            document.getElementById("riskChartBars").replaceChildren();
            document.getElementById("riskChartExplanation").textContent = "";
            document.getElementById("riskChartRaw").textContent = "";
            return;
        }

        const keys = ["Dropout", "Enrolled", "Graduate"];

        const predicted = keys.reduce((best, key) =>
            probabilities[key] > probabilities[best] ? key : best
        );

        const bars = document.getElementById("riskChartBars");
        bars.replaceChildren();

        keys.forEach(key => {
            const percent = probabilities[key] * 100;

            const item = document.createElement("div");
            item.style.marginBottom = "18px";

            const header = document.createElement("div");
            header.style.cssText =
                "display:flex;justify-content:space-between;" +
                "gap:12px;margin-bottom:8px;font-weight:600;";

            const label = document.createElement("span");
            label.textContent = labels[key];

            const value = document.createElement("span");
            value.textContent = percent.toFixed(2) + "%";

            header.append(label, value);

            const track = document.createElement("div");
            track.style.cssText =
                "height:14px;background:#e8edf5;" +
                "border-radius:99px;overflow:hidden;";

            const fill = document.createElement("div");
            fill.style.width = percent + "%";
            fill.style.height = "100%";
            fill.style.background = colors[key];
            fill.style.borderRadius = "99px";

            track.appendChild(fill);
            item.append(header, track);

            bars.appendChild(item);
        });

        document.getElementById("riskChartMessage").textContent =
            "Nhóm có xác suất cao nhất: " + labels[predicted];

        document.getElementById("riskChartExplanation").textContent =
            "Đây là xác suất do mô hình Logistic Regression ước lượng " +
            "dựa trên dữ liệu đầu vào. Kết quả chỉ hỗ trợ nhận diện " +
            "xu hướng học tập, không phải kết luận chắc chắn về sinh viên.";

        document.getElementById("riskChartRaw").textContent =
            JSON.stringify(probabilities, null, 2);
    }

    let scheduled = false;

    const observer = new MutationObserver(() => {
        if (scheduled) return;

        scheduled = true;

        queueMicrotask(() => {
            scheduled = false;
            render();
        });
    });

    observer.observe(probabilityElement, {
        childList: true,
        characterData: true,
        subtree: true
    });

    observer.observe(resultElement, {
        childList: true,
        characterData: true,
        subtree: true
    });

    render();
})();