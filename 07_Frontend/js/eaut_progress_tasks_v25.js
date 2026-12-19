(function () {
    "use strict";

    const VERSION = "25.02.H.6.C";

    const I = window.EduPathAccountIsolationV25;
    const S = window.EduPathRoadmapStoreV25;
    const C = window.EduPathProgressContractV25;
    const P = window.EduPathProgressStoreV25;
    const A = window.EduPathProgressAnalyticsV25;
    const W = window.EduPathProgressWriterV25;

    if (![I,S,C,P,A,W].every(Boolean)) {
        throw new Error("Progress UI dependencies missing");
    }

    let root = null;
    let signature = null;
    let summary = null;
    let scheduled = false;
    let destroyed = false;

    const controls = new Map();
    const weeks = new Map();

    const stats = {
        MountCount:0,
        UnmountCount:0,
        RefreshCount:0,
        SuccessfulChanges:0,
        Errors:0
    };

    function el(tag,cls,text) {
        const node = document.createElement(tag);

        if (cls) node.className = cls;

        if (text !== undefined) {
            node.textContent = text;
        }

        return node;
    }

    function setText(node,text) {
        text = String(text);

        if (node.textContent !== text) {
            node.textContent = text;
        }
    }

    function visible(node) {
        if (!node?.isConnected ||
            !node.getClientRects().length) {
            return false;
        }

        for (let n=node;n;n=n.parentElement) {

            if (n.tagName === "DETAILS" && !n.open) {

                const head = [...n.children].find(
                    x => x.tagName === "SUMMARY"
                );

                if (!head?.contains(node)) {
                    return false;
                }
            }

            const style = getComputedStyle(n);

            if (
                n.hidden ||
                style.display === "none" ||
                style.visibility === "hidden" ||
                style.visibility === "collapse"
            ) {
                return false;
            }
        }

        return true;
    }

    function findAnchor() {
        return [
            document.getElementById(
                "epUnifiedLegacyProgressV2"
            ),
            document.getElementById(
                "epProgressTasksV24"
            ),
            document.getElementById(
                "epProgressDashboard"
            )
        ].find(visible) || null;
    }

    function getScope() {

        if (location.hash !== "#progress") {
            return null;
        }

        const context = I.currentContext();

        if (!I.validContext(context)) {
            return null;
        }

        const record = S.load();

        if (!record ||
            !I.ownsRecord(context,record)) {
            return null;
        }

        const anchor = findAnchor();

        if (!anchor || !anchor.parentElement) {
            return null;
        }

        const tasks = C.getTasks(context,record);

        return {
            context,
            record,
            tasks,
            anchor,
            signature:JSON.stringify([
                context.studentId,
                context.majorId,
                record.planId,
                record.savedAt
            ])
        };
    }

    function unmount() {

        for (const item of controls.values()) {
            if (item.dispose) item.dispose();
        }

        controls.clear();
        weeks.clear();

        if (root) {
            root.remove();
            stats.UnmountCount++;
        }

        root = null;
        summary = null;
        signature = null;
    }

    function metric(label) {

        const box = el("div","ep25p-metric");

        const caption = el("small","",label);
        const value = el("strong","","0");

        box.append(caption,value);

        return {box,value};
    }

    function createSummary() {

        const container = el(
            "section","ep25p-summary"
        );

        const grid = el("div","ep25p-grid");

        const tasks = metric(
            "Nhi\u1ec7m v\u1ee5 ho\u00e0n th\u00e0nh"
        );

        const percent = metric(
            "Ti\u1ebfn \u0111\u1ed9 t\u1ed5ng th\u1ec3"
        );

        const hours = metric(
            "Gi\u1edd theo k\u1ebf ho\u1ea1ch"
        );

        const completedWeeks = metric(
            "Tu\u1ea7n ho\u00e0n th\u00e0nh"
        );

        grid.append(
            tasks.box,
            percent.box,
            hours.box,
            completedWeeks.box
        );

        const track = el("div","ep25p-track");

        track.setAttribute("role","progressbar");
        track.setAttribute("aria-label","Learning progress");
        track.setAttribute("aria-valuemin","0");
        track.setAttribute("aria-valuemax","100");

        const fill = el("div","ep25p-fill");

        track.appendChild(fill);

        const next = el("p","ep25p-next");

        const message = el(
            "p","ep25p-message",
            "Ti\u1ebfn \u0111\u1ed9 \u0111\u01b0\u1ee3c l\u01b0u theo l\u1ed9 tr\u00ecnh."
        );

        message.setAttribute("role","status");
        message.setAttribute("aria-live","polite");

        container.append(
            grid,track,next,message
        );

        root.appendChild(container);

        return {
            tasks,percent,hours,
            completedWeeks,track,fill,
            next,message
        };
    }

    function createTask(task) {

        const row = el("label","ep25p-task");

        const checkbox = el(
            "input","ep25p-checkbox"
        );

        checkbox.type = "checkbox";
        checkbox.dataset.taskUid = task.task_uid;

        checkbox.setAttribute(
            "aria-label",
            String(task.title || task.task_uid)
        );

        const content = el(
            "div","ep25p-task-content"
        );

        const title = el(
            "strong","",task.title
        );

        const meta = el(
            "small","",
            (task.skill_name || task.skill_id || "") +
            " | " + task.hours + "h"
        );

        const state = el(
            "span","ep25p-state"
        );

        content.append(title,meta);
        row.append(checkbox,content,state);

        controls.set(task.task_uid,{
            row,
            checkbox,
            state,
            dispose:null
        });

        return row;
    }

    function mount(scope) {

        root = el("section","ep25p-root");

        root.id = "epProgressTasksV25";

        root.dataset.major =
            scope.context.majorId;

        root.dataset.planId =
            scope.record.planId;

        const heading = el(
            "h2","",
            "Ti\u1ebfn \u0111\u1ed9 h\u1ecdc t\u1eadp c\u00e1 nh\u00e2n"
        );

        const subtitle = el(
            "p","ep25p-subtitle",
            scope.context.majorId + " | " +
            scope.record.roadmap.duration_weeks +
            " tu\u1ea7n"
        );

        root.append(heading,subtitle);

        summary = createSummary();

        scope.record.roadmap.weeks.forEach(
            (week,index) => {

                const number = index+1;

                const group = el(
                    "details","ep25p-week"
                );

                group.open = true;

                const head = el(
                    "summary","ep25p-week-head"
                );

                const name = el(
                    "strong","",
                    "Tu\u1ea7n " + number
                );

                const count = el(
                    "span","ep25p-week-count"
                );

                head.append(name,count);

                group.appendChild(head);

                for (const task of week.tasks) {
                    group.appendChild(
                        createTask(task)
                    );
                }

                weeks.set(number,{group,count});

                root.appendChild(group);
            }
        );

        scope.anchor.parentElement.insertBefore(
            root,scope.anchor
        );

        signature = scope.signature;

        stats.MountCount++;
    }

    function syncBindings() {

        for (const [uid,item] of controls) {

            const shown = visible(item.checkbox);

            if (!shown && item.dispose) {

                item.dispose();
                item.dispose = null;

            } else if (shown && !item.dispose) {

                item.dispose = W.bindCheckbox(
                    item.checkbox,
                    uid,
                    result => {

                        if (!root ||
                            !root.contains(item.checkbox)) {
                            return;
                        }

                        if (result.success) {

                            if (result.changed) {
                                stats.SuccessfulChanges++;
                            }

                            setText(
                                summary.message,
                                "\u0110\u00e3 c\u1eadp nh\u1eadt ti\u1ebfn \u0111\u1ed9."
                            );

                        } else {

                            stats.Errors++;

                            setText(
                                summary.message,
                                "Kh\u00f4ng th\u1ec3 l\u01b0u. Vui l\u00f2ng th\u1eed l\u1ea1i."
                            );

                            console.error(
                                "Progress task write failed",
                                result.error
                            );
                        }

                        schedule();
                    }
                );
            }
        }
    }

    function refresh(scope) {

        const progress = P.getProgress();

        C.validateProgress(
            scope.context,
            scope.record,
            progress
        );

        const analytics = A.analyze(
            scope.context,
            scope.record,
            progress
        );

        const total = analytics.Overall;

        const completed = new Set(
            progress.completedTasks.map(
                t => t.taskUid
            )
        );

        const percent = Math.round(
            total.TaskPercent
        );

        setText(
            summary.tasks.value,
            total.CompletedTasks + "/" +
            total.TotalTasks
        );

        setText(
            summary.percent.value,
            percent+"%"
        );

        setText(
            summary.hours.value,
            total.CompletedHours + "/" +
            total.TotalHours + "h"
        );

        setText(
            summary.completedWeeks.value,
            analytics.CompletedWeeks + "/" +
            analytics.DurationWeeks
        );

        const width = percent+"%";

        if (summary.fill.style.width !== width) {
            summary.fill.style.width = width;
        }

        if (
            summary.track.getAttribute(
                "aria-valuenow"
            ) !== String(percent)
        ) {
            summary.track.setAttribute(
                "aria-valuenow",
                String(percent)
            );
        }

        setText(
            summary.next,
            analytics.NextTask
                ? "Ti\u1ebfp theo: " +
                  analytics.NextTask.Title
                : "\u0110\u00e3 ho\u00e0n th\u00e0nh l\u1ed9 tr\u00ecnh."
        );

        for (const [uid,item] of controls) {

            const done = completed.has(uid);

            if (item.dispose &&
                !item.checkbox.disabled) {

                W.refresh(item.checkbox);

            } else if (!item.dispose) {

                item.checkbox.checked = done;
            }

            item.row.classList.toggle(
                "ep25p-done",done
            );

            setText(
                item.state,
                done
                    ? "\u0110\u00e3 xong"
                    : "Ch\u01b0a xong"
            );
        }

        for (const week of analytics.Weekly) {

            const item = weeks.get(week.Week);

            if (item) {

                setText(
                    item.count,
                    week.CompletedTasks + "/" +
                    week.TotalTasks
                );
            }
        }

        stats.RefreshCount++;
    }

    function sync() {

        if (destroyed) return false;

        try {

            const scope = getScope();

            if (!scope) {
                unmount();
                return false;
            }

            if (
                !root?.isConnected ||
                signature !== scope.signature ||
                root.parentElement !==
                    scope.anchor.parentElement
            ) {
                unmount();
                mount(scope);
            }

            syncBindings();
            refresh(scope);

            return true;

        } catch (error) {

            stats.Errors++;
            unmount();

            console.error(
                "Progress UI V25:",error
            );

            return false;
        }
    }

    function schedule() {

        if (scheduled || destroyed) return;

        scheduled = true;

        requestAnimationFrame(() => {
            scheduled = false;
            sync();
        });
    }

    const events = [
        "hashchange",
        "storage",
        "edupath:profile-updated",
        "edupath:v25:roadmap-generated",
        "edupath:v25:progress-updated"
    ];

    for (const event of events) {
        window.addEventListener(event,schedule);
    }

    const observer = new MutationObserver(
        schedule
    );

    observer.observe(document.body,{
        childList:true,
        subtree:true,
        attributes:true,
        attributeFilter:["open","hidden"]
    });

    const timer = setInterval(schedule,500);

    function getStatus() {

        return {
            Version:VERSION,
            Ready:!destroyed,
            Route:location.hash,
            Mounted:!!root?.isConnected,

            TotalControls:controls.size,

            BoundControls:[
                ...controls.values()
            ].filter(x => !!x.dispose).length,

            SupportedMajors:
                C.getStatus().SupportedMajors,

            SavedRoadmapOnly:true,
            SharedWriter:true,
            WeeklyAnalytics:true,
            AutoSave:false,
            LegacyModified:false,

            ...stats
        };
    }

    function destroy() {

        destroyed = true;

        clearInterval(timer);
        observer.disconnect();

        for (const event of events) {
            window.removeEventListener(
                event,schedule
            );
        }

        unmount();
    }

    window.EduPathProgressTasksV25 =
        Object.freeze({
            version:VERSION,
            sync,
            getStatus,
            destroy
        });

    schedule();

})();