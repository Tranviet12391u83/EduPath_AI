(() => {
    "use strict";

    const ID = "epSkillAnalyticsV2351";

    function mount() {
        const root = document.getElementById(
            "epUnifiedAssessmentV2350"
        );

        const selector = document.getElementById(
            "ep2350MajorSelect"
        );

        if (!root || !selector) return false;

        if (document.getElementById(ID)) return true;

        let result = null;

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

        const title = el(
            "h2",
            "Biểu đồ phân tích năng lực chuyên ngành"
        );

        const description = el(
            "p",
            "Kết quả dựa trên điểm tự đánh giá kỹ năng, " +
            "không thay thế đánh giá của giảng viên."
        );

        const button = el(
            "button",
            "Phân tích năng lực hiện tại",
            "ep2351-button"
        );

        button.type = "button";

        const status = el(
            "p",
            "Hoàn thành biểu mẫu kỹ năng để bắt đầu phân tích.",
            "ep2351-status"
        );

        status.setAttribute("role", "status");

        const output = el("div");

        panel.append(title, description, button, status, output);
        root.after(panel);

        function activeForm() {
            return document.getElementById(
                selector.value === "IT" ? "itForm" :
                selector.value === "THERMAL" ? "thermalForm" :
                "epMultiMajorPanel"
            );
        }

        function getSkills() {
            const form = activeForm();

            if (!form) return [];

            return [...form.querySelectorAll("select")]
                .filter(control => {
                    const values = [...control.options]
                        .map(o => o.value.trim())
                        .filter(Boolean);

                    return !control.disabled &&
                        values.length === 5 &&
                        ["1","2","3","4","5"].every(
                            v => values.includes(v)
                        );
                })
                .map(control => ({
                    id: control.id || control.name,

                    name:
                        control.labels?.[0]?.textContent.trim() ||
                        control.parentElement
                            ?.querySelector("label")
                            ?.textContent.trim() ||
                        control.getAttribute("aria-label") ||
                        control.name ||
                        control.id,

                    score: control.value === ""
                        ? null
                        : Number(control.value)
                }));
        }

        function radar(skills) {
            const ns = "http://www.w3.org/2000/svg";

            const svg = document.createElementNS(ns, "svg");

            svg.setAttribute("viewBox", "0 0 400 400");
            svg.setAttribute("class", "ep2351-radar");
            svg.setAttribute("role", "img");

            svg.setAttribute(
                "aria-label",
                "Biểu đồ Radar năng lực chuyên ngành"
            );

            function add(tag, attrs, text) {
                const node = document.createElementNS(ns, tag);

                Object.entries(attrs).forEach(([key, value]) =>
                    node.setAttribute(key, String(value))
                );

                if (text !== undefined) {
                    node.textContent = text;
                }

                svg.appendChild(node);

                return node;
            }

            function point(i, value, extra = 0) {
                const angle =
                    i * 2 * Math.PI / skills.length - Math.PI / 2;

                const r = 135 * value / 5 + extra;

                return [
                    200 + r * Math.cos(angle),
                    200 + r * Math.sin(angle)
                ];
            }

            for (let level = 1; level <= 5; level++) {
                add("polygon", {
                    points: skills.map((_, i) =>
                        point(i, level).join(",")
                    ).join(" "),
                    fill: "none",
                    stroke: "currentColor",
                    "stroke-opacity": ".18"
                });
            }

            skills.forEach((skill, i) => {
                const [x, y] = point(i, 5);
                const [lx, ly] = point(i, 5, 25);

                add("line", {
                    x1: 200,
                    y1: 200,
                    x2: x,
                    y2: y,
                    stroke: "currentColor",
                    "stroke-opacity": ".18"
                });

                const label = add("text", {
                    x: lx,
                    y: ly,
                    fill: "currentColor",
                    "font-size": 12,
                    "text-anchor": "middle"
                }, "KN" + (i + 1));

                const tip = document.createElementNS(ns, "title");
                tip.textContent = skill.name;
                label.appendChild(tip);
            });

            add("polygon", {
                points: skills.map((s, i) =>
                    point(i, s.score).join(",")
                ).join(" "),
                fill: "#7770ef",
                "fill-opacity": ".23",
                stroke: "#7770ef",
                "stroke-width": 2.5
            });

            skills.forEach((s, i) => {
                const [x, y] = point(i, s.score);

                add("circle", {
                    cx: x,
                    cy: y,
                    r: 4,
                    fill: "#7770ef"
                });
            });

            return svg;
        }

        function summary(title, skills, empty) {
            const card = el("div", undefined, "ep2351-card");

            card.appendChild(el("h3", title));

            if (!skills.length) {
                card.appendChild(el("p", empty));
                return card;
            }

            const list = el("ul");

            skills.forEach(s => {
                list.appendChild(
                    el("li", s.name + " (" + s.score + "/5)")
                );
            });

            card.appendChild(list);

            return card;
        }

        function analyze() {
            result = null;
            output.replaceChildren();

            const skills = getSkills();

            if (!skills.length) {
                status.textContent =
                    "Chưa tìm thấy bộ kỹ năng của ngành.";
                return null;
            }

            const answered = skills.filter(s =>
                Number.isInteger(s.score) &&
                s.score >= 1 &&
                s.score <= 5
            );

            if (answered.length !== skills.length) {
                status.textContent =
                    "Đã trả lời " + answered.length +
                    "/" + skills.length +
                    " kỹ năng. Vui lòng hoàn thành biểu mẫu.";

                return null;
            }

            const average = answered.reduce(
                (sum, s) => sum + s.score, 0
            ) / answered.length;

            const strengths = answered.filter(s => s.score >= 4);
            const moderate = answered.filter(s => s.score === 3);
            const gaps = answered.filter(s => s.score <= 2);

            result = {
                major: selector.value,
                skills: answered,
                average,
                strengths,
                moderate,
                gaps,
                method: "self_assessment_rule_based"
            };

            const grid = el("div", undefined, "ep2351-grid");

            const metrics = [
                ["Điểm trung bình", average.toFixed(2) + "/5"],

                ["Tỷ lệ điểm tối đa",
                    Math.round(average / 5 * 100) + "%"],

                ["Kỹ năng nổi bật",
                    strengths.length + "/" + answered.length],

                ["Cần cải thiện",
                    gaps.length + "/" + answered.length]
            ];

            metrics.forEach(([name, value]) => {
                const card = el("div", undefined, "ep2351-card");

                card.append(
                    el("div", name, "ep2351-caption"),
                    el("div", value, "ep2351-value")
                );

                grid.appendChild(card);
            });

            output.appendChild(grid);

            if (answered.length >= 3) {
                output.append(
                    el("h3", "Biểu đồ Radar"),
                    radar(answered)
                );
            }

            output.appendChild(
                el("h3", "Chi tiết từng kỹ năng")
            );

            answered.forEach((s, i) => {
                const row = el("div", undefined, "ep2351-row");
                const label = el("div", undefined, "ep2351-label");

                label.append(
                    el("span", "KN" + (i + 1) + " - " + s.name),
                    el("strong", s.score + "/5")
                );

                const track = el(
                    "div", undefined, "ep2351-track"
                );

                const fill = el(
                    "div", undefined, "ep2351-fill"
                );

                fill.style.width = s.score * 20 + "%";

                fill.dataset.level =
                    s.score >= 4 ? "strong" :
                    s.score === 3 ? "moderate" :
                    "gap";

                track.appendChild(fill);
                row.append(label, track);
                output.appendChild(row);
            });

            const columns = el(
                "div", undefined, "ep2351-columns"
            );

            columns.append(
                summary(
                    "Điểm mạnh",
                    strengths,
                    "Chưa có kỹ năng ở mức 4–5."
                ),
                summary(
                    "Kỹ năng cần cải thiện",
                    gaps,
                    "Không có kỹ năng ở mức 1–2."
                )
            );

            output.appendChild(columns);

            output.appendChild(summary(
                "Kỹ năng cần củng cố",
                moderate,
                "Không có kỹ năng ở mức 3."
            ));

            status.textContent =
                "Đã phân tích " + answered.length +
                " kỹ năng - " +
                selector.selectedOptions[0].textContent;

            document.dispatchEvent(
                new CustomEvent("edupath:skill-analysis-updated", {
                    detail: { major: result.major }
                })
            );

            return result;
        }

        function invalidate() {
            result = null;
            output.replaceChildren();

            status.textContent =
                "Dữ liệu đã thay đổi. Hãy phân tích lại.";

            document.dispatchEvent(
                new CustomEvent("edupath:skill-analysis-invalidated")
            );
        }

        button.addEventListener("click", analyze);

        root.addEventListener("change", event => {
            if (event.target === selector) {
                invalidate();
            } else if (result) {
                analyze();
            }
        });

        // Detect programmatic major switches and stale results.
        function getResult() {
            if (!result) return null;

            const current = getSkills();

            const valid =
                result.major === selector.value &&
                current.length === result.skills.length &&
                current.every((s, i) =>
                    s.id === result.skills[i].id &&
                    s.score === result.skills[i].score
                );

            if (!valid) {
                invalidate();
                return null;
            }

            return result;
        }

        // Connect the existing AI shortcut without adding a duplicate.
        document.addEventListener("click", event => {
            const shortcut = event.target.closest(
                "#ep-ai-shortcuts-v2348 button, " +
                "#ep-ai-shortcuts-v2348 a"
            );

            if (!shortcut) return;

            if (shortcut.textContent.trim() === "Biểu đồ") {
                event.preventDefault();
                event.stopImmediatePropagation();

                panel.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });
            }
        }, true);

        window.EduPathSkillAnalyticsV2351 = {
            version: "23.51.B",
            preview: false,
            getSkills,
            analyze,
            getResult,
            invalidate
        };

        console.log("[EP2351] Skill Analytics READY");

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
            "DOMContentLoaded",
            start,
            { once: true }
        );
    } else {
        start();
    }
})();