(() => {
    "use strict";

    const ID = "epIntelligentAnalysisV2352";

    function mount() {
        const analytics = document.getElementById(
            "epSkillAnalyticsV2351"
        );

        if (!analytics) return false;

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
            "Phân tích và nhận xét học tập"
        );

        const description = el(
            "p",
            "Tổng hợp dữ liệu học thuật, năng lực chuyên ngành " +
            "và tiến độ học tập hiện tại."
        );

        const button = el(
            "button",
            "Phân tích tổng hợp",
            "ep2352-button"
        );

        button.type = "button";

        const status = el("p", "", "ep2352-status");
        status.setAttribute("role", "status");

        const output = el("div");

        panel.append(
            heading,
            description,
            button,
            status,
            output
        );

        analytics.after(panel);

        function readNumber(form, name, min, max) {
            const field = form?.elements.namedItem(name);

            if (!field || !String(field.value).trim()) {
                return null;
            }

            const value = Number(field.value);

            return Number.isFinite(value) &&
                value >= min &&
                value <= max
                    ? value
                    : null;
        }

        function collect() {
            const form = document.getElementById(
                "epStudentAcademicDataForm"
            );

            const profile =
                window.EduPathStudentProfile?.load?.();

            const skill =
                window.EduPathSkillAnalyticsV2351
                    ?.getResult?.();

            const overview =
                window.EduPathSkillOverview?.getData?.();

            const groups =
                overview?.major === profile?.major &&
                Array.isArray(overview?.groups)
                    ? overview.groups
                    : [];

            const validGroups = groups.filter(g =>
                Number.isInteger(g.total) &&
                Number.isInteger(g.done) &&
                g.total >= 0 &&
                g.done >= 0 &&
                g.done <= g.total
            );

            const progressValid =
                groups.length > 0 &&
                validGroups.length === groups.length;

            const total = validGroups.reduce(
                (sum, g) => sum + g.total, 0
            );

            const completed = validGroups.reduce(
                (sum, g) => sum + g.done, 0
            );

            return {
                major: profile?.major || null,

                academic: {
                    gpa: readNumber(form, "gpa", 0, 4),

                    credits: readNumber(
                        form, "credits", 0, 300
                    ),

                    expected: readNumber(
                        form, "credits_expected", 1, 300
                    ),

                    failed: readNumber(
                        form, "failed_courses", 0, 100
                    ),

                    attendance: readNumber(
                        form, "attendance_rate", 0, 100
                    ),

                    studyHours: readNumber(
                        form, "study_hours_per_week", 0, 168
                    ),

                    warning:
                        form?.elements.namedItem(
                            "academic_warning"
                        )?.value || null,

                    source:
                        form?.elements.namedItem(
                            "data_source"
                        )?.value || "unknown"
                },

                skill:
                    skill?.major === profile?.major
                        ? skill
                        : null,

                progress: progressValid && total > 0
                    ? {
                        total,
                        completed,
                        remaining: total - completed,
                        percent: completed / total * 100
                    }
                    : null
            };
        }

        function evaluate(data) {
            const strengths = [];
            const concerns = [];
            const actions = [];
            const missing = [];

            const a = data.academic;

            if (a.gpa === null) {
                missing.push("GPA");
            } else if (a.gpa >= 3.2) {
                strengths.push(
                    "GPA hiện tại đạt " +
                    a.gpa.toFixed(2) + "/4."
                );
            } else if (a.gpa < 2) {
                concerns.push(
                    "GPA hiện tại là " +
                    a.gpa.toFixed(2) +
                    "/4, cần xem xét kết quả từng học phần."
                );

                actions.push(
                    "Trao đổi với cố vấn học tập để lập kế hoạch cải thiện."
                );
            } else {
                actions.push(
                    "Duy trì kết quả học tập và xác định học phần cần củng cố."
                );
            }

            let creditPercent = null;

            if (
                a.credits !== null &&
                a.expected !== null &&
                a.expected > 0
            ) {
                creditPercent =
                    a.credits / a.expected * 100;

                if (creditPercent >= 100) {
                    strengths.push(
                        "Số tín chỉ tích lũy đã đạt hoặc vượt kế hoạch nhập vào."
                    );
                } else {
                    concerns.push(
                        "Còn " +
                        (a.expected - a.credits) +
                        " tín chỉ so với kế hoạch nhập vào."
                    );

                    actions.push(
                        "Đối chiếu số tín chỉ với kế hoạch đào tạo thực tế."
                    );
                }
            } else {
                missing.push("Tín chỉ và kế hoạch tín chỉ");
            }

            if (a.failed === null) {
                missing.push("Số học phần chưa đạt");
            } else if (a.failed > 0) {
                concerns.push(
                    "Có " + a.failed +
                    " học phần chưa đạt theo dữ liệu nhập."
                );

                actions.push(
                    "Kiểm tra lịch học lại hoặc cải thiện học phần."
                );
            } else {
                strengths.push(
                    "Không có học phần chưa đạt theo dữ liệu nhập."
                );
            }

            if (a.attendance === null) {
                missing.push("Tỷ lệ chuyên cần");
            } else if (a.attendance >= 90) {
                strengths.push(
                    "Tỷ lệ chuyên cần đạt " +
                    a.attendance + "%."
                );
            } else if (a.attendance < 80) {
                concerns.push(
                    "Tỷ lệ chuyên cần hiện tại là " +
                    a.attendance + "%."
                );

                actions.push(
                    "Kiểm tra yêu cầu chuyên cần của từng học phần."
                );
            }

            if (a.studyHours === null) {
                missing.push("Thời gian tự học");
            } else {
                actions.push(
                    "Phân bổ " + a.studyHours +
                    " giờ tự học mỗi tuần theo các nhiệm vụ ưu tiên."
                );
            }

            if (
                a.warning === "warning" ||
                a.warning === "probation"
            ) {
                concerns.push(
                    "Biểu mẫu ghi nhận trạng thái cảnh báo học tập."
                );

                actions.push(
                    "Xác nhận trạng thái với cố vấn hoặc phòng đào tạo."
                );
            }

            if (data.skill) {
                const skill = data.skill;

                strengths.push(
                    "Điểm tự đánh giá kỹ năng trung bình: " +
                    skill.average.toFixed(2) + "/5."
                );

                skill.strengths.forEach(s => {
                    strengths.push(
                        s.name + ": " + s.score + "/5."
                    );
                });

                [...skill.gaps]
                    .sort((a, b) => a.score - b.score)
                    .forEach(s => {
                        concerns.push(
                            s.name + ": " + s.score + "/5."
                        );
                    });

                const priorities = [
                    ...skill.gaps,
                    ...skill.moderate
                ].sort((a, b) => a.score - b.score);

                priorities.slice(0, 3).forEach(s => {
                    actions.push(
                        "Ưu tiên củng cố " + s.name +
                        " thông qua nhiệm vụ trong lộ trình."
                    );
                });
            } else {
                missing.push(
                    "Kết quả phân tích kỹ năng của ngành trong hồ sơ"
                );
            }

            if (data.progress) {
                const p = data.progress;

                actions.push(
                    "Đã hoàn thành " +
                    p.completed + "/" + p.total +
                    " nhiệm vụ; còn " + p.remaining +
                    " nhiệm vụ trong lộ trình."
                );
            } else {
                missing.push("Tiến độ lộ trình");
            }

            return {
                major: data.major,
                academic: a,
                creditPercent,
                progress: data.progress,
                strengths,
                concerns,
                actions: [...new Set(actions)],
                missing,
                method: "rule_based_academic_analysis",
                modelPrediction: false
            };
        }

        function listCard(title, items, cls) {
            const card = el(
                "div", undefined, "ep2352-card " + cls
            );

            card.appendChild(el("h3", title));

            if (!items.length) {
                card.appendChild(el(
                    "p",
                    "Chưa có nội dung được ghi nhận."
                ));

                return card;
            }

            const list = el("ul");

            items.forEach(item => {
                list.appendChild(el("li", item));
            });

            card.appendChild(list);

            return card;
        }

        function metric(title, value) {
            const card = el(
                "div", undefined, "ep2352-metric"
            );

            card.append(
                el("span", title),
                el("strong", value)
            );

            return card;
        }

        function analyze() {
            lastResult = null;
            output.replaceChildren();

            const data = collect();

            if (!data.major) {
                status.textContent =
                    "Chưa xác định được ngành học trong hồ sơ.";

                return null;
            }

            const result = evaluate(data);

            lastResult = result;

            const grid = el(
                "div", undefined, "ep2352-grid"
            );

            grid.append(
                metric(
                    "GPA",
                    result.academic.gpa === null
                        ? "--"
                        : result.academic.gpa.toFixed(2) + "/4"
                ),

                metric(
                    "Tín chỉ / kế hoạch",
                    result.creditPercent === null
                        ? "--"
                        : result.creditPercent.toFixed(1) + "%"
                ),

                metric(
                    "Năng lực tự đánh giá",
                    data.skill
                        ? data.skill.average.toFixed(2) + "/5"
                        : "--"
                ),

                metric(
                    "Tiến độ lộ trình",
                    result.progress
                        ? result.progress.percent.toFixed(1) + "%"
                        : "--"
                )
            );

            output.appendChild(grid);

            const columns = el(
                "div", undefined, "ep2352-columns"
            );

            columns.append(
                listCard(
                    "Điểm tích cực",
                    result.strengths,
                    "ep2352-positive"
                ),

                listCard(
                    "Vấn đề cần cải thiện",
                    result.concerns,
                    "ep2352-concern"
                )
            );

            output.appendChild(columns);

            output.appendChild(listCard(
                "Đề xuất hành động",
                result.actions,
                "ep2352-action"
            ));

            if (result.missing.length) {
                output.appendChild(listCard(
                    "Dữ liệu cần bổ sung",
                    result.missing,
                    "ep2352-missing"
                ));
            }

            output.appendChild(el(
                "p",
                "Phương pháp: phân tích theo quy tắc. " +
                "Các ngưỡng GPA và chuyên cần chỉ mang tính tham khảo, " +
                "không phải quy định cảnh báo chính thức của EAUT. " +
                "Chưa sử dụng dự đoán Risk hoặc K-Means trong báo cáo này.",
                "ep2352-disclaimer"
            ));

            if (result.academic.source !== "real") {
                output.appendChild(el(
                    "p",
                    "Lưu ý: nguồn dữ liệu chưa được xác nhận là dữ liệu thực.",
                    "ep2352-disclaimer"
                ));
            }

            status.textContent =
                "Đã tổng hợp dữ liệu hiện tại.";

            return result;
        }

        function invalidate() {
            lastResult = null;
            output.replaceChildren();

            status.textContent =
                "Dữ liệu đã thay đổi. Hãy phân tích lại.";
        }

        button.addEventListener("click", analyze);

        document.addEventListener("change", event => {
            if (event.target.closest(
                "#epStudentAcademicDataForm, " +
                "#epUnifiedAssessmentV2350"
            )) {
                invalidate();
            }
        });

        document.addEventListener("input", event => {
            if (event.target.closest(
                "#epStudentAcademicDataForm"
            )) {
                invalidate();
            }
        });

        [
            "edupath:skill-analysis-updated",
            "edupath:skill-analysis-invalidated",
            "edupath:progress-updated",
            "edupath:mm-roadmap-saved"
        ].forEach(name => {
            document.addEventListener(name, invalidate);
        });

        window.EduPathIntelligentAnalysisV2352 = {
            version: "23.52.A",
            collect,
            evaluate,
            analyze,
            invalidate,
            getResult: () => lastResult
        };

        console.log("[EP2352] Intelligent Analysis READY");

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