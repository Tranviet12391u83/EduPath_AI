(function () {
    "use strict";

    const VERSION = "25.02.H.5.A2";

    const I = window.EduPathAccountIsolationV25;
    const R = window.EduPathRoadmapRendererV25;

    if (!I || !R) {
        throw new Error("Progress dependencies missing");
    }

    const clone = value => structuredClone(value);

    const validTime = value =>
        typeof value === "string" &&
        Number.isFinite(Date.parse(value));

    function requireRoadmap(ctx, record) {
        if (!I.validContext(ctx)) {
            throw new Error("Invalid student context");
        }

        if (!I.ownsRecord(ctx, record)) {
            throw new Error("Invalid roadmap ownership");
        }

        if (
            record.roadmap?.major_id !== ctx.majorId ||
            record.roadmap?.roadmap_fingerprint !== record.planId
        ) {
            throw new Error("Invalid roadmap identity");
        }

        R.validatePlan(record.roadmap);

        const tasks = record.roadmap.weeks.flatMap(
            week => week.tasks
        );

        const map = new Map();

        for (const task of tasks) {
            if (
                typeof task.task_uid !== "string" ||
                !task.task_uid ||
                map.has(task.task_uid) ||
                !Number.isFinite(task.hours) ||
                task.hours <= 0
            ) {
                throw new Error("Invalid roadmap task");
            }

            map.set(task.task_uid, task);
        }

        if (tasks.length !== record.roadmap.total_tasks) {
            throw new Error("Invalid task count");
        }

        return {tasks, map};
    }

    function makeKey(ctx, planId) {
        return I.makeKey("progress", ctx, planId);
    }

    function createProgress(ctx, record) {
        requireRoadmap(ctx, record);

        const now = new Date().toISOString();

        return {
            version: 25,
            schemaVersion: 1,
            studentId: ctx.studentId,
            majorId: ctx.majorId,
            planId: record.planId,
            fingerprint: record.fingerprint,
            createdAt: now,
            updatedAt: now,
            completedTasks: []
        };
    }

    function validateProgress(ctx, record, progress) {
        const {map} = requireRoadmap(ctx, record);

        if (
            !progress ||
            typeof progress !== "object" ||
            Array.isArray(progress)
        ) {
            throw new Error("Invalid progress object");
        }

        if (
            progress.version !== 25 ||
            progress.schemaVersion !== 1
        ) {
            throw new Error("Invalid progress schema");
        }

        if (
            progress.studentId !== ctx.studentId ||
            progress.majorId !== ctx.majorId
        ) {
            throw new Error("Invalid progress owner");
        }

        if (
            progress.planId !== record.planId ||
            progress.fingerprint !== record.fingerprint
        ) {
            throw new Error("Invalid progress roadmap");
        }

        if (
            !validTime(progress.createdAt) ||
            !validTime(progress.updatedAt) ||
            Date.parse(progress.updatedAt) <
            Date.parse(progress.createdAt)
        ) {
            throw new Error("Invalid progress timestamps");
        }

        if (!Array.isArray(progress.completedTasks)) {
            throw new Error("Invalid completedTasks");
        }

        const seen = new Set();

        for (const item of progress.completedTasks) {
            if (
                !item ||
                typeof item.taskUid !== "string" ||
                !map.has(item.taskUid) ||
                seen.has(item.taskUid) ||
                !validTime(item.completedAt) ||
                Date.parse(item.completedAt) <
                Date.parse(progress.createdAt) ||
                Date.parse(item.completedAt) >
                Date.parse(progress.updatedAt)
            ) {
                throw new Error("Invalid completed task");
            }

            seen.add(item.taskUid);
        }

        return true;
    }

    function calculate(ctx, record, progress) {
        validateProgress(ctx, record, progress);

        const {tasks} = requireRoadmap(ctx, record);

        const completed = new Set(
            progress.completedTasks.map(x => x.taskUid)
        );

        const totalHours = tasks.reduce(
            (sum, task) => sum + task.hours, 0
        );

        const completedHours = tasks.reduce(
            (sum, task) => sum + (
                completed.has(task.task_uid)
                    ? task.hours : 0
            ),
            0
        );

        return {
            TotalTasks: tasks.length,
            CompletedTasks: completed.size,
            RemainingTasks: tasks.length - completed.size,

            TaskPercent: tasks.length
                ? completed.size / tasks.length * 100
                : 0,

            TotalHours: totalHours,
            CompletedHours: completedHours,
            RemainingHours: totalHours - completedHours,

            HoursPercent: totalHours
                ? completedHours / totalHours * 100
                : 0
        };
    }

    function getTasks(ctx, record) {
        return clone(
            requireRoadmap(ctx, record).tasks
        );
    }

    function getStatus() {
        return {
            Version: VERSION,
            Ready: true,
            SchemaVersion: 1,
            SupportedMajors: I.getStatus().SupportedMajors,
            Namespace: "edupath_v25_progress:",
            OwnershipScoped: true,
            RoadmapScoped: true,
            TaskUIDBased: true,
            ReadOnly: true,
            StorageConnected: false,
            ProgressConnected: false,
            AutoSave: false,
            LegacyModified: false
        };
    }

    window.EduPathProgressContractV25 = Object.freeze({
        version: VERSION,
        makeKey,
        createProgress,
        validateProgress,
        calculate,
        getTasks,
        getStatus
    });

})();