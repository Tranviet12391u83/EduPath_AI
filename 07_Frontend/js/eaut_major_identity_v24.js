(() => {
    "use strict";

    const W = window;
    const D = document;

    if (W.EduPathMajorIdentityV24) return;

    const version = "24.03.E2";

    let original = null;
    let wrapper = null;
    let name = null;
    let updateCount = 0;
    let running = false;

    const active = () =>
        /^#\/?roadmap(?:[/?]|$)/i.test(location.hash);

    const normalize = value =>
        String(value || "").trim().replace(/\s+/g," ");

    function clear() {
        original?.classList.remove("ep24-major-original");
        wrapper?.remove();

        original = null;
        wrapper = null;
        name = null;
    }

    function locate() {
        const card = D.getElementById("majorSelect")
            ?.closest(".eaut-card");

        if (!card) return null;

        const node = [...card.querySelectorAll("*")]
            .find(n =>
                n.children.length === 0 &&
                normalize(n.textContent)
                    .startsWith("Chuyên ngành chính:")
            );

        return node || null;
    }

    function createCard(node) {
        wrapper = D.createElement("div");

        wrapper.id = "epMajorIdentityV24";
        wrapper.className = "ep24-major-identity";

        const icon = D.createElement("span");

        icon.className = "ep24-major-icon";
        icon.setAttribute("aria-hidden","true");

        icon.innerHTML = `
            <svg width="27" height="27"
                 viewBox="0 0 24 24"
                 fill="none"
                 stroke="currentColor"
                 stroke-width="1.7"
                 stroke-linecap="round"
                 stroke-linejoin="round">
                <path d="M2 10l10-5 10 5-10 5-10-5Z"/>
                <path d="M6 12v5c3 3 9 3 12 0v-5"/>
                <path d="M22 10v6"/>
            </svg>
        `;

        const check = D.createElement("span");

        check.className = "ep24-major-check";
        check.setAttribute("aria-hidden","true");

        check.innerHTML = `
            <svg width="23" height="23"
                 viewBox="0 0 24 24"
                 fill="none"
                 stroke="currentColor"
                 stroke-width="1.7"
                 stroke-linecap="round"
                 stroke-linejoin="round">
                <circle cx="12" cy="12" r="9"/>
                <path d="m8 12 3 3 5-6"/>
            </svg>
        `;

        name = D.createElement("span");

        wrapper.append(icon,name,check);

        original = node;

        node.after(wrapper);

        node.classList.add("ep24-major-original");
    }

    function sync() {
        if (running || !active()) return false;

        running = true;

        try {
            const node = locate();

            if (!node) {
                clear();
                return false;
            }

            const major = normalize(node.textContent)
                .replace(/^Chuyên ngành chính:\s*/,"")
                .trim();

            if (!major) {
                clear();
                return false;
            }

            if (
                original !== node ||
                !wrapper?.isConnected
            ) {
                clear();
                createCard(node);
            }

            if (name.textContent !== major) {
                name.textContent = major;
                updateCount++;
            }

            if (node.nextElementSibling !== wrapper) {
                node.after(wrapper);
            }

            if (!node.classList.contains(
                "ep24-major-original"
            )) {
                node.classList.add(
                    "ep24-major-original"
                );
            }

            return true;

        } finally {
            running = false;
        }
    }

    function getStatus() {
        return {
            version,
            major:name?.textContent || null,
            visible:
                !!wrapper?.getClientRects().length &&
                getComputedStyle(wrapper).visibility
                    === "visible",
            originalPreserved:
                !!original?.isConnected &&
                normalize(original.textContent)
                    .startsWith("Chuyên ngành chính:"),
            unique:D.querySelectorAll(
                "#epMajorIdentityV24"
            ).length === 1,
            updateCount
        };
    }

    const observer = new MutationObserver(sync);

    observer.observe(D.documentElement,{
        childList:true,
        characterData:true,
        subtree:true
    });

    W.addEventListener("hashchange",sync);
    W.addEventListener("pageshow",sync);

    W.EduPathMajorIdentityV24 = {
        version,
        preview:false,
        sync,
        getStatus,

        destroy() {
            observer.disconnect();

            W.removeEventListener("hashchange",sync);
            W.removeEventListener("pageshow",sync);

            clear();

            delete W.EduPathMajorIdentityV24;
        }
    };

    sync();

    console.log(
        "PASS - Major Identity V24.03.E2 loaded"
    );
})();