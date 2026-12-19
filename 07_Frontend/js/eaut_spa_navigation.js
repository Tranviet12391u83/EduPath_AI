(() => {
    "use strict";

    if (window.EduPathSPA) return;

    const main = document.querySelector("main.eaut-container");
    const nav = document.getElementById("epMainNav");

    if (!main || !nav) {
        console.error("[EduPath SPA] Main or nav missing");
        return;
    }

    const pages = [
        "home", "profile", "analysis",
        "roadmap", "progress", "about"
    ];

    const byId = id => document.getElementById(id);
    const children = [...main.children];

    // Keep existing DOM positions and hidden states.
    const groups = {
        home: [
            byId("home"),
            byId("personalDashboardSection")
        ],
        profile: [
            byId("studentProfileSection"),
            byId("profileUpdateActions"),
            byId("profileUpdateSection")
        ],
        analysis: [
            children.find(el =>
                !el.id &&
                el.tagName === "SECTION" &&
                el.querySelector("h1,h2,h3")?.textContent
                    .includes("Chọn ngành học")
            ),
            byId("thermalAssessment"),
            byId("itAssessment")
        ],
        roadmap: [
            byId("thermalRoadmapResult"),
            byId("itRoadmapResult")
        ]
    };

    // 21E.1M.5D.2: Move existing assessments to Roadmap.
    // Analysis AI becomes a separate page for future AI modules.
    groups.roadmap = [
        ...groups.analysis,
        ...groups.roadmap
    ];
    groups.analysis = [];

    // 21E.1M.5D.3A - New AI Analysis page
    const aiSection = document.createElement("section");
    aiSection.id = "epAIAnalysisPage";
    aiSection.className = "eaut-card";
    aiSection.dataset.epPage = "analysis";

    aiSection.innerHTML = `
        <div style="margin-bottom:24px">
            <h2>Phân tích năng lực học tập</h2>
            <p>
                Đánh giá học thuật, dự báo AI,
                phân tích kỹ năng và đề xuất cải thiện.
            </p>
        </div>

        <div class="ep-ai-feature-grid">
            <article class="ep-ai-feature-card">
                <h3>Đánh giá sinh viên</h3>
                <p>
                    Phân tích thông tin học tập,
                    điểm số và kết quả học thuật.
                </p>
            </article>

            <article class="ep-ai-feature-card">
                <h3>Dự báo khả năng học tập</h3>
                <p>
                    Risk Prediction và
                    K-Means Student Clustering.
                </p>
            </article>

            <article class="ep-ai-feature-card">
                <h3>Skill Gap Analysis</h3>
                <p>
                    Xác định kiến thức và kỹ năng
                    cần cải thiện.
                </p>
            </article>

            <article class="ep-ai-feature-card">
                <h3>Đề xuất cá nhân hóa</h3>
                <p>
                    Decision Engine hỗ trợ
                    xây dựng kế hoạch cải thiện.
                </p>
            </article>
        </div>
    `;

    const aiStyle = document.createElement("style");
    aiStyle.id = "epAIAnalysisStyle";
    aiStyle.textContent = `
        .ep-ai-feature-grid {
            display: grid;
            grid-template-columns:
                repeat(2, minmax(0, 1fr));
            gap: 16px;
        }

        .ep-ai-feature-card {
            border: 1px solid
                var(--ep-border, rgba(130,140,170,.25));
            border-radius: 18px;
            padding: 22px;
            background: rgba(130,140,170,.06);
        }

        .ep-ai-feature-card h3 {
            margin: 0 0 12px;
            font-size: 17px;
        }

        .ep-ai-feature-card p {
            margin: 0;
            line-height: 1.65;
        }

        @media (max-width: 700px) {
            .ep-ai-feature-grid {
                grid-template-columns: 1fr;
            }
        }
    `;

    document.head.appendChild(aiStyle);
    main.appendChild(aiSection);
    const owned = new Map();

    for (const [page, elements] of Object.entries(groups)) {
        for (const el of elements) {
            if (el) owned.set(el, page);
        }
    }

    if (owned.size !== 10) {
        console.error(
            "[EduPath SPA] Unexpected section mapping:",
            owned.size
        );
        return;
    }

    // CSS hides pages without touching HTML hidden attributes.
    for (const [el, page] of owned) {
        el.dataset.epPage = page;
    }

    // Placeholder pages; can be replaced with real content later.
    const placeholders = {
        progress: {
            title: "Tiến độ học tập",
            description: "Trang Tiến độ đang được hoàn thiện."
        },
        about: {
            title: "Giới thiệu EduPath AI",
            description: "Trang Giới thiệu đang được hoàn thiện."
        }
    };

    for (const [page, content] of Object.entries(placeholders)) {
        const section = document.createElement("section");
        section.className = "eaut-card ep-spa-placeholder";
        section.dataset.epPage = page;

        const heading = document.createElement("h2");
        heading.textContent = content.title;

        const description = document.createElement("p");
        description.textContent = content.description;

        section.append(heading, description);
        main.appendChild(section);
    }

    // EP_UI_2C_PAGE_EXIT
    let epTransitionTimer = null;

    function epSwitchPage(page) {
        const current = main.dataset.epActivePage;

        if (epTransitionTimer !== null) {
            clearTimeout(epTransitionTimer);
            epTransitionTimer = null;
        }

        const reducedMotion = window.matchMedia(
            "(prefers-reduced-motion: reduce)"
        ).matches;

        if (!current || current === page || reducedMotion) {
            main.classList.remove("ep-page-exiting");
            main.dataset.epActivePage = page;
            return;
        }

        main.classList.add("ep-page-exiting");

        epTransitionTimer = setTimeout(() => {
            main.dataset.epActivePage = page;
            main.classList.remove("ep-page-exiting");
            epTransitionTimer = null;
        }, 120);
    }
    function navigate(page, updateHistory = true) {
        if (page === "ai") page = "analysis";
        if (!pages.includes(page)) page = "home";

        epSwitchPage(page);

        nav.querySelectorAll("a[data-page]").forEach(link => {
            if (link.dataset.page === page) {
                link.setAttribute("aria-current", "page");
            } else {
                link.removeAttribute("aria-current");
            }
        });

        if (updateHistory && location.hash !== "#" + page) {
            history.pushState(null, "", "#" + page);
        }

        window.scrollTo(0, 0);
        return page;
    }

    nav.addEventListener("click", event => {
        const link = event.target.closest("a[data-page]");

        if (!link || !nav.contains(link)) return;

        event.preventDefault();
        navigate(link.dataset.page);
    });

    window.addEventListener("popstate", () => {
        navigate(location.hash.slice(1), false);
    });

    window.addEventListener("hashchange", () => {
        navigate(location.hash.slice(1), false);
    });

    window.EduPathSPA = {
        navigate,
        getCurrentPage: () => main.dataset.epActivePage,
        pages: [...pages]
    };

    navigate(location.hash.slice(1), false);

    console.log("[EduPath SPA] READY: 6 pages");
})();