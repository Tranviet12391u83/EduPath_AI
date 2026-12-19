(() => {
    "use strict";

    const W = window;
    const D = document;

    W.EduPathTaskFilterV24?.destroy?.();

    const active = () =>
        /^#\/?roadmap(?:[/?]|$)/i.test(location.hash);

    const normalize = v => String(v || "")
        .normalize("NFC").trim().replace(/\s+/g," ");

    const searchText = v => normalize(v)
        .toLowerCase().normalize("NFD")
        .replace(/[\u0300-\u036f]/g,"")
        .replace(/đ/g,"d");

    function collect() {
        const renderer = D.getElementById(
            "epLegacyRoadmapRendererV1"
        );

        const data =
            W.EduPathLearningTimelineV24?.collect?.();

        if (!renderer || !data) return null;

        const record =
            W.EduPathRoadmapStore?.load?.(data.major);

        if (
            !record ||
            record.major !== data.major ||
            record.planId !== renderer.dataset.planId ||
            !Array.isArray(record.roadmap?.weeks)
        ) return null;

        const tasks = [];

        for (const week of data.weeks) {
            const source = record.roadmap.weeks.find(
                w => Number(w.week) === week.week
            );

            if (
                !Array.isArray(source?.activities) ||
                source.activities.length !== week.tasks.length
            ) return null;

            for (const input of week.tasks) {
                const id = input.dataset.activityId;
                const match = id?.match(/^W(\d+)_A(\d+)$/);

                if (!match ||
                    Number(match[1]) !== week.week) {
                    return null;
                }

                const activity =
                    source.activities[Number(match[2])-1];

                const li = input.closest("li");

                if (
                    !activity?.skill_id ||
                    !activity?.skill_name ||
                    !activity?.activity ||
                    !li ||
                    !normalize(li.textContent).includes(
                        normalize(activity.activity)
                    )
                ) return null;

                tasks.push({
                    id,
                    week:week.week,
                    skillId:activity.skill_id,
                    skill:activity.skill_name,
                    title:activity.activity,
                    topic:activity.topic || "",
                    completed:input.checked,
                    input,
                    node:li,
                    weekNode:week.node
                });
            }
        }

        if (
            tasks.length !== data.total ||
            new Set(tasks.map(t => t.id)).size !== tasks.length
        ) return null;

        return {
            major:data.major,
            planId:record.planId,
            owner:renderer.dataset.studentId || "",
            tasks,
            weeks:data.weeks,
            renderer
        };
    }

    const panel = D.createElement("section");

    panel.id = "epTaskFilterV24";
    panel.hidden = true;

    panel.innerHTML = `
        <div class="tf-header">
            <div class="tf-icon" aria-hidden="true">
                <svg width="23" height="23"
                     viewBox="0 0 24 24"
                     fill="none"
                     stroke="currentColor"
                     stroke-width="1.8"
                     stroke-linecap="round">
                    <path d="M4 6h16M7 12h10M10 18h4"/>
                </svg>
            </div>
            <div>
                <h3>Bộ lọc nhiệm vụ</h3>
                <p>Tìm kiếm và quản lý hoạt động học tập</p>
            </div>
        </div>

        <label>
            Tìm kiếm nhiệm vụ
            <input id="epTFSearch" type="search"
                placeholder="Nhập nội dung cần tìm...">
        </label>

        <div class="tf-grid">
            <label>
                Tuần học
                <select id="epTFWeek"></select>
            </label>

            <label>
                Nhóm kỹ năng
                <select id="epTFSkill"></select>
            </label>

            <label>
                Trạng thái
                <select id="epTFStatus">
                    <option value="all">Tất cả trạng thái</option>
                    <option value="todo">Chưa hoàn thành</option>
                    <option value="done">Đã hoàn thành</option>
                </select>
            </label>
        </div>

        <div class="tf-footer">
            <span id="epTFCount" aria-live="polite"></span>
            <button type="button" id="epTFReset">
                Đặt lại bộ lọc
            </button>
        </div>

        <div class="tf-empty" hidden>
            Không tìm thấy nhiệm vụ phù hợp.
        </div>
    `;

    const controls = {
        search:panel.querySelector("#epTFSearch"),
        week:panel.querySelector("#epTFWeek"),
        skill:panel.querySelector("#epTFSkill"),
        status:panel.querySelector("#epTFStatus")
    };

    const count = panel.querySelector("#epTFCount");
    const empty = panel.querySelector(".tf-empty");

    const originalOpen = new Map();

    let currentPlan = null;
    let lastOptions = "";
    let lastResult = null;
    let running = false;
    let timer = null;
    let refreshCount = 0;

    function clearHidden() {
        D.querySelectorAll(
            "#epLegacyRoadmapRendererV1 .ep24-filter-hidden"
        ).forEach(n =>
            n.classList.remove("ep24-filter-hidden")
        );
    }

    function restoreWeeks() {
        for (const [node,open] of originalOpen) {
            if (node.isConnected) node.open = open;
        }

        originalOpen.clear();
    }

    function setOptions(select,options) {
        const previous = select.value;

        select.replaceChildren(
            ...options.map(([value,label]) =>
                new Option(label,value)
            )
        );

        select.value = options.some(
            o => o[0] === previous
        ) ? previous : "all";
    }

    function updateOptions(data) {
        const skills = [...new Map(
            data.tasks.map(t => [t.skillId,t.skill])
        )];

        const weeks = data.weeks.map(
            w => [String(w.week),`Tuần ${w.week}`]
        );

        const signature = JSON.stringify([weeks,skills]);

        if (signature === lastOptions) return;

        setOptions(controls.week,[
            ["all","Tất cả các tuần"],...weeks
        ]);

        setOptions(controls.skill,[
            ["all","Tất cả kỹ năng"],...skills
        ]);

        lastOptions = signature;
    }

    function matches(task,filters) {
        return (
            (filters.week === "all" ||
                String(task.week) === filters.week) &&
            (filters.skill === "all" ||
                task.skillId === filters.skill) &&
            (filters.status === "all" ||
                task.completed ===
                    (filters.status === "done")) &&
            searchText(
                task.title+" "+task.topic+" "+task.skill
            ).includes(searchText(filters.search))
        );
    }

    function readFilters() {
        return Object.fromEntries(
            Object.entries(controls).map(
                ([key,node]) => [key,node.value]
            )
        );
    }

    function hidePanel() {
        clearHidden();
        restoreWeeks();
        panel.hidden = true;
    }

    function apply() {
        if (running) return false;

        if (!active()) {
            hidePanel();
            return false;
        }

        running = true;

        try {
            const data = collect();

            if (!data) {
                hidePanel();
                lastResult = null;
                return false;
            }

            const nav = data.renderer.querySelector(
                ".tl-navigation"
            );

            if (panel.parentElement !== data.renderer) {
                if (nav?.parentElement === data.renderer) {
                    nav.before(panel);
                } else {
                    data.weeks[0].node.before(panel);
                }
            }

            panel.hidden = false;

            const identity = JSON.stringify([
                data.owner,data.major,data.planId
            ]);

            if (currentPlan !== identity) {
                restoreWeeks();
                controls.search.value = "";
                controls.status.value = "all";

                lastOptions = "";
                updateOptions(data);

                controls.week.value = "all";
                controls.skill.value = "all";

                currentPlan = identity;
            }

            updateOptions(data);

            const filters = readFilters();

            const filtering =
                !!filters.search.trim() ||
                filters.week !== "all" ||
                filters.skill !== "all" ||
                filters.status !== "all";

            const matched = data.tasks.filter(
                t => matches(t,filters)
            );

            const ids = new Set(
                matched.map(t => t.id)
            );

            const visibleWeeks = new Set(
                matched.map(t => t.week)
            );

            for (const task of data.tasks) {
                task.node.classList.toggle(
                    "ep24-filter-hidden",
                    !ids.has(task.id)
                );
            }

            for (const week of data.weeks) {
                const visible =
                    visibleWeeks.has(week.week);

                week.node.classList.toggle(
                    "ep24-filter-hidden",!visible
                );

                if (filtering) {
                    if (!originalOpen.has(week.node)) {
                        originalOpen.set(
                            week.node,week.node.open
                        );
                    }

                    if (visible && !week.node.open) {
                        week.node.open = true;
                    }
                }
            }

            if (!filtering) restoreWeeks();

            const text =
                `Hiển thị ${matched.length}/${data.tasks.length} nhiệm vụ`;

            if (count.textContent !== text) {
                count.textContent = text;
            }

            empty.hidden = matched.length !== 0;

            lastResult = {
                major:data.major,
                total:data.tasks.length,
                matched:matched.length,
                completed:data.tasks.filter(
                    t => t.completed
                ).length,
                filters,
                ids:[...ids]
            };

            refreshCount++;

            return true;

        } finally {
            running = false;
        }
    }

    function reset() {
        controls.search.value = "";
        controls.week.value = "all";
        controls.skill.value = "all";
        controls.status.value = "all";

        return apply();
    }

    function schedule() {
        clearTimeout(timer);
        timer = setTimeout(apply,100);
    }

    panel.addEventListener("input",apply);
    panel.addEventListener("change",apply);

    panel.querySelector("#epTFReset")
        .addEventListener("click",reset);

    D.addEventListener(
        "edupath:progress-updated",schedule
    );

    D.addEventListener(
        "edupath:mm-roadmap-saved",schedule
    );

    W.addEventListener("hashchange",schedule);
    W.addEventListener("pageshow",schedule);

    const observer = new MutationObserver(records => {
        if (records.some(r => !panel.contains(r.target))) {
            schedule();
        }
    });

    observer.observe(D.documentElement,{
        childList:true,
        subtree:true
    });

    const watcher = setInterval(() => {
        if (active()) apply();
    },1200);

    W.EduPathTaskFilterV24 = {
        version:"24.04.C2",
        preview:false,
        collect,
        matches,
        apply,
        sync:apply,
        reset,

        getStatus() {
            return {
                ...lastResult,
                visible:panel.isConnected &&
                    !panel.hidden &&
                    panel.getClientRects().length > 0,
                refreshCount
            };
        },

        destroy() {
            observer.disconnect();

            clearTimeout(timer);
            clearInterval(watcher);

            D.removeEventListener(
                "edupath:progress-updated",schedule
            );

            D.removeEventListener(
                "edupath:mm-roadmap-saved",schedule
            );

            W.removeEventListener("hashchange",schedule);
            W.removeEventListener("pageshow",schedule);

            clearHidden();
            restoreWeeks();
            panel.remove();

            delete W.EduPathTaskFilterV24;
        }
    };

    schedule();

    console.log("EduPath Task Filter V24.04.C2 loaded");
})();