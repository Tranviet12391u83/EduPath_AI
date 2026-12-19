(() => {
    "use strict";

    const W = window;
    const D = document;

    if (W.EduPathLearningTimelineV24) return;

    const rootId = "epLegacyRoadmapRendererV1";

    const active = () =>
        /^#\/?roadmap(?:[/?]|$)/i.test(location.hash);

    const root = () => D.getElementById(rootId);

    const boxes = node => [
        ...node.querySelectorAll(
            'input[type="checkbox"][data-activity-id]'
        )
    ];

    function collect() {
        const r = root();

        if (!r) return null;

        const weeks = [...r.children]
            .filter(n =>
                n.tagName === "DETAILS" &&
                boxes(n).length > 0
            )
            .map(node => {
                const summary = node.querySelector(
                    ":scope > summary"
                );

                const match = summary?.textContent.match(
                    /Tuần\s*(\d+)/i
                );

                const tasks = boxes(node);

                return {
                    week: Number(match?.[1]),
                    total: tasks.length,
                    completed: tasks.filter(
                        n => n.checked
                    ).length,
                    node,
                    summary,
                    tasks
                };
            });

        if (!weeks.length ||
            weeks.some(w =>
                !Number.isInteger(w.week) ||
                w.week < 1 ||
                !w.summary
            )
        ) return null;

        const ids = weeks.flatMap(w =>
            w.tasks.map(n => n.dataset.activityId)
        );

        const total = weeks.reduce(
            (s,w) => s+w.total,0
        );

        const completed = weeks.reduce(
            (s,w) => s+w.completed,0
        );

        if (
            ids.some(id => !id) ||
            new Set(ids).size !== ids.length ||
            new Set(weeks.map(w => w.week)).size
                !== weeks.length ||
            total !== Number(r.dataset.total) ||
            weeks.length !== Number(r.dataset.weeks)
        ) return null;

        weeks.sort((a,b) => a.week-b.week);

        const current = weeks.find(
            w => w.completed < w.total
        )?.week ?? null;

        return {
            major:r.dataset.major,
            total,
            completed,
            remaining:total-completed,
            current,
            weeks
        };
    }

    const touched = new Set();

    let lastRoot = null;
    let lastPlan = null;
    let signature = null;
    let renderCount = 0;
    let debounce = null;

    function navigate(week) {
        const data = collect();

        const item = data?.weeks.find(
            w => w.week === Number(week)
        );

        if (!item || !active()) return false;

        item.node.open = true;

        item.node.scrollIntoView({
            behavior:"smooth",
            block:"start"
        });

        return true;
    }

    function cleanup(r) {
        if (!r) return;

        r.querySelectorAll(
            ".tl-navigation,.tl-status,.tl-progress"
        ).forEach(n => n.remove());

        r.classList.remove("ep24-timeline");

        for (const node of touched) {
            if (!node.isConnected || r.contains(node)) {
                node.classList.remove(
                    "tl-week","tl-task"
                );

                delete node.dataset.tlState;
                delete node.dataset.tlDone;

                touched.delete(node);
            }
        }
    }

    function refresh() {
        if (!active()) return;

        const r = root();
        const data = collect();

        if (lastRoot && lastRoot !== r) {
            cleanup(lastRoot);
            signature = null;
        }

        if (!r || !data) {
            cleanup(r);
            signature = null;
            return;
        }

        for (const node of touched) {
            if (!node.isConnected) {
                touched.delete(node);
            }
        }

        const plan = JSON.stringify([
            r.dataset.studentId,
            r.dataset.major,
            r.dataset.planId
        ]);

        const newPlan =
            r !== lastRoot || plan !== lastPlan;

        const nextSignature = JSON.stringify(
            data.weeks.map(w => [
                w.week,
                w.tasks.map(n => [
                    n.dataset.activityId,
                    n.checked
                ])
            ])
        );

        let nav = r.querySelector(
            ":scope > .tl-navigation"
        );

        const decorationsReady =
            !!nav && data.weeks.every(w =>
                w.node.classList.contains("tl-week") &&
                w.summary.querySelector(".tl-status") &&
                w.summary.querySelector(".tl-progress") &&
                w.tasks.every(n =>
                    n.closest("li[data-activity-id]")
                        ?.classList.contains("tl-task")
                )
            );

        if (
            !newPlan &&
            decorationsReady &&
            signature === nextSignature
        ) return;

        lastRoot = r;
        lastPlan = plan;
        signature = nextSignature;
        renderCount++;

        r.classList.add("ep24-timeline");

        if (!nav) {
            nav = D.createElement("div");
            nav.className = "tl-navigation";
            data.weeks[0].node.before(nav);
        }

        nav.innerHTML = `
            <div class="tl-title">
                Lộ trình theo tuần
            </div>

            <div class="tl-subtitle">
                ${data.weeks.length} tuần ·
                ${data.total} nhiệm vụ ·
                ${data.completed} đã hoàn thành
            </div>

            <div class="tl-grid"></div>

            <div class="tl-legend">
                <span>✓ Hoàn thành</span>
                <span>◷ Tuần tiếp theo</span>
                <span>○ Chưa hoàn thành</span>
            </div>
        `;

        const grid = nav.querySelector(".tl-grid");

        for (const week of data.weeks) {
            const done =
                week.completed === week.total;

            const state = done
                ? "done"
                : week.week === data.current
                    ? "current"
                    : "pending";

            const label = done
                ? "Hoàn thành"
                : state === "current"
                    ? "Tuần tiếp theo"
                    : week.completed > 0
                        ? "Đang thực hiện"
                        : "Chưa bắt đầu";

            const symbol = done
                ? "✓"
                : state === "current" ? "◷" : "○";

            const button = D.createElement("button");

            button.type = "button";
            button.className = "tl-week-button";
            button.dataset.state = state;
            button.dataset.week = String(week.week);

            button.setAttribute(
                "aria-label",
                `Mở tuần ${week.week}, ${label}`
            );

            button.innerHTML = `
                <strong>Tuần ${week.week}</strong>
                <span style="font-size:20px">
                    ${symbol}
                </span>
                <span class="tl-count">
                    ${week.completed}/${week.total}
                </span>
            `;

            button.addEventListener(
                "click",
                () => navigate(week.week)
            );

            grid.appendChild(button);

            week.node.classList.add("tl-week");
            week.node.dataset.tlState = state;

            touched.add(week.node);

            week.summary.querySelectorAll(
                ".tl-status,.tl-progress"
            ).forEach(n => n.remove());

            const status = D.createElement("span");
            status.className = "tl-status";

            status.textContent =
                `${label} · ${week.completed}/${week.total}`;

            week.summary.appendChild(status);

            const progress = D.createElement("span");
            progress.className = "tl-progress";

            progress.setAttribute(
                "role","progressbar"
            );

            progress.setAttribute(
                "aria-label",`Tiến độ tuần ${week.week}`
            );

            progress.setAttribute(
                "aria-valuemin","0"
            );

            progress.setAttribute(
                "aria-valuemax",String(week.total)
            );

            progress.setAttribute(
                "aria-valuenow",String(week.completed)
            );

            const fill = D.createElement("span");
            fill.className = "tl-fill";

            fill.style.width =
                `${week.completed/week.total*100}%`;

            progress.appendChild(fill);
            week.summary.appendChild(progress);

            for (const checkbox of week.tasks) {
                const task = checkbox.closest(
                    "li[data-activity-id]"
                );

                if (!task) continue;

                task.classList.add("tl-task");

                task.dataset.tlDone =
                    String(checkbox.checked);

                touched.add(task);
            }
        }

        if (newPlan && data.current !== null) {
            const current = data.weeks.find(
                w => w.week === data.current
            );

            if (current) current.node.open = true;
        }
    }

    function schedule() {
        clearTimeout(debounce);
        debounce = setTimeout(refresh,350);
    }

    function onChange(event) {
        if (root()?.contains(event.target)) {
            schedule();
        }
    }

    D.addEventListener("change",onChange);

    D.addEventListener(
        "edupath:progress-updated",schedule
    );

    D.addEventListener(
        "edupath:mm-roadmap-saved",schedule
    );

    W.addEventListener("hashchange",schedule);
    W.addEventListener("pageshow",schedule);

    const timer = setInterval(refresh,1000);

    W.EduPathLearningTimelineV24 = {
        version:"24.03.C",
        preview:false,
        collect,
        navigate,
        refresh,
        getRenderCount:() => renderCount,

        destroy() {
            clearInterval(timer);
            clearTimeout(debounce);

            D.removeEventListener("change",onChange);

            D.removeEventListener(
                "edupath:progress-updated",schedule
            );

            D.removeEventListener(
                "edupath:mm-roadmap-saved",schedule
            );

            W.removeEventListener(
                "hashchange",schedule
            );

            W.removeEventListener(
                "pageshow",schedule
            );

            cleanup(lastRoot);
            cleanup(root());

            touched.clear();

            delete W.EduPathLearningTimelineV24;
        }
    };

    refresh();

    console.log(
        "PASS - Learning Timeline V24.03.C loaded"
    );
})();