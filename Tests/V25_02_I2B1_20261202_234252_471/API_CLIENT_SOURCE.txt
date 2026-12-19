(function () {
    "use strict";

    const VERSION = "25.02.G.2";
    const BASE = "/api/eaut/v25/roadmap";

    class RoadmapAPIError extends Error {

        constructor(message, status, detail) {

            super(message);

            this.name = "RoadmapAPIError";
            this.status = status;
            this.detail = detail;
        }
    }

    async function request(path, method, payload) {

        const controller = new AbortController();

        const timer = setTimeout(
            () => controller.abort(),
            30000
        );

        try {

            const options = {
                method: method || "GET",
                signal: controller.signal,
                cache: "no-store",
                credentials: "same-origin",
                headers: {
                    "Accept": "application/json"
                }
            };

            if (payload !== undefined) {

                options.headers["Content-Type"] =
                    "application/json";

                options.body =
                    JSON.stringify(payload);
            }

            const response = await fetch(
                BASE + path,
                options
            );

            let data;

            try {

                data = await response.json();

            } catch (error) {

                throw new RoadmapAPIError(
                    "API returned invalid JSON",
                    response.status,
                    null
                );
            }

            if (!response.ok) {

                throw new RoadmapAPIError(
                    "Roadmap API HTTP "
                    + response.status,
                    response.status,
                    data.detail || data
                );
            }

            return data;

        } catch (error) {

            if (error.name === "AbortError") {

                throw new RoadmapAPIError(
                    "Roadmap API request timed out",
                    0,
                    null
                );
            }

            throw error;

        } finally {

            clearTimeout(timer);
        }
    }

    function identifier(value) {

        if (
            typeof value !== "string"
            || !value.trim()
        ) {

            throw new TypeError(
                "Major identifier is required"
            );
        }

        return encodeURIComponent(
            value.trim().toUpperCase()
        );
    }

    function payload(value) {

        if (
            !value
            || typeof value !== "object"
            || Array.isArray(value)
        ) {

            throw new TypeError(
                "Roadmap payload must be an object"
            );
        }

        return value;
    }

    const api = Object.freeze({

        version: VERSION,

        basePath: BASE,

        getStatus() {

            return request("/status");
        },

        getMajors() {

            return request("/majors");
        },

        getContract(majorId) {

            return request(
                "/contract/" + identifier(majorId)
            );
        },

        getGoals(majorId) {

            return request(
                "/goals/" + identifier(majorId)
            );
        },

        validate(input) {

            return request(
                "/validate",
                "POST",
                payload(input)
            );
        },

        generate(input) {

            return request(
                "/generate",
                "POST",
                payload(input)
            );
        },

        getInfo() {

            return {
                version: VERSION,
                basePath: BASE,
                autoGenerate: false,
                autoSave: false,
                storageModified: false,
                legacyFunctionsReplaced: false
            };
        },

        RoadmapAPIError
    });

    if (
        window.EduPathUnifiedRoadmapAPIV25
        && window.EduPathUnifiedRoadmapAPIV25.version
            !== VERSION
    ) {

        throw new Error(
            "Unified Roadmap API version conflict"
        );
    }

    window.EduPathUnifiedRoadmapAPIV25 = api;

})();
