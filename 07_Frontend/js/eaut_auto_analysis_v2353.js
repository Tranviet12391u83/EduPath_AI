(() => {
    "use strict";

    const VERSION = "23.53.FIX2";

    function mount() {
        const skill = window.EduPathSkillAnalyticsV2351;
        const analysis = window.EduPathIntelligentAnalysisV2352;
        const recommendation =
            window.EduPathPersonalizedRecommendationsV2353;

        const form = document.getElementById(
            "epStudentAcademicDataForm"
        );

        const unified = document.getElementById(
            "epUnifiedAssessmentV2350"
        );

        const selector = document.getElementById(
            "ep2350MajorSelect"
        );

        const panels = {
            skill: document.getElementById(
                "epSkillAnalyticsV2351"
            ),
            analysis: document.getElementById(
                "epIntelligentAnalysisV2352"
            ),
            recommendation: document.getElementById(
                "epPersonalizedRecommendationsV2353"
            )
        };

        if (
            !skill || !analysis || !recommendation ||
            !form || !unified || !selector ||
            !Object.values(panels).every(Boolean)
        ) return false;

        window.EduPathAutoAnalysisV2353?.destroy?.();

        const statuses = {};

        Object.entries(panels).forEach(([key, panel]) => {
            const box = document.createElement("div");
            box.className = "ep2353-auto-status";
            box.setAttribute("role", "status");

            const dot = document.createElement("span");
            dot.className = "ep2353-auto-dot";

            const text = document.createElement("span");

            box.append(dot, text);

            const heading = panel.querySelector("h2");

            if (heading) {
                heading.after(box);
            } else {
                panel.prepend(box);
            }

            statuses[key] = {box, text};

            panel.classList.add("ep2353-auto-enabled");
        });

        function setStatus(key, message, state = "waiting") {
            const item = statuses[key];

            item.box.dataset.state = state;
            item.text.textContent = message;
        }

        const required = [
            ["gpa", 0, 4, false],
            ["credits", 0, 300, true],
            ["credits_expected", 1, 300, true],
            ["failed_courses", 0, 100, true],
            ["attendance_rate", 0, 100, false],
            ["study_hours_per_week", 0, 168, false]
        ];

        let timer = null;
        let running = false;
        let lastSignature = null;
        let lastState = null;
        let runCount = 0;

        const answered = new WeakSet();

        function profile() {
            return window.EduPathStudentProfile?.load?.();
        }

        function isAnalysisRoute() {
            const route = location.hash
                .replace(/^#\/?/, "")
                .split(/[/?]/)[0]
                .toLowerCase();

            return ["analysis", "ai"].includes(route);
        }

        function academicReadiness() {
            const missing = [];

            required.forEach(([name, min, max, integer]) => {
                const field = form.elements.namedItem(name);

                const raw = String(
                    field?.value ?? ""
                ).trim();

                const value = Number(raw);

                if (
                    !raw ||
                    !Number.isFinite(value) ||
                    value < min ||
                    value > max ||
                    (integer && !Number.isInteger(value)) ||
                    field?.validity?.valid === false
                ) {
                    missing.push(name);
                }
            });

            return {
                ready: missing.length === 0,
                total: required.length,
                completed: required.length - missing.length,
                missing
            };
        }

        function skillControls() {
            const active = document.getElementById(
                selector.value === "IT" ? "itForm" :
                selector.value === "THERMAL" ? "thermalForm" :
                "epMultiMajorPanel"
            );

            if (!active) return [];

            return [...active.querySelectorAll("select")]
                .filter(el => {
                    const values = [...el.options]
                        .map(o => o.value.trim())
                        .filter(Boolean);

                    return !el.disabled &&
                        values.length === 5 &&
                        ["1","2","3","4","5"].every(
                            v => values.includes(v)
                        );
                });
        }

        function skillReadiness() {
            const skills = skill.getSkills();
            const controls = skillControls();

            const valid = skills.filter(s =>
                Number.isInteger(s.score) &&
                s.score >= 1 &&
                s.score <= 5
            );

            return {
                ready:
                    skills.length > 0 &&
                    valid.length === skills.length &&
                    controls.length === skills.length,

                total: skills.length,
                completed: valid.length,

                confirmed: controls.filter(
                    el => answered.has(el)
                ).length
            };
        }

        function signature() {
            const p = profile();

            return JSON.stringify({
                student: p?.studentId || null,
                major: p?.major || null,
                selectedMajor: selector.value,

                academic: [...form.elements]
                    .filter(el => el.name)
                    .map(el => [el.name, el.value]),

                skills: skill.getSkills(),

                confirmed: skillControls().map(
                    el => answered.has(el)
                ),

                overview:
                    window.EduPathSkillOverview?.getData?.()
            });
        }

        function clearCombined() {
            analysis.invalidate();
            recommendation.invalidate();
        }

        function run(force = false) {
            if (running || !isAnalysisRoute()) return null;

            running = true;

            try {
                const current = signature();

                if (!force && current === lastSignature) {
                    return lastState;
                }

                const p = profile();
                const a = academicReadiness();
                const s = skillReadiness();

                const sameMajor =
                    !!p?.studentId &&
                    !!p?.major &&
                    p.major === selector.value;

                const state = {
                    academicReady: a.ready,
                    skillReady: s.ready,
                    sameMajor,
                    skillGenerated: false,
                    analysisGenerated: false,
                    recommendationGenerated: false,
                    skillConfirmed: s.confirmed === s.total &&
                        s.total > 0
                };

                // 1. Skill analytics

                if (s.ready && p?.studentId) {
                    state.skillGenerated = !!skill.analyze();

                    let message =
                        "Đã tự động cập nhật biểu đồ kỹ năng.";

                    if (!sameMajor) {
                        message =
                            "Đang xem trước kỹ năng ngành khác.";
                    }

                    if (!state.skillConfirmed) {
                        message +=
                            " Điểm có sẵn chưa được xác nhận đầy đủ.";
                    }

                    setStatus(
                        "skill",
                        message,
                        state.skillGenerated ? "ready" : "waiting"
                    );
                } else {
                    skill.invalidate();

                    setStatus(
                        "skill",
                        "Đang chờ dữ liệu kỹ năng: " +
                        s.completed + "/" + s.total
                    );
                }

                // 2. Intelligent analysis

                if (
                    a.ready &&
                    state.skillGenerated &&
                    sameMajor
                ) {
                    state.analysisGenerated = !!analysis.analyze();

                    setStatus(
                        "analysis",
                        state.analysisGenerated
                            ? "Đã tự động cập nhật theo dữ liệu hiện tại."
                            : "Chưa tạo được báo cáo.",
                        state.analysisGenerated
                            ? "ready" : "waiting"
                    );
                } else {
                    clearCombined();

                    setStatus(
                        "analysis",
                        !sameMajor
                            ? "Hãy chọn đúng ngành trong hồ sơ."
                            : "Đang chờ dữ liệu học thuật: " +
                              a.completed + "/" + a.total
                    );
                }

                // 3. Personalized recommendations

                if (state.analysisGenerated) {
                    state.recommendationGenerated =
                        !!recommendation.analyze();

                    setStatus(
                        "recommendation",
                        state.recommendationGenerated
                            ? "Đề xuất đã tự động cập nhật."
                            : "Chưa tạo được đề xuất.",
                        state.recommendationGenerated
                            ? "ready" : "waiting"
                    );
                } else {
                    recommendation.invalidate();

                    setStatus(
                        "recommendation",
                        "Đang chờ phân tích tổng hợp."
                    );
                }

                if (!state.skillConfirmed) {
                    ["analysis", "recommendation"].forEach(key => {
                        if (statuses[key].box.dataset.state === "ready") {
                            statuses[key].text.textContent +=
                                " Kết quả tạm tính theo điểm đang hiển thị.";
                        }
                    });
                }

                lastSignature = signature();
                lastState = state;
                runCount++;

                return state;

            } catch (error) {
                lastSignature = null;
                lastState = null;

                skill.invalidate();
                clearCombined();

                Object.keys(statuses).forEach(key => {
                    setStatus(
                        key,
                        "Không thể cập nhật tự động.",
                        "error"
                    );
                });

                console.error("[EP2353 AUTO]", error);

                return null;
            } finally {
                running = false;
            }
        }

        function schedule(force = true) {
            if (running || !isAnalysisRoute()) return;

            clearTimeout(timer);

            timer = setTimeout(() => {
                timer = null;
                run(force);
            }, 650);
        }

        function handleInput(event) {
            if (
                !form.contains(event.target) &&
                !unified.contains(event.target)
            ) return;

            if (
                event.isTrusted &&
                skillControls().includes(event.target)
            ) {
                answered.add(event.target);
            }

            schedule();
        }

        function handleProgress() {
            schedule();
        }

        function handleRoute() {
            clearTimeout(timer);
            timer = null;
            lastSignature = null;

            if (isAnalysisRoute()) schedule();
        }

        document.addEventListener("input", handleInput);
        document.addEventListener("change", handleInput);

        const events = [
            "edupath:progress-updated",
            "edupath:mm-roadmap-saved"
        ];

        events.forEach(name => {
            document.addEventListener(name, handleProgress);
        });

        window.addEventListener("hashchange", handleRoute);
        window.addEventListener("pageshow", handleRoute);

        const watcher = setInterval(() => {
            if (
                !isAnalysisRoute() ||
                running ||
                timer !== null
            ) return;

            try {
                if (signature() !== lastSignature) {
                    schedule(false);
                }
            } catch (error) {
                console.warn("[EP2353 AUTO]", error.message);
            }
        }, 1000);

        window.EduPathAutoAnalysisV2353 = {
            version: VERSION,
            preview: false,

            run: () => run(true),

            getState: () => lastState,
            getRunCount: () => runCount,

            academicReadiness,
            skillReadiness,

            destroy() {
                clearTimeout(timer);
                clearInterval(watcher);

                document.removeEventListener(
                    "input", handleInput
                );

                document.removeEventListener(
                    "change", handleInput
                );

                events.forEach(name => {
                    document.removeEventListener(
                        name, handleProgress
                    );
                });

                window.removeEventListener(
                    "hashchange", handleRoute
                );

                window.removeEventListener(
                    "pageshow", handleRoute
                );

                Object.values(statuses).forEach(
                    s => s.box.remove()
                );

                Object.values(panels).forEach(panel => {
                    panel.classList.remove(
                        "ep2353-auto-enabled"
                    );
                });
            }
        };

        schedule();

        console.log("[EP2353 AUTO] Permanent engine READY");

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