(function () {

    "use strict";

    const VERSION = "25.02.G.5.C";
    const ID = "epRoadmapRendererV25";

    window.EduPathRoadmapRendererV25?.destroy();

    let panel = null;
    let currentPlan = null;

    function require(ok, message) {

        if (!ok) throw new Error(message);
    }

    function el(tag, text, className) {

        const node = document.createElement(tag);

        if (text !== undefined) {

            node.textContent = String(text);
        }

        if (className) {

            node.className = className;
        }

        return node;
    }

    function appendText(parent, label, value) {

        if (
            value === null ||
            value === undefined ||
            value === ""
        ) return;

        const row = el(
            "p", undefined, "ep25-meta"
        );

        row.appendChild(
            el("strong", label + ": ")
        );

        row.appendChild(
            document.createTextNode(
                Array.isArray(value)
                    ? value.join("; ")
                    : String(value)
            )
        );

        parent.appendChild(row);
    }

    function validatePlan(plan) {

        require(
            plan && typeof plan === "object",
            "Invalid roadmap"
        );

        require(
            typeof plan.major_id === "string" &&
            plan.major_id.length > 0,
            "Invalid major"
        );

        require(
            [4, 8, 12].includes(
                plan.duration_weeks
            ),
            "Invalid duration"
        );

        require(
            Number.isFinite(plan.weekly_hours) &&
            plan.weekly_hours >= 1 &&
            plan.weekly_hours <= 40,
            "Invalid weekly hours"
        );

        require(
            Array.isArray(plan.weeks) &&
            plan.weeks.length === plan.duration_weeks,
            "Invalid week count"
        );

        require(
            Number.isFinite(plan.total_hours) &&
            plan.total_hours >= 0,
            "Invalid total hours"
        );

        const ids = new Set();

        let total = 0;
        let count = 0;
        let deferred = 0;

        for (
            const [index, week] of
            plan.weeks.entries()
        ) {

            require(
                week.week === index + 1,
                "Invalid week sequence"
            );

            require(
                Array.isArray(week.tasks),
                "Invalid task list"
            );

            require(
                Number.isFinite(week.total_hours) &&
                week.total_hours >= 0 &&
                week.total_hours <= plan.weekly_hours,
                "Invalid weekly capacity"
            );

            let weekHours = 0;

            for (const task of week.tasks) {

                require(
                    typeof task.task_uid === "string" &&
                    task.task_uid &&
                    !ids.has(task.task_uid),
                    "Duplicate or missing task UID"
                );

                require(
                    Number.isFinite(task.hours) &&
                    task.hours > 0,
                    "Invalid task hours"
                );

                ids.add(task.task_uid);

                weekHours += task.hours;
                count++;
            }

            require(
                Math.abs(
                    weekHours - week.total_hours
                ) < 0.000001,
                "Weekly hour mismatch"
            );

            const pending = week.deferred_tasks ?? [];

            require(
                Array.isArray(pending),
                "Invalid deferred tasks"
            );

            deferred += pending.length;
            total += week.total_hours;
        }

        require(
            Math.abs(total - plan.total_hours)
                < 0.000001,
            "Total hour mismatch"
        );

        require(
            count === plan.total_tasks,
            "Task count mismatch"
        );

        require(
            deferred ===
                (plan.deferred_task_count ?? 0),
            "Deferred task count mismatch"
        );

        require(
            Array.isArray(
                plan.skill_allocation_summary
            ),
            "Skill allocation missing"
        );

        let skillHours = 0;

        for (
            const skill of
            plan.skill_allocation_summary
        ) {

            require(
                Number.isFinite(
                    skill.allocated_hours
                ) &&
                skill.allocated_hours >= 0,
                "Invalid skill allocation"
            );

            skillHours += skill.allocated_hours;
        }

        require(
            Math.abs(
                skillHours - plan.total_hours
            ) < 0.000001,
            "Skill allocation mismatch"
        );

        return {

            weeks: plan.weeks.length,

            tasks: count,

            deferred,

            hours: total
        };
    }

    function unmount() {

        panel?.remove();

        panel = null;
        currentPlan = null;
    }

    function render(plan, options = {}) {

        const metrics = validatePlan(plan);

        const anchor = options.anchor ||
            document.getElementById(
                "epUnifiedAssessmentV2350"
            );

        require(
            anchor instanceof HTMLElement &&
            anchor.isConnected,
            "Renderer anchor missing"
        );

        const next = el("section");

        next.id = ID;

        next.dataset.major = plan.major_id;

        next.dataset.fingerprint =
            plan.roadmap_fingerprint || "";

        next.appendChild(
            el(
                "h2",
                "Lộ trình học tập cá nhân hóa"
            )
        );

        next.appendChild(
            el(
                "p",
                options.majorName || plan.major_id,
                "ep25-subtitle"
            )
        );

        next.appendChild(
            el(
                "p",
                options.synthetic === true
                    ? "Dữ liệu kiểm thử - Chưa lưu"
                    : "Lộ trình xem trước - Chưa lưu",
                "ep25-notice"
            )
        );

        const grid = el(
            "div", undefined, "ep25-grid"
        );

        const stats = [

            [
                "Thời lượng",
                metrics.weeks + " tuần"
            ],

            [
                "Tổng giờ học",
                metrics.hours + " giờ"
            ],

            [
                "Nhiệm vụ học tập",
                metrics.tasks
            ],

            [
                "Giờ mỗi tuần",
                plan.weekly_hours + " giờ"
            ],

            [
                "Nhiệm vụ chờ phân bổ",
                metrics.deferred
            ]
        ];

        for (const [label, value] of stats) {

            const card = el(
                "div", undefined, "ep25-stat"
            );

            card.appendChild(
                el("small", label)
            );

            card.appendChild(
                el(
                    "div",
                    value,
                    "ep25-value"
                )
            );

            grid.appendChild(card);
        }

        next.appendChild(grid);

        next.appendChild(
            el(
                "h3",
                "Phân bổ thời gian theo kỹ năng"
            )
        );

        for (
            const skill of
            plan.skill_allocation_summary
        ) {

            const hours =
                skill.allocated_hours;

            next.appendChild(
                el(
                    "div",
                    (skill.skill_name ||
                     skill.skill_id) +
                    " - " + hours + " giờ"
                )
            );

            const track = el(
                "div", undefined, "ep25-track"
            );

            const fill = el(
                "div", undefined, "ep25-fill"
            );

            fill.style.width = Math.min(
                100,
                metrics.hours
                    ? hours / metrics.hours * 100
                    : 0
            ) + "%";

            track.appendChild(fill);
            next.appendChild(track);
        }

        next.appendChild(
            el(
                "h3",
                "Kế hoạch học tập theo tuần"
            )
        );

        for (const week of plan.weeks) {

            const details = el("details");

            details.dataset.week =
                String(week.week);

            details.open = week.week === 1;

            details.appendChild(
                el(
                    "summary",
                    "Tuần " + week.week +
                    " - " + week.tasks.length +
                    " nhiệm vụ - " +
                    week.total_hours + " giờ"
                )
            );

            for (const task of week.tasks) {

                const card = el(
                    "article",
                    undefined,
                    "ep25-task"
                );

                card.dataset.taskUid =
                    task.task_uid;

                card.appendChild(
                    el(
                        "div",
                        task.title || "Nhiệm vụ học tập",
                        "ep25-task-title"
                    )
                );

                appendText(
                    card,
                    "Kỹ năng",
                    task.skill_name
                );

                appendText(
                    card,
                    "Thời lượng",
                    task.hours + " giờ"
                );

                appendText(
                    card,
                    "Chủ đề",
                    task.topic
                );

                appendText(
                    card,
                    "Mục tiêu học tập",
                    task.learning_objective
                );

                appendText(
                    card,
                    "Hoạt động học tập",
                    task.description
                );

                appendText(
                    card,
                    "Sản phẩm cần hoàn thành",
                    task.assessment_deliverable ||
                    task.deliverable
                );

                appendText(
                    card,
                    "Tiêu chí đánh giá",
                    task.assessment_criteria
                );

                details.appendChild(card);
            }

            for (
                const task of
                week.deferred_tasks || []
            ) {

                const pending = el(
                    "article",
                    undefined,
                    "ep25-deferred"
                );

                pending.appendChild(
                    el(
                        "strong",
                        task.title ||
                        "Nhiệm vụ chờ phân bổ"
                    )
                );

                appendText(
                    pending,
                    "Trạng thái",
                    "Chưa được phân bổ thời gian"
                );

                details.appendChild(pending);
            }

            next.appendChild(details);
        }

        const close = el(
            "button",
            "Đóng lộ trình xem trước"
        );

        close.type = "button";

        close.addEventListener(
            "click", unmount
        );

        next.appendChild(close);

        const cloned = structuredClone(plan);

        unmount();

        anchor.insertAdjacentElement(
            "afterend", next
        );

        panel = next;
        currentPlan = cloned;

        return metrics;
    }

    function onRouteChange() {

        unmount();
    }

    window.addEventListener(
        "hashchange", onRouteChange
    );

    window.EduPathRoadmapRendererV25 =
        Object.freeze({

            version: VERSION,

            render,

            validatePlan,

            unmount,

            getPlan() {

                return currentPlan
                    ? structuredClone(currentPlan)
                    : null;
            },

            getStatus() {

                return {

                    Version: VERSION,

                    Mounted: !!panel?.isConnected,

                    Major:
                        currentPlan?.major_id || null,

                    Weeks:
                        currentPlan?.duration_weeks || 0,

                    Tasks:
                        currentPlan?.total_tasks || 0,

                    TotalHours:
                        currentPlan?.total_hours || 0,

                    Deferred:
                        currentPlan?.deferred_task_count || 0,

                    AutoSave: false,

                    AutoGenerate: false,

                    ProgressConnected: false,

                    LegacyHandlersReplaced: false
                };
            },

            destroy() {

                window.removeEventListener(
                    "hashchange", onRouteChange
                );

                unmount();

                delete window.EduPathRoadmapRendererV25;
            }
        });

})();
