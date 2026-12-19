(() => {
    "use strict";

    const page = document.getElementById("epAIAnalysisPage");

    if (!page || document.getElementById("academicSection")) {
        console.error("[Academic Integration] Invalid page state");
        return;
    }

    const section = document.createElement("section");
    section.id = "academicSection";
    section.className = "ep-academic-module";

    section.innerHTML = `
        <h2>Đánh giá học thuật bằng AI</h2>
        <p>
            Phân tích dữ liệu học tập thực tế bằng
            Risk Prediction và K-Means.
        </p>

        <div class="ep-academic-panel academic-box">
            <h3>1. Dữ liệu đầu vào</h3>

            <label for="academicRiskInput">
                Risk data (JSON)
            </label>
            <textarea id="academicRiskInput"
                rows="7"
                placeholder="Nhập JSON Risk đầy đủ"></textarea>

            <label for="academicClusterInput">
                Cluster data (JSON)
            </label>
            <textarea id="academicClusterInput"
                rows="5">null</textarea>

            <button id="academicAnalyzeButton"
                type="button">
                Phân tích học thuật
            </button>

            <p id="academicError" role="alert"></p>
        </div>

        <div class="ep-academic-panel academic-box">
            <h3>2. Risk Prediction</h3>
            <div id="academicRiskResult">
                Chưa có kết quả phân tích.
            </div>
            <div id="academicProbabilityResult"></div>
        </div>

        <div class="ep-academic-panel academic-box">
            <h3>3. K-Means Clustering</h3>
            <div id="academicClusterResult">
                Chưa có kết quả phân nhóm.
            </div>
        </div>
    `;

    page.appendChild(section);

    const style = document.createElement("style");
    style.id = "epAcademicIntegrationStyle";
    style.textContent = `
        .ep-academic-module {
            margin-top: 28px;
        }
        .ep-academic-panel {
            margin-top: 20px;
            padding: 22px;
            border: 1px solid
                var(--ep-border, rgba(130,140,170,.25));
            border-radius: 18px;
            background: rgba(130,140,170,.05);
        }
        .ep-academic-module label {
            display: block;
            margin: 14px 0 7px;
            font-weight: 600;
        }
        .ep-academic-module textarea {
            width: 100%;
            box-sizing: border-box;
            padding: 12px;
            border: 1px solid #94a3b8;
            border-radius: 10px;
            background: var(--ep-input-bg, #fff);
            color: var(--ep-text, #111827);
        }
        #academicAnalyzeButton {
            margin-top: 15px;
            padding: 12px 20px;
            border: 0;
            border-radius: 12px;
            background: #635bdb;
            color: white;
            cursor: pointer;
        }
        #academicError {
            color: #dc2626;
        }
        #academicRiskResult,
        #academicClusterResult {
            white-space: pre-wrap;
            overflow-wrap: anywhere;
        }
    `;

    document.head.appendChild(style);

    const scripts = [
        "js/academic_form.js",
        "js/academic.js",
        "js/academic_risk_chart.js",
        "js/academic_cluster_chart.js"
    ];

    async function initialize() {
        for (const src of scripts) {
            await new Promise((resolve, reject) => {
                const script = document.createElement("script");
                script.src = src;
                script.onload = resolve;
                script.onerror = () => reject(
                    new Error("Cannot load " + src)
                );
                document.body.appendChild(script);
            });
        }

        window.EduPathAcademicIntegration = {
            ready: true,
            version: "21E.1M.5D.3B.5A"
        };

        console.log("[Academic Integration] READY");
    }

    initialize().catch(error => {
        console.error("[Academic Integration]", error);
        document.getElementById("academicError").textContent =
            error.message;
    });
})();