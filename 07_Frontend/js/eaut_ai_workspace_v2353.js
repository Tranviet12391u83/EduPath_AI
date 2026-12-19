(() => {
    "use strict";

    const VERSION = "23.53.C3";

    const definitions = [
        ["Tổng quan", "ep-ai-dashboard-v2348"],
        ["Dữ liệu học thuật", "epStudentAcademicDataForm"],
        ["Đánh giá kỹ năng", "epUnifiedAssessmentV2350"],
        ["Biểu đồ năng lực", "epSkillAnalyticsV2351"],
        ["Phân tích tổng hợp", "epIntelligentAnalysisV2352"],
        ["Machine Learning", "epMLIntegrationV2352"],
        ["Đề xuất cá nhân hóa", "epPersonalizedRecommendationsV2353"],
        ["Nhiệm vụ ưu tiên", "epSmartTasksV2353"],
        ["Dữ liệu nâng cao", "epAdvancedAcademicV2352"]
    ];

    const groups = [
        ["Dữ liệu đầu vào", [0, 1, 2]],
        ["Phân tích thông minh", [3, 4, 5]],
        ["Kế hoạch học tập", [6, 7]],
        ["Công cụ", [8]]
    ];

    const icons = [
        '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',

        '<rect x="5" y="4" width="14" height="17" rx="2"/><rect x="9" y="2" width="6" height="4" rx="1"/><path d="M9 11h6M9 15h6"/>',

        '<path d="m3 6 2 2 4-4M12 6h9M3 13l2 2 4-4M12 13h9M3 20l2 2 4-4M12 20h9"/>',

        '<path d="M3 3v18h18M7 16v-5M12 16V6M17 16V9"/>',

        '<path d="M12 18V6M12 6a4 4 0 0 0-8 0v3a4 4 0 0 0 0 7 4 4 0 0 0 8 2M12 6a4 4 0 0 1 8 0v3a4 4 0 0 1 0 7 4 4 0 0 1-8 2M4 9h4M16 9h4"/>',

        '<circle cx="12" cy="5" r="3"/><circle cx="5" cy="19" r="3"/><circle cx="19" cy="19" r="3"/><path d="m10 8-4 8m8-8 4 8M8 19h8"/>',

        '<path d="m12 3 2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5L12 3Z"/>',

        '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="m7 12 3 3 7-7"/>',

        '<path d="M4 7h16M4 12h16M4 17h16"/><circle cx="8" cy="7" r="2" fill="currentColor"/><circle cx="16" cy="12" r="2" fill="currentColor"/><circle cx="10" cy="17" r="2" fill="currentColor"/>'
    ];

    function el(tag, text, cls) {
        const node = document.createElement(tag);

        if (text) node.textContent = text;
        if (cls) node.className = cls;

        return node;
    }

    function icon(index) {
        const svg = document.createElementNS(
            "http://www.w3.org/2000/svg", "svg"
        );

        const attrs = {
            viewBox: "0 0 24 24",
            width: "18",
            height: "18",
            fill: "none",
            stroke: "currentColor",
            "stroke-width": "1.7",
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
            "aria-hidden": "true"
        };

        Object.entries(attrs).forEach(([k,v]) =>
            svg.setAttribute(k,v)
        );

        svg.innerHTML = icons[index];

        return svg;
    }

    function activeRoute() {
        const route = location.hash
            .replace(/^#\/?/, "")
            .split(/[/?]/)[0]
            .toLowerCase();

        return ["analysis", "ai"].includes(route);
    }

    function mount() {
        const root = document.getElementById(
            "epAIAnalysisPage"
        );

        const sidebar = document.getElementById(
            "ep-ai-shortcuts-v2348"
        );

        if (!root || !sidebar) return false;

        const targets = definitions.map(
            ([label,id]) => ({
                label,
                id,
                node: document.getElementById(id)
            })
        );

        if (targets.some(t =>
            !t.node || !root.contains(t.node)
        )) return false;

        if (window.EduPathAIWorkspaceV2353) {
            return true;
        }

        const original = [...sidebar.childNodes];
        const marked = new Map();

        function mark(node, cls) {
            if (!node.classList.contains(cls)) {
                node.classList.add(cls);

                if (!marked.has(node)) {
                    marked.set(node, []);
                }

                marked.get(node).push(cls);
            }
        }

        const nav = el("nav");
        nav.id = "ep2353c-navigation";

        nav.setAttribute(
            "aria-label", "Lối tắt phân tích AI"
        );

        const header = el(
            "div", "", "ep-nav-header"
        );

        const logo = el(
            "div", "", "ep-nav-logo"
        );

        logo.appendChild(icon(4));

        const heading = el("div");

        heading.append(
            el("strong", "AI Workspace"),
            el("small", "Phân tích học tập")
        );

        header.append(logo, heading);
        nav.appendChild(header);

        const buttons = new Map();

        let activeId = null;
        let lockedUntil = 0;

        function setActive(id) {
            activeId = id;

            buttons.forEach((button,key) => {
                button.dataset.active =
                    String(key === id);

                if (key === id) {
                    button.setAttribute(
                        "aria-current", "location"
                    );
                } else {
                    button.removeAttribute(
                        "aria-current"
                    );
                }
            });
        }

        function navigate(id) {
            if (!activeRoute()) return false;

            const node = document.getElementById(id);

            if (!node || !root.contains(node)) {
                return false;
            }

            if (node.tagName === "DETAILS") {
                node.open = true;
            }

            lockedUntil = Date.now() + 1000;

            setActive(id);

            node.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

            return true;
        }

        groups.forEach(([name,indexes]) => {
            const group = el(
                "div", "", "ep-nav-group"
            );

            group.appendChild(el(
                "div", name, "ep-nav-group-title"
            ));

            indexes.forEach(index => {
                const item = targets[index];

                const button = el("button");

                button.type = "button";
                button.dataset.target = item.id;

                button.append(
                    icon(index),
                    el(
                        "span",
                        item.label,
                        "ep-nav-label"
                    )
                );

                button.addEventListener(
                    "click", event => {
                        event.preventDefault();
                        event.stopPropagation();
                        navigate(item.id);
                    }
                );

                buttons.set(item.id, button);

                group.appendChild(button);
            });

            nav.appendChild(group);
        });

        const footer = el(
            "div", "", "ep-nav-footer"
        );

        const dot = el(
            "span", "", "ep-nav-online"
        );

        const status = el(
            "span", "Đang chờ dữ liệu"
        );

        footer.append(dot,status);
        nav.appendChild(footer);

        sidebar.replaceChildren(nav);

        function syncStatus() {
            const engine =
                window.EduPathAutoAnalysisV2353;

            const state = engine?.getState?.();

            const ready =
                !!state?.analysisGenerated &&
                !!state?.recommendationGenerated;

            dot.dataset.ready = String(ready);

            status.textContent = !engine
                ? "Chưa kết nối phân tích"
                : ready
                    ? "Phân tích đã cập nhật"
                    : "Đang chờ dữ liệu";
        }

        function syncLayout() {
            targets.forEach(item => {
                const node =
                    document.getElementById(item.id);

                if (node && root.contains(node)) {
                    mark(node,"ep2353c-target");

                    if (
                        item.id !==
                        "epStudentAcademicDataForm"
                    ) {
                        mark(
                            node,
                            "ep2353c-unified-panel"
                        );
                    }
                }
            });

            const academic = document.getElementById(
                "ep-academic-dashboard-v2349"
            );

            if (academic && root.contains(academic)) {
                mark(
                    academic,
                    "ep2353c-unified-panel"
                );
            }

            const headings = [
                ...root.querySelectorAll(
                    "h1,h2,h3,h4,h5,strong"
                )
            ].filter(node =>
                node.textContent.trim() ===
                "Biểu đồ xác suất học thuật"
            );

            headings.forEach(heading => {
                let node = heading.parentElement;

                for (
                    let depth = 0;
                    node && node !== root && depth < 5;
                    depth++, node = node.parentElement
                ) {
                    if (node.classList.contains(
                        "ep2353c-probability-card"
                    )) break;

                    const color =
                        getComputedStyle(node)
                            .backgroundColor;

                    const rgb = color.match(
                        /[\d.]+/g
                    )?.map(Number);

                    if (
                        rgb &&
                        rgb.length >= 3 &&
                        rgb.slice(0,3).every(v => v >= 235) &&
                        (rgb.length === 3 || rgb[3] > .8)
                    ) {
                        mark(
                            node,
                            "ep2353c-probability-card"
                        );

                        break;
                    }
                }
            });
        }

        function updateActive() {
            if (
                !activeRoute() ||
                Date.now() < lockedUntil
            ) return;

            const visible = targets.map(item => ({
                id: item.id,
                node: document.getElementById(item.id)
            })).filter(item =>
                item.node &&
                item.node.getClientRects().length > 0
            ).map(item => ({
                id: item.id,
                top: item.node
                    .getBoundingClientRect().top
            }));

            if (!visible.length) return;

            visible.sort((a,b) => a.top-b.top);

            const passed = visible.filter(
                item => item.top <= 170
            );

            setActive(
                passed.length
                    ? passed[passed.length-1].id
                    : visible[0].id
            );
        }

        let frame = null;

        function onScroll() {
            if (frame !== null) return;

            frame = requestAnimationFrame(() => {
                frame = null;
                updateActive();
            });
        }

        function sync() {
            if (!activeRoute()) return;

            syncLayout();
            syncStatus();
            updateActive();
        }

        window.addEventListener(
            "scroll", onScroll, true
        );

        window.addEventListener(
            "resize", onScroll
        );

        window.addEventListener(
            "hashchange", sync
        );

        const watcher = setInterval(sync, 1000);

        window.EduPathAIWorkspaceV2353 = {
            version: VERSION,
            preview: false,
            navigate,
            sync,

            getActive: () => activeId,

            getItems: () => definitions.map(
                ([label,id],index) => ({
                    number: index + 1,
                    label,
                    id
                })
            ),

            getStatus() {
                return {
                    shortcuts: buttons.size,

                    groups: nav.querySelectorAll(
                        ".ep-nav-group"
                    ).length,

                    panels: root.querySelectorAll(
                        ".ep2353c-unified-panel"
                    ).length,

                    probabilityCards:
                        root.querySelectorAll(
                            ".ep2353c-probability-card"
                        ).length,

                    theme: document.documentElement
                        .getAttribute("data-ep-theme")
                };
            },

            destroy() {
                clearInterval(watcher);

                if (frame !== null) {
                    cancelAnimationFrame(frame);
                }

                window.removeEventListener(
                    "scroll",onScroll,true
                );

                window.removeEventListener(
                    "resize",onScroll
                );

                window.removeEventListener(
                    "hashchange",sync
                );

                marked.forEach((classes,node) => {
                    classes.forEach(cls =>
                        node.classList.remove(cls)
                    );
                });

                sidebar.replaceChildren(...original);

                delete window.EduPathAIWorkspaceV2353;
            }
        };

        sync();

        console.log("[EP2353C3] AI Workspace READY");

        return true;
    }

    function start() {
        let timer;

        const observer = new MutationObserver(attempt);

        function attempt() {
            if (mount()) {
                observer.disconnect();
                clearInterval(timer);
            }
        }

        observer.observe(document.body, {
            childList: true,
            subtree: true
        });

        timer = setInterval(attempt,500);

        attempt();
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",start,{once:true}
        );
    } else {
        start();
    }
})();