(() => {
    "use strict";

    const fields = [
        ["admission_grade", "Điểm đầu vào"],
        ["previous_qualification_grade", "Điểm trình độ trước đó"],
        ["age_at_enrollment", "Tuổi khi nhập học"],
        ["sem1_enrolled", "Số học phần đăng ký kỳ 1"],
        ["sem1_evaluations", "Số lần đánh giá kỳ 1"],
        ["sem1_approved", "Số học phần đạt kỳ 1"],
        ["sem1_grade", "Điểm trung bình kỳ 1"],
        ["sem1_without_evaluations", "Số học phần không được đánh giá"]
    ];

    const riskNames = {
        admission_grade: "Admission grade",
        previous_qualification_grade: "Previous qualification (grade)",
        age_at_enrollment: "Age at enrollment",
        sem1_enrolled: "Curricular units 1st sem (enrolled)",
        sem1_evaluations: "Curricular units 1st sem (evaluations)",
        sem1_approved: "Curricular units 1st sem (approved)",
        sem1_grade: "Curricular units 1st sem (grade)",
        sem1_without_evaluations:
            "Curricular units 1st sem (without evaluations)"
    };

    const clusterInput =
        document.getElementById("academicClusterInput");
    const riskInput =
        document.getElementById("academicRiskInput");

    if (!clusterInput || !riskInput ||
        document.getElementById("academicVietnameseForm")) {
        return;
    }

    const panel = document.createElement("div");
    panel.id = "academicVietnameseForm";

    panel.style.cssText = [
        "padding:20px",
        "margin:18px 0",
        "border:1px solid #dbe3ef",
        "border-radius:12px",
        "background:#fff"
    ].join(";");

    const heading = document.createElement("h3");
    heading.textContent = "Biểu mẫu thông tin học thuật";
    panel.appendChild(heading);

    const description = document.createElement("p");
    description.textContent =
        "Nhập 8 chỉ số để tạo dữ liệu K-Means. " +
        "Có thể cập nhật các chỉ số tương ứng trong JSON Risk " +
        "nếu đã có hồ sơ Risk đầy đủ.";
    panel.appendChild(description);

    const grid = document.createElement("div");
    grid.style.cssText =
        "display:grid;" +
        "grid-template-columns:repeat(auto-fit,minmax(220px,1fr));" +
        "gap:14px;margin:16px 0;";

    fields.forEach(([key, label]) => {
        const wrapper = document.createElement("div");

        const text = document.createElement("label");
        text.textContent = label;
        text.htmlFor = "form_" + key;
        text.style.cssText =
            "display:block;font-weight:600;margin-bottom:6px;";

        const input = document.createElement("input");
        input.type = "number";
        input.step = "any";
        input.id = "form_" + key;
        input.placeholder = "Nhập giá trị";
        input.style.cssText =
            "width:100%;box-sizing:border-box;" +
            "padding:10px;border:1px solid #cbd5e1;" +
            "border-radius:8px;";

        wrapper.append(text, input);
        grid.appendChild(wrapper);
    });

    panel.appendChild(grid);

    const status = document.createElement("p");
    status.setAttribute("role", "status");

    function makeButton(label, action) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = label;
        button.style.cssText =
            "margin:5px;padding:10px 15px;" +
            "background:#315efb;color:white;" +
            "border:0;border-radius:8px;cursor:pointer;";

        button.addEventListener("click", () => {
            status.textContent = "";
            try {
                action();
            } catch (error) {
                status.textContent = error.message;
            }
        });

        panel.appendChild(button);
    }

    function getValues() {
        const result = {};

        fields.forEach(([key, label]) => {
            const raw = document
                .getElementById("form_" + key).value.trim();

            if (raw === "") {
                throw new Error("Chưa nhập: " + label);
            }

            const value = Number(raw);

            if (!Number.isFinite(value)) {
                throw new Error("Giá trị không hợp lệ: " + label);
            }

            if (value < 0) {
                throw new Error("Giá trị phải không âm: " + label);
            }

            result[key] = value;
        });

        const integerFields = [
            "age_at_enrollment",
            "sem1_enrolled",
            "sem1_evaluations",
            "sem1_approved",
            "sem1_without_evaluations"
        ];

        integerFields.forEach(key => {
            if (!Number.isInteger(result[key])) {
                throw new Error(
                    "Trường " + key + " phải là số nguyên."
                );
            }
        });

        return result;
    }

    makeButton("Tạo JSON K-Means", () => {
        const values = getValues();
        clusterInput.value = JSON.stringify(values, null, 2);
        status.textContent =
            "Đã tạo JSON K-Means. Nhấn Phân tích học thuật để chạy.";
    });

    makeButton("Cập nhật JSON Risk hiện có", () => {
        const values = getValues();
        const raw = riskInput.value.trim();

        if (!raw || raw === "null") {
            throw new Error(
                "Hãy dán JSON Risk đầy đủ 30 đặc trưng trước."
            );
        }

        const risk = JSON.parse(raw);

        if (!risk || typeof risk !== "object" ||
            Array.isArray(risk)) {
            throw new Error("Risk phải là JSON object.");
        }

        const requiredNames = Object.values(riskNames);

        if (!requiredNames.every(name =>
            Object.prototype.hasOwnProperty.call(risk, name)
        )) {
            throw new Error(
                "JSON Risk thiếu một hoặc nhiều đặc trưng cần cập nhật."
            );
        }

        Object.entries(values).forEach(([key, value]) => {
            risk[riskNames[key]] = value;
        });

        riskInput.value = JSON.stringify(risk, null, 2);

        status.textContent =
            "Đã cập nhật 8 chỉ số trong JSON Risk hiện có. " +
            "Các đặc trưng khác được giữ nguyên.";
    });

    panel.appendChild(status);

    const parent = clusterInput.closest(".academic-box");

    if (parent) {
        const firstLabel = parent.querySelector(
            'label[for="academicRiskInput"]'
        );

        if (firstLabel) {
            parent.insertBefore(panel, firstLabel);
        } else {
            parent.prepend(panel);
        }
    }
})();