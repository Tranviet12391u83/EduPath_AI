(function () {

    "use strict";

    const VERSION = "25.02.G.4.C";

    const ID = "epMultiMajorTimeV25";

    const INPUT = "epMultiMajorWeeklyHoursV25";

    const bridge =
        window.EduPathAssessmentBridgeV25;

    if (!bridge) {

        throw new Error(
            "Assessment Bridge missing"
        );
    }

    window.EduPathRoadmapDurationV25?.destroy();

    let panel = null;
    let duration = null;
    let selector = null;
    let input = null;
    let frame = 0;

    const values = new Map();

    let currentMajor = "";

    function activeRoute() {

        return [
            "#analysis", "#ai"
        ].includes(location.hash);
    }

    function validHours(value) {

        return Number.isFinite(value) &&
            value >= 1 &&
            value <= 40 &&
            Number.isInteger(value * 2);
    }

    function refresh() {

        if (!panel || !input || !duration) {
            return false;
        }

        const hours = Number(input.value);
        const weeks = Number(duration.value);

        const valid =
            validHours(hours) &&
            [4, 8, 12].includes(weeks);

        const output = {

            weeks: weeks + " tuần",

            hours: valid
                ? hours + " giờ"
                : "--",

            total: valid
                ? weeks * hours + " giờ"
                : "--",

            message: valid
                ? ""
                : "Vui lòng kiểm tra số giờ học."
        };

        for (
            const [key, value] of
            Object.entries(output)
        ) {

            const el = panel.querySelector(
                '[data-time="' + key + '"]'
            );

            if (el.textContent !== value) {

                el.textContent = value;
            }
        }

        return valid;
    }

    function onInput() {

        if (currentMajor && input) {

            values.set(
                currentMajor,
                input.value
            );
        }

        refresh();
    }

    function unmount() {

        input?.removeEventListener(
            "input", onInput
        );

        duration?.removeEventListener(
            "change", refresh
        );

        panel?.remove();

        panel = null;
        input = null;
        duration = null;
        selector = null;
        currentMajor = "";
    }

    function mount(root, major, target) {

        unmount();

        selector = root.querySelector(
            "#ep2350MajorSelect"
        );

        duration = target;

        currentMajor = major;

        panel = document.createElement("div");

        panel.id = ID;

        panel.innerHTML = `
            <label for="${INPUT}">
                Số giờ học mỗi tuần
            </label>

            <input
                id="${INPUT}"
                type="number"
                min="1"
                max="40"
                step="0.5"
            >

            <small>
                Nhập thời gian học phù hợp
                với lịch cá nhân.
            </small>

            <div class="ep25-time-grid">

                <div class="ep25-time-stat">
                    <small>Thời lượng</small>
                    <div class="ep25-time-value"
                         data-time="weeks"></div>
                </div>

                <div class="ep25-time-stat">
                    <small>Giờ mỗi tuần</small>
                    <div class="ep25-time-value"
                         data-time="hours"></div>
                </div>

                <div class="ep25-time-stat">
                    <small>Tổng giờ học</small>
                    <div class="ep25-time-value"
                         data-time="total"></div>
                </div>

            </div>

            <p data-time="message"
               role="status"></p>
        `;

        duration.insertAdjacentElement(
            "afterend",
            panel
        );

        input = panel.querySelector("input");

        input.value = values.get(major) ?? "5";

        input.addEventListener(
            "input", onInput
        );

        duration.addEventListener(
            "change", refresh
        );

        refresh();
    }

    function sync() {

        const root = document.getElementById(
            "epUnifiedAssessmentV2350"
        );

        const selected = root?.querySelector(
            "#ep2350MajorSelect"
        );

        const original = root?.querySelector(
            "#epMultiMajorSelect"
        );

        const target = root?.querySelector(
            "#epMultiMajorDuration"
        );

        const major = selected?.value || "";

        if (
            !activeRoute() ||
            !root ||
            !target ||
            !major ||
            ["IT", "THERMAL"].includes(major) ||
            original?.value !== major ||
            target.getClientRects().length === 0
        ) {

            if (panel) unmount();

            return;
        }

        if (
            !panel ||
            !panel.isConnected ||
            duration !== target ||
            currentMajor !== major
        ) {

            mount(root, major, target);
        }

        refresh();
    }

    function schedule() {

        if (frame) return;

        frame = requestAnimationFrame(() => {

            frame = 0;

            sync();
        });
    }

    function onChange(event) {

        if (
            [
                "ep2350MajorSelect",
                "epMultiMajorSelect",
                "epMultiMajorDuration"
            ].includes(event.target?.id)
        ) {

            schedule();
        }
    }

    const observer = new MutationObserver(
        schedule
    );

    observer.observe(document.body, {

        childList: true,

        subtree: true,

        attributes: true,

        attributeFilter: [
            "hidden",
            "style",
            "class"
        ]
    });

    document.addEventListener(
        "change", onChange
    );

    window.addEventListener(
        "hashchange", schedule
    );

    window.EduPathRoadmapDurationV25 =
        Object.freeze({

            version: VERSION,

            sync,

            getSettings() {

                sync();

                if (!panel || !refresh()) {

                    throw new Error(
                        "Invalid or unavailable study time"
                    );
                }

                return {

                    weeklyHours: Number(input.value)
                };
            },

            async collectCurrent() {

                const root = document.getElementById(
                    "epUnifiedAssessmentV2350"
                );

                const major = root?.querySelector(
                    "#ep2350MajorSelect"
                )?.value;

                if (
                    ["IT", "THERMAL"].includes(major)
                ) {

                    return bridge.collectCurrent();
                }

                return bridge.collectCurrent(
                    this.getSettings()
                );
            },

            getStatus() {

                return {

                    Version: VERSION,

                    Mounted: !!panel?.isConnected,

                    Major: currentMajor,

                    WeeklyHours: input
                        ? Number(input.value)
                        : null,

                    DurationWeeks: duration
                        ? Number(duration.value)
                        : null,

                    TotalHours: input && duration
                        ? Number(input.value) *
                          Number(duration.value)
                        : null,

                    Valid: refresh(),

                    Theme:
                        document.documentElement
                            .getAttribute("data-ep-theme"),

                    AutoSave: false,

                    LegacyHandlersReplaced: false
                };
            },

            destroy() {

                observer.disconnect();

                cancelAnimationFrame(frame);

                document.removeEventListener(
                    "change", onChange
                );

                window.removeEventListener(
                    "hashchange", schedule
                );

                unmount();

                values.clear();

                delete window.EduPathRoadmapDurationV25;
            }
        });

    sync();

})();
