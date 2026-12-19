(() => {
    "use strict";

    const W = window;
    const D = document;

    for (const name of [
        "EduPathRoadmapAlignmentV24",
        "EduPathRoadmapColorV24",
        "EduPathRoadmapWorkspaceV24",
        "EduPathPriorityTasksV24"
    ]) {
        W[name]?.destroy?.();
    }

    const active = () =>
        /^#\/?roadmap(?:[/?]|$)/i.test(location.hash);

    const $ = id => D.getElementById(id);

    const visible = node => {
        if (!node?.isConnected || node.hidden) return false;
        const r = node.getBoundingClientRect();
        return r.width > 0 && r.height > 0 &&
            getComputedStyle(node).visibility === "visible";
    };

    const escapeHTML = value => String(value ?? "")
        .replace(/[&<>"']/g,c => ({
            "&":"&amp;",
            "<":"&lt;",
            ">":"&gt;",
            '"':"&quot;",
            "'":"&#39;"
        })[c]);

    const panel = D.createElement("section");
    panel.id = "epPriorityTasksV24";
    panel.hidden = true;

    const sidebar = D.createElement("aside");
    sidebar.id = "epRoadmapWorkspaceV24";
    sidebar.hidden = true;

    const icons = {
        dashboard:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
        priority:'<path d="M12 2l2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5z"/>',
        filter:'<path d="M4 6h16M7 12h10M10 18h4"/>',
        timeline:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4M17 3v4M3 10h18M8 15h2M14 15h2"/>',
        progress:'<path d="M4 20V12M10 20V8M16 20V4M22 20H2"/>'
    };

    const svg = name => `
        <svg viewBox="0 0 24 24" fill="none"
             stroke="currentColor" stroke-width="1.7"
             stroke-linecap="round"
             stroke-linejoin="round">
            ${icons[name]}
        </svg>`;

    const items = [
        {
            key:"dashboard",
            label:"Tổng quan lộ trình",
            target:() => $("epRoadmapDashboardV24")
        },
        {
            key:"priority",
            label:"Nhiệm vụ ưu tiên",
            target:() => panel
        },
        {
            key:"filter",
            label:"Bộ lọc nhiệm vụ",
            target:() => $("epTaskFilterV24")
        },
        {
            key:"timeline",
            label:"Lộ trình theo tuần",
            target:() => D.querySelector(
                "#epLegacyRoadmapRendererV1 .tl-navigation"
            )
        },
        {
            key:"progress",
            label:"Tiến độ học tập"
        }
    ];

    const navButton = item => `
        <button type="button" data-rw-key="${item.key}">
            ${svg(item.key)}
            <span>${item.label}</span>
        </button>`;

    sidebar.innerHTML = `
        <div class="rw-title">Roadmap Workspace</div>
        <div class="rw-subtitle">Quản lý lộ trình học tập</div>

        <div class="rw-group">TỔNG QUAN</div>
        ${navButton(items[0])}

        <div class="rw-group">KẾ HOẠCH HỌC TẬP</div>
        ${items.slice(1,4).map(navButton).join("")}

        <div class="rw-group">THEO DÕI</div>
        ${navButton(items[4])}

        <div class="rw-footer">
            Chuyên ngành chính
            <strong id="epRWMajor">--</strong>
            <span id="epRWStats">--</span>
        </div>`;

    const palettes = {
        dark:{
            surface:"#202534",
            inner:"#292f40",
            control:"#292f40",
            border:"#3b4356",
            text:"#edf0f7",
            muted:"#aab5c9",
            accent:"#b4a7ff"
        },
        light:{
            surface:"#ffffff",
            inner:"#f8fafc",
            control:"#f1f5f9",
            border:"#e2e8f0",
            text:"#1e293b",
            muted:"#64748b",
            accent:"#7164dc"
        }
    };

    let signature = "";
    let result = null;
    let renderCount = 0;
    let activeKey = "dashboard";
    let lockUntil = 0;
    let frame = 0;
    let timer = null;
    let running = false;

    const originals = new Map();

    function paint(node,properties) {
        if (!node) return;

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

            node.style.setProperty(key,value,"important");
        }
    }

    function paintAll(selector,properties) {
        D.querySelectorAll(selector).forEach(
            node => paint(node,properties)
        );
    }

    function restorePaint() {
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

        const selected = new Map(
            (record.roadmap.selected_skills || [])
                .map(s => [s.skill_id,s])
        );

        const tasks = [];

        for (const task of data.tasks) {
            const match = task.id.match(/^W(\d+)_A(\d+)$/);

            if (!match) return null;

            const week = record.roadmap.weeks.find(
                w => Number(w.week) === task.week
            );

            const source =
                week?.activities?.[Number(match[2])-1];

            if (!source || source.skill_id !== task.skillId) {
                return null;
            }

            const skill = selected.get(task.skillId);

            const rawRating =
                source.self_rating ?? skill?.self_rating;

            const rating =
                Number.isInteger(rawRating) &&
                rawRating >= 1 && rawRating <= 5
                    ? rawRating : null;

            const rawPriority =
                source.priority_score ?? skill?.priority_score;

            tasks.push({
                ...task,
                completed:task.input.checked,
                rating,
                priority:Number.isFinite(rawPriority)
                    ? rawPriority:null,
                hours:Number.isFinite(source.hours)
                    ? source.hours:null,
                description:source.learning_activity ||
                    source.activity,
                level:rating === null ? 4 :
                    rating <= 2 ? 1 :
                    rating === 3 ? 2 : 3
            });
        }

        const pending = tasks.filter(t => !t.completed);

        const ranked = [...pending].sort((a,b) =>
            a.week-b.week ||
            a.level-b.level ||
            (b.priority ?? -Infinity) -
                (a.priority ?? -Infinity) ||
            (a.rating ?? 6)-(b.rating ?? 6) ||
            a.id.localeCompare(
                b.id,undefined,{numeric:true}
            )
        );

        return {
            major:data.major,
            planId:data.planId,
            total:tasks.length,
            completed:tasks.length-pending.length,
            remaining:pending.length,
            weakSkills:new Set(
                pending.filter(t => t.level === 1)
                    .map(t => t.skillId)
            ).size,
            recommended:ranked.slice(0,3),
            weeks:data.weeks.length
        };
    }

    function renderPriority(data) {
        const filter = $("epTaskFilterV24");

        if (!filter || !data) return false;

        if (panel.nextElementSibling !== filter) {
            filter.before(panel);
        }

        panel.hidden = false;

        const view = {
            major:data.major,
            planId:data.planId,
            total:data.total,
            completed:data.completed,
            remaining:data.remaining,
            weakSkills:data.weakSkills,
            recommended:data.recommended.map(t => ({
                id:t.id,
                week:t.week,
                skillId:t.skillId,
                skill:t.skill,
                rating:t.rating,
                priority:t.priority,
                hours:t.hours,
                description:t.description,
                level:t.level
            }))
        };

        result = view;

        const next = JSON.stringify(view);

        if (signature === next) return true;

        signature = next;

        const levels = {
            1:"Ưu tiên cao",
            2:"Ưu tiên vừa",
            3:"Thông thường",
            4:"Chưa đủ dữ liệu"
        };

        panel.innerHTML = `
            <div class="pt-header">
                <div class="pt-icon">${svg("priority")}</div>
                <div>
                    <h3>Nhiệm vụ học tập ưu tiên</h3>
                    <p>Đề xuất theo năng lực và tiến độ cá nhân</p>
                </div>
            </div>

            <div class="pt-metrics">
                <div class="pt-metric">
                    <strong>${view.recommended.length}</strong>
                    <p>Đề xuất ưu tiên</p>
                </div>
                <div class="pt-metric">
                    <strong>${view.weakSkills}</strong>
                    <p>Kỹ năng cần củng cố</p>
                </div>
                <div class="pt-metric">
                    <strong>${view.remaining}</strong>
                    <p>Nhiệm vụ còn lại</p>
                </div>
            </div>

            <div class="pt-list">
                ${view.recommended.length
                    ? view.recommended.map((t,i) => `
                    <article class="pt-task">
                        <div class="pt-task-head">
                            <span class="pt-rank">
                                ${String(i+1).padStart(2,"0")}
                            </span>
                            <span class="pt-level ${t.level === 1 ? "pt-high":""}">
                                ${levels[t.level]}
                            </span>
                        </div>

                        <div class="pt-meta">Tuần ${t.week}</div>

                        <h4>${escapeHTML(t.skill)}</h4>

                        <p>${escapeHTML(t.description)}</p>

                        <div class="pt-meta">
                            Thời lượng: ${t.hours ?? "Chưa xác định"}${t.hours !== null ? " giờ":""}
                            <br>
                            Năng lực: ${t.rating !== null ? t.rating+"/5":"Chưa đánh giá"}
                        </div>

                        <button type="button"
                            data-task-id="${escapeHTML(t.id)}">
                            Xem nhiệm vụ →
                        </button>
                    </article>`).join("")
                    : `<div class="pt-empty">
                        Không còn nhiệm vụ chưa hoàn thành.
                       </div>`
                }
            </div>

            <div class="pt-note">
                Xếp hạng dựa trên tuần học, năng lực tự đánh giá
                và điểm ưu tiên trong lộ trình đã lưu.
            </div>`;

        renderCount++;

        return true;
    }

    function navigateTask(id) {
        if (!active()) return false;

        const filter = W.EduPathTaskFilterV24;
        const task = collect()?.recommended.find(t => t.id === id);

        if (!task || !filter.reset()) return false;

        const week = $("epTFWeek");
        const skill = $("epTFSkill");
        const status = $("epTFStatus");

        if (!week || !skill || !status) return false;

        week.value = String(task.week);
        skill.value = task.skillId;
        status.value = "todo";

        if (!filter.apply()) return false;

        const target = filter.collect()?.tasks.find(
            t => t.id === id
        );

        if (
            !target ||
            !filter.getStatus().ids.includes(id)
        ) return false;

        target.weekNode.open = true;

        target.node.scrollIntoView({
            behavior:"smooth",
            block:"center"
        });

        return true;
    }

    function headerBottom() {
        const headers = [...D.querySelectorAll("header")]
            .filter(node => {
                const r = node.getBoundingClientRect();
                const p = getComputedStyle(node).position;

                return r.height > 0 && r.top <= 30 &&
                    ["fixed","sticky"].includes(p);
            });

        return Math.max(
            110,
            ...headers.map(n => n.getBoundingClientRect().bottom)
        );
    }

    function setActive(key) {
        activeKey = key;

        sidebar.querySelectorAll("[data-rw-key]")
            .forEach(node => {
                const selected = node.dataset.rwKey === key;

                node.dataset.active = String(selected);

                if (selected) {
                    node.setAttribute("aria-current","location");
                } else {
                    node.removeAttribute("aria-current");
                }
            });
    }

    function navigate(key) {
        if (!active()) return false;

        if (key === "progress") {
            location.hash = "#progress";
            return true;
        }

        const target = items.find(i => i.key === key)
            ?.target?.();

        if (!visible(target)) return false;

        lockUntil = performance.now()+1200;

        setActive(key);

        paint(target,{
            "scroll-margin-top":`${headerBottom()+20}px`
        });

        target.scrollIntoView({
            behavior:"smooth",
            block:"start"
        });

        return true;
    }

    function syncSidebar(data,host) {
        const dashboard = $("epRoadmapDashboardV24");
        const rect = host.getBoundingClientRect();

        const available = rect.left-36;
        const compact = available < 210 ||
            W.innerWidth < 1050;

        sidebar.dataset.compact = String(compact);

        if (compact) {
            if (sidebar.nextElementSibling !== dashboard) {
                dashboard.before(sidebar);
            }
        } else {
            if (sidebar.parentElement !== D.body) {
                D.body.appendChild(sidebar);
            }

            const width = Math.min(270,available);

            const top = Math.max(
                headerBottom()+20,
                rect.top
            );

            sidebar.style.width = `${width}px`;

            sidebar.style.left =
                `${Math.max(12,rect.left-width-20)}px`;

            sidebar.style.top = `${top}px`;

            sidebar.style.maxHeight =
                `${Math.max(100,W.innerHeight-top-20)}px`;
        }

        sidebar.hidden = false;

        const names = {
            IT:"Công nghệ thông tin",
            THERMAL:"Kỹ thuật nhiệt"
        };

        const identity = $("epMajorIdentityV24")
            ?.textContent?.trim()
            .replace(/^Chuyên ngành chính\s*:?\s*/i,"");

        const major = names[data.major] ||
            identity || data.major;

        const stats =
            `${data.weeks} tuần · ${data.total} nhiệm vụ`;

        const majorNode = $("epRWMajor");
        const statsNode = $("epRWStats");

        if (majorNode.textContent !== major) {
            majorNode.textContent = major;
        }

        if (statsNode.textContent !== stats) {
            statsNode.textContent = stats;
        }

        if (performance.now() >= lockUntil) {
            let current = "dashboard";

            for (const item of items.slice(0,4)) {
                const target = item.target();

                if (
                    visible(target) &&
                    target.getBoundingClientRect().top
                        <= headerBottom()+100
                ) {
                    current = item.key;
                }
            }

            setActive(current);
        }
    }

    function syncColors() {
        const theme =
            D.documentElement.getAttribute("data-ep-theme")
                === "dark" ? "dark":"light";

        const p = palettes[theme];

        paintAll(`
            #epPriorityTasksV24,
            #epTaskFilterV24,
            #epLegacyRoadmapRendererV1 .tl-navigation,
            #epRoadmapDashboardV24,
            #epRoadmapWorkspaceV24
        `,{
            "background-color":p.surface,
            "background-image":"none",
            "border-color":p.border,
            "color":p.text,
            "box-shadow":"none"
        });

        paintAll(`
            #epPriorityTasksV24 :is(
                .pt-header,.pt-metrics,.pt-list,
                .pt-meta,.pt-task-head,.pt-note
            ),
            #epTaskFilterV24 :is(
                .tf-header,.tf-grid,.tf-footer
            )
        `,{
            "background-color":"transparent",
            "background-image":"none",
            "box-shadow":"none"
        });

        paintAll(`
            #epPriorityTasksV24 :is(
                .pt-task,.pt-metric,.pt-icon
            ),
            #epTaskFilterV24 .tf-icon,
            #epRoadmapWorkspaceV24 .rw-footer
        `,{
            "background-color":p.inner,
            "background-image":"none",
            "border-color":p.border
        });

        paintAll(`
            #epPriorityTasksV24 :is(h2,h3,h4),
            #epTaskFilterV24 :is(h2,h3,h4),
            #epLegacyRoadmapRendererV1
                .tl-navigation :is(h2,h3,h4)
        `,{
            "color":p.text,
            "background-color":"transparent"
        });

        paintAll(`
            #epPriorityTasksV24 :is(p,.pt-meta,.pt-note),
            #epTaskFilterV24 :is(p,label,#epTFCount),
            #epLegacyRoadmapRendererV1 .tl-navigation p
        `,{
            "color":p.muted,
            "background-color":"transparent"
        });

        paintAll(`
            #epTaskFilterV24 input,
            #epTaskFilterV24 select
        `,{
            "background-color":p.control,
            "color":p.text,
            "border-color":p.border,
            "box-shadow":"none"
        });

        paintAll(`
            #epPriorityTasksV24 button,
            #epTaskFilterV24 button
        `,{
            "background-color":p.control,
            "background-image":"none",
            "color":p.accent,
            "border-color":p.border,
            "box-shadow":"none"
        });

        for (const node of originals.keys()) {
            if (!node.isConnected) originals.delete(node);
        }
    }

    function sync() {
        if (running) return false;

        running = true;

        try {
            if (!active()) {
                panel.hidden = true;
                sidebar.hidden = true;
                restorePaint();
                return false;
            }

            const host = $("majorSelect")?.closest(".eaut-card");

            const dashboard = $("epRoadmapDashboardV24");
            const filter = $("epTaskFilterV24");

            const data = collect();

            if (
                !host ||
                !dashboard?.getClientRects().length ||
                !filter ||
                filter.hidden ||
                !data
            ) {
                panel.hidden = true;
                sidebar.hidden = true;
                restorePaint();
                result = null;
                return false;
            }

            renderPriority(data);
            syncSidebar(data,host);
            syncColors();

            return true;

        } finally {
            running = false;
        }
    }

    function schedule() {
        clearTimeout(timer);
        timer = setTimeout(sync,100);
    }

    function scheduleFrame() {
        if (frame) return;

        frame = requestAnimationFrame(() => {
            frame = 0;

            if (!active() || sidebar.hidden) return;

            const host = $("majorSelect")?.closest(".eaut-card");
            const data = result;

            if (host && data) {
                syncSidebar({
                    major:data.major,
                    total:data.total,
                    weeks:W.EduPathLearningTimelineV24
                        ?.collect?.()?.weeks?.length ?? 0
                },host);
            }
        });
    }

    panel.addEventListener("click",event => {
        const button = event.target.closest("[data-task-id]");

        if (button) navigateTask(button.dataset.taskId);
    });

    sidebar.addEventListener("click",event => {
        const button = event.target.closest("[data-rw-key]");

        if (button) navigate(button.dataset.rwKey);
    });

    const themeObserver = new MutationObserver(schedule);

    themeObserver.observe(D.documentElement,{
        attributes:true,
        attributeFilter:["data-ep-theme"]
    });

    const domObserver = new MutationObserver(records => {
        if (records.some(r =>
            !panel.contains(r.target) &&
            !sidebar.contains(r.target)
        )) schedule();
    });

    domObserver.observe(D.documentElement,{
        childList:true,
        subtree:true
    });

    W.addEventListener("scroll",scheduleFrame,{
        passive:true,
        capture:true
    });

    W.addEventListener("resize",schedule);
    W.addEventListener("hashchange",schedule);
    W.addEventListener("pageshow",schedule);

    D.addEventListener("edupath:progress-updated",schedule);
    D.addEventListener("edupath:mm-roadmap-saved",schedule);

    const watcher = setInterval(sync,1200);

    W.EduPathPriorityTasksV24 = {
        version:"24.05.C2",
        preview:false,
        collect,
        render:sync,
        navigate:navigateTask,

        getStatus() {
            return {
                ...result,
                visible:visible(panel),
                renderCount
            };
        }
    };

    W.EduPathRoadmapWorkspaceV24 = {
        version:"24.05.C2",
        preview:false,
        navigate,
        sync,

        getStatus() {
            const host = $("majorSelect")?.closest(".eaut-card");

            const s = sidebar.getBoundingClientRect();
            const h = host?.getBoundingClientRect();

            const compact = sidebar.dataset.compact === "true";

            const ready = visible(sidebar) && visible(host);

            return {
                version:this.version,
                visible:visible(sidebar),
                active:activeKey,
                compact,
                items:items.map(i => i.key),
                unique:D.querySelectorAll(
                    "#epRoadmapWorkspaceV24"
                ).length === 1,
                alignment:ready && !compact
                    ? Math.abs(
                        s.top-Math.max(
                            headerBottom()+20,h.top
                        )
                    ):null,
                noOverlap:ready && !compact
                    ? s.right <= h.left:null
            };
        },

        destroy() {
            clearInterval(watcher);
            clearTimeout(timer);
            cancelAnimationFrame(frame);

            themeObserver.disconnect();
            domObserver.disconnect();

            W.removeEventListener("scroll",scheduleFrame,true);
            W.removeEventListener("resize",schedule);
            W.removeEventListener("hashchange",schedule);
            W.removeEventListener("pageshow",schedule);

            D.removeEventListener("edupath:progress-updated",schedule);
            D.removeEventListener("edupath:mm-roadmap-saved",schedule);

            restorePaint();

            panel.remove();
            sidebar.remove();

            delete W.EduPathPriorityTasksV24;
            delete W.EduPathRoadmapWorkspaceV24;
        }
    };

    schedule();

    console.log("EduPath Roadmap Workspace V24.05.C2 loaded");
})();

