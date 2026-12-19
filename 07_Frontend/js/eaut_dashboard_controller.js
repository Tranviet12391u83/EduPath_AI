(function () {
    "use strict";

    const DashboardController = {
        getCurrentMajor() {
            const profileAPI = window.EduPathStudentProfile;

            if (!profileAPI ||
                typeof profileAPI.load !== "function") {
                return null;
            }

            const profile = profileAPI.load();

            if (!profile ||
                !["IT", "THERMAL"].includes(profile.major)) {
                return null;
            }

            return profile.major;
        },

        getDashboardData() {
            const major = this.getCurrentMajor();

            if (!major) {
                return {
                    status: "NO_PROFILE",
                    major: null,
                    summary: null
                };
            }

            const summaryAPI =
                window.EduPathProgressSummary;

            if (!summaryAPI ||
                typeof summaryAPI.summarize !== "function") {
                return {
                    status: "SUMMARY_UNAVAILABLE",
                    major,
                    summary: null
                };
            }

            let summary;

            try {
                summary = summaryAPI.summarize(major);
            } catch (error) {
                console.error(
                    "[EduPath Dashboard]",
                    error
                );

                return {
                    status: "SUMMARY_ERROR",
                    major,
                    summary: null
                };
            }

            if (!summary || summary.major !== major) {
                return {
                    status: "NO_ROADMAP",
                    major,
                    summary: null
                };
            }

            return {
                status: "READY",
                major,
                summary: {
                    planId: summary.planId,
                    total: summary.total,
                    completed: summary.completed,
                    remaining: summary.remaining,
                    percent: summary.percent,
                    nextWeek: summary.nextWeek,
                    weeks: summary.weeks,
                    savedAt: summary.savedAt
                }
            };
        },

        getStatus() {
            return this.getDashboardData().status;
        }
    };

    window.EduPathDashboardController =
        DashboardController;
})();