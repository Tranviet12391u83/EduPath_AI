(() => {
    "use strict";

    const source = document.getElementById(
        "academicClusterResult"
    );

    if (!source) {
        console.warn(
            "EduPath Clustering: Result element not found."
        );
        return;
    }

    if (document.getElementById("edupathClusterCard")) {
        return;
    }

    const profiles = {
        0: {
            title: "Nhóm cần hỗ trợ học tập chuyên sâu",
            english: "Academic Disengagement / High Risk",
            description:
                "Cụm có đặc điểm học tập gắn với mức độ tham gia " +
                "hoặc kết quả học tập thấp hơn trong dữ liệu phân cụm.",
            recommendations: [
                "Rà soát các học phần chưa đạt.",
                "Xây dựng kế hoạch học tập theo tuần.",
                "Tăng cường hỗ trợ từ cố vấn học tập.",
                "Theo dõi tiến độ và đánh giá lại định kỳ."
            ]
        },
        1: {
            title: "Nhóm tiến trình học tập ổn định",
            english: "Regular Academic Progress",
            description:
                "Cụm thể hiện tiến trình học tập tương đối ổn định " +
                "theo đặc điểm của mô hình K-Means.",
            recommendations: [
                "Duy trì lịch học tập đều đặn.",
                "Theo dõi kết quả sau mỗi học kỳ.",
                "Phát triển kỹ năng chuyên môn.",
                "Xây dựng mục tiêu học tập dài hạn."
            ]
        },
        2: {
            title: "Nhóm học tập khối lượng cao và đạt kết quả tốt",
            english: "High-Load Successful Progress",
            description:
                "Cụm có đặc điểm gắn với khối lượng học tập cao " +
                "và tiến trình hoàn thành học phần thuận lợi.",
            recommendations: [
                "Duy trì hiệu quả học tập hiện tại.",
                "Cân đối khối lượng học và thời gian nghỉ ngơi.",
                "Tham gia dự án nghiên cứu hoặc thực hành.",
                "Phát triển năng lực chuyên sâu."
            ]
        }
    };

    const supportNames = {
        "Intensive Support": "Hỗ trợ chuyên sâu",
        "Standard Support": "Hỗ trợ tiêu chuẩn",
        "Light Support": "Hỗ trợ nhẹ",
        "Advanced Support": "Hỗ trợ nâng cao",
        "Self-Directed Support": "Hỗ trợ tự định hướng"
    };

    const card = document.createElement("section");
    card.id = "edupathClusterCard";
    card.style.cssText = [
        "margin-top:18px",
        "padding:22px",
        "border:1px solid #dbe3ef",
        "border-radius:12px",
        "background:#ffffff"
    ].join(";");

    source.insertAdjacentElement("afterend", card);

    function element(tag, content, css) {
        const node = document.createElement(tag);

        if (content !== undefined) {
            node.textContent = String(content);
        }

        if (css) {
            node.style.cssText = css;
        }

        return node;
    }

    function parseClusterResult() {
        const raw = source.textContent.trim();

        if (!raw || !raw.startsWith("{")) {
            return null;
        }

        try {
            const data = JSON.parse(raw);

            if (
                !data ||
                typeof data !== "object" ||
                Array.isArray(data)
            ) {
                return null;
            }

            if (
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
        const data = parseClusterResult();

        card.replaceChildren();

        if (!data) {
            card.appendChild(
                element(
                    "p",
                    "Chưa có kết quả phân nhóm hợp lệ.",
                    "color:#64748b;margin:0;"
                )
            );
            return;
        }

        const profile = profiles[data.cluster_id];

        const header = element(
            "div",
            undefined,
            "display:flex;justify-content:space-between;" +
            "align-items:center;gap:12px;flex-wrap:wrap;"
        );

        const title = element(
            "h3",
            "Kết quả phân nhóm sinh viên",
            "margin:0;font-size:19px;"
        );

        const badge = element(
            "span",
            "CỤM " + data.cluster_id,
            "padding:7px 13px;background:#e8efff;" +
            "color:#315efb;border-radius:99px;font-weight:700;"
        );

        header.append(title, badge);
        card.appendChild(header);

        card.appendChild(
            element(
                "h3",
                profile.title,
                "margin:20px 0 6px;font-size:21px;"
            )
        );

        card.appendChild(
            element(
                "p",
                typeof data.cluster_name === "string"
                    ? data.cluster_name
                    : profile.english,
                "color:#64748b;margin:0 0 18px;"
            )
        );

        const support = typeof data.support_level === "string"
            ? data.support_level
            : "Chưa xác định";

        const supportVietnamese =
            supportNames[support] || support;

        const supportBox = element(
            "div",
            undefined,
            "background:#f1f5ff;padding:15px;" +
            "border-radius:10px;margin-bottom:18px;"
        );

        supportBox.appendChild(
            element(
                "strong",
                "Mức hỗ trợ: " + supportVietnamese
            )
        );

        supportBox.appendChild(
            element(
                "p",
                support,
                "margin:5px 0 0;color:#64748b;"
            )
        );

        card.appendChild(supportBox);

        card.appendChild(
            element(
                "p",
                profile.description,
                "line-height:1.7;"
            )
        );

        card.appendChild(
            element(
                "h4",
                "Đề xuất hỗ trợ học tập",
                "margin:20px 0 10px;"
            )
        );

        const list = document.createElement("ul");
        list.style.cssText =
            "padding-left:22px;line-height:1.9;";

        profile.recommendations.forEach(text => {
            list.appendChild(element("li", text));
        });

        card.appendChild(list);

        card.appendChild(
            element(
                "p",
                "Lưu ý: Đây là diễn giải và đề xuất dựa trên " +
                "nhóm phân cụm, không phải dự đoán chắc chắn " +
                "về kết quả học tập của một sinh viên.",
                "color:#64748b;font-size:13px;" +
                "line-height:1.6;margin-top:18px;"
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

    observer.observe(source, {
        childList: true,
        characterData: true,
        subtree: true
    });

    render();
})();