(() => {
    "use strict";

    const VERSION = "23.53.B2";
    const ID = "epSmartTasksV2353";

    function normalize(value) {
        return String(value ?? "")
            .normalize("NFC")
            .toLocaleLowerCase("vi")
            .replace(/^bạn tự đánh giá năng lực\s+/i, "")
            .replace(/\s+ở mức nào[?!.]*$/i, "")
            .replace(/[?!.]+$/g, "")
            .replace(/\s+/g, " ")
            .trim();
    }

    function rank(tasks, skills) {
        const scores = new Map();

        for (const item of skills || []) {
            const name = normalize(item.name);

            if (
                name &&
                Number.isInteger(item.score) &&
                item.score >= 1 &&
                item.score <= 5
            ) {
                if (!scores.has(name)) {
                    scores.set(name, item.score);
                } else if (scores.get(name) !== item.score) {
                    scores.set(name, null);
                }
            }
        }

        const seen = new Set();

        return (tasks || []).filter(task => {
            if (
                !Number.isInteger(task.week) ||
                task.week < 1 ||
                !Number.isInteger(task.index) ||
                task.index < 0 ||
                typeof task.title !== "string" ||
                !task.title.trim() ||
                typeof task.skill !== "string"
            ) return false;

            const key = task.week + ":" + task.index;

            if (seen.has(key)) return false;

            seen.add(key);
            return true;

        }).map(task => {
            const score =
                scores.get(normalize(task.skill)) ?? null;

            return {
                week: task.week,
                index: task.index,
                title: task.title,
                skill: task.skill,
                score,

                priority:
                    score === null ? 4 :
                    score <= 2 ? 1 :
                    score === 3 ? 2 : 3
            };

        }).sort((a, b) =>
            a.week - b.week ||
            a.priority - b.priority ||
            (a.score ?? 6) - (b.score ?? 6) ||
            a.index - b.index
        );
    }

    function mount() {
        const root = document.getElementById(
            "epAIAnalysisPage"
        );

        const anchor = document.getElementById(
            "epPersonalizedRecommendationsV2353"
        );

        if (
            !root ||
            !anchor ||
            !window.EduPathLearningRecommendations ||
            !window.EduPathSkillOverview ||
            !window.EduPathSkillAnalyticsV2351 ||
            !window.EduPathAutoAnalysisV2353
        ) return false;

        if (document.getElementById(ID)) return true;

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
            "Nhiệm vụ học tập ưu tiên"
        );

        const description = el(
            "p",
            "Đề xuất từ lộ trình hiện tại và năng lực " +
            "chuyên ngành. Tự động cập nhật."
        );

        const status = el(
            "p",
            "Đang đồng bộ dữ liệu...",
            "ep2353b-status"
        );

        status.setAttribute("role", "status");

        const output = el("div");

        const link = el(
            "a",
            "Xem toàn bộ lộ trình học tập",
            "ep2353b-link"
        );

        link.href = "#roadmap";

        panel.append(
            heading,
            description,
            status,
            output,
            link
        );

        anchor.after(panel);

        let lastResult = null;
        let lastSignature = null;
        let timer = null;

        function activeRoute() {
            return ["#analysis", "#ai"].includes(
                location.hash.toLowerCase()
            );
        }

        function collect() {
            const profile =
                window.EduPathStudentProfile?.load?.();

            const overview =
                window.EduPathSkillOverview.getData();

            const recommendations =
                window.EduPathLearningRecommendations.getData();

            const skill =
                window.EduPathSkillAnalyticsV2351.getResult();

            const auto =
                window.EduPathAutoAnalysisV2353.getState();

            const selector = document.getElementById(
                "ep2350MajorSelect"
            );

            if (
                !profile?.studentId ||
                !profile?.major ||
                overview?.major !== profile.major ||
                selector?.value !== profile.major ||
                !Array.isArray(overview?.groups) ||
                !Array.isArray(recommendations?.tasks)
            ) return null;

            const groups = overview.groups;

            if (!groups.every(g =>
                Number.isInteger(g.total) &&
                Number.isInteger(g.done) &&
                g.total >= 0 &&
                g.done >= 0 &&
                g.done <= g.total
            )) return null;

            const total = groups.reduce(
                (sum, g) => sum + g.total, 0
            );

            const completed = groups.reduce(
                (sum, g) => sum + g.done, 0
            );

            const remaining = total - completed;

            if (recommendations.remaining !== remaining) {
                return null;
            }

            const activeSkills =
                skill?.major === profile.major
                    ? skill.skills || []
                    : [];

            const tasks = rank(
                recommendations.tasks,
                activeSkills
            );

            if (
                tasks.length > remaining ||
                (remaining > 0 && tasks.length === 0)
            ) return null;

            const groupNames = new Set(
                groups.map(g => normalize(g.name))
            );

            if (!tasks.every(task =>
                groupNames.has(normalize(task.skill))
            )) return null;

            const uncovered = activeSkills.filter(s =>
                Number.isInteger(s.score) &&
                s.score <= 2 &&
                !groupNames.has(normalize(s.name))
            );

            return {
                owner: JSON.stringify([
                    profile.studentId,
                    profile.major
                ]),

                major: profile.major,

                total,
                completed,
                remaining,

                percent: total > 0
                    ? Math.round(completed / total * 100)
                    : 0,

                confirmed: auto?.skillConfirmed === true,

                tasks,
                uncovered,

                method: "rule_based_task_ranking"
            };
        }

        function render(data) {
            output.replaceChildren();

            if (!data) {
                status.textContent =
                    "Chưa có dữ liệu lộ trình phù hợp " +
                    "hoặc đang chờ đồng bộ.";
                return;
            }

            const metrics = el(
                "div", undefined, "ep2353b-metrics"
            );

            [
                ["Tổng nhiệm vụ", data.total],
                ["Đã hoàn thành", data.completed],
                ["Còn lại", data.remaining]
            ].forEach(([label, value]) => {
                const box = el(
                    "div", undefined, "ep2353b-metric"
                );

                box.append(
                    el("span", label),
                    el("strong", String(value))
                );

                metrics.appendChild(box);
            });

            output.appendChild(metrics);

            const track = el(
                "div", undefined, "ep2353b-track"
            );

            const fill = el(
                "div", undefined, "ep2353b-fill"
            );

            fill.style.width = data.percent + "%";

            track.appendChild(fill);
            output.appendChild(track);

            output.appendChild(el(
                "p",
                "Tiến độ hoàn thành: " + data.percent + "%"
            ));

            if (data.total === 0) {
                status.textContent =
                    "Sinh viên chưa có lộ trình học tập.";
                return;
            }

            if (data.remaining === 0) {
                status.textContent =
                    "Đã hoàn thành toàn bộ lộ trình.";
                return;
            }

            status.textContent =
                "Đã đồng bộ " + data.tasks.length +
                " nhiệm vụ được đề xuất.";

            if (!data.confirmed) {
                output.appendChild(el(
                    "p",
                    "Mức ưu tiên kỹ năng đang được tính " +
                    "theo điểm hiển thị trong biểu mẫu. " +
                    "Điểm tự đánh giá có thể chưa được " +
                    "xác nhận đầy đủ.",
                    "ep2353b-note"
                ));
            }

            const labels = {
                1: "Ưu tiên cao",
                2: "Cần củng cố",
                3: "Duy trì",
                4: "Theo lộ trình"
            };

            data.tasks.forEach(task => {
                const card = el(
                    "article", undefined, "ep2353b-task"
                );

                card.dataset.priority =
                    String(task.priority);

                const meta = el(
                    "div", undefined, "ep2353b-meta"
                );

                meta.append(
                    el(
                        "span",
                        "Tuần " + task.week +
                        " - Nhiệm vụ " + task.index
                    ),

                    el(
                        "span",
                        labels[task.priority]
                    )
                );

                card.append(
                    meta,
                    el("h3", task.title),
                    el("p", "Kỹ năng: " + task.skill),

                    el(
                        "p",
                        task.score === null
                            ? "Chưa có điểm kỹ năng tương ứng."
                            : "Điểm tự đánh giá: " +
                              task.score + "/5."
                    ),

                    el(
                        "span",
                        "Chưa hoàn thành",
                        "ep2353b-note"
                    )
                );

                output.appendChild(card);
            });

            if (data.uncovered.length) {
                const note = el(
                    "div", undefined, "ep2353b-uncovered"
                );

                note.appendChild(el(
                    "h3",
                    "Kỹ năng cần bổ sung vào kế hoạch"
                ));

                data.uncovered.forEach(s => {
                    note.appendChild(el(
                        "p",
                        normalize(s.name) +
                        " - " + s.score + "/5"
                    ));
                });

                note.appendChild(el(
                    "p",
                    "Chưa có nhóm nhiệm vụ tương ứng " +
                    "trong lộ trình hiện tại. " +
                    "Hãy xem xét khi lập lộ trình tiếp theo.",
                    "ep2353b-note"
                ));

                output.appendChild(note);
            }

            output.appendChild(el(
                "p",
                "Ưu tiên theo tuần học, sau đó theo " +
                "điểm kỹ năng. Không thay đổi lộ trình gốc.",
                "ep2353b-note"
            ));
        }

        function refresh(force = false) {
            if (!activeRoute()) return null;

            try {
                const data = collect();
                const signature = JSON.stringify(data);

                if (
                    !force &&
                    signature === lastSignature
                ) return lastResult;

                lastSignature = signature;
                lastResult = data;

                render(data);

                return data;

            } catch (error) {
                lastResult = null;
                lastSignature = null;

                output.replaceChildren();

                status.textContent =
                    "Không thể đồng bộ nhiệm vụ.";

                console.error("[EP2353B]", error);

                return null;
            }
        }

        function schedule() {
            clearTimeout(timer);

            timer = setTimeout(() => {
                timer = null;
                refresh();
            }, 850);
        }

        const events = [
            "edupath:skill-analysis-updated",
            "edupath:skill-analysis-invalidated",
            "edupath:progress-updated",
            "edupath:mm-roadmap-saved"
        ];

        events.forEach(name => {
            document.addEventListener(name, schedule);
        });

        window.addEventListener("hashchange", schedule);

        const watcher = setInterval(() => {
            if (activeRoute() && timer === null) {
                refresh();
            }
        }, 1500);

        window.EduPathSmartTasksV2353 = {
            version: VERSION,
            normalize,
            rank,

            refresh: () => refresh(true),

            getResult: () =>
                activeRoute() ? refresh() : null,

            destroy() {
                clearInterval(watcher);
                clearTimeout(timer);

                events.forEach(name => {
                    document.removeEventListener(
                        name, schedule
                    );
                });

                window.removeEventListener(
                    "hashchange", schedule
                );

                panel.remove();
            }
        };

        refresh(true);

        console.log("[EP2353B] Smart Tasks READY");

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
            "DOMContentLoaded", start, {once: true}
        );
    } else {
        start();
    }
})();