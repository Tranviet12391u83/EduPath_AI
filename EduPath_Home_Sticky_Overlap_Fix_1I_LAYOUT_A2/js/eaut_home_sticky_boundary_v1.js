/* ===== EDUPATH_HOME_STICKY_BOUNDARY_V1 =====
 * Wrap ONLY the two added Home sidebars; the original Hero, Dashboard,
 * Daily Tasks, Analytics, full-width summary and Footer are untouched.
 * Native CSS sticky is then bounded by the tall, two-row sidebar wrapper.
 */
(() => {
  'use strict';
  if (window.EduPathHomeStickyBoundary) return;

  function setup() {
    const main = document.querySelector('main.eaut-container.ep-home-six-zone');
    const bottom = document.getElementById('epHomeBottomSidebar');
    const left = document.getElementById('epHomeLeftSidebar');
    const right = document.getElementById('epHomeRightSidebar');
    if (!main || !bottom || bottom.parentElement !== main || !left || !right) {
      console.warn('[EduPath Sticky Boundary] Home layout is not ready.');
      return;
    }

    function wrap(sidebar, id) {
      if (sidebar.parentElement?.id === id) return sidebar.parentElement;
      if (sidebar.parentElement !== main || document.getElementById(id)) {
        console.warn('[EduPath Sticky Boundary] Sidebar structure changed; no move:', id);
        return null;
      }
      const boundary = document.createElement('div');
      boundary.id = id;
      boundary.className = 'ep-hsb-boundary';
      boundary.dataset.epPage = 'home';
      boundary.setAttribute('role', 'presentation');
      main.insertBefore(boundary, sidebar);
      boundary.appendChild(sidebar);
      return boundary;
    }

    const l = wrap(left, 'epHomeLeftStickyBoundary');
    const r = wrap(right, 'epHomeRightStickyBoundary');
    if (!l || !r) return;

    // Existing Home Summary handles its dynamic Header offset using ResizeObserver.
    // No duplicated scrolling listener, no user data changes, no theme changes.
    window.EduPathHomeStickyBoundary = Object.freeze({ version: '1I_LAYOUT_A2' });
    console.info('[EduPath Sticky Boundary] READY — sidebars stop before bottom summary');
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', setup, { once: true });
  } else {
    setup();
  }
})();
/* ===== END EDUPATH_HOME_STICKY_BOUNDARY_V1 ===== */
