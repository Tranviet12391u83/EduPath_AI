(() => {
    "use strict";

    const ID = "epUnifiedAssessmentV2350";
    let state = null;

    function mount() {
        if (state) return true;

        const root = document.getElementById("epAIAnalysisPage");
        const itForm = document.getElementById("itForm");
        const thermalForm = document.getElementById("thermalForm");
        const it = itForm?.closest("section");
        const thermal = document.getElementById("thermalAssessment");
        const mm = document.getElementById("epMultiMajorPanel");
        const mmSelect = document.getElementById("epMultiMajorSelect");
        const profile = window.EduPathStudentProfile?.load?.();

        if (
            !root || !it || !thermal || !thermalForm ||
            !mm || !mmSelect || !profile?.major ||
            !mmSelect.options.length
        ) return false;

        const panels = [it, thermal, mm];

        if (
            new Set(panels).size !== 3 ||
            panels.some(a =>
                panels.some(b => a !== b && a.contains(b))
            ) ||
            panels.some(p => p.contains(root))
        ) return false;

        const majors = [
            ["IT", "C\u00f4ng ngh\u1ec7 th\u00f4ng tin"],
            ["THERMAL", "C\u00f4ng ngh\u1ec7 k\u1ef9 thu\u1eadt nhi\u1ec7t"],
            ...[...mmSelect.options]
                .filter(o =>
                    o.value &&
                    !["IT", "THERMAL"].includes(o.value)
                )
                .map(o => [o.value, o.textContent.trim()])
        ];

        const wrapper = document.createElement("section");
        wrapper.id = ID;

        const title = document.createElement("h2");
        title.textContent =
            "\u0110\u00e1nh gi\u00e1 n\u0103ng l\u1ef1c chuy\u00ean ng\u00e0nh";

        const description = document.createElement("p");
        description.textContent =
            "Skill Assessment - EduPath AI";

        const label = document.createElement("label");
        label.htmlFor = "ep2350MajorSelect";
        label.textContent = "Ng\u00e0nh h\u1ecdc";

        const select = document.createElement("select");
        select.id = "ep2350MajorSelect";
        select.className = "ep2350-selector";

        for (const [value, text] of majors) {
            select.add(new Option(text, value));
        }

        const status = document.createElement("p");
        status.className = "ep2350-status";

        const body = document.createElement("div");
        body.className = "ep2350-body";

        wrapper.append(title, description, label, select, status, body);

        const anchors = panels.map(panel => {
            const anchor = document.createComment("EP2350 original");
            panel.before(anchor);

            return {
                panel,
                anchor,
                hidden: panel.hidden
            };
        });

        root.appendChild(wrapper);
        panels.forEach(panel => body.appendChild(panel));

        function activate(major) {
            if (!majors.some(m => m[0] === major)) {
                return false;
            }

            select.value = major;

            const active =
                major === "IT" ? it :
                major === "THERMAL" ? thermal : mm;

            panels.forEach(panel => {
                panel.toggleAttribute(
                    "data-ep2350-inactive",
                    panel !== active
                );

                panel.hidden = panel !== active;
            });

            if (active === mm && mmSelect.value !== major) {
                mmSelect.value = major;
                mmSelect.dispatchEvent(
                    new Event("change", { bubbles: true })
                );
            }

            const current =
                window.EduPathStudentProfile?.load?.();

            const matches = current?.major === major;

            wrapper.toggleAttribute(
                "data-ep2350-preview",
                !matches
            );

            status.textContent = matches
                ? "Ng\u00e0nh h\u1ecdc theo h\u1ed3 s\u01a1 sinh vi\u00ean"
                : "Preview only - select your profile major to create a roadmap.";

            return true;
        }

        // Prevent roadmap creation for a different profile major.
        wrapper.addEventListener("submit", event => {
            const current =
                window.EduPathStudentProfile?.load?.();

            if (current?.major !== select.value) {
                event.preventDefault();
                event.stopImmediatePropagation();
            }
        }, true);

        wrapper.addEventListener("click", event => {
            const button = event.target.closest("button");

            if (!button) return;

            const current =
                window.EduPathStudentProfile?.load?.();

            if (
                body.contains(button) &&
                current?.major !== select.value
            ) {
                event.preventDefault();
                event.stopImmediatePropagation();
            }
        }, true);

        select.addEventListener("change", () => {
            activate(select.value);
        });

        // Keep the original MultiMajor selector for its controller.
        mmSelect.classList.add("ep2350-original-selector");

        state = {
            wrapper,
            select,
            activate,
            majors,
            anchors
        };

        activate(
            majors.some(m => m[0] === profile.major)
                ? profile.major
                : majors[0][0]
        );

        window.EduPathUnifiedAssessmentV2350 = {
            preview: false,
            version: "23.50.D",
            majorCount: majors.length,
            activate,
            getMajor: () => select.value,
            getMajors: () => majors.map(m => m[0])
        };

        console.log(
            "[EP2350] Unified assessment READY",
            majors.length
        );

        return true;
    }

    function start() {
        let timer = null;
        let observer = null;

        function attempt() {
            try {
                if (!mount()) return;

                observer?.disconnect();

                if (timer !== null) {
                    clearInterval(timer);
                }
            } catch (error) {
                console.error("[EP2350]", error);
            }
        }

        observer = new MutationObserver(attempt);

        observer.observe(document.body, {
            childList: true,
            subtree: true
        });

        timer = setInterval(attempt, 500);

        attempt();
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            start,
            { once: true }
        );
    } else {
        start();
    }
})();