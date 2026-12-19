(() => {
    "use strict";

    const W = window;
    const D = document;

    const VERSION = "24.07.D.FIX8";
    const ID = "epProgressTasksV24";
    const ATTR = "data-ep-progress-stable";

    W.EduPathProgressTasksV24?.destroy?.();
    W.EduPathLegacyDashboardFixV24?.destroy?.();

    let panel = null;
    let contextKey = "";
    let running = false;
    let destroyed = false;
    let updates = 0;
    let errors = 0;
    let mounts = 0;

    const events = [];
    const expanded = new Set([1]);

    function el(tag, cls, text) {

        const node = D.createElement(tag);

        if (cls) node.className = cls;

        if (text !== undefined) {
            node.textContent = String(text);
        }

        return node;
    }

    function collect() {

        if (
            destroyed ||
            location.hash !== "#progress"
        ) return null;

        const S = W.EduPathUnifiedMajorSelectorV2;
        const C = W.EduPathProgressControllerV2;
        const E = W.EduPathProgress;

        if (!S || !C || !E) return null;

        const owner = S.studentId?.();

        if (!owner) return null;

        const selected = C.selected();

        // Only IT has completed runtime verification.
        if (
            selected?.type !== "LEGACY" ||
            selected.major !== "IT" ||
            !selected.planId
        ) return null;

        const record = C.legacyRecord(selected);

        const host = D.getElementById(
            "epUnifiedLegacyProgressV2"
        );

        if (
            record?.planId !== selected.planId ||
            host?.dataset.planId !== selected.planId ||
            host?.dataset.major !== selected.major ||
            !host.getClientRects().length
        ) return null;

        const weeks = record.roadmap?.weeks;

        if (!Array.isArray(weeks)) return null;

        const tasks = [];

        for (const week of weeks) {

            const number = Number(week.week);

            if (
                !Number.isInteger(number) ||
                number < 1 ||
                !Array.isArray(week.activities)
            ) return null;

            week.activities.forEach((a,i) => {

                tasks.push({
                    id:`W${number}_A${i+1}`,
                    week:number,
                    skill:a.skill_name || "",
                    title:a.activity || "",
                    objective:a.learning_objective || ""
                });
            });
        }

        if (
            !tasks.length ||
            new Set(tasks.map(t=>t.id)).size !==
                tasks.length ||
            tasks.some(t=>!t.title) ||
            Number(host.dataset.total) !== tasks.length
        ) return null;

        const progress = E.load(selected.planId);
        const controller = C.progressMap(selected.planId);

        if (!tasks.every(t =>
            (progress[t.id]===true) ===
            (controller[t.id]===true)
        )) return null;

        const key = JSON.stringify([
            owner,
            selected.major,
            selected.planId,
            tasks
        ]);

        return {
            owner,
            major:selected.major,
            planId:selected.planId,
            host,
            tasks,
            progress,
            key
        };
    }

    function setText(node,value) {

        if (
            node &&
            node.textContent !== String(value)
        ) {
            node.textContent = String(value);
        }
    }

    function hideLegacy(active) {

        const root = D.documentElement;

        if (active) {

            if (root.getAttribute(ATTR)!=="true") {
                root.setAttribute(ATTR,"true");
            }

        } else if (root.hasAttribute(ATTR)) {

            root.removeAttribute(ATTR);
        }
    }

    function build(data) {

        const root = el("section");

        root.id = ID;
        root.dataset.major = data.major;
        root.dataset.planId = data.planId;

        root.append(
            el("h3","","Quản lý nhiệm vụ học tập"),
            el(
                "p",
                "pt-subtitle",
                "Theo dõi và cập nhật tiến độ lộ trình cá nhân"
            )
        );

        const metrics = el("div","pt-metrics");

        for (const title of [
            "Hoàn thành",
            "Còn lại",
            "Tiến độ"
        ]) {

            const metric = el("div","pt-metric");

            metric.append(
                el("span","",title),
                el("strong","","0")
            );

            metrics.appendChild(metric);
        }

        root.appendChild(metrics);

        const weeks = [
            ...new Set(data.tasks.map(t=>t.week))
        ].sort((a,b)=>a-b);

        for (const week of weeks) {

            const details = el("details");

            details.dataset.week = String(week);
            details.open = expanded.has(week);

            details.addEventListener("toggle",()=>{

                if (
                    !details.isConnected ||
                    !panel?.contains(details)
                ) return;

                if (details.open) expanded.add(week);
                else expanded.delete(week);
            });

            const summary = el(
                "summary","",`Tuần ${week}`
            );

            summary.appendChild(
                el("span","pt-week-count","")
            );

            const track = el("div","pt-track");

            track.appendChild(
                el("div","pt-fill")
            );

            details.append(summary,track);

            for (const task of data.tasks.filter(
                t=>t.week===week
            )) {

                const label = el("label","pt-task");
                const input = el("input");

                input.type = "checkbox";
                input.dataset.pt24Id = task.id;

                const content = el("div");

                content.append(
                    el("div","pt-skill",task.skill),
                    el("div","pt-title",task.title)
                );

                if (task.objective) {

                    content.appendChild(
                        el(
                            "div",
                            "pt-objective",
                            task.objective
                        )
                    );
                }

                content.appendChild(
                    el("div","pt-status","")
                );

                label.append(input,content);
                details.appendChild(label);
            }

            root.appendChild(details);
        }

        root.addEventListener("change",onChange);

        return root;
    }

    function update(data) {

        const total = data.tasks.length;

        const completed = data.tasks.filter(
            t=>data.progress[t.id]===true
        ).length;

        const metrics = panel.querySelectorAll(
            ".pt-metric strong"
        );

        setText(metrics[0],`${completed}/${total}`);
        setText(metrics[1],total-completed);

        setText(
            metrics[2],
            (completed/total*100).toFixed(1)+"%"
        );

        for (const input of panel.querySelectorAll(
            "input[data-pt24-id]"
        )) {

            const checked =
                data.progress[input.dataset.pt24Id]===true;

            if (input.checked!==checked) {
                input.checked = checked;
            }

            input.disabled = false;

            const label = input.closest(".pt-task");

            if (
                label.dataset.completed!==String(checked)
            ) {
                label.dataset.completed = String(checked);
            }

            setText(
                label.querySelector(".pt-status"),
                checked
                    ?"Đã hoàn thành"
                    :"Chưa hoàn thành"
            );
        }

        for (const details of panel.querySelectorAll(
            "details"
        )) {

            const inputs = [
                ...details.querySelectorAll(
                    "input[data-pt24-id]"
                )
            ];

            const done = inputs.filter(
                n=>n.checked
            ).length;

            setText(
                details.querySelector(".pt-week-count"),
                `${done}/${inputs.length} hoàn thành`
            );

            const fill = details.querySelector(".pt-fill");

            const width =
                `${inputs.length
                    ?done/inputs.length*100
                    :0}%`;

            if (fill.style.width!==width) {
                fill.style.width = width;
            }
        }
    }

    function sync() {

        if (running || destroyed) return false;

        running = true;

        try {

            const data = collect();

            if (!data) {

                panel?.remove();

                hideLegacy(false);

                const S = W.EduPathUnifiedMajorSelectorV2;
                const selected = S?.selected?.();

                // Discard cached DOM when the owner or
                // selected plan is no longer verified.
                if (
                    !S?.studentId?.() ||
                    !selected ||
                    selected.major!=="IT" ||
                    (
                        contextKey &&
                        !contextKey.startsWith(
                            JSON.stringify([
                                S.studentId(),
                                selected.major,
                                selected.planId
                            ]).slice(0,-1)+","
                        )
                    )
                ) {
                    panel = null;
                    contextKey = "";
                    expanded.clear();
                    expanded.add(1);
                }

                return false;
            }

            if (!panel || contextKey!==data.key) {

                panel?.remove();

                if (
                    contextKey &&
                    contextKey!==data.key
                ) {
                    expanded.clear();
                    expanded.add(1);
                }

                contextKey = data.key;
                panel = build(data);
            }

            if (
                !panel.isConnected ||
                panel.parentElement!==
                    data.host.parentElement ||
                data.host.nextElementSibling!==panel
            ) {

                data.host.insertAdjacentElement(
                    "afterend",panel
                );

                mounts++;
            }

            update(data);

            hideLegacy(true);

            return true;

        } catch(error) {

            errors++;

            panel?.remove();

            hideLegacy(false);

            console.error(
                "[EduPath] Stable Progress failed",
                error
            );

            return false;

        } finally {

            running = false;
        }
    }

    function onChange(event) {

        const input = event.target;

        if (!input?.matches?.(
            "input[data-pt24-id]"
        )) return;

        const data = collect();

        const E = W.EduPathProgress;
        const C = W.EduPathProgressControllerV2;

        const id = input.dataset.pt24Id;

        if (
            !event.isTrusted ||
            !data ||
            !panel?.contains(input) ||
            data.key!==contextKey ||
            !data.tasks.some(t=>t.id===id)
        ) {

            errors++;
            sync();

            return;
        }

        const requested = input.checked;

        if (
            E.setCompleted(
                data.planId,id,requested
            )!==true ||
            E.isCompleted(
                data.planId,id
            )!==requested
        ) {

            errors++;
            sync();

            console.error(
                "FAIL - Progress save"
            );

            return;
        }

        updates++;

        C.apply();

        sync();

        console.log(
            "PASS - Stable progress saved",
            {activityId:id,completed:requested}
        );
    }

    function onProgress(event) {

        const data = collect();

        if (
            data &&
            event.detail?.planId===data.planId
        ) {

            events.push({
                activityId:event.detail.activityId,
                completed:event.detail.completed
            });

            if (events.length>100) events.shift();
        }

        queueMicrotask(sync);
    }

    W.addEventListener("hashchange",sync,true);
    W.addEventListener("pageshow",sync);

    W.addEventListener(
        "edupath:progress-updated",
        onProgress
    );

    const timer = setInterval(sync,400);

    W.EduPathProgressTasksV24 = {

        version:VERSION,
        preview:false,
        collect,
        sync,
        events,

        getStatus() {

            const data = collect();

            const legacy = D.getElementById(
                "epProgressDashboard"
            );

            return {
                version:VERSION,
                preview:false,
                mounted:!!panel?.isConnected,
                major:data?.major || null,
                planId:data?.planId || null,
                ownerValid:!!data?.owner,
                total:data?.tasks.length || 0,
                completed:data
                    ?data.tasks.filter(
                        t=>data.progress[t.id]===true
                    ).length
                    :0,
                renderedTasks:panel?.isConnected
                    ?panel.querySelectorAll(
                        "input[data-pt24-id]"
                    ).length
                    :0,
                independentPanel:Boolean(
                    panel?.isConnected &&
                    data &&
                    panel.parentElement===
                        data.host.parentElement
                ),
                legacyHidden:!!legacy &&
                    getComputedStyle(legacy).display==="none",
                mounts,
                updates,
                errors
            };
        },

        destroy() {

            destroyed = true;

            clearInterval(timer);

            W.removeEventListener(
                "hashchange",sync,true
            );

            W.removeEventListener(
                "pageshow",sync
            );

            W.removeEventListener(
                "edupath:progress-updated",
                onProgress
            );

            panel?.remove();

            hideLegacy(false);

            delete W.EduPathProgressTasksV24;
        }
    };

    sync();

})();

