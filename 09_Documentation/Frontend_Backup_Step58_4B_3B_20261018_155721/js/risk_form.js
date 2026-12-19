(() => {
    "use strict";

    const features = ["Marital status","Application mode","Application order","Course","Daytime/evening attendance\t","Previous qualification","Previous qualification (grade)","Nacionality","Mother\u0027s qualification","Father\u0027s qualification","Mother\u0027s occupation","Father\u0027s occupation","Admission grade","Displaced","Educational special needs","Debtor","Tuition fees up to date","Gender","Scholarship holder","Age at enrollment","International","Curricular units 1st sem (credited)","Curricular units 1st sem (enrolled)","Curricular units 1st sem (evaluations)","Curricular units 1st sem (approved)","Curricular units 1st sem (grade)","Curricular units 1st sem (without evaluations)","Unemployment rate","Inflation rate","GDP"];

    const groups = [
        {
            title: "01. Tuyển sinh và chương trình",
            indices: [1, 2, 3, 4, 5, 6, 12]
        },
        {
            title: "02. Cá nhân, gia đình và tài chính",
            indices: [0, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20]
        },
        {
            title: "03. Kết quả học kỳ 1",
            indices: [21, 22, 23, 24, 25, 26]
        },
        {
            title: "04. Chỉ số kinh tế",
            indices: [27, 28, 29]
        }
    ];

    const host = document.getElementById("riskFormMount");
    const jsonInput = document.getElementById("academicRiskInput");
    const predictButton = document.getElementById("riskPredictButton");

    if (!host || !jsonInput || !predictButton) {
        console.error("Risk form: Required elements missing.");
        return;
    }

    const heading = document.createElement("h2");
    heading.textContent = "Biểu mẫu Risk Prediction";
    host.appendChild(heading);

    const intro = document.createElement("p");
    intro.textContent =
        "Nhập đủ 30 đặc trưng. Các trường mã danh mục " +
        "phải dùng mã gốc của dataset, không nhập số tùy ý.";
    host.appendChild(intro);

    const controls = new Map();

    for (const group of groups) {
        const section = document.createElement("section");
        section.className = "risk-form-group";

        const title = document.createElement("h3");
        title.textContent = group.title;
        section.appendChild(title);

        const grid = document.createElement("div");
        grid.className = "risk-fields";

        for (const index of group.indices) {
            const name = features[index];

            const wrapper = document.createElement("div");
            wrapper.className = "risk-field";

            const label = document.createElement("label");
            const id = "risk_feature_" + index;
            label.htmlFor = id;
            label.textContent = (index + 1) + ". " + name.trim();

            const input = document.createElement("input");
            input.id = id;
            input.type = "number";
            input.step = "any";
            input.required = true;
            input.placeholder = "Nhập giá trị hợp lệ";

            wrapper.append(label, input);
            grid.appendChild(wrapper);
            controls.set(index, input);
        }

        section.appendChild(grid);
        host.appendChild(section);
    }

    const status = document.createElement("p");
    status.id = "riskFormStatus";
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");

    const buildButton = document.createElement("button");
    buildButton.type = "button";
    buildButton.className = "risk-form-action";
    buildButton.textContent = "Tạo JSON từ biểu mẫu";

    buildButton.addEventListener("click", () => {
        status.textContent = "";

        const result = {};

        for (let i = 0; i < features.length; i++) {
            const control = controls.get(i);
            const raw = control.value.trim();

            if (raw === "") {
                status.textContent =
                    "Chưa nhập trường: " + features[i].trim();
                control.focus();
                return;
            }

            const value = Number(raw);

            if (!Number.isFinite(value) ||
                Math.abs(value) > 1000000) {
                status.textContent =
                    "Giá trị không hợp lệ: " + features[i].trim();
                control.focus();
                return;
            }

            result[features[i]] = value;
        }

        jsonInput.value = JSON.stringify(result, null, 2);

        status.textContent =
            "Đã tạo JSON đủ 30 trường. Kiểm tra mã danh mục " +
            "và nhấn Predict Academic Risk để dự đoán.";

        jsonInput.scrollIntoView({
            behavior: "smooth",
            block: "center"
        });
    });

    host.append(buildButton, status);

    const importButton = document.createElement("button");
    importButton.type = "button";
    importButton.className = "risk-form-action secondary";
    importButton.textContent = "Đọc JSON hiện có vào biểu mẫu";

    importButton.addEventListener("click", () => {
        try {
            const data = JSON.parse(jsonInput.value);

            if (!data || typeof data !== "object" ||
                Array.isArray(data)) {
                throw new Error("JSON phải là object.");
            }

            const keys = Object.keys(data);

            if (keys.length !== features.length ||
                keys.some(key => !features.includes(key))) {
                throw new Error(
                    "JSON phải chứa chính xác 30 đặc trưng."
                );
            }

            const values = features.map(name => {
                const value = data[name];

                if (typeof value !== "number" ||
                    !Number.isFinite(value)) {
                    throw new Error(
                        "Giá trị không hợp lệ: " + name.trim()
                    );
                }

                return value;
            });

            features.forEach((name, index) => {
                controls.get(index).value = values[index];
            });

            status.textContent =
                "Đã nhập 30 giá trị từ JSON vào biểu mẫu.";
        } catch (error) {
            status.textContent = error.message;
        }
    });

    host.appendChild(importButton);
})();