(() => {
    "use strict";

    const source = document.getElementById(
        "academicClusterResult"
    );

    if (!source) {
        console.warn(
            "EduPath KMeans Explanation: Missing cluster result."
        );
        return;
    }

    if (document.getElementById("edupathClusterExplanation")) {
        return;
    }

    const profiles = {
        0: {
            name: "Academic Disengagement / High Risk",
            description:
                "Hồ sơ được phân vào nhóm có đặc điểm " +
                "gắn với mức độ tham gia hoặc tiến trình " +
                "học tập cần được quan tâm thêm."
        },
        1: {
            name: "Regular Academic Progress",
            description:
                "Hồ sơ thuộc nhóm có các đặc điểm " +
                "tương đồng với tiến trình học tập " +
                "tương đối ổn định."
        },
        2: {
            name: "High-Load Successful Progress",
            description:
                "Hồ sơ thuộc nhóm có đặc điểm " +
                "gắn với khối lượng học tập cao " +
                "và tiến trình hoàn thành học phần thuận lợi."
        }
    };

    const features = [
        "Điểm xét tuyển đầu vào",
        "Điểm trình độ học vấn trước đó",
        "Tuổi khi nhập học",
        "Số học phần đăng ký học kỳ 1",
        "Số lượt đánh giá học kỳ 1",
        "Số học phần đạt học kỳ 1",
        "Điểm trung bình học kỳ 1",
        "Số học phần không được đánh giá học kỳ 1"
    ];

    const card = document.createElement("section");
    card.id = "edupathClusterExplanation";
    card.hidden = true;

    card.style.cssText = [
        "margin-top:18px",
        "padding:22px",
        "border:1px solid #dbe3ef",
        "border-radius:12px",
        "background:#ffffff"
    ].join(";");

    const clusterCard = document.getElementById(
        "edupathClusterCard"
    );

    if (clusterCard) {
        clusterCard.insertAdjacentElement("afterend", card);
    } else {
        source.insertAdjacentElement("afterend", card);
    }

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

    function readResult() {
        try {
            const raw = source.textContent.trim();
            const data = JSON.parse(raw);

            if (
                !data ||
                typeof data !== "object" ||
                !Number.isInteger(data.cluster_id) ||
                !Object.prototype.hasOwnProperty.call(
                    profiles,
                    data.cluster_id
                )
            ) {
                return null;
            }

            return data;
        } catch {
            return null;
        }
    }

    function render() {
        const result = readResult();

        card.replaceChildren();

        if (!result) {
            card.hidden = true;
            return;
        }

        card.hidden = false;

        const profile = profiles[result.cluster_id];

        const header = make(
            "div",
            undefined,
            "display:flex;justify-content:space-between;" +
            "align-items:center;gap:12px;flex-wrap:wrap;"
        );

        header.appendChild(
            make(
                "h3",
                "Giải thích mô hình K-Means",
                "margin:0;font-size:20px;"
            )
        );

        header.appendChild(
            make(
                "span",
                "K = 3",
                "padding:7px 12px;border-radius:99px;" +
                "background:#e8efff;color:#315efb;" +
                "font-weight:700;"
            )
        );

        card.appendChild(header);

        card.appendChild(
            make(
                "h4",
                "Cụm " + result.cluster_id + ": " + profile.name,
                "margin:20px 0 10px;"
            )
        );

        card.appendChild(
            make(
                "p",
                profile.description,
                "line-height:1.7;"
            )
        );

        card.appendChild(
            make(
                "h4",
                "Nguyên lý phân cụm",
                "margin:20px 0 10px;"
            )
        );

        card.appendChild(
            make(
                "p",
                "K-Means nhóm các hồ sơ sinh viên dựa trên " +
                "mức độ tương đồng của các đặc trưng đầu vào. " +
                "Mỗi hồ sơ được gán vào một cụm theo khoảng " +
                "cách tới tâm cụm trong không gian đặc trưng " +
                "đã xử lý bởi pipeline của mô hình.",
                "line-height:1.7;"
            )
        );

        card.appendChild(
            make(
                "h4",
                "Tám đặc trưng được sử dụng",
                "margin:20px 0 10px;"
            )
        );

        const list = document.createElement("ol");
        list.style.cssText =
            "padding-left:22px;line-height:1.9;";

        features.forEach(feature => {
            list.appendChild(make("li", feature));
        });

        card.appendChild(list);

        const note = make(
            "div",
            undefined,
            "padding:15px;background:#f1f5f9;" +
            "border-radius:10px;margin-top:18px;"
        );

        note.appendChild(
            make(
                "strong",
                "Giới hạn cần lưu ý"
            )
        );

        note.appendChild(
            make(
                "p",
                "Mã cụm 0, 1 và 2 không biểu thị thứ hạng " +
                "học lực. K-Means không trực tiếp dự đoán " +
                "xác suất bỏ học, không xác định nguyên nhân " +
                "và không tự cung cấp độ tin cậy cho từng " +
                "hồ sơ. Tên cụm là nhãn diễn giải được " +
                "đặt sau khi phân tích kết quả phân cụm.",
                "line-height:1.7;margin:10px 0 0;"
            )
        );

        card.appendChild(note);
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

    observer.observe(source, {
        childList: true,
        characterData: true,
        subtree: true
    });

    render();
})();