/* EP_PROGRESS_GUARD_BEGIN */

(() => {
    "use strict";

    const W = window;
    const D = document;

    const VERSION = "24.07.E.FIX4";
    const ATTR = "data-ep-progress-guard-v24";

    W.EduPathProgressGuardV24?.destroy?.();

    let active = false;
    let checks = 0;
    let destroyed = false;
    let context = null;

    function sync() {

        if (destroyed) return false;

        checks++;

        const P = W.EduPathProgressTasksV24;
        const C = W.EduPathProgressControllerV2;
        const S = W.EduPathUnifiedMajorSelectorV2;

        const owner = S?.studentId?.();
        const selected = C?.selected?.();

        const host = D.getElementById(
            "epUnifiedLegacyProgressV2"
        );

        const panel = D.getElementById(
            "epProgressTasksV24"
        );

        const validSelection = Boolean(
            location.hash === "#progress" &&
            P?.version === "24.07.D.FIX8" &&
            P.preview === false &&
            owner &&
            selected?.type === "LEGACY" &&
            selected.major === "IT" &&
            selected.planId
        );

        if (
            !validSelection ||
            (
                context &&
                (
                    context.owner !== owner ||
                    context.planId !== selected.planId ||
                    context.major !== selected.major
                )
            )
        ) {
            context = null;
        }

        if (validSelection && !context) {

            const data = P.collect?.();

            if (
                data &&
                data.owner === owner &&
                data.major === selected.major &&
                data.planId === selected.planId &&
                P.getStatus().independentPanel
            ) {

                context = {
                    owner,
                    major:data.major,
                    planId:data.planId,
                    panel
                };
            }
        }

        active = Boolean(
            validSelection &&
            context &&
            context.owner === owner &&
            context.planId === selected.planId &&
            context.panel === panel &&
            host?.dataset.major === context.major &&
            host?.dataset.planId === context.planId &&
            panel?.dataset.major === context.major &&
            panel?.dataset.planId === context.planId &&
            panel.parentElement === host.parentElement &&
            host.getClientRects().length &&
            panel.getClientRects().length
        );

        const root = D.documentElement;

        if (active) {

            if (root.getAttribute(ATTR)!=="true") {
                root.setAttribute(ATTR,"true");
            }

        } else {

            root.removeAttribute(ATTR);

            if (!panel || context?.panel !== panel) {
                context = null;
            }
        }

        return active;
    }

    const timer = setInterval(sync,100);

    W.addEventListener("hashchange",sync,true);
    W.addEventListener("pageshow",sync);

    W.addEventListener(
        "edupath:progress-updated",
        sync
    );

    W.EduPathProgressGuardV24 = {

        version:VERSION,
        preview:false,
        sync,

        getStatus() {

            const legacy = D.getElementById(
                "epProgressDashboard"
            );

            const P = W.EduPathProgressTasksV24;
            const S = W.EduPathUnifiedMajorSelectorV2;

            return {
                version:VERSION,
                preview:false,
                active,
                ownerValid:Boolean(
                    context &&
                    S?.studentId?.()===context.owner
                ),
                legacyHidden:!!legacy &&
                    getComputedStyle(legacy).display==="none",
                legacyHeight:
                    legacy?.getBoundingClientRect().height,
                completed:P?.getStatus?.()?.completed,
                checks
            };
        },

        destroy() {

            destroyed = true;

            clearInterval(timer);

            W.removeEventListener(
                "hashchange",sync,true
            );

            W.removeEventListener("pageshow",sync);

            W.removeEventListener(
                "edupath:progress-updated",
                sync
            );

            D.documentElement.removeAttribute(ATTR);

            context = null;

            delete W.EduPathProgressGuardV24;
        }
    };

    sync();

})();

/* EP_PROGRESS_GUARD_END */
