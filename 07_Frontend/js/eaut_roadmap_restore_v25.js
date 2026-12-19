(() => {
    "use strict";

    const VERSION = "25.02.H.8.B";

    window.EduPathRoadmapRestoreV25
        ?.destroy?.();

    const I = window.EduPathAccountIsolationV25;
    const S = window.EduPathRoadmapStoreV25;
    const R = window.EduPathRoadmapRendererV25;
    const P = window.EduPathRoadmapPageV25;
    const U = window.EduPathRoadmapTasksV25;

    if (![I,S,R,P,U].every(Boolean)) {
        console.error("[EP25 Restore] Dependencies missing");
        return;
    }

    const ID = "epRoadmapRendererV25";
    const MARKER = "epSavedRoadmapAnchorV25";

    let marker = null;
    let ownedPanel = null;
    let signature = null;
    let dismissed = null;
    let scheduled = false;
    let destroyed = false;
    let reason = "INITIAL";
    let lastError = null;

    const stats = {
        MountCount:0,
        UnmountCount:0,
        RestoreCount:0,
        Errors:0
    };

    function visible(node) {

        if (!node?.isConnected ||
            !node.getClientRects().length) {
            return false;
        }

        for (
            let p = node;
            p;
            p = p.parentElement
        ) {

            const css = getComputedStyle(p);

            if (
                p.hidden ||
                css.display === "none" ||
                css.visibility === "hidden" ||
                css.visibility === "collapse"
            ) return false;
        }

        return true;
    }

    function findAnchor() {

        return [
            document.getElementById(
                "epRoadmapDashboardV24"
            ),
            document.getElementById(
                "epLegacyRoadmapRendererV1"
            )
        ].find(visible) || null;
    }

    function unmount() {

        const panel =
            document.getElementById(ID);

        if (
            ownedPanel &&
            panel === ownedPanel
        ) {
            R.unmount();
        }

        if (marker || ownedPanel) {
            stats.UnmountCount++;
        }

        marker?.remove();

        marker = null;
        ownedPanel = null;
        signature = null;
    }

    function getScope() {

        if (location.hash !== "#roadmap") {

            reason = "OTHER_ROUTE";

            return null;
        }

        const context = I.currentContext();

        if (!I.validContext(context)) {

            reason = "NO_ACTIVE_STUDENT";

            return null;
        }

        // Existing preview has priority.

        if (P.getPlan()) {

            reason = "PREVIEW_PRIORITY";

            return null;
        }

        const record = S.load();

        if (!record) {

            reason = "NO_SAVED_ROADMAP";

            return null;
        }

        if (
            !I.ownsRecord(context,record) ||
            record.roadmap.major_id !== context.majorId ||
            record.roadmap.roadmap_fingerprint !== record.planId
        ) {
            throw new Error("Saved roadmap ownership mismatch");
        }

        R.validatePlan(record.roadmap);

        const anchor = findAnchor();

        if (!anchor) {

            reason = "WAITING_FOR_ANCHOR";

            return null;
        }

        return {
            context,
            record,
            anchor,
            signature:JSON.stringify([
                context.studentId,
                context.majorId,
                record.planId,
                record.savedAt
            ])
        };
    }

    function mount(scope) {

        if (
            !I.isCurrent(scope.context) ||
            location.hash !== "#roadmap" ||
            P.getPlan()
        ) return false;

        const existing =
            document.getElementById(ID);

        if (existing) {

            reason = "EXTERNAL_RENDERER_PRESENT";

            return false;
        }

        marker = document.createElement("div");

        marker.id = MARKER;

        marker.className =
            "ep25-roadmap-page-anchor";

        scope.anchor.before(marker);

        R.render(
            structuredClone(scope.record.roadmap),
            {
                anchor:marker,
                majorName:scope.context.majorId,
                synthetic:false
            }
        );

        ownedPanel = document.getElementById(ID);

        if (
            !ownedPanel ||
            ownedPanel.previousElementSibling !== marker ||
            ownedPanel.dataset.major !== scope.context.majorId ||
            ownedPanel.dataset.fingerprint !== scope.record.planId
        ) {
            throw new Error("Restored renderer mismatch");
        }

        signature = scope.signature;

        ownedPanel.dataset.epRestoreV25 = "saved";

        const notice = ownedPanel.querySelector(
            ".ep25-notice"
        );

        if (notice) {

            notice.textContent =
                "L\u1ed9 tr\u00ecnh \u0111\u00e3 l\u01b0u - Ti\u1ebfn \u0111\u1ed9 c\u00e1 nh\u00e2n";
        }

        const close = [...ownedPanel.children]
            .find(node =>
                node.tagName === "BUTTON"
            );

        if (close) {

            close.textContent =
                "\u0110\u00f3ng l\u1ed9 tr\u00ecnh";

            close.addEventListener(
                "click",
                event => {

                    if (event.isTrusted) {

                        dismissed = signature;
                    }
                },
                {capture:true}
            );
        }

        stats.MountCount++;
        stats.RestoreCount++;

        reason = "RESTORED";

        U.sync();

        return true;
    }

    function sync() {

        if (destroyed) return false;

        try {

            const scope = getScope();

            if (!scope) {

                unmount();

                return false;
            }

            if (dismissed === scope.signature) {

                unmount();

                reason = "DISMISSED";

                return false;
            }

            if (
                ownedPanel?.isConnected &&
                marker?.isConnected &&
                ownedPanel.previousElementSibling === marker &&
                marker.parentElement === scope.anchor.parentElement &&
                signature === scope.signature &&
                visible(ownedPanel)
            ) {

                reason = "RESTORED";

                lastError = null;

                return true;
            }

            unmount();

            const result = mount(scope);

            lastError = null;

            return result;

        } catch (error) {

            const message = String(
                error?.message || error
            );

            if (lastError !== message) {

                stats.Errors++;

                console.error(
                    "[EP25 Restore]",
                    error
                );
            }

            lastError = message;

            reason = "ERROR";

            unmount();

            return false;
        }
    }

    function schedule() {

        if (destroyed || scheduled) return;

        scheduled = true;

        requestAnimationFrame(() => {

            scheduled = false;

            sync();
        });
    }

    function onRoute() {

        dismissed = null;

        unmount();

        schedule();
    }

    function onProfile() {

        dismissed = null;

        unmount();

        schedule();
    }

    function onStorage(event) {

        const context = I.currentContext();

        const key = I.validContext(context)
            ? I.makeKey("current",context)
            : null;

        if (
            event.key === null ||
            event.key === key ||
            /profile/i.test(event.key || "")
        ) {

            schedule();
        }
    }

    const observer =
        new MutationObserver(schedule);

    observer.observe(
        document.documentElement,
        {
            childList:true,
            subtree:true,
            attributes:true,
            attributeFilter:["hidden"]
        }
    );

    window.addEventListener(
        "hashchange",onRoute
    );

    window.addEventListener(
        "edupath:profile-updated",onProfile
    );

    window.addEventListener(
        "edupath:v25:roadmap-generated",schedule
    );

    window.addEventListener(
        "storage",onStorage
    );

    // EP_PERSONAL_FIX01C1
    window.addEventListener(
        "edupath:v25:roadmap-saved",schedule
    );

    const timer = setInterval(schedule,500);

    window.EduPathRoadmapRestoreV25 =
        Object.freeze({

            version:VERSION,

            sync,

            reopen() {

                dismissed = null;

                return sync();
            },

            getStatus() {

                return {
                    Version:VERSION,
                    Ready:!destroyed,
                    Route:location.hash,

                    Mounted:
                        !!ownedPanel?.isConnected,

                    Reason:reason,

                    LastError:lastError,

                    SupportedMajors:
                        I.getMajors().length,

                    PreviewPriority:true,

                    OwnershipScoped:true,

                    SavedRoadmapOnly:true,

                    ReadOnly:true,

                    AutoSave:false,

                    AutoGenerate:false,

                    LegacyModified:false,

                    ...stats
                };
            },

            destroy() {

                destroyed = true;

                observer.disconnect();

                clearInterval(timer);

                window.removeEventListener(
                    "edupath:v25:roadmap-saved",schedule
                );

                window.removeEventListener(
                    "hashchange",onRoute
                );

                window.removeEventListener(
                    "edupath:profile-updated",onProfile
                );

                window.removeEventListener(
                    "edupath:v25:roadmap-generated",schedule
                );

                window.removeEventListener(
                    "storage",onStorage
                );

                unmount();

                delete window.EduPathRoadmapRestoreV25;
            }
        });

    schedule();

    console.log(
        "[EduPath] Persistent Roadmap Restore READY",
        VERSION
    );

})();