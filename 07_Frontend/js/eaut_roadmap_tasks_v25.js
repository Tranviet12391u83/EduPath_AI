(function () {
    "use strict";

    const VERSION = "25.02.H.6.B";

    const I = window.EduPathAccountIsolationV25;
    const S = window.EduPathRoadmapStoreV25;
    const C = window.EduPathProgressContractV25;
    const P = window.EduPathProgressStoreV25;
    const W = window.EduPathProgressWriterV25;

    if (![I,S,C,P,W].every(Boolean)) {
        throw new Error("Roadmap Task UI dependencies missing");
    }

    const bindings = new Map();

    let host = null;
    let summary = null;
    let signature = null;
    let scheduled = false;
    let destroyed = false;

    const stats = {
        Mounted:0,
        Unmounted:0,
        Refreshes:0,
        SuccessfulChanges:0,
        Errors:0
    };

    function element(tag,className,text) {

        const node = document.createElement(tag);

        if (className) {
            node.className = className;
        }

        if (text !== undefined) {
            node.textContent = text;
        }

        return node;
    }

    function visible(node) {

        if (!node?.isConnected) {
            return false;
        }

        if (!node.getClientRects().length) {
            return false;
        }

        for (let n=node;n;n=n.parentElement) {

            const style = getComputedStyle(n);

            if (
                n.hidden ||
                style.display === "none" ||
                style.visibility === "hidden"
            ) {
                return false;
            }
        }

        return true;
    }

    function getScope() {

        if (location.hash !== "#roadmap") {
            return null;
        }

        const context = I.currentContext();

        if (!I.validContext(context)) {
            return null;
        }

        const record = S.load();

        if (!record || !I.ownsRecord(context,record)) {
            return null;
        }

        const panel = document.getElementById(
            "epRoadmapRendererV25"
        );

        if (!visible(panel)) {
            return null;
        }

        // Never attach controls to an unsaved preview.

        if (
            panel.dataset.major !== context.majorId ||
            panel.dataset.fingerprint !== record.planId
        ) {
            return null;
        }

        const tasks = C.getTasks(context,record);

        return {
            context,
            record,
            panel,
            tasks,
            signature:JSON.stringify([
                context.studentId,
                context.majorId,
                record.planId,
                record.savedAt
            ])
        };
    }

    function removeBinding(node) {

        const item = bindings.get(node);

        if (!item) {
            return;
        }

        item.dispose();
        item.wrapper.remove();

        bindings.delete(node);
    }

    function unmount() {

        for (const node of [...bindings.keys()]) {
            removeBinding(node);
        }

        if (summary) {
            summary.root.remove();
        }

        if (host) {
            stats.Unmounted++;
        }

        summary = null;
        signature = null;
        host = null;
    }

    function createSummary(panel) {

        const root = element(
            "section",
            "ep25-progress-summary"
        );

        root.id = "epRoadmapTaskSummaryV25";

        const title = element(
            "h3",
            "",
            "Ti\u1ebfn \u0111\u1ed9 th\u1ef1c hi\u1ec7n"
        );

        const count = element(
            "strong",
            "ep25-progress-count",
            "0/0"
        );

        const percent = element(
            "span",
            "ep25-progress-percent",
            "0%"
        );

        const header = element(
            "div",
            "ep25-progress-header"
        );

        header.append(count,percent);

        const bar = element(
            "div",
            "ep25-progress-track"
        );

        bar.setAttribute("role","progressbar");
        bar.setAttribute("aria-label","Learning progress");
        bar.setAttribute("aria-valuemin","0");
        bar.setAttribute("aria-valuemax","100");

        const fill = element(
            "div",
            "ep25-progress-fill"
        );

        bar.appendChild(fill);

        const hours = element(
            "div",
            "ep25-progress-hours"
        );

        const notice = element(
            "div",
            "ep25-progress-notice",
            "Ti\u1ebfn \u0111\u1ed9 \u0111\u01b0\u1ee3c l\u01b0u theo l\u1ed9 tr\u00ecnh."
        );

        notice.setAttribute("role","status");
        notice.setAttribute("aria-live","polite");

        root.append(
            title,header,bar,hours,notice
        );

        panel.prepend(root);

        return {
            root,count,percent,bar,fill,hours,notice
        };
    }

    function refresh(scope) {

        if (!summary) {
            return;
        }

        const progress = P.getProgress();

        C.validateProgress(
            scope.context,
            scope.record,
            progress
        );

        const totals = C.calculate(
            scope.context,
            scope.record,
            progress
        );

        const completed = new Set(
            progress.completedTasks.map(
                item => item.taskUid
            )
        );

        const percent = Math.round(
            totals.TaskPercent
        );

        const countText =
            totals.CompletedTasks + "/" +
            totals.TotalTasks +
            " nhi\u1ec7m v\u1ee5";

        if (summary.count.textContent !== countText) {
            summary.count.textContent = countText;
        }

        if (summary.percent.textContent !== percent+"%") {
            summary.percent.textContent = percent+"%";
        }

        summary.fill.style.width = percent+"%";

        summary.bar.setAttribute(
            "aria-valuenow",
            String(percent)
        );

        const hoursText =
            totals.CompletedHours + "/" +
            totals.TotalHours +
            " gi\u1edd theo k\u1ebf ho\u1ea1ch";

        if (summary.hours.textContent !== hoursText) {
            summary.hours.textContent = hoursText;
        }

        for (const [node,item] of bindings) {

            if (item.control.disabled) {
                continue;
            }

            const done = completed.has(item.uid);

            W.refresh(item.control);

            item.wrapper.classList.toggle(
                "ep25-task-done",
                done
            );

            const label = done
                ? "\u0110\u00e3 ho\u00e0n th\u00e0nh"
                : "Ch\u01b0a ho\u00e0n th\u00e0nh";

            if (item.label.textContent !== label) {
                item.label.textContent = label;
            }
        }

        stats.Refreshes++;
    }

    function bindTask(node,uid) {

        const wrapper = element(
            "label",
            "ep25-task-completion"
        );

        const control = element(
            "input",
            "ep25-task-checkbox"
        );

        control.type = "checkbox";
        control.dataset.ep25TaskUid = uid;

        control.setAttribute(
            "aria-label",
            "Ho\u00e0n th\u00e0nh nhi\u1ec7m v\u1ee5"
        );

        const label = element(
            "span",
            "ep25-task-state",
            "Ch\u01b0a ho\u00e0n th\u00e0nh"
        );

        wrapper.append(control,label);

        node.appendChild(wrapper);

        try {

            const dispose = W.bindCheckbox(
                control,
                uid,
                result => {

                    if (result.success) {

                        if (result.changed) {
                            stats.SuccessfulChanges++;
                        }

                        if (summary) {
                            summary.notice.textContent =
                                "\u0110\u00e3 c\u1eadp nh\u1eadt ti\u1ebfn \u0111\u1ed9.";
                        }

                    } else {

                        stats.Errors++;

                        if (summary) {
                            summary.notice.textContent =
                                "Kh\u00f4ng th\u1ec3 l\u01b0u. Vui l\u00f2ng th\u1eed l\u1ea1i.";
                        }

                        console.error(
                            "Roadmap task update failed",
                            result.error
                        );
                    }

                    schedule();
                }
            );

            bindings.set(node,{
                uid,
                wrapper,
                control,
                label,
                dispose
            });

        } catch (error) {

            wrapper.remove();
            throw error;
        }
    }

    function sync() {

        if (destroyed) {
            return false;
        }

        try {

            const scope = getScope();

            if (!scope) {
                unmount();
                return false;
            }

            if (
                host !== scope.panel ||
                signature !== scope.signature ||
                !summary?.root.isConnected
            ) {

                unmount();

                host = scope.panel;
                signature = scope.signature;

                summary = createSummary(host);

                stats.Mounted++;
            }

            const allowed = new Set(
                scope.tasks.map(t => t.task_uid)
            );

            const nodes = [
                ...host.querySelectorAll(
                    ".ep25-task[data-task-uid]"
                )
            ];

            const counts = new Map();

            for (const node of nodes) {

                const uid = node.dataset.taskUid;

                counts.set(
                    uid,
                    (counts.get(uid) || 0)+1
                );
            }

            for (const [node,item] of bindings) {

                if (
                    !host.contains(node) ||
                    !item.wrapper.isConnected ||
                    node.dataset.taskUid !== item.uid ||
                    !allowed.has(item.uid) ||
                    counts.get(item.uid) !== 1 ||
                    !visible(node)
                ) {
                    removeBinding(node);
                }
            }

            for (const node of nodes) {

                const uid = node.dataset.taskUid;

                if (
                    !bindings.has(node) &&
                    allowed.has(uid) &&
                    counts.get(uid) === 1 &&
                    visible(node)
                ) {
                    bindTask(node,uid);
                }
            }

            refresh(scope);

            return true;

        } catch (error) {

            stats.Errors++;

            unmount();

            console.error(
                "Roadmap Task UI:",
                error
            );

            return false;
        }
    }

    function schedule() {

        if (scheduled || destroyed) {
            return;
        }

        scheduled = true;

        requestAnimationFrame(() => {
            scheduled = false;
            sync();
        });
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

    const events = [
        "hashchange",
        "storage",
        "edupath:profile-updated",
        "edupath:v25:roadmap-generated",
        "edupath:v25:roadmap-saved", // EP_PERSONAL_FIX01C1
        "edupath:v25:progress-updated"
    ];

    for (const event of events) {
        window.addEventListener(event,schedule);
    }

    const timer = setInterval(schedule,500);

    function getStatus() {

        return {
            Version:VERSION,
            Ready:!destroyed,
            Route:location.hash,
            Mounted:!!host,
            BoundTasks:bindings.size,
            SupportedMajors:
                C.getStatus().SupportedMajors,

            SavedRoadmapOnly:true,
            TrustedWriterIntegrated:true,
            AutoSave:false,
            LegacyModified:false,

            ...stats,
            Mounted:!!host
        };
    }

    function destroy() {

        destroyed = true;

        observer.disconnect();
        clearInterval(timer);

        for (const event of events) {
            window.removeEventListener(
                event,schedule
            );
        }

        unmount();
    }

    window.EduPathRoadmapTasksV25 =
        Object.freeze({
            version:VERSION,
            sync,
            getStatus,
            destroy
        });

    schedule();

})();