/* EDUPATH PROFILE UPDATE CONTROLLER V1 */
(function () {
    "use strict";

    function initialize(options = {}) {
        const manager = window.EduPathStudentProfile;
        const updateUI = window.EduPathProfileUpdate;
        const profileUI = window.EduPathProfileUI;
        const controller = window.EduPathProfileController;

        const profileContainer =
            document.getElementById("studentProfileSection");

        const actions =
            document.getElementById("profileUpdateActions");

        const button =
            document.getElementById("updateProfileButton");

        const updateContainer =
            document.getElementById("profileUpdateSection");

        if (
            !manager ||
            !updateUI ||
            !profileUI ||
            !controller ||
            !profileContainer ||
            !actions ||
            !button ||
            !updateContainer
        ) {
            return {
                success: false,
                reason: "DEPENDENCY_MISSING"
            };
        }

        const majors = Array.isArray(options.majors)
            ? options.majors
            : [];

        let editing = false;

        function showView() {
            editing = false;

            updateContainer.hidden = true;
            updateContainer.replaceChildren();

            profileContainer.hidden = false;

            const profile = manager.load();

            actions.hidden = !profile;
            button.disabled = !profile;

            return profile;
        }

        function showUpdate() {
            if (!manager.load()) {
                return {
                    success: false,
                    reason: "PROFILE_NOT_FOUND"
                };
            }

            const result = updateUI.render(
                updateContainer,
                {
                    majors,

                    onCancel() {
                        showView();
                    },

                    onUpdated() {
                        controller.applyProfile();

                        profileUI.render(
                            profileContainer,
                            { majors }
                        );
                        showView();

                        // EDUPATH_DASHBOARD_PROFILE_SYNC_V1
                        const dashboardUI = window.EduPathDashboardUI;

                        if (
                            dashboardUI &&
                            typeof dashboardUI.render === "function"
                        ) {
                            try {
                                dashboardUI.render();
                            } catch (error) {
                                console.error(
                                    "[EduPath] Dashboard sync failed",
                                    error
                                );
                            }
                        }

                        if (
                            typeof options.onUpdated === "function"
                        ) {
                            options.onUpdated(manager.load());
                        }
                    }
                }
            );

            if (!result.success) {
                return result;
            }

            editing = true;
            profileContainer.hidden = true;
            updateContainer.hidden = false;
            actions.hidden = true;

            return {
                success: true,
                mode: "UPDATE"
            };
        }

        button.addEventListener("click", showUpdate);

        showView();

        return {
            success: true,
            mode: "READY",

            isEditing() {
                return editing;
            },

            showView,
            showUpdate
        };
    }

    window.EduPathProfileUpdateController =
        Object.freeze({
            initialize
        });
})();