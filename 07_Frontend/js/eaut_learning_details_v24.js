(() => {
    "use strict";

    const W = window;
    const D = document;

    W.EduPathLearningDetailsV24?.destroy?.();
    W.EduPathRoadmapThemeV24?.destroy?.();

    const VERSION = "24.06.D2";
    const CLASS = "ep24-learning-details";

    const active = () =>
        /^#\/?roadmap(?:[/?]|$)/i.test(location.hash);

    const text = value =>
        typeof value === "string" && value.trim()
            ? value : null;

    const icons = {
        objective:
            '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
        activity:
            '<path d="m8 6-6 6 6 6m8-12 6 6-6 6M14 4l-4 16"/>',
        deliverable:
            '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18m-12 5 2 2 4-4"/>',
        criteria:
            '<rect x="5" y="4" width="14" height="18" rx="2"/><path d="M9 4V2h6v2M9 13l2 2 4-4"/>',
        clock:
            '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
        chevron:
            '<path d="m6 9 6 6 6-6"/>'
    };

    const svg = name => `
        <svg viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.7"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true">
            ${icons[name]}
        </svg>`;

    const expanded = new Set();

    let currentPlan = "";
    let lastData = null;
    let syncCount = 0;
    let running = false;
    let timer = null;
    let frame = 0;

    function collect() {

        const filter = W.EduPathTaskFilterV24;

        if (
            filter?.version !== "24.04.C2" ||
            filter.preview !== false
        ) return null;

        const data = filter.collect();

        if (!data) return null;

        const record =
            W.EduPathRoadmapStore?.load?.(data.major);

        if (
            !record ||
            record.major !== data.major ||
            record.planId !== data.planId ||
            !Array.isArray(record.roadmap?.weeks)
        ) return null;

        const tasks = [];

        for (const task of data.tasks) {

            const match = String(task.id)
                .match(/^W(\d+)_A(\d+)$/);

            if (!match) return null;

            const week = record.roadmap.weeks.find(
                w => Number(w.week) === Number(task.week)
            );

            const source =
                week?.activities?.[Number(match[2])-1];

            if (
                !source ||
                Number(match[1]) !== Number(task.week) ||
                source.skill_id !== task.skillId ||
                !task.node?.isConnected
            ) return null;

            tasks.push({
                id:task.id,
                week:task.week,
                skillId:task.skillId,
                skill:task.skill,
                node:task.node,
                input:task.input,

                objective:text(source.learning_objective),
                activity:text(source.learning_activity),

                deliverable:
                    text(source.assessment_deliverable) ??
                    text(source.deliverable),

                criteria:text(source.assessment_criteria),

                hours:Number.isFinite(source.hours) &&
                    source.hours > 0
                        ? source.hours:null
            });
        }

        if (
            new Set(tasks.map(t => t.id)).size !== tasks.length
        ) return null;

        return {
            major:data.major,
            owner:data.owner,
            planId:data.planId,
            renderer:data.renderer,
            total:tasks.length,
            tasks
        };
    }

    function signature(task) {
        return JSON.stringify([
            task.id,
            task.objective,
            task.activity,
            task.deliverable,
            task.criteria,
            task.hours
        ]);
    }

    function setExpanded(root,open) {

        const button = root.querySelector(".ld-toggle");
        const body = root.querySelector(".ld-body");

        if (!button || !body) return false;

        button.setAttribute(
            "aria-expanded",String(open)
        );

        button.querySelector(".ld-toggle-label")
            .textContent = open
                ? "Thu gọn chi tiết"
                : "Chi tiết nhiệm vụ";

        body.hidden = !open;

        if (open) {
            expanded.add(root.dataset.taskId);
        } else {
            expanded.delete(root.dataset.taskId);
        }

        return true;
    }

    function createDetail(task) {

        const root = D.createElement("div");

        root.className = CLASS;
        root.dataset.taskId = task.id;
        root.dataset.signature = signature(task);

        const bodyId = `ep24LearningBody_${task.id}`;

        root.innerHTML = `
            <div class="ld-toolbar">
                <span class="ld-hours">
                    ${svg("clock")}
                    <span class="ld-hours-value"></span>
                </span>
                <button type="button"
                    class="ld-toggle"
                    aria-expanded="false"
                    aria-controls="${bodyId}">
                    <span class="ld-toggle-label">
                        Chi tiết nhiệm vụ
                    </span>
                    ${svg("chevron")}
                </button>
            </div>
            <div class="ld-body" id="${bodyId}" hidden>
            </div>`;

        root.querySelector(".ld-hours-value")
            .textContent = task.hours !== null
                ? `${task.hours} giờ học tập`
                : "Chưa xác định thời lượng";

        const body = root.querySelector(".ld-body");

        const fields = [
            ["objective","Mục tiêu học tập"],
            ["activity","Hoạt động thực hành"],
            ["deliverable","Sản phẩm đầu ra"],
            ["criteria","Tiêu chí đánh giá"]
        ];

        for (const [key,label] of fields) {

            const item = D.createElement("div");

            item.className = "ld-item";
            item.dataset.field = key;

            item.innerHTML = `
                <div class="ld-title">
                    ${svg(key)}
                    <span></span>
                </div>
                <p class="ld-text"></p>`;

            item.querySelector(".ld-title span")
                .textContent = label;

            item.querySelector(".ld-text")
                .textContent = task[key] ??
                    "Chưa có dữ liệu trong lộ trình.";

            body.appendChild(item);
        }

        const note = D.createElement("p");

        note.className = "ld-note";

        note.textContent =
            "Trạng thái hoàn thành được quản lý tại trang Tiến độ.";

        body.appendChild(note);

        root.querySelector(".ld-toggle")
            .addEventListener("click",event => {

                event.stopPropagation();

                setExpanded(root,body.hidden);
            });

        setExpanded(root,expanded.has(task.id));

        return root;
    }

    function removeDetails() {
        D.querySelectorAll(`.${CLASS}`)
            .forEach(n => n.remove());
    }

    // Unified roadmap theme

    const palettes = {
        light:{
            surface:"#ffffff",
            inner:"#f8fafc",
            control:"#f1f5f9",
            border:"#e2e8f0",
            text:"#1e293b",
            muted:"#64748b",
            accent:"#7164dc",
            selected:"#ede9fe"
        },
        dark:{
            surface:"#202534",
            inner:"#292f40",
            control:"#292f40",
            border:"#3b4356",
            text:"#edf0f7",
            muted:"#aab5c9",
            accent:"#b4a7ff",
            selected:"#40365e"
        }
    };

    const panelSelectors = [
        "#epRoadmapDashboardV24",
        "#epPriorityTasksV24",
        "#epTaskFilterV24",
        "#epLegacyRoadmapRendererV1 .tl-navigation",
        "#epRoadmapWorkspaceV24"
    ].join(",");

    const originals = new Map();

    function paint(node,properties) {

        if (!originals.has(node)) {
            originals.set(node,new Map());
        }

        const saved = originals.get(node);

        for (const [key,value] of Object.entries(properties)) {

            if (!saved.has(key)) {
                saved.set(key,{
                    value:node.style.getPropertyValue(key),
                    priority:node.style.getPropertyPriority(key)
                });
            }

            if (
                node.style.getPropertyValue(key) !== value ||
                node.style.getPropertyPriority(key) !== "important"
            ) {
                node.style.setProperty(key,value,"important");
            }
        }
    }

    function paintAll(selector,properties) {
        D.querySelectorAll(selector).forEach(
            n => paint(n,properties)
        );
    }

    function restoreTheme() {

        for (const [node,properties] of originals) {

            for (const [key,saved] of properties) {

                if (saved.value) {
                    node.style.setProperty(
                        key,saved.value,saved.priority
                    );
                } else {
                    node.style.removeProperty(key);
                }
            }
        }

        originals.clear();
    }

    function syncTheme() {

        if (!active()) {
            restoreTheme();
            return false;
        }

        const theme = D.documentElement
            .getAttribute("data-ep-theme");

        const p = palettes[theme];

        if (!p) return false;

        paintAll(panelSelectors,{
            "background-color":p.surface,
            "background-image":"none",
            "border-color":p.border,
            "color":p.text,
            "box-shadow":"none"
        });

        paintAll(`
            #epPriorityTasksV24 .pt-task,
            #epPriorityTasksV24 .pt-metric,
            #epPriorityTasksV24 .pt-icon,
            #epTaskFilterV24 .tf-icon,
            #epRoadmapDashboardV24 .rd-metric,
            #epRoadmapWorkspaceV24 .rw-footer,
            .ep24-learning-details .ld-item
        `,{
            "background-color":p.inner,
            "background-image":"none",
            "border-color":p.border,
            "color":p.text
        });

        paintAll(`
            #epPriorityTasksV24 .pt-header,
            #epPriorityTasksV24 .pt-metrics,
            #epPriorityTasksV24 .pt-list,
            #epPriorityTasksV24 .pt-task-head,
            #epTaskFilterV24 .tf-header,
            #epTaskFilterV24 .tf-grid,
            #epTaskFilterV24 .tf-footer,
            .ep24-learning-details,
            .ep24-learning-details .ld-toolbar
        `,{
            "background-color":"transparent",
            "background-image":"none",
            "box-shadow":"none"
        });

        paintAll(`
            #epPriorityTasksV24 h3,
            #epPriorityTasksV24 h4,
            #epTaskFilterV24 h3,
            #epTaskFilterV24 h4,
            #epRoadmapWorkspaceV24 .rw-footer strong,
            .ep24-learning-details .ld-text
        `,{
            "color":p.text,
            "background-color":"transparent"
        });

        paintAll(`
            #epPriorityTasksV24 p,
            #epPriorityTasksV24 .pt-meta,
            #epPriorityTasksV24 .pt-note,
            #epTaskFilterV24 p,
            #epTaskFilterV24 label,
            #epTFCount,
            #epRoadmapWorkspaceV24 .rw-subtitle,
            #epRoadmapWorkspaceV24 .rw-group,
            .ep24-learning-details .ld-hours,
            .ep24-learning-details .ld-note
        `,{
            "color":p.muted,
            "background-color":"transparent"
        });

        paintAll(`
            #epPriorityTasksV24 .pt-rank,
            #epPriorityTasksV24 .pt-metric strong,
            #epRoadmapWorkspaceV24 .rw-title,
            .ep24-learning-details .ld-title
        `,{
            "color":p.accent,
            "background-color":"transparent"
        });

        paintAll(`
            #epTaskFilterV24 input,
            #epTaskFilterV24 select
        `,{
            "background-color":p.control,
            "background-image":"none",
            "border-color":p.border,
            "color":p.text
        });

        paintAll(`
            #epPriorityTasksV24 button,
            #epTaskFilterV24 button,
            .ep24-learning-details .ld-toggle
        `,{
            "background-color":p.control,
            "background-image":"none",
            "border-color":p.border,
            "color":p.accent,
            "box-shadow":"none"
        });

        paintAll(".ep24-learning-details .ld-body",{
            "background-color":p.surface,
            "background-image":"none",
            "border-color":p.border,
            "color":p.text
        });

        D.querySelectorAll(
            "#epRoadmapWorkspaceV24 button[data-rw-key]"
        ).forEach(node => {

            const selected =
                node.dataset.active === "true";

            paint(node,{
                "background-color":selected
                    ? p.selected:"transparent",
                "background-image":"none",
                "color":selected ? p.accent:p.text
            });
        });

        D.querySelectorAll(
            "#epLegacyRoadmapRendererV1 .tl-week-button"
        ).forEach(node => {

            const selected = node.matches(`
                .active,.is-active,.current,.is-current,
                [data-active="true"],
                [data-current="true"],
                [aria-current="true"],
                [aria-current="step"],
                [aria-pressed="true"]
            `);

            paint(node,{
                "background-color":selected
                    ? p.selected:p.inner,
                "background-image":"none",
                "border-color":p.border,
                "color":selected ? p.accent:p.text
            });
        });

        for (const node of originals.keys()) {
            if (!node.isConnected) originals.delete(node);
        }

        return true;
    }

    function scheduleTheme() {

        if (frame) return;

        frame = requestAnimationFrame(() => {
            frame = 0;
            syncTheme();
        });
    }

    function sync() {

        if (running) return false;

        running = true;

        try {

            if (!active()) {
                removeDetails();
                restoreTheme();
                lastData = null;
                return false;
            }

            const data = collect();

            if (!data) {
                removeDetails();
                lastData = null;
                scheduleTheme();
                return false;
            }

            const planKey = JSON.stringify([
                data.owner,data.major,data.planId
            ]);

            if (currentPlan !== planKey) {
                removeDetails();
                expanded.clear();
                currentPlan = planKey;
            }

            const validNodes = new Set(
                data.tasks.map(t => t.node)
            );

            D.querySelectorAll(`.${CLASS}`)
                .forEach(node => {
                    if (!validNodes.has(node.parentElement)) {
                        node.remove();
                    }
                });

            for (const task of data.tasks) {

                const existing = [...task.node.children]
                    .filter(n => n.classList.contains(CLASS));

                const first = existing[0];

                existing.slice(1).forEach(n => n.remove());

                if (
                    first &&
                    first.dataset.signature === signature(task)
                ) continue;

                first?.remove();

                task.node.appendChild(createDetail(task));
            }

            lastData = data;
            syncCount++;

            scheduleTheme();

            return true;

        } finally {
            running = false;
        }
    }

    function schedule() {
        clearTimeout(timer);
        timer = setTimeout(sync,150);
    }

    function toggle(id,open) {

        const root = [...D.querySelectorAll(`.${CLASS}`)]
            .find(n => n.dataset.taskId === id);

        if (!root) return false;

        return setExpanded(
            root,
            typeof open === "boolean"
                ? open
                : root.querySelector(".ld-body").hidden
        );
    }

    const themeObserver = new MutationObserver(scheduleTheme);

    themeObserver.observe(D.documentElement,{
        attributes:true,
        attributeFilter:["data-ep-theme"]
    });

    const domObserver = new MutationObserver(records => {

        if (records.some(r =>
            r.type === "childList" &&
            !r.target.closest?.(`.${CLASS}`)
        )) schedule();

        if (records.some(r =>
            r.type === "attributes" &&
            r.target.closest?.(
                panelSelectors + ",." + CLASS
            )
        )) scheduleTheme();
    });

    domObserver.observe(D.body,{
        childList:true,
        subtree:true,
        attributes:true,
        attributeFilter:[
            "style","class","data-active",
            "aria-current","aria-pressed"
        ]
    });

    W.addEventListener("hashchange",schedule);
    W.addEventListener("pageshow",schedule);

    D.addEventListener(
        "edupath:progress-updated",schedule
    );

    D.addEventListener(
        "edupath:mm-roadmap-saved",schedule
    );

    const watcher = setInterval(sync,1500);

    W.EduPathLearningDetailsV24 = {
        version:VERSION,
        preview:false,
        collect,
        sync,
        toggle,

        getStatus() {

            const nodes = [
                ...D.querySelectorAll(`.${CLASS}`)
            ];

            return {
                version:VERSION,
                preview:false,
                major:lastData?.major ?? null,
                planId:lastData?.planId ?? null,
                total:lastData?.total ?? 0,
                mounted:nodes.length,

                expanded:nodes.filter(n =>
                    !n.querySelector(".ld-body").hidden
                ).length,

                unique:new Set(
                    nodes.map(n => n.dataset.taskId)
                ).size === nodes.length,

                syncCount
            };
        },

        destroy() {

            clearInterval(watcher);
            clearTimeout(timer);
            cancelAnimationFrame(frame);

            domObserver.disconnect();
            themeObserver.disconnect();

            W.removeEventListener("hashchange",schedule);
            W.removeEventListener("pageshow",schedule);

            D.removeEventListener(
                "edupath:progress-updated",schedule
            );

            D.removeEventListener(
                "edupath:mm-roadmap-saved",schedule
            );

            restoreTheme();
            removeDetails();
            expanded.clear();

            delete W.EduPathLearningDetailsV24;
            delete W.EduPathRoadmapThemeV24;
        }
    };

    W.EduPathRoadmapThemeV24 = {
        version:VERSION,
        preview:false,
        sync:syncTheme,

        getStatus() {
            return {
                version:VERSION,
                preview:false,
                theme:D.documentElement
                    .getAttribute("data-ep-theme"),

                mode:"OBSERVER",

                panels:[...D.querySelectorAll(panelSelectors)]
                    .map(n => ({
                        id:n.id || n.className,
                        background:getComputedStyle(n)
                            .backgroundColor,
                        color:getComputedStyle(n).color
                    }))
            };
        }
    };

    sync();

})();