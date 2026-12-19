(() => {
    "use strict";

    const W = window;
    const D = document;

    if (W.EduPathRoadmapDashboardV24) return;

    const activeRoute = () =>
        /^#\/?roadmap(?:[/?]|$)/i.test(location.hash);

    const panel = D.createElement("section");
    panel.id = "epRoadmapDashboardV24";
    panel.hidden = true;

    const escape = value =>
        String(value ?? "").replace(
            /[&<>"']/g,
            c => ({
                "&": "&amp;",
                "<": "&lt;",
                ">": "&gt;",
                '"': "&quot;",
                "'": "&#39;"
            })[c]
        );

    const paths = {
        route: '<circle cx="6" cy="18" r="3"/><circle cx="18" cy="6" r="3"/><path d="M9 18h5a4 4 0 0 0 0-8h-4a4 4 0 0 1 0-8h5"/>',
        total: '<path d="m12 2 10 5-10 5L2 7l10-5ZM2 12l10 5 10-5M2 17l10 5 10-5"/>',
        done: '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
        clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
        skills: '<rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/>'
    };

    function icon(name,color,size=18) {
        return `
            <svg width="${size}" height="${size}"
                viewBox="0 0 24 24"
                fill="none"
                stroke="${color}"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true">
                ${paths[name]}
            </svg>
        `;
    }

    function collect() {
        const profile =
            W.EduPathStudentProfile?.load?.();

        const overview =
            W.EduPathSkillOverview?.getData?.();

        const rec =
            W.EduPathLearningRecommendations
                ?.getData?.();

        if (
            !profile?.studentId ||
            !profile?.major ||
            overview?.major !== profile.major ||
            !Array.isArray(overview?.groups) ||
            !overview.groups.length
        ) return null;

        const groups = overview.groups;

        if (!groups.every(g =>
            Number.isInteger(g.total) &&
            Number.isInteger(g.done) &&
            g.total >= 0 &&
            g.done >= 0 &&
            g.done <= g.total
        )) return null;

        const total = groups.reduce(
            (s,g) => s + g.total, 0
        );

        const completed = groups.reduce(
            (s,g) => s + g.done, 0
        );

        const remaining = total - completed;

        const percent = total
            ? completed / total * 100
            : 0;

        const candidate =
            rec?.remaining === remaining &&
            Array.isArray(rec?.tasks)
                ? rec.tasks[0]
                : null;

        const next =
            candidate &&
            remaining > 0 &&
            Number.isInteger(candidate.week) &&
            candidate.week > 0 &&
            typeof candidate.title === "string" &&
            groups.some(g =>
                g.name === candidate.skill &&
                g.done < g.total
            )
                ? candidate
                : null;

        return {
            major: profile.major,
            total,
            completed,
            remaining,
            percent,
            skillCount: groups.length,
            next
        };
    }

    function metric(label,value,symbol,color) {
        return `
            <div class="rd-card">
                <div class="rd-label">
                    ${icon(symbol,color)}
                    ${escape(label)}
                </div>
                <div class="rd-value"
                    style="color:${color}">
                    ${escape(value)}
                </div>
            </div>
        `;
    }

    let lastSignature = null;
    let renderCount = 0;
    let debounce = null;

    function refresh() {
        const renderer = D.getElementById(
            "epLegacyRoadmapRendererV1"
        );

        panel.hidden =
            !activeRoute() ||
            !renderer ||
            !renderer.getClientRects().length;

        if (panel.hidden) return;

        if (
            panel.parentElement !== renderer.parentElement ||
            panel.nextElementSibling !== renderer
        ) {
            renderer.before(panel);
        }

        const data = collect();
        const signature = JSON.stringify(data);

        if (signature === lastSignature) return;

        lastSignature = signature;
        renderCount++;

        if (!data) {
            panel.innerHTML = `
                <div class="rd-title">
                    Lộ trình học tập cá nhân
                </div>
                <div class="rd-description">
                    Chưa có dữ liệu lộ trình hợp lệ.
                    Hãy tạo hoặc khôi phục lộ trình học tập.
                </div>
            `;
            return;
        }

        const majorNames = {
            IT: "Công nghệ thông tin",
            THERMAL: "Công nghệ kỹ thuật nhiệt"
        };

        const majorName =
            majorNames[data.major] || data.major;

        const percentText =
            data.percent.toLocaleString("vi-VN", {
                maximumFractionDigits: 1
            }) + "%";

        const circumference = 2 * Math.PI * 48;

        const dash =
            circumference * data.percent / 100;

        panel.innerHTML = `
            <div class="rd-header">
                <div>
                    <div class="rd-eyebrow">
                        LEARNING WORKSPACE
                    </div>
                    <h2>Lộ trình học tập cá nhân</h2>
                    <div class="rd-subtitle">
                        ${escape(majorName)}
                    </div>
                </div>
                <div class="rd-logo">
                    ${icon("route","currentColor",26)}
                </div>
            </div>

            <div class="rd-metrics">
                ${metric(
                    "Tổng nhiệm vụ",
                    data.total,
                    "total",
                    "var(--rd-accent)"
                )}
                ${metric(
                    "Đã hoàn thành",
                    data.completed,
                    "done",
                    "var(--rd-green)"
                )}
                ${metric(
                    "Còn lại",
                    data.remaining,
                    "clock",
                    "var(--rd-amber)"
                )}
                ${metric(
                    "Nhóm kỹ năng",
                    data.skillCount,
                    "skills",
                    "var(--rd-blue)"
                )}
            </div>

            <div class="rd-card rd-progress">
                <svg class="rd-ring"
                    viewBox="0 0 120 120"
                    role="img"
                    aria-label="Tiến độ ${percentText}">

                    <circle cx="60" cy="60" r="48"
                        fill="none"
                        stroke="var(--rd-track)"
                        stroke-width="9"/>

                    <circle cx="60" cy="60" r="48"
                        fill="none"
                        stroke="var(--rd-accent)"
                        stroke-width="9"
                        stroke-linecap="round"
                        stroke-dasharray="${dash} ${circumference}"
                        transform="rotate(-90 60 60)"/>

                    <text x="60" y="58"
                        text-anchor="middle"
                        font-size="23"
                        font-weight="700"
                        fill="var(--rd-text)">
                        ${percentText}
                    </text>

                    <text x="60" y="75"
                        text-anchor="middle"
                        font-size="10"
                        fill="var(--rd-muted)">
                        Hoàn thành
                    </text>
                </svg>

                <div class="rd-progress-body">
                    <div class="rd-title">
                        Tiến độ tổng thể
                    </div>

                    <div class="rd-description">
                        Đã hoàn thành ${data.completed}
                        trên ${data.total} nhiệm vụ học tập.
                    </div>

                    <div class="rd-track">
                        <div class="rd-fill"
                            style="width:${data.percent}%">
                        </div>
                    </div>
                </div>
            </div>

            <div class="rd-card rd-next">
                <div class="rd-title">
                    Nhiệm vụ tiếp theo
                </div>

                ${data.next ? `
                    <div class="rd-task-meta">
                        TUẦN ${escape(data.next.week)}
                        · ${escape(data.next.skill)}
                    </div>
                    <div class="rd-task-text">
                        ${escape(data.next.title)}
                    </div>
                ` : `
                    <div class="rd-description">
                        ${data.total > 0 &&
                          data.remaining === 0
                            ? "Bạn đã hoàn thành lộ trình."
                            : "Chưa có đề xuất nhiệm vụ phù hợp."}
                    </div>
                `}
            </div>
        `;
    }

    function schedule() {
        clearTimeout(debounce);
        debounce = setTimeout(refresh,500);
    }

    D.addEventListener(
        "edupath:progress-updated",schedule
    );

    D.addEventListener(
        "edupath:mm-roadmap-saved",schedule
    );

    W.addEventListener("hashchange",refresh);
    W.addEventListener("pageshow",refresh);

    const timer = setInterval(refresh,1000);

    W.EduPathRoadmapDashboardV24 = {
        version: "24.02.B",
        preview: false,
        collect,
        refresh,
        getRenderCount: () => renderCount,

        destroy() {
            clearInterval(timer);
            clearTimeout(debounce);

            D.removeEventListener(
                "edupath:progress-updated",schedule
            );

            D.removeEventListener(
                "edupath:mm-roadmap-saved",schedule
            );

            W.removeEventListener(
                "hashchange",refresh
            );

            W.removeEventListener(
                "pageshow",refresh
            );

            panel.remove();

            delete W.EduPathRoadmapDashboardV24;
        }
    };

    refresh();

    console.log(
        "PASS - Roadmap Dashboard V24.02.B loaded"
    );
})();