(() => {
    "use strict";

    const riskResult = document.getElementById(
        "academicRiskResult"
    );

    const probabilityResult = document.getElementById(
        "academicProbabilityResult"
    );

    if (!riskResult || !probabilityResult) {
        console.warn(
            "EduPath Risk Explanation: Missing result elements."
        );
        return;
    }

    if (document.getElementById("edupathRiskExplanation")) {
        return;
    }

    const names = ["Dropout", "Enrolled", "Graduate"];

    const descriptions = {
        Dropout:
            "Mô hình dự đoán trạng thái Dropout có xác suất " +
            "cao nhất. Hồ sơ này nên được xem xét thêm " +
            "để xác định nhu cầu hỗ trợ học tập.",

        Enrolled:
            "Mô hình dự đoán trạng thái Enrolled có xác suất " +
            "cao nhất. Điều này thể hiện xu hướng tiếp tục " +
            "theo học theo dữ liệu mà mô hình đã học.",

        Graduate:
            "Mô hình dự đoán trạng thái Graduate có xác suất " +
            "cao nhất. Đây là tín hiệu thuận lợi theo mô hình, " +
            "nhưng không đảm bảo kết quả tốt nghiệp."
    };

    const card = document.createElement("section");
    card.id = "edupathRiskExplanation";

    card.style.cssText = [
        "margin-top:18px",
        "padding:22px",
        "border:1px solid #dbe3ef",
        "border-radius:12px",
        "background:#ffffff"
    ].join(";");

    probabilityResult.insertAdjacentElement("afterend", card);

    function make(tag, content, css) {
        const node = document.createElement(tag);

        if (content !== undefined) {
            node.textContent = String(content);
        }

        if (css) {
            node.style.cssText = css;
        }

        return node;
    }

    function findRiskData() {
        const sources = [
            riskResult.textContent,
            probabilityResult.textContent
        ];

        for (const raw of sources) {
            try {
                const parsed = JSON.parse(raw.trim());

                if (!parsed || typeof parsed !== "object") {
                    continue;
                }

                const candidates = [
                    parsed,
                    parsed.risk_prediction,
                    parsed.probabilities
                        ? parsed
                        : null
                ];

                for (const item of candidates) {
                    if (!item || typeof item !== "object") {
                        continue;
                    }

                    const probabilities =
                        item.probabilities ||
                        item.class_probabilities ||
                        item.prediction_probabilities ||
                        item;

                    if (!probabilities ||
                        typeof probabilities !== "object") {
                        continue;
                    }

                    const values = names.map(
                        name => probabilities[name]
                    );

                    if (!values.every(
                        value =>
                            typeof value === "number" &&
                            Number.isFinite(value) &&
                            value >= 0 &&
                            value <= 1
                    )) {
                        continue;
                    }

                    const sum = values.reduce(
                        (a, b) => a + b, 0
                    );

                    if (Math.abs(sum - 1) > 0.02) {
                        continue;
                    }

                    const max = Math.max(...values);
                    const winner = names[values.indexOf(max)];

                    return {
                        probabilities,
                        winner
                    };
                }
            } catch {
                // Ignore non-JSON output.
            }
        }

        return null;
    }

    function render() {
        const data = findRiskData();

        card.replaceChildren();

        if (!data) {
            card.hidden = true;
            return;
        }

        card.hidden = false;

        card.appendChild(
            make(
                "h3",
                "Giải thích kết quả AI",
                "margin:0 0 14px;font-size:20px;"
            )
        );

        card.appendChild(
            make(
                "h4",
                "Trạng thái có xác suất cao nhất: " +
                    data.winner,
                "margin:0 0 15px;"
            )
        );

        const grid = make(
            "div",
            undefined,
            "display:grid;" +
            "grid-template-columns:repeat(auto-fit,minmax(110px,1fr));" +
            "gap:10px;margin-bottom:18px;"
        );

        names.forEach(name => {
            const cell = make(
                "div",
                undefined,
                "padding:13px;background:#f1f5f9;" +
                "border-radius:9px;text-align:center;"
            );

            cell.appendChild(
                make(
                    "div",
                    name,
                    "font-size:13px;color:#64748b;"
                )
            );

            cell.appendChild(
                make(
                    "strong",
                    (data.probabilities[name] * 100).toFixed(2) + "%",
                    "display:block;font-size:19px;margin-top:5px;"
                )
            );

            grid.appendChild(cell);
        });

        card.appendChild(grid);

        card.appendChild(
            make(
                "p",
                descriptions[data.winner],
                "line-height:1.7;margin:0 0 14px;"
            )
        );

        card.appendChild(
            make(
                "p",
                "Lưu ý: Đây là dự đoán thống kê từ mô hình " +
                "Machine Learning, không phải kết luận chắc chắn. " +
                "Phần này chưa sử dụng SHAP hoặc LIME để " +
                "giải thích ảnh hưởng của từng đặc trưng.",
                "color:#64748b;font-size:13px;line-height:1.6;"
            )
        );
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

    const options = {
        childList: true,
        characterData: true,
        subtree: true
    };

    observer.observe(riskResult, options);
    observer.observe(probabilityResult, options);

    render();
})();