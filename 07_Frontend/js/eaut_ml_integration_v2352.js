(() => {
    "use strict";

    const ID = "epMLIntegrationV2352";
    const BASE = "http://127.0.0.1:8000";

    function mount() {
        const anchor = document.getElementById(
            "epIntelligentAnalysisV2352"
        );

        if (!anchor) return false;
        if (document.getElementById(ID)) return true;

        let result = null;
        let revision = 0;
        let controller = null;

        function el(tag, text, cls) {
            const node = document.createElement(tag);

            if (text !== undefined) {
                node.textContent = text;
            }

            if (cls) node.className = cls;

            return node;
        }

        const panel = el("section");
        panel.id = ID;

        const title = el(
            "h2",
            "Phân tích Machine Learning"
        );

        const description = el(
            "p",
            "Kết quả từ các mô hình đã huấn luyện và mô hình " +
            "thử nghiệm. Không thay thế kết luận của nhà trường."
        );

        const controls = el(
            "div", undefined, "ep2352ml-controls"
        );

        const eautButton = el(
            "button", "Phân nhóm EAUT thử nghiệm"
        );

        const legacyButton = el(
            "button", "Chạy mô hình dữ liệu gốc"
        );

        eautButton.type = "button";
        legacyButton.type = "button";

        controls.append(eautButton, legacyButton);

        const status = el(
            "p",
            "Chưa thực hiện phân tích Machine Learning.",
            "ep2352ml-status"
        );

        status.setAttribute("role", "status");

        const output = el("div");

        panel.append(
            title,
            description,
            controls,
            status,
            output
        );

        anchor.after(panel);

        function profileKey() {
            const profile =
                window.EduPathStudentProfile?.load?.();

            return JSON.stringify([
                profile?.studentId || null,
                profile?.major || null
            ]);
        }

        function invalidate() {
            revision++;
            controller?.abort();
            controller = null;
            result = null;

            output.replaceChildren();

            eautButton.disabled = false;
            legacyButton.disabled = false;

            status.textContent =
                "Dữ liệu đã thay đổi. Hãy phân tích lại.";
        }

        function parseJSON(id) {
            const field = document.getElementById(id);

            if (!field) {
                throw new Error("Không tìm thấy trường " + id);
            }

            const raw = field.value.trim();

            if (!raw || raw === "null") return null;

            let value;

            try {
                value = JSON.parse(raw);
            } catch {
                throw new Error("JSON không hợp lệ: " + id);
            }

            if (
                value === null ||
                typeof value !== "object" ||
                Array.isArray(value)
            ) {
                throw new Error("Dữ liệu phải là JSON object.");
            }

            return value;
        }

        function legacyPayload() {
            const risk = parseJSON("academicRiskInput");
            const cluster = parseJSON("academicClusterInput");

            if (!risk && !cluster) {
                throw new Error(
                    "Cần cung cấp dữ liệu Risk hoặc K-Means gốc."
                );
            }

            return {
                risk_data: risk,
                cluster_data: cluster
            };
        }

        function eautPayload() {
            const form = document.getElementById(
                "epStudentAcademicDataForm"
            );

            if (!form) {
                throw new Error("Không tìm thấy biểu mẫu học thuật.");
            }

            function number(name, min, max, integer = false) {
                const field = form.elements.namedItem(name);
                const raw = String(field?.value ?? "").trim();

                if (!raw) {
                    throw new Error("Thiếu dữ liệu: " + name);
                }

                const value = Number(raw);

                if (
                    !Number.isFinite(value) ||
                    value < min ||
                    value > max ||
                    (integer && !Number.isInteger(value))
                ) {
                    throw new Error(
                        "Dữ liệu không hợp lệ: " + name
                    );
                }

                return value;
            }

            return {
                gpa_4: number("gpa", 0, 4),

                credits_earned:
                    number("credits", 0, 300, true),

                credits_expected:
                    number("credits_expected", 1, 300, true),

                failed_courses:
                    number("failed_courses", 0, 100, true),

                study_hours_per_week:
                    number("study_hours_per_week", 0, 168),

                attendance_rate:
                    number("attendance_rate", 0, 100) / 100
            };
        }

        function probabilityRows(probabilities) {
            if (
                !probabilities ||
                typeof probabilities !== "object" ||
                Array.isArray(probabilities)
            ) return [];

            const rows = Object.entries(probabilities);

            if (
                !rows.length ||
                rows.some(([name, value]) =>
                    typeof value !== "number" ||
                    !Number.isFinite(value) ||
                    value < 0 ||
                    value > 1
                )
            ) return [];

            const sum = rows.reduce(
                (total, row) => total + row[1], 0
            );

            if (Math.abs(sum - 1) > 0.02) return [];

            return rows.sort((a, b) => b[1] - a[1]);
        }

        function className(name) {
            const labels = {
                Dropout: "Nhóm bỏ học",
                Enrolled: "Nhóm đang theo học",
                Graduate: "Nhóm tốt nghiệp"
            };

            return labels[name] || String(name);
        }

        function renderRisk(risk) {
            const card = el(
                "div", undefined, "ep2352ml-card"
            );

            card.appendChild(el(
                "h3", "Risk Prediction - Logistic Regression"
            ));

            if (!risk) {
                card.appendChild(el(
                    "p", "Chưa có kết quả dự đoán Risk."
                ));

                return card;
            }

            const rows = probabilityRows(risk.probabilities);

            if (!rows.length) {
                card.appendChild(el(
                    "p",
                    "Không có dữ liệu xác suất hợp lệ để vẽ biểu đồ."
                ));
            }

            for (const [name, probability] of rows) {
                const row = el(
                    "div", undefined, "ep2352ml-row"
                );

                const label = el(
                    "div", undefined, "ep2352ml-label"
                );

                label.append(
                    el("span", className(name)),
                    el("strong", (probability * 100).toFixed(2) + "%")
                );

                const track = el(
                    "div", undefined, "ep2352ml-track"
                );

                const fill = el(
                    "div", undefined, "ep2352ml-fill"
                );

                fill.style.width = probability * 100 + "%";

                track.appendChild(fill);
                row.append(label, track);
                card.appendChild(row);
            }

            if (rows.length) {
                card.appendChild(el(
                    "p",
                    "Nhóm có xác suất mô hình cao nhất: " +
                    className(rows[0][0]) + "."
                ));
            }

            card.appendChild(el(
                "p",
                "Xác suất trên là đầu ra của mô hình với dữ liệu " +
                "đầu vào hiện tại, không phải xác suất bỏ học " +
                "đã được kiểm chứng cho sinh viên EAUT.",
                "ep2352ml-note"
            ));

            return card;
        }

        function renderCluster(data, isEAUT) {
            const card = el(
                "div", undefined, "ep2352ml-card"
            );

            card.appendChild(el(
                "h3",
                isEAUT
                    ? "EAUT K-Means V1 - Thử nghiệm"
                    : "K-Means Clustering - Dữ liệu gốc"
            ));

            if (!data) {
                card.appendChild(el(
                    "p", "Chưa có kết quả phân nhóm."
                ));

                return card;
            }

            const cluster = data.cluster_id ?? data.cluster;

            const validCluster =
                Number.isInteger(cluster) &&
                cluster >= 0;

            card.appendChild(el(
                "div",
                validCluster
                    ? "Cluster " + cluster
                    : "Chưa xác định mã nhóm",
                "ep2352ml-cluster"
            ));

            if (typeof data.model === "string") {
                card.appendChild(el(
                    "p", "Mô hình: " + data.model
                ));
            }

            if (
                Number.isInteger(data.n_clusters) &&
                data.n_clusters > 0
            ) {
                card.appendChild(el(
                    "p", "Số nhóm: " + data.n_clusters
                ));
            }

            if (isEAUT) {
                card.appendChild(el(
                    "p",
                    "Mô hình EAUT hiện được sử dụng cho mục đích " +
                    "thử nghiệm, chưa xác thực trên sinh viên thực tế.",
                    "ep2352ml-note"
                ));
            }

            card.appendChild(el(
                "p",
                "Mã Cluster chỉ là định danh nhóm. Không tự suy " +
                "diễn nhóm 0, 1 hoặc 2 là học lực yếu, khá hay giỏi.",
                "ep2352ml-note"
            ));

            return card;
        }

        function render(data, mode) {
            output.replaceChildren();

            if (mode === "eaut") {
                output.appendChild(
                    renderCluster(data, true)
                );
            } else {
                output.append(
                    renderRisk(data.risk_prediction),
                    renderCluster(data.student_cluster, false)
                );
            }

            output.appendChild(el(
                "p",
                "Kết quả Machine Learning được trình bày riêng " +
                "với nhận xét theo quy tắc. Không sử dụng kết quả " +
                "này để tự động quyết định cảnh báo học tập.",
                "ep2352ml-note"
            ));
        }

        async function run(mode) {
            invalidate();

            const requestRevision = revision;
            const owner = profileKey();

            try {
                const profile =
                    window.EduPathStudentProfile?.load?.();

                if (!profile?.studentId || !profile?.major) {
                    throw new Error("Chưa xác định hồ sơ sinh viên.");
                }

                const payload = mode === "eaut"
                    ? eautPayload()
                    : legacyPayload();

                const consent = document
                    .getElementById("epStudentAcademicDataForm")
                    ?.elements.namedItem("consent_status")?.value;

                if (mode === "eaut" && consent !== "yes") {
                    throw new Error(
                        "Cần xác nhận đồng ý phân tích dữ liệu."
                    );
                }

                if (mode === "legacy") {
                    const confirmed = window.confirm(
                        "Chỉ sử dụng dữ liệu thử nghiệm hoặc dữ liệu " +
                        "đã được phép xử lý và đúng hợp đồng mô hình gốc. " +
                        "Tiếp tục?"
                    );

                    if (!confirmed) {
                        status.textContent = "Đã hủy phân tích.";
                        return null;
                    }
                }

                const path = mode === "eaut"
                    ? "/eaut/cluster"
                    : "/academic/analyze";

                controller = new AbortController();

                eautButton.disabled = true;
                legacyButton.disabled = true;

                status.textContent =
                    "Đang chạy mô hình Machine Learning...";

                const response = await fetch(BASE + path, {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify(payload),
                    signal: controller.signal
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error("API HTTP " + response.status);
                }

                if (
                    requestRevision !== revision ||
                    owner !== profileKey()
                ) return null;

                if (
                    !data ||
                    typeof data !== "object" ||
                    Array.isArray(data)
                ) {
                    throw new Error("Phản hồi mô hình không hợp lệ.");
                }

                if (
                    mode === "legacy" &&
                    !data.risk_prediction &&
                    !data.student_cluster
                ) {
                    throw new Error("Mô hình chưa trả về kết quả.");
                }

                if (
                    mode === "eaut" &&
                    !Number.isInteger(data.cluster_id)
                ) {
                    throw new Error("Thiếu mã nhóm EAUT hợp lệ.");
                }

                const currentPayload = mode === "eaut"
                    ? eautPayload()
                    : legacyPayload();

                if (
                    JSON.stringify(currentPayload) !==
                    JSON.stringify(payload)
                ) {
                    invalidate();
                    return null;
                }

                result = {
                    mode,
                    data,
                    owner,
                    payload,
                    timestamp: new Date().toISOString()
                };

                render(data, mode);

                status.textContent =
                    "Đã nhận kết quả từ mô hình.";

                return result;

            } catch (error) {
                if (requestRevision === revision) {
                    status.textContent =
                        "Không thể phân tích: " + error.message;
                }

                return null;

            } finally {
                if (requestRevision === revision) {
                    eautButton.disabled = false;
                    legacyButton.disabled = false;
                    controller = null;
                }
            }
        }

        function getResult() {
            if (!result) return null;

            try {
                const payload = result.mode === "eaut"
                    ? eautPayload()
                    : legacyPayload();

                if (
                    result.owner !== profileKey() ||
                    JSON.stringify(payload) !==
                    JSON.stringify(result.payload)
                ) {
                    invalidate();
                    return null;
                }
            } catch {
                invalidate();
                return null;
            }

            return result;
        }

        eautButton.addEventListener(
            "click", () => run("eaut")
        );

        legacyButton.addEventListener(
            "click", () => run("legacy")
        );

        function handleInput(event) {
            if (event.target.closest(
                "#epStudentAcademicDataForm, " +
                "#academicRiskInput, " +
                "#academicClusterInput"
            )) {
                invalidate();
            }
        }

        document.addEventListener("input", handleInput);
        document.addEventListener("change", handleInput);

        window.addEventListener("hashchange", () => {
            if (result && result.owner !== profileKey()) {
                invalidate();
            }
        });

        window.EduPathMLIntegrationV2352 = {
            version: "23.52.B",
            eautPayload,
            legacyPayload,
            probabilityRows,
            getResult,
            invalidate,
            runEAUT: () => run("eaut"),
            runLegacy: () => run("legacy")
        };

        console.log("[EP2352ML] Machine Learning Integration READY");

        return true;
    }

    function start() {
        let timer;

        const observer = new MutationObserver(attempt);

        function attempt() {
            if (mount()) {
                observer.disconnect();
                clearInterval(timer);
            }
        }

        observer.observe(document.body, {
            childList: true,
            subtree: true
        });

        timer = setInterval(attempt, 500);
        attempt();
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded", start, { once: true }
        );
    } else {
        start();
    }
})();