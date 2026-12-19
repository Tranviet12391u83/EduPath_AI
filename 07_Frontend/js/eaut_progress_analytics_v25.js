(function () {
    "use strict";

    const VERSION = "25.02.H.5.D2";

    const C = window.EduPathProgressContractV25;
    const P = window.EduPathProgressStoreV25;
    const T = window.EduPathTaskCompletionV25;
    const I = window.EduPathAccountIsolationV25;
    const S = window.EduPathRoadmapStoreV25;

    if (!C || !P || !T || !I || !S) {
        throw new Error("Analytics dependencies missing");
    }

    const clone = value => structuredClone(value);

    function summarize(tasks, completed) {

        const done = tasks.filter(
            task => completed.has(task.task_uid)
        );

        const totalTasks = tasks.length;

        const totalHours = tasks.reduce(
            (sum, task) => sum + task.hours,
            0
        );

        const completedHours = done.reduce(
            (sum, task) => sum + task.hours,
            0
        );

        const status = totalTasks === 0
            ? "NO_TASKS"
            : done.length === 0
                ? "NOT_STARTED"
                : done.length === totalTasks
                    ? "COMPLETED"
                    : "IN_PROGRESS";

        return {
            TotalTasks: totalTasks,
            CompletedTasks: done.length,
            RemainingTasks: totalTasks - done.length,

            TaskPercent: totalTasks
                ? done.length / totalTasks * 100
                : 0,

            TotalHours: totalHours,
            CompletedHours: completedHours,
            RemainingHours: totalHours - completedHours,

            HoursPercent: totalHours
                ? completedHours / totalHours * 100
                : 0,

            Status: status
        };
    }

    function analyze(ctx, record, progress) {

        C.validateProgress(ctx, record, progress);

        const plan = record.roadmap;

        const tasks = C.getTasks(ctx, record);

        const completed = new Set(
            progress.completedTasks.map(
                item => item.taskUid
            )
        );

        const overall = summarize(
            tasks,
            completed
        );

        const weekly = plan.weeks.map(
            (week, index) => ({
                Week: index + 1,

                ...summarize(
                    week.tasks,
                    completed
                )
            })
        );

        const skillMap = new Map();

        for (const task of tasks) {

            if (
                typeof task.skill_id !== "string" ||
                !task.skill_id
            ) {
                throw new Error("Invalid skill ID");
            }

            const id = task.skill_id;

            if (!skillMap.has(id)) {
                skillMap.set(id, {
                    SkillId: id,
                    SkillName: task.skill_name || id,
                    Tasks: []
                });
            }

            skillMap.get(id).Tasks.push(task);
        }

        const skills = Array.from(
            skillMap.values()
        ).map(skill => ({
            SkillId: skill.SkillId,
            SkillName: skill.SkillName,

            ...summarize(
                skill.Tasks,
                completed
            )
        }));

        const nextWeek = weekly.find(
            week => week.RemainingTasks > 0
        );

        let nextTask = null;

        for (
            let i = 0;
            i < plan.weeks.length;
            i++
        ) {
            const task = plan.weeks[i].tasks.find(
                item => !completed.has(item.task_uid)
            );

            if (task) {
                nextTask = {
                    Week: i + 1,
                    TaskUid: task.task_uid,
                    Title: task.title,
                    SkillId: task.skill_id,
                    Hours: task.hours
                };

                break;
            }
        }

        return {
            Version: VERSION,
            Major: ctx.majorId,
            PlanId: record.planId,
            DurationWeeks: plan.duration_weeks,

            Overall: overall,
            Weekly: weekly,
            Skills: skills,

            CompletedWeeks: weekly.filter(
                week => week.Status === "COMPLETED"
            ).length,

            ActiveWeeks: weekly.filter(
                week => week.TotalTasks > 0
            ).length,

            EmptyWeeks: weekly.filter(
                week => week.TotalTasks === 0
            ).length,

            CompletedSkills: skills.filter(
                skill => skill.Status === "COMPLETED"
            ).length,

            TotalSkills: skills.length,

            NextWeek: nextWeek?.Week ?? null,
            NextTask: nextTask
        };
    }

    function analyzeCurrent() {

        const ctx = I.currentContext();

        if (!I.validContext(ctx)) {
            throw new Error("Invalid student context");
        }

        const record = S.load();

        if (!record || !I.ownsRecord(ctx, record)) {
            throw new Error("Saved roadmap required");
        }

        const progress = P.getProgress();

        const latest = I.currentContext();
        const latestRecord = S.load();

        if (
            !I.validContext(latest) ||
            latest.studentId !== ctx.studentId ||
            latest.majorId !== ctx.majorId ||
            !latestRecord ||
            JSON.stringify(latestRecord) !==
            JSON.stringify(record)
        ) {
            throw new Error("Active roadmap changed");
        }

        return analyze(ctx, record, progress);
    }

    function getStatus() {
        return {
            Version: VERSION,
            Ready: true,
            SupportedMajors:
                C.getStatus().SupportedMajors,

            OverallAnalytics: true,
            WeeklyAnalytics: true,
            SkillAnalytics: true,
            NextTaskAnalytics: true,
            NextWeekAnalytics: true,

            ReadOnly: true,
            DerivedMetrics: true,
            TaskUIDBased: true,
            ProductionWriteEnabled: false,
            AutoSave: false,
            ProgressConnected: false,
            LegacyModified: false
        };
    }

    window.EduPathProgressAnalyticsV25 =
        Object.freeze({
            version: VERSION,
            analyze,
            analyzeCurrent,
            getStatus
        });

})();