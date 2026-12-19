(function () {

    "use strict";

    const VERSION = "25.02.G.3.D";

    const api = window.EduPathUnifiedRoadmapAPIV25;

    if (!api) {
        throw new Error("Roadmap API Client missing");
    }

    const configs = {

        IT: {
            prefix: "it_",
            hours: "itWeeklyHours",
            duration: "itRoadmapDuration"
        },

        THERMAL: {
            prefix: "question_",
            hours: "weeklyHours",
            duration: "roadmapDuration"
        }
    };

    function require(ok, message) {

        if (!ok) {
            throw new Error(message);
        }
    }

    function findControl(scope, id) {

        const matches = [
            ...scope.querySelectorAll(
                "input, select, textarea"
            )
        ].filter(el => el.id === id);

        require(
            matches.length === 1,
            "Expected one control: " + id
        );

        return matches[0];
    }

    function findQuestion(scope, major, id) {

        const config = configs[major];

        if (config) {

            return findControl(
                scope,
                config.prefix + id
            );
        }

        const control = findControl(
            scope,
            "ep-mm-" + id
        );

        require(
            control.dataset.questionId === id,
            "Question mapping mismatch: " + id
        );

        return control;
    }

    async function getDefinition(major) {

        const [contract, goals] =
            await Promise.all([

                api.getContract(major),

                api.getGoals(major)

            ]);

        require(
            contract.contract.major_id === major,
            "Major contract mismatch"
        );

        require(
            contract.contract.required_score_ids
                .length === 9,
            "Expected nine skill questions"
        );

        return {
            contract: contract.contract,
            goals: goals.goal_options
        };
    }

    function collect(
        scope,
        major,
        definition,
        settings = {}
    ) {

        require(
            definition.contract.major_id === major,
            "Definition mismatch"
        );

        const config = configs[major];

        const scores = {};
        const goalChoices = {};

        for (
            const id of
            definition.contract.required_score_ids
        ) {

            const control = findQuestion(
                scope, major, id
            );

            require(
                /^[1-5]$/.test(control.value),
                "Invalid skill score: " + id
            );

            scores[id] = Number(control.value);
        }

        for (
            const [id, options] of
            Object.entries(definition.goals)
        ) {

            const control = findQuestion(
                scope, major, id
            );

            require(
                options.includes(control.value),
                "Invalid goal: " + id
            );

            goalChoices[id] = control.value;
        }

        const duration = Number(

            findControl(
                scope,
                config
                    ? config.duration
                    : "epMultiMajorDuration"
            ).value

        );

        const hours = config

            ? Number(
                findControl(
                    scope,
                    config.hours
                ).value
            )

            : settings.weeklyHours;

        require(
            [4, 8, 12].includes(duration),
            "Invalid duration"
        );

        require(
            typeof hours === "number" &&
            Number.isFinite(hours) &&
            hours >= 1 &&
            hours <= 40 &&
            Number.isInteger(hours * 2),
            "Invalid or missing weekly hours"
        );

        return {

            major_id: major,

            scores,

            duration_weeks: duration,

            weekly_hours: hours,

            goal_choices: goalChoices
        };
    }

    async function collectCurrent(settings = {}) {

        require(
            ["#analysis", "#ai"].includes(
                location.hash
            ),
            "Open AI Analysis page first"
        );

        const root = document.getElementById(
            "epUnifiedAssessmentV2350"
        );

        require(root, "Assessment form missing");

        const selector = findControl(
            root,
            "ep2350MajorSelect"
        );

        const major = selector.value;

        const definition =
            await getDefinition(major);

        require(
            root.isConnected &&
            selector.isConnected &&
            selector.value === major &&
            ["#analysis", "#ai"].includes(
                location.hash
            ),
            "Assessment changed during request"
        );

        if (!configs[major]) {

            const originalSelector = findControl(
                root,
                "epMultiMajorSelect"
            );

            require(
                originalSelector.value === major,
                "Major selectors not synchronized"
            );
        }

        return collect(
            root,
            major,
            definition,
            settings
        );
    }

    window.EduPathAssessmentBridgeV25 =
        Object.freeze({

            version: VERSION,

            getDefinition,

            collect,

            collectCurrent,

            async validateCurrent(settings = {}) {

                const payload =
                    await collectCurrent(settings);

                return api.validate(payload);
            },

            getInfo() {

                return {

                    version: VERSION,

                    autoGenerate: false,

                    autoSave: false,

                    legacyHandlersReplaced: false,

                    progressConnected: false
                };
            }
        });

})();
