/* ===== EDUPATH_HOME_STICKY_SUMMARY_V1 =====
 * Additive HOME-only enhancement for six-zone layout.
 * Updates previously added bottom area with real Roadmap summary.
 * Reads existing APIs only; no localStorage writes or model requests.
 */
(() => {
  'use strict';
  if (window.EduPathHomeStickySummary) return;

  const main = document.querySelector('main.eaut-container.ep-home-six-zone');
  const bottom = document.getElementById('epHomeBottomSidebar');
  const left = document.getElementById('epHomeLeftSidebar');
  const right = document.getElementById('epHomeRightSidebar');
  const header = document.querySelector('.eaut-header');
  if (!main || !bottom || !left || !right || !header || bottom.parentElement !== main) {
    console.warn('[EduPath Home Summary] Six-zone layout is missing; no changes applied.');
    return;
  }

  const create = (tag, className, value) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (value !== undefined) node.textContent = String(value);
    return node;
  };
  const headerGroup = create('div', 'ep-hl-heading ep-hls-heading');
  headerGroup.append(
    create('small', 'ep-hl-kicker', 'HỌC TẬP CÁ NHÂN HÓA'),
    create('h2', '', 'Tóm tắt học tập nhanh'),
    create('p', '', 'Thông tin từ lộ trình đang sử dụng, tự đồng bộ theo tiến độ.')
  );

  const definitions = [
    ['major', 'Ngành hiện tại'],
    ['duration', 'Thời lượng lộ trình'],
    ['remaining', 'Nhiệm vụ còn lại'],
    ['next', 'Tuần học tiếp theo']
  ];
  const values = new Map();
  const details = new Map();
  const metrics = create('dl', 'ep-hls-metrics');
  metrics.setAttribute('aria-label', 'Bốn chỉ số tóm tắt học tập');
  for (const [key, label] of definitions) {
    const card = create('div', `ep-hls-metric ep-hls-metric-${key}`);
    const term = create('dt', 'ep-hls-label', label);
    const value = create('dd', 'ep-hls-value', '—');
    const detail = create('span', 'ep-hls-detail', 'Chưa có dữ liệu');
    value.id = `epHls${key[0].toUpperCase()}${key.slice(1)}`;
    card.append(term, value, detail);
    metrics.appendChild(card);
    values.set(key, value);
    details.set(key, detail);
  }
  const note = create('p', 'ep-hls-note', 'Thông tin lấy từ hồ sơ, lộ trình và trạng thái nhiệm vụ đã lưu. Không phải dự đoán của AI.');
  const status = create('span', 'ep-hls-visually-hidden');
  status.id = 'epHlsStatus';
  status.setAttribute('role', 'status');
  status.setAttribute('aria-live', 'polite');
  bottom.replaceChildren(headerGroup, metrics, note, status);
  bottom.classList.add('ep-hls-ready');
  bottom.setAttribute('aria-label', 'Tóm tắt học tập nhanh');

  const formatInt = n => new Intl.NumberFormat('vi-VN', {maximumFractionDigits: 0}).format(n);
  const majorNames = {IT: 'Công nghệ thông tin', THERMAL: 'Công nghệ kỹ thuật Nhiệt'};
  const set = (key, val, detail) => {
    values.get(key).textContent = val;
    details.get(key).textContent = detail;
  };
  const empty = (major, reason) => {
    set('major', major ? majorNames[major] : '—', major ? 'Ngành trong hồ sơ' : 'Chưa chọn ngành');
    set('duration', '—', reason);
    set('remaining', '—', reason);
    set('next', '—', reason);
    status.textContent = reason;
  };

  function refresh() {
    try {
      const controller = window.EduPathDashboardController;
      const store = window.EduPathRoadmapStore;
      if (typeof controller?.getDashboardData !== 'function' || typeof store?.load !== 'function') {
        empty(null, 'Chưa thể đọc dữ liệu lộ trình');
        return;
      }
      const dashboard = controller.getDashboardData();
      const major = dashboard?.major;
      if (!Object.prototype.hasOwnProperty.call(majorNames, major)) {
        empty(null, 'Chưa có hồ sơ hợp lệ');
        return;
      }
      if (dashboard.status !== 'READY' || !dashboard.summary) {
        empty(major, 'Chưa có lộ trình hợp lệ');
        return;
      }
      const summary = dashboard.summary;
      const record = store.load(major);
      const total = Number(summary.total);
      const completed = Number(summary.completed);
      const weeks = record?.roadmap?.weeks;
      if (!record || record.planId !== summary.planId || !Array.isArray(weeks) || !weeks.length ||
          !Number.isSafeInteger(total) || total <= 0 || !Number.isSafeInteger(completed) ||
          completed < 0 || completed > total) {
        empty(major, 'Dữ liệu lộ trình chưa nhất quán');
        return;
      }
      const validWeekIds = weeks.map(w => Number(w?.week ?? w?.week_number));
      if (validWeekIds.some(n => !Number.isSafeInteger(n) || n < 1) ||
          (new Set(validWeekIds)).size !== validWeekIds.length) {
        empty(major, 'Dữ liệu tuần học chưa hợp lệ');
        return;
      }
      const remaining = total - completed;
      let nextWeek;
      if (remaining === 0) {
        nextWeek = 'Hoàn thành';
      } else {
        const raw = summary.nextWeek && typeof summary.nextWeek === 'object'
          ? (summary.nextWeek.week ?? summary.nextWeek.weekNumber)
          : summary.nextWeek;
        const parsed = Number(raw);
        nextWeek = Number.isSafeInteger(parsed) && validWeekIds.includes(parsed)
          ? `Tuần ${parsed}` : '—';
      }
      set('major', majorNames[major], 'Ngành đang sử dụng');
      set('duration', `${formatInt(weeks.length)} tuần`, 'Theo lộ trình đã lưu');
      set('remaining', formatInt(remaining), `Trên ${formatInt(total)} nhiệm vụ`);
      set('next', nextWeek, remaining === 0 ? 'Đã hoàn thành mọi nhiệm vụ' : 'Theo nhiệm vụ chưa hoàn thành');
      status.textContent = `Đã cập nhật tóm tắt: ${remaining} nhiệm vụ còn lại.`;
    } catch (error) {
      console.warn('[EduPath Home Summary] Không thể đồng bộ:', error);
      empty(null, 'Không thể đọc dữ liệu hiện tại');
    }
  }

  function syncHeaderOffset() {
    // Header is already sticky in the existing design; measure it instead of hardcoding.
    const height = Math.max(0, Math.ceil(header.getBoundingClientRect().height));
    main.style.setProperty('--ep-hls-top', `${height + 14}px`);
  }
  if (typeof ResizeObserver === 'function') {
    const ro = new ResizeObserver(syncHeaderOffset);
    ro.observe(header);
  }
  window.addEventListener('resize', syncHeaderOffset, {passive: true});
  window.addEventListener('pageshow', () => {syncHeaderOffset(); refresh();});
  window.addEventListener('hashchange', refresh);
  window.addEventListener('focus', refresh);
  window.addEventListener('storage', refresh);
  window.addEventListener('edupath:progress-updated', refresh);
  window.addEventListener('edupath:roadmap-updated', refresh);

  // Dashboard rerenders after profile/roadmap updates; observe only the four numbers.
  const watcher = new MutationObserver(refresh);
  for (const id of ['dashboardMajorBadge','dashboardTotalTasks','dashboardCompletedTasks','dashboardNextWeek']) {
    const target = document.getElementById(id);
    if (target) watcher.observe(target, {subtree:true, childList:true, characterData:true});
  }
  syncHeaderOffset();
  refresh();
  window.EduPathHomeStickySummary = Object.freeze({refresh, version:'1I_LAYOUT_A'});
  console.info('[EduPath Home Summary] READY — sticky sidebars + true roadmap summary');
})();
/* ===== END EDUPATH_HOME_STICKY_SUMMARY_V1 ===== */