/* EP_ROADMAP_COMPACT_BEGIN */

(() => {
    "use strict";

    const W = window;
    const D = document;

    W.EduPathRoadmapCompactV24?.destroy?.();

    function sync() {
        const sidebar = D.getElementById(
            "epRoadmapWorkspaceV24"
        );

        if (!sidebar) return;

        const footer = sidebar.querySelector(".rw-footer");

        const group = [...sidebar.querySelectorAll(".rw-group")]
            .find(n =>
                n.textContent.trim().toUpperCase() === "THEO DÕI"
            );

        if (!footer || !group || group.contains(footer)) {
            return;
        }

        group.classList.add("ep24-hide-progress-group");
    }

    const observer = new MutationObserver(sync);

    observer.observe(D.documentElement,{
        childList:true,
        subtree:true
    });

    W.addEventListener("hashchange",sync);
    W.addEventListener("pageshow",sync);

    sync();

    W.EduPathRoadmapCompactV24 = {
        version:"24.07.UI.FIX6",
        preview:false,
        sync,

        getStatus() {
            const sidebar = D.getElementById(
                "epRoadmapWorkspaceV24"
            );

            const footer = sidebar?.querySelector(".rw-footer");

            return {
                version:this.version,
                preview:false,

                visibleFunctions:
                    [...(sidebar?.querySelectorAll(
                        "button[data-rw-key]"
                    ) || [])].filter(n =>
                        n.getClientRects().length > 0
                    ).length,

                footerPreserved:!!footer,
                major:footer?.querySelector(
                    "#epRWMajor"
                )?.textContent,

                stats:footer?.querySelector(
                    "#epRWStats"
                )?.textContent
            };
        },

        destroy() {
            observer.disconnect();

            W.removeEventListener("hashchange",sync);
            W.removeEventListener("pageshow",sync);

            D.querySelectorAll(".ep24-hide-progress-group")
                .forEach(n =>
                    n.classList.remove("ep24-hide-progress-group")
                );

            delete W.EduPathRoadmapCompactV24;
        }
    };

})();

/* EP_ROADMAP_COMPACT_END */