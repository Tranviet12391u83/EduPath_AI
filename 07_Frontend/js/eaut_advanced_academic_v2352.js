(() => {
    "use strict";

    const ID = "epAdvancedAcademicV2352";

    const fieldLabels = {
        form_admission_grade:
            "Điểm đầu vào",

        form_previous_qualification_grade:
            "Điểm trình độ trước khi nhập học",

        form_age_at_enrollment:
            "Tuổi khi nhập học",

        form_sem1_enrolled:
            "Số học phần đăng ký học kỳ 1",

        form_sem1_evaluations:
            "Số lượt đánh giá học kỳ 1",

        form_sem1_approved:
            "Số học phần đạt học kỳ 1",

        form_sem1_grade:
            "Điểm trung bình học kỳ 1",

        form_sem1_without_evaluations:
            "Số học phần chưa được đánh giá"
    };

    function mount() {
        const root = document.getElementById(
            "epAIAnalysisPage"
        );

        const form = document.getElementById(
            "academicVietnameseForm"
        );

        const risk = document.getElementById(
            "academicRiskInput"
        );

        const cluster = document.getElementById(
            "academicClusterInput"
        );

        const analyze = document.getElementById(
            "academicAnalyzeButton"
        );

        if (!root || !form || !risk || !cluster || !analyze) {
            return false;
        }

        if (document.getElementById(ID)) return true;

        const targets = [form, risk, cluster, analyze];

        if (!targets.every(node => root.contains(node))) {
            console.warn("[EP2352C] Unexpected route ownership");
            return false;
        }

        function el(tag, text, cls) {
            const node = document.createElement(tag);

            if (text !== undefined) {
                node.textContent = text;
            }

            if (cls) node.className = cls;

            return node;
        }

        const panel = el("details");
        panel.id = ID;
        panel.open = false;

        const summary = el(
            "summary",
            "Dữ liệu mô hình nâng cao"
        );

        const description = el(
            "p",
            "Khu vực dành cho nghiên cứu và kiểm thử " +
            "Logistic Regression, K-Means trên dữ liệu gốc. " +
            "Không bắt buộc đối với sinh viên sử dụng " +
            "chức năng phân tích học thuật EAUT.",
            "ep2352c-description"
        );

        const notice = el(
            "p",
            "Giữ nguyên thang đo và cách mã hóa của bộ dữ liệu " +
            "huấn luyện. Không tự quy đổi GPA hệ 4 hoặc điểm " +
            "EAUT sang dữ liệu mô hình gốc.",
            "ep2352c-notice"
        );

        panel.append(summary, description, notice);

        form.before(panel);

        // Preserve existing form ownership and event listeners.
        // Only hide technical controls while details is closed.

        const marked = new Set();

        function mark(node) {
            if (!node || !root.contains(node)) return;

            node.classList.add("ep2352c-technical");
            marked.add(node);
        }

        mark(form);
        mark(risk);
        mark(cluster);
        mark(analyze);

        function markLabel(control) {
            [...(control.labels || [])].forEach(mark);

            const parent = control.parentElement;

            if (parent) {
                [...parent.children].forEach(node => {
                    if (
                        node.tagName === "LABEL" &&
                        (
                            node.htmlFor === control.id ||
                            node.contains(control)
                        )
                    ) {
                        mark(node);
                    }
                });
            }
        }

        markLabel(risk);
        markLabel(cluster);

        Object.entries(fieldLabels).forEach(([id, text]) => {
            const control = document.getElementById(id);

            if (!control || !form.contains(control)) return;

            const label = control.labels?.[0] ||
                control.parentElement?.querySelector("label");

            if (label && !label.contains(control)) {
                if (!label.querySelector("input,select,textarea")) {
                    label.textContent = text;
                }
            }

            control.setAttribute("aria-label", text);
        });

        risk.setAttribute(
            "aria-label",
            "Dữ liệu Risk Prediction dạng JSON"
        );

        cluster.setAttribute(
            "aria-label",
            "Dữ liệu K-Means dạng JSON"
        );

        function sync() {
            marked.forEach(node => {
                node.classList.toggle(
                    "ep2352c-collapsed",
                    !panel.open
                );
            });

            summary.setAttribute(
                "aria-expanded",
                String(panel.open)
            );
        }

        panel.addEventListener("toggle", sync);

        sync();

        const results = [
            "academicRiskResult",
            "academicProbabilityResult",
            "academicClusterResult",
            "academicError"
        ];

        results.forEach(id => {
            const node = document.getElementById(id);

            if (node && root.contains(node)) {
                node.classList.add("ep2352c-result");
            }
        });

        // Open advanced input from the existing ML button
        // when neither technical JSON input has data.
        document.addEventListener("click", event => {
            const button = event.target.closest(
                "#epMLIntegrationV2352 button"
            );

            if (!button) return;

            if (
                button.textContent.trim() !==
                "Chạy mô hình dữ liệu gốc"
            ) return;

            const empty = field => {
                const value = field.value.trim();
                return !value || value === "null";
            };

            if (empty(risk) && empty(cluster)) {
                event.preventDefault();
                event.stopImmediatePropagation();

                panel.open = true;
                sync();

                panel.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });
            }
        }, true);

        window.EduPathAdvancedAcademicV2352 = {
            version: "23.52.C",

            open() {
                panel.open = true;
                sync();
            },

            close() {
                panel.open = false;
                sync();
            },

            isOpen: () => panel.open,

            getControls: () => [...marked],

            getFieldLabels: () => ({ ...fieldLabels })
        };

        console.log("[EP2352C] Advanced Academic Input READY");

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