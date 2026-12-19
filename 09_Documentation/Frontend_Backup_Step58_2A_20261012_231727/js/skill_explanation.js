(() => {
    "use strict";

    const results = document.getElementById("resultsSection");
    const gapBody = document.getElementById("skillGapBody");
    const learningPath = document.getElementById("learningPath");
    const priority = document.getElementById("resultPrioritySkill");
    const largestGap = document.getElementById("resultLargestGap");

    if (!results || !gapBody || !learningPath ||
        !priority || !largestGap) {
        console.warn("EduPath: Missing Skill Gap elements.");
        return;
    }

    if (document.getElementById("edupathSkillExplanation")) {
        return;
    }

    const card = document.createElement("section");
    card.id = "edupathSkillExplanation";
    card.hidden = true;

    card.style.cssText = [
        "margin-top:22px",
        "padding:22px",
        "background:#ffffff",
        "border:1px solid #dbe3ef",
        "border-radius:12px"
    ].join(";");

    const roadmap = document.getElementById("roadmapSection");

    if (roadmap) {
        roadmap.appendChild(card);
    } else {
        results.appendChild(card);
    }

    function make(tag, content, css) {
        const el = document.createElement(tag);
        if (content !== undefined) {
            el.textContent = String(content);
        }
        if (css) el.style.cssText = css;
        return el;
    }

    function sectionTitle(text) {
        return make(
            "h4",
            text,
            "font-size:16px;margin:18px 0 8px;"
        );
    }

    function paragraph(text) {
        return make(
            "p",
            text,
            "line-height:1.75;margin:6px 0;color:#334155;"
        );
    }

    function getText(element) {
        return element.textContent.trim();
    }

    function hasAnalysis() {
        return gapBody.querySelectorAll("tr").length > 0 &&
               getText(priority).length > 0 &&
               getText(learningPath).length > 0;
    }

    function render() {
        card.replaceChildren();

        if (!hasAnalysis()) {
            card.hidden = true;
            return;
        }

        card.hidden = false;

        const skill = getText(priority);
        const gap = getText(largestGap);
        const pathText = getText(learningPath);

        card.appendChild(
            make(
                "h3",
                "Giải thích Skill Gap & Recommendation",
                "font-size:20px;margin:0 0 16px;"
            )
        );

        const summary = make(
            "div",
            undefined,
            "padding:16px;background:#f1f5ff;" +
            "border-radius:10px;margin-bottom:16px;"
        );

        summary.appendChild(
            make(
                "strong",
                "Kỹ năng được ưu tiên: " + skill
            )
        );

        if (gap && gap !== "-") {
            summary.appendChild(
                paragraph(
                    "Khoảng cách kỹ năng lớn nhất: " + gap
                )
            );
        }

        card.appendChild(summary);

        card.appendChild(
            sectionTitle("1. Vì sao xuất hiện Skill Gap?")
        );

        card.appendChild(
            paragraph(
                "Skill Gap phản ánh chênh lệch giữa mức kỹ năng " +
                "hiện tại và mức yêu cầu của mục tiêu nghề nghiệp " +
                "theo quy tắc tính toán của EduPath AI. " +
                "Bảng Skill Gap và biểu đồ phía trên thể hiện " +
                "các kết quả được hệ thống tính toán."
            )
        );

        card.appendChild(
            sectionTitle("2. Vì sao kỹ năng này được ưu tiên?")
        );

        card.appendChild(
            paragraph(
                "Dashboard xác định '" + skill +
                "' là kỹ năng ưu tiên trong kết quả phân tích " +
                "hiện tại. Đây là lựa chọn từ cơ chế xếp " +
                "ưu tiên của hệ thống; không nên suy luận " +
                "rằng kỹ năng này nhất thiết có khoảng " +
                "cách lớn nhất nếu chưa kiểm tra quy tắc " +
                "xếp hạng."
            )
        );

        card.appendChild(
            sectionTitle("3. Lộ trình học tập được đề xuất")
        );

        card.appendChild(
            paragraph(
                "Hệ thống đã tạo lộ trình học tập trong " +
                "phần Recommendation. Các hoạt động và " +
                "nội dung cụ thể được hiển thị ở mục " +
                "Lộ trình học tập phía trên."
            )
        );

        const pathPreview = pathText
            .replace(/\s+/g, " ")
            .slice(0, 260);

        if (pathPreview) {
            const preview = make(
                "div",
                undefined,
                "padding:14px;background:#f8fafc;" +
                "border-left:3px solid #64748b;" +
                "border-radius:8px;margin-top:10px;"
            );

            preview.appendChild(
                make(
                    "strong",
                    "Trích nội dung lộ trình đang hiển thị"
                )
            );

            preview.appendChild(
                paragraph(
                    pathPreview +
                    (pathText.replace(/\s+/g, " ").length > 260
                        ? "..."
                        : "")
                )
            );

            card.appendChild(preview);
        }

        card.appendChild(
            sectionTitle("4. Giới hạn của kết quả")
        );

        card.appendChild(
            paragraph(
                "Các đề xuất là công cụ hỗ trợ ra quyết định, " +
                "không đảm bảo kết quả học tập hay việc làm. " +
                "Phần giải thích này mô tả dữ liệu và kết quả " +
                "đang hiển thị, không phải phương pháp " +
                "giải thích nhân quả hoặc SHAP/LIME."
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

    [gapBody, learningPath, priority, largestGap]
        .forEach(el => observer.observe(el, options));

    render();
})();