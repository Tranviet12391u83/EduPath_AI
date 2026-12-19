(() => {
    "use strict";

    const ID = "epPersonalizedRecommendationsV2353";

    function generate(data) {
        if (!data?.major) return [];

        const items = [];
        const a = data.academic || {};

        function add(id, title, evidence, action, priority, route) {
            items.push({
                id,
                title,
                evidence,
                action,
                priority,
                route
            });
        }

        const valid = (value, min, max) =>
            typeof value === "number" &&
            Number.isFinite(value) &&
            value >= min &&
            value <= max;

        // 1. Skill recommendations

        if (data.skill) {
            const skills = [
                ...(data.skill.gaps || []),
                ...(data.skill.moderate || [])
            ].filter(s =>
                typeof s.name === "string" &&
                valid(s.score, 1, 3)
            ).sort((a, b) => a.score - b.score);

            skills.slice(0, 5).forEach((s, i) => {
                add(
                    "skill_" + i,
                    "Củng cố " + s.name,
                    "Điểm tự đánh giá: " + s.score + "/5.",
                    "Tìm nhiệm vụ phù hợp trong lộ trình " +
                    "và thực hành kỹ năng này.",
                    s.score <= 2 ? 1 : 2,
                    "roadmap"
                );
            });
        }

        // 2. Academic recommendations

        if (valid(a.gpa, 0, 4) && a.gpa < 2) {
            add(
                "gpa",
                "Cải thiện kết quả học tập",
                "GPA hiện tại: " + a.gpa.toFixed(2) + "/4.",
                "Xem lại kết quả từng học phần và trao đổi " +
                "với cố vấn học tập.",
                1,
                "analysis"
            );
        }

        if (valid(a.failed, 0, 100) && a.failed > 0) {
            add(
                "failed_courses",
                "Xem xét học phần chưa đạt",
                "Có " + a.failed + " học phần chưa đạt.",
                "Kiểm tra lịch học lại, điều kiện tiên quyết " +
                "và kế hoạch đăng ký học phần.",
                1,
                "analysis"
            );
        }

        if (
            valid(a.credits, 0, 300) &&
            valid(a.expected, 1, 300) &&
            a.credits < a.expected
        ) {
            add(
                "credits",
                "Đối chiếu kế hoạch tín chỉ",
                "Còn " + (a.expected - a.credits) +
                " tín chỉ so với kế hoạch nhập vào.",
                "Đối chiếu với chương trình đào tạo " +
                "và kế hoạch của học kỳ.",
                2,
                "analysis"
            );
        }

        if (
            a.warning === "warning" ||
            a.warning === "probation"
        ) {
            add(
                "academic_warning",
                "Xác nhận trạng thái cảnh báo học tập",
                "Biểu mẫu ghi nhận trạng thái cảnh báo.",
                "Trao đổi với cố vấn hoặc phòng đào tạo " +
                "để xác nhận và lập kế hoạch hỗ trợ.",
                1,
                "analysis"
            );
        }

        if (valid(a.attendance, 0, 100)) {
            if (a.attendance < 80) {
                add(
                    "attendance",
                    "Cải thiện mức độ tham gia học tập",
                    "Tỷ lệ chuyên cần: " + a.attendance + "%.",
                    "Kiểm tra lịch học và yêu cầu chuyên cần " +
                    "của từng học phần.",
                    2,
                    "analysis"
                );
            } else if (a.attendance >= 90) {
                add(
                    "attendance_maintain",
                    "Duy trì chuyên cần",
                    "Tỷ lệ chuyên cần: " + a.attendance + "%.",
                    "Tiếp tục duy trì lịch học ổn định.",
                    3,
                    "analysis"
                );
            }
        }

        // 3. Roadmap recommendations

        const p = data.progress;

        if (
            p &&
            Number.isInteger(p.total) &&
            Number.isInteger(p.completed) &&
            p.total > 0 &&
            p.completed >= 0 &&
            p.completed <= p.total
        ) {
            const remaining = p.total - p.completed;

            if (remaining > 0) {
                add(
                    "roadmap",
                    "Tiếp tục lộ trình học tập",
                    "Đã hoàn thành " + p.completed + "/" +
                    p.total + " nhiệm vụ. Còn " +
                    remaining + " nhiệm vụ.",
                    "Mở lộ trình và lựa chọn nhiệm vụ " +
                    "chưa hoàn thành phù hợp với tuần hiện tại.",
                    2,
                    "roadmap"
                );
            } else {
                add(
                    "roadmap_complete",
                    "Duy trì kiến thức đã học",
                    "Đã hoàn thành toàn bộ nhiệm vụ trong lộ trình.",
                    "Ôn tập và đánh giá lại kỹ năng chuyên ngành.",
                    3,
                    "analysis"
                );
            }
        }

        // 4. Study planning

        if (
            valid(a.studyHours, 0, 168) &&
            a.studyHours > 0
        ) {
            add(
                "study_time",
                "Phân bổ thời gian tự học",
                "Thời gian tự học đã nhập: " +
                a.studyHours + " giờ/tuần.",
                "Phân bổ thời gian hiện có cho các kỹ năng " +
                "ưu tiên, phù hợp lịch học và nghỉ ngơi.",
                2,
                "roadmap"
            );
        }

        return items.sort((a, b) =>
            a.priority - b.priority
        );
    }

    function mount() {
        const anchor = document.getElementById(
            "epIntelligentAnalysisV2352"
        );

        const engine =
            window.EduPathIntelligentAnalysisV2352;

        if (!anchor || !engine) return false;

        if (document.getElementById(ID)) return true;

        let lastResult = null;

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

        const heading = el(
            "h2",
            "Đề xuất học tập cá nhân hóa"
        );

        const description = el(
            "p",
            "Đề xuất dựa trên dữ liệu học thuật, " +
            "đánh giá kỹ năng và tiến độ hiện tại."
        );

        const button = el(
            "button",
            "Tạo đề xuất cá nhân hóa",
            "ep2353-primary"
        );

        button.type = "button";

        const status = el(
            "p",
            "Chưa tạo đề xuất.",
            "ep2353-status"
        );

        status.setAttribute("role", "status");

        const output = el("div");

        panel.append(
            heading,
            description,
            button,
            status,
            output
        );

        anchor.after(panel);

        const priorities = {
            1: "Ưu tiên cao",
            2: "Cần thực hiện",
            3: "Duy trì"
        };

        function owner() {
            const p =
                window.EduPathStudentProfile?.load?.();

            return JSON.stringify([
                p?.studentId || null,
                p?.major || null
            ]);
        }

        function invalidate() {
            lastResult = null;
            output.replaceChildren();

            status.textContent =
                "Dữ liệu đã thay đổi. Hãy tạo lại đề xuất.";
        }

        function render(items, data) {
            output.replaceChildren();

            const grid = el(
                "div", undefined, "ep2353-grid"
            );

            [1, 2, 3].forEach(priority => {
                const metric = el(
                    "div", undefined, "ep2353-metric"
                );

                metric.append(
                    el("span", priorities[priority]),
                    el(
                        "strong",
                        String(items.filter(
                            item => item.priority === priority
                        ).length)
                    )
                );

                grid.appendChild(metric);
            });

            output.appendChild(grid);

            if (data.academic?.source !== "real") {
                output.appendChild(el(
                    "p",
                    "Nguồn dữ liệu học thuật chưa được xác nhận " +
                    "là dữ liệu thực.",
                    "ep2353-note"
                ));
            }

            if (!data.skill) {
                output.appendChild(el(
                    "p",
                    "Hãy phân tích năng lực chuyên ngành " +
                    "để bổ sung đề xuất kỹ năng.",
                    "ep2353-note"
                ));
            }

            if (!items.length) {
                output.appendChild(el(
                    "p",
                    "Chưa đủ dữ liệu để tạo đề xuất cụ thể."
                ));
            }

            items.forEach(item => {
                const card = el(
                    "article", undefined, "ep2353-card"
                );

                card.dataset.priority =
                    String(item.priority);

                const label = el(
                    "span",
                    priorities[item.priority],
                    "ep2353-priority"
                );

                const title = el("h3", item.title);

                const evidence = el(
                    "p", item.evidence, "ep2353-evidence"
                );

                const action = el("p", item.action);

                const link = el(
                    "a",
                    item.route === "roadmap"
                        ? "Mở lộ trình học tập"
                        : "Xem thông tin phân tích",
                    "ep2353-link"
                );

                link.href = "#" + item.route;

                link.addEventListener("click", () => {
                    if (item.route === "analysis") {
                        requestAnimationFrame(() => {
                            anchor.scrollIntoView({
                                behavior: "smooth",
                                block: "start"
                            });
                        });
                    }
                });

                card.append(
                    label,
                    title,
                    evidence,
                    action,
                    link
                );

                output.appendChild(card);
            });

            output.appendChild(el(
                "p",
                "Đề xuất theo quy tắc hỗ trợ học tập. " +
                "Không phải quyết định chính thức của EAUT " +
                "và không tự động thay đổi lộ trình.",
                "ep2353-note"
            ));
        }

        function analyze() {
            lastResult = null;

            const data = engine.collect();

            if (!data?.major) {
                output.replaceChildren();

                status.textContent =
                    "Chưa xác định được ngành học.";

                return null;
            }

            const items = generate(data);

            lastResult = {
                major: data.major,
                owner: owner(),
                items,
                snapshot: JSON.stringify(data),
                method: "rule_based_recommendation"
            };

            render(items, data);

            status.textContent =
                "Đã tạo " + items.length + " đề xuất.";

            return lastResult;
        }

        function getResult() {
            if (!lastResult) return null;

            if (
                lastResult.owner !== owner() ||
                lastResult.snapshot !==
                    JSON.stringify(engine.collect())
            ) {
                invalidate();
                return null;
            }

            return lastResult;
        }

        button.addEventListener("click", analyze);

        function handleInput(event) {
            if (event.target.closest(
                "#epStudentAcademicDataForm, " +
                "#epUnifiedAssessmentV2350"
            )) {
                invalidate();
            }
        }

        document.addEventListener("input", handleInput);
        document.addEventListener("change", handleInput);

        [
            "edupath:skill-analysis-updated",
            "edupath:skill-analysis-invalidated",
            "edupath:progress-updated",
            "edupath:mm-roadmap-saved"
        ].forEach(name => {
            document.addEventListener(name, invalidate);
        });

        window.addEventListener("hashchange", getResult);

        window.EduPathPersonalizedRecommendationsV2353 = {
            version: "23.53.A",
            generate,
            analyze,
            getResult,
            invalidate
        };

        console.log("[EP2353] Personalized Recommendations READY");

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