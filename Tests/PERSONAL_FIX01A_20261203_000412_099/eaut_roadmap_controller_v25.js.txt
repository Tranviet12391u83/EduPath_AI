
(() => {
    "use strict";

    const VERSION = "25.02.G.5.D3";

    const ID = "epRoadmapControllerStatusV25";

    const LEGACY = new Set(["IT", "THERMAL"]);

    window.EduPathRoadmapControllerPreviewV25?.destroy?.();
    window.EduPathRoadmapControllerV25?.destroy?.();

    let destroyed = false;
    let binding = null;
    let busy = false;
    let revision = 0;
    let lastResult = null;
    let scheduled = false;

    const stats = {
        Requests: 0,
        ValidationCalls: 0,
        GenerateCalls: 0,
        RenderCalls: 0,
        DuplicateBlocked: 0,
        ProfileBlocked: 0,
        StaleBlocked: 0,
        Errors: 0
    };

    const routeOK = () =>
        ["#analysis", "#ai"].includes(location.hash);

    const profileMajor = () =>
        window.EduPathStudentProfile?.load?.()?.major;

    const session = () =>
        sessionStorage.getItem("edupath_active_student_v1");

    const renderer = () =>
        window.EduPathRoadmapRendererV25;

    function message(text, state = "idle") {
        if (!binding || destroyed) return;

        const node = binding.status;

        if (node.textContent !== text)
            node.textContent = text;

        if (node.dataset.state !== state)
            node.dataset.state = state;
    }

    function invalidate() {
        revision++;
        lastResult = null;
        renderer()?.unmount();

        message(
            "Hãy hoàn thành đánh giá và tạo lộ trình."
        );
    }

    function errorText(error) {
        const text = String(error?.message || error);

        if (/score|question/i.test(text))
            return "Vui lòng hoàn thành đủ 9 câu hỏi đánh giá.";

        if (/goal/i.test(text))
            return "Vui lòng chọn đầy đủ mục tiêu học tập.";

        if (/hour|duration|time/i.test(text))
            return "Vui lòng kiểm tra thời lượng học tập.";

        return "Không thể tạo lộ trình. Hãy kiểm tra dữ liệu và kết nối.";
    }

    async function generate() {
        if (destroyed || !binding || !routeOK())
            return false;

        if (busy) {
            stats.DuplicateBlocked++;
            return false;
        }

        const current = binding;
        const major = current.select.value;
        const owner = session();

        if (!owner || profileMajor() !== major) {
            stats.ProfileBlocked++;

            message(
                "Chỉ được tạo lộ trình cho ngành trong hồ sơ sinh viên.",
                "error"
            );

            return false;
        }

        const api = window.EduPathUnifiedRoadmapAPIV25;
        const duration = window.EduPathRoadmapDurationV25;
        const view = renderer();

        if (!api || !duration || !view) {
            stats.Errors++;
            message("Module tạo lộ trình chưa sẵn sàng.", "error");
            return false;
        }

        const token = revision;

        function isCurrent() {
            return !destroyed &&
                binding === current &&
                current.root.isConnected &&
                revision === token &&
                current.select.value === major &&
                profileMajor() === major &&
                session() === owner &&
                routeOK();
        }

        function guard() {
            if (!isCurrent()) {
                stats.StaleBlocked++;
                return false;
            }
            return true;
        }

        busy = true;
        stats.Requests++;
        lastResult = null;

        current.root.setAttribute("aria-busy", "true");

        view.unmount();

        message("Đang kiểm tra dữ liệu đánh giá...", "busy");

        try {
            const payload = await duration.collectCurrent();

            if (!guard()) return false;

            if (payload.major_id !== major)
                throw new Error("Major mismatch");

            stats.ValidationCalls++;

            const validation = await api.validate(payload);

            if (!guard()) return false;

            if (validation.status !== "valid")
                throw new Error("Validation failed");

            message(
                "Đang tạo lộ trình học tập cá nhân hóa...",
                "busy"
            );

            stats.GenerateCalls++;

            const result = await api.generate(payload);

            if (!guard()) return false;

            if (
                result.status !== "success" ||
                result.student_data_saved !== false
            ) throw new Error("Invalid API result");

            const plan = result.roadmap;

            if (
                plan.major_id !== major ||
                plan.duration_weeks !== payload.duration_weeks ||
                plan.weekly_hours !== payload.weekly_hours
            ) throw new Error("Roadmap mismatch");

            view.render(plan, {
                anchor: current.root,
                majorName:
                    current.select.selectedOptions[0]
                        ?.textContent || major,
                synthetic: false
            });

            stats.RenderCalls++;

            lastResult = {
                Major: plan.major_id,
                Weeks: plan.duration_weeks,
                WeeklyHours: plan.weekly_hours,
                TotalHours: plan.total_hours,
                Tasks: plan.total_tasks,
                StudentDataSaved: false
            };

            // EP_ROADMAP_PAGE_EVENT_V25_BEGIN
            window.dispatchEvent(new CustomEvent(
                "edupath:v25:roadmap-generated",
                {
                    detail: {
                        fingerprint: plan.roadmap_fingerprint
                    }
                }
            ));
            // EP_ROADMAP_PAGE_EVENT_V25_END


            message(
                "Đã tạo lộ trình thành công. Lộ trình xem trước, chưa lưu.",
                "success"
            );

            document.getElementById(
                "epRoadmapRendererV25"
            )?.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

            return true;

        } catch (error) {
            stats.Errors++;

            if (isCurrent())
                message(errorText(error), "error");

            console.error("[EP25 Controller]", error);

            return false;

        } finally {
            busy = false;
            current.root.removeAttribute("aria-busy");
        }
    }

    function onSubmit(event) {
        if (!binding || !routeOK()) return;

        const {itForm, thermalForm, select} = binding;

        if (
            event.target !== itForm &&
            event.target !== thermalForm
        ) return;

        event.preventDefault();
        event.stopImmediatePropagation();

        const expected =
            event.target === itForm ? "IT" : "THERMAL";

        if (select.value !== expected) return;

        void generate();
    }

    function onClick(event) {
        if (!binding || !routeOK()) return;

        const button = event.target?.closest?.("button");

        if (button !== binding.mmButton) return;

        event.preventDefault();
        event.stopImmediatePropagation();

        if (LEGACY.has(binding.select.value)) return;

        void generate();
    }

    function onInput(event) {
        if (event.target.matches?.("input,select,textarea"))
            invalidate();
    }

    function detach() {
        if (!binding) return;

        const root = binding.root;

        root.removeEventListener("submit", onSubmit, true);
        root.removeEventListener("click", onClick, true);
        root.removeEventListener("input", onInput, true);
        root.removeEventListener("change", onInput, true);

        root.removeAttribute("aria-busy");

        binding.status.remove();

        binding = null;

        revision++;
        lastResult = null;

        renderer()?.unmount();
    }

    function sync() {
        if (destroyed) return false;

        const root = document.getElementById(
            "epUnifiedAssessmentV2350"
        );

        const select = root?.querySelector("#ep2350MajorSelect");
        const itForm = root?.querySelector("#itForm");
        const thermalForm = root?.querySelector("#thermalForm");
        const panel = root?.querySelector("#epMultiMajorPanel");

        const buttons = Array.from(
            panel?.querySelectorAll("button") || []
        ).filter(button =>
            button.textContent.trim() === "Tạo lộ trình"
        );

        if (
            !root || !select ||
            !itForm || !thermalForm ||
            buttons.length !== 1
        ) {
            if (binding) detach();
            return false;
        }

        if (
            binding?.root === root &&
            binding.select === select &&
            binding.itForm === itForm &&
            binding.thermalForm === thermalForm &&
            binding.mmButton === buttons[0] &&
            binding.status.isConnected
        ) return true;

        detach();

        const status = document.createElement("p");

        status.id = ID;
        status.setAttribute("role", "status");
        status.setAttribute("aria-live", "polite");

        root.appendChild(status);

        binding = {
            root,
            select,
            itForm,
            thermalForm,
            mmButton: buttons[0],
            status
        };

        root.addEventListener("submit", onSubmit, true);
        root.addEventListener("click", onClick, true);
        root.addEventListener("input", onInput, true);
        root.addEventListener("change", onInput, true);

        message("Roadmap Controller V25 đã sẵn sàng.");

        return true;
    }

    function schedule() {
        if (scheduled || destroyed) return;

        scheduled = true;

        requestAnimationFrame(() => {
            scheduled = false;
            sync();
        });
    }

    function onRoute() {
        invalidate();
        schedule();
    }

    const observer = new MutationObserver(schedule);

    observer.observe(document.documentElement, {
        childList: true,
        subtree: true
    });

    window.addEventListener("hashchange", onRoute);

    window.EduPathRoadmapControllerV25 = Object.freeze({
        version: VERSION,

        sync,

        getStatus() {
            return {
                Version: VERSION,
                Ready: !!binding && !destroyed,
                Busy: busy,
                Major: binding?.select.value || null,
                ProfileMajor: profileMajor(),
                ...stats,
                LastResult: structuredClone(lastResult),
                AutoSave: false,
                AutoGenerate: false,
                ProgressConnected: false
            };
        },

        destroy() {
            destroyed = true;

            observer.disconnect();

            window.removeEventListener("hashchange", onRoute);

            detach();

            delete window.EduPathRoadmapControllerV25;
        }
    });

    sync();

    console.log("[EP25] Roadmap Controller READY", VERSION);

})();
