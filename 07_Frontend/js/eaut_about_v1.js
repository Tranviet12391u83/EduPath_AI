(() => {
    "use strict";

    if (window.EduPathAboutDashboard) return;

    function create(tag, className, text) {
        const el = document.createElement(tag);
        if (className) el.className = className;
        if (text !== undefined) el.textContent = text;
        return el;
    }

    function render() {
        const host = document.querySelector(
            '[data-ep-page="about"].ep-spa-placeholder'
        );

        if (!host) return false;

        let dashboard = document.getElementById(
            "epAboutDashboard"
        );

        if (!dashboard) {
            dashboard = create("div");
            dashboard.id = "epAboutDashboard";
            host.replaceChildren(dashboard);
        }

        dashboard.replaceChildren();

        const hero = create("div", "ep-about-hero");

        hero.append(
            create("span", "ep-about-tag", "EAUT Edition"),
            create("h2", "", "EduPath AI"),
            create("p", "",
                "Hệ thống phân tích dữ liệu học tập, " +
                "đánh giá năng lực và đề xuất lộ trình " +
                "phát triển cá nhân hóa cho sinh viên.")
        );

        dashboard.appendChild(hero);

        const features = [
            [
                "Phân tích học thuật",
                "Đánh giá dữ liệu học tập và hỗ trợ " +
                "nhận diện các yếu tố cần cải thiện."
            ],
            [
                "Dự báo bằng AI",
                "Ứng dụng Risk Prediction và K-Means " +
                "để phân tích rủi ro và phân nhóm sinh viên."
            ],
            [
                "Lộ trình cá nhân hóa",
                "Đề xuất hoạt động học tập phù hợp " +
                "với kỹ năng và mục tiêu phát triển."
            ],
            [
                "Theo dõi tiến độ",
                "Theo dõi nhiệm vụ đã hoàn thành, " +
                "tỷ lệ tiến độ và kết quả theo từng tuần."
            ]
        ];

        const grid = create("div", "ep-about-grid");

        features.forEach(([title, description]) => {
            const card = create("article", "ep-about-card");
            card.append(
                create("h3", "", title),
                create("p", "", description)
            );
            grid.appendChild(card);
        });

        dashboard.append(
            create("h3", "", "Chức năng chính"),
            grid
        );

        const process = create("div", "ep-about-process");

        [
            ["01", "Thu thập dữ liệu"],
            ["02", "Phân tích AI"],
            ["03", "Đề xuất lộ trình"],
            ["04", "Theo dõi tiến độ"]
        ].forEach(([number, title]) => {
            const step = create("div", "ep-about-step");
            step.append(
                create("strong", "", number),
                create("span", "", title)
            );
            process.appendChild(step);
        });

        dashboard.append(
            create("h3", "", "Quy trình hoạt động"),
            process
        );

        const tech = create("div", "ep-about-tech");

        [
            "Python",
            "FastAPI",
            "Machine Learning",
            "K-Means",
            "Logistic Regression",
            "HTML",
            "CSS",
            "JavaScript"
        ].forEach(name => {
            tech.appendChild(create("span", "", name));
        });

        dashboard.append(
            create("h3", "", "Công nghệ sử dụng"),
            tech
        );

        return true;
    }

    window.EduPathAboutDashboard = {
        version: "21E.UI.2E.4B",
        render
    };

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded", render, { once: true }
        );
    } else {
        render();
    }
})();