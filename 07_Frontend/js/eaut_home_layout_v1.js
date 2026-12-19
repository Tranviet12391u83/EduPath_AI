/* ===== EDUPATH_HOME_LAYOUT_V1 =====
 * Additive six-zone HOME layout. Preserves #home and #personalDashboardSection,
 * SPA navigation, all existing dashboard/task/analytics elements and theme logic.
 * No localStorage writes, model calls or fabricated statistics.
 */
(() => {
  'use strict';
  if (window.EduPathHomeLayout) return;
  const main = document.querySelector('main.eaut-container');
  const hero = document.getElementById('home');
  const dashboard = document.getElementById('personalDashboardSection');
  if (!main || !hero || !dashboard || hero.parentElement !== main || dashboard.parentElement !== main) {
    console.warn('[EduPath Home Layout] Expected original home sections not found. Nothing changed.');
    return;
  }

  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = String(text);
    return node;
  };
  const heading = (kicker, title, desc) => {
    const group = el('div', 'ep-hl-heading');
    group.append(el('small', 'ep-hl-kicker', kicker), el('h2', '', title));
    if (desc) group.append(el('p', '', desc));
    return group;
  };
  const pageLink = (title, hash, caption) => {
    const link = el('a', 'ep-hl-link');
    link.href = hash;
    link.append(el('span', 'ep-hl-link-text', title));
    if (caption) link.append(el('small', '', caption));
    return link;
  };
  const jumpButton = (title, targetId) => {
    const button = el('button', 'ep-hl-jump', title);
    button.type = 'button';
    button.dataset.epHlJump = targetId;
    return button;
  };

  const left = el('aside', 'ep-hl-aside ep-hl-left');
  left.id = 'epHomeLeftSidebar';
  left.dataset.epPage = 'home';
  left.setAttribute('aria-label', 'Điều hướng trong trang chủ');
  left.appendChild(heading('LỐI TẮT', 'Khám phá trang chủ', 'Đi thẳng đến phần bạn cần.'));
  const jumps = el('div', 'ep-hl-jumps');
  jumps.append(
    jumpButton('Giới thiệu lộ trình', 'home'),
    jumpButton('Tổng quan học tập', 'personalDashboardSection'),
    jumpButton('Việc cần làm tiếp theo', 'epDailyTasks'),
    jumpButton('Hoạt động học tập', 'epLearningAnalytics')
  );
  left.appendChild(jumps);
  left.appendChild(el('p', 'ep-hl-mini-note', 'Các mục được giữ nguyên theo tiến độ phát triển của EduPath AI.'));

  const right = el('aside', 'ep-hl-aside ep-hl-right');
  right.id = 'epHomeRightSidebar';
  right.dataset.epPage = 'home';
  right.setAttribute('aria-label', 'Thông tin lộ trình hiện tại');
  right.appendChild(heading('HỌC TẬP', 'Lộ trình của bạn', 'Tóm tắt từ Dashboard đang sử dụng.'));
  const summary = el('div', 'ep-hl-summary');
  const summaryMajor = el('span', 'ep-hl-summary-major', 'Chưa có ngành học');
  summaryMajor.id = 'epHlMajor';
  const summaryProgress = el('strong', 'ep-hl-summary-progress', '—');
  summaryProgress.id = 'epHlProgress';
  const summaryDetail = el('p', 'ep-hl-summary-detail', 'Chưa có dữ liệu tiến độ hợp lệ.');
  summaryDetail.id = 'epHlDetail';
  const track = el('div', 'ep-hl-progress-track');
  const fill = el('div', 'ep-hl-progress-fill');
  fill.id = 'epHlProgressFill';
  fill.style.width = '0%';
  track.appendChild(fill);
  track.setAttribute('role', 'progressbar');
  track.setAttribute('aria-label', 'Tiến độ học tập từ Dashboard');
  track.setAttribute('aria-valuemin', '0');
  track.setAttribute('aria-valuemax', '100');
  track.setAttribute('aria-valuenow', '0');
  summary.append(summaryMajor, summaryProgress, summaryDetail, track);
  right.append(summary, pageLink('Mở lộ trình', '#roadmap'), pageLink('Xem tiến độ', '#progress'));
  right.appendChild(el('p', 'ep-hl-mini-note', 'Số liệu được lấy từ Dashboard, không phải bản dự đoán của AI.'));

  const lower = el('section', 'ep-hl-bottom');
  lower.id = 'epHomeBottomSidebar';
  lower.dataset.epPage = 'home';
  lower.setAttribute('aria-label', 'Các khu vực khác của EduPath AI');
  const lowerHead = heading('KHÁM PHÁ THÊM', 'Các khu vực học tập', 'Các trang hiện có của EduPath AI.');
  const lowerLinks = el('div', 'ep-hl-bottom-links');
  lowerLinks.append(
    pageLink('Hồ sơ', '#profile', 'Thông tin sinh viên'),
    pageLink('Phân tích AI', '#analysis', 'Phân tích học tập'),
    pageLink('Lộ trình', '#roadmap', 'Kế hoạch theo ngành'),
    pageLink('Tiến độ', '#progress', 'Theo dõi nhiệm vụ')
  );
  lower.append(lowerHead, lowerLinks);

  const footer = el('footer', 'ep-hl-footer');
  footer.id = 'epHomeFooter';
  footer.dataset.epPage = 'home';
  const leftFooter = el('div', 'ep-hl-footer-brand');
  leftFooter.append(el('strong', '', 'EduPath AI'), el('small', '', 'EAUT Edition · Học tập theo lộ trình cá nhân hóa'));
  footer.append(leftFooter, pageLink('Giới thiệu dự án', '#about'));

  // Append new areas as direct siblings. SPA CSS works only with direct children.
  // Original sections keep their exact elements, IDs, children, and JS bindings.
  main.append(left, right, lower, footer);
  main.classList.add('ep-home-six-zone');

  const refresh = () => {
    const majorRaw = document.getElementById('dashboardMajorBadge')?.textContent?.trim();
    const done = Number(document.getElementById('dashboardCompletedTasks')?.textContent?.trim());
    const total = Number(document.getElementById('dashboardTotalTasks')?.textContent?.trim());
    const progressRaw = document.getElementById('dashboardProgressPercent')?.textContent?.trim();
    const percentage = Number((progressRaw || '').replace('%', '').trim());
    const isValid = Boolean(majorRaw && majorRaw !== '--' && Number.isFinite(total) && total > 0 &&
      Number.isFinite(done) && done >= 0 && done <= total && Number.isFinite(percentage) &&
      percentage >= 0 && percentage <= 100);
    summaryMajor.textContent = majorRaw === 'IT' ? 'Công nghệ thông tin' :
      majorRaw === 'THERMAL' ? 'Công nghệ kỹ thuật nhiệt' : 'Chưa có ngành học';
    if (!isValid) {
      summaryProgress.textContent = '—';
      summaryDetail.textContent = 'Chưa có lộ trình hoặc dữ liệu tiến độ hợp lệ.';
      fill.style.width = '0%';
      track.setAttribute('aria-valuenow', '0');
      return;
    }
    summaryProgress.textContent = `${percentage.toLocaleString('vi-VN', { maximumFractionDigits: 1 })}%`;
    summaryDetail.textContent = `${done}/${total} nhiệm vụ đã hoàn thành`;
    fill.style.width = `${percentage}%`;
    track.setAttribute('aria-valuenow', String(percentage));
  };

  // Only watch original dashboard output fields, not the entire subtree; no observer loop.
  const watched = ['dashboardMajorBadge', 'dashboardCompletedTasks', 'dashboardTotalTasks', 'dashboardProgressPercent'];
  const observer = new MutationObserver(refresh);
  watched.forEach(id => {
    const target = document.getElementById(id);
    if (target) observer.observe(target, { childList: true, characterData: true, subtree: true });
  });
  const refreshJumps = () => {
    left.querySelectorAll('button[data-ep-hl-jump]').forEach(button => {
      const ready = Boolean(document.getElementById(button.dataset.epHlJump));
      button.disabled = !ready;
      button.title = ready ? '' : 'Mục này chưa được cài đặt hoặc chưa được khởi tạo.';
    });
  };
  left.addEventListener('click', event => {
    const button = event.target.closest('button[data-ep-hl-jump]');
    if (!button) return;
    const target = document.getElementById(button.dataset.epHlJump);
    if (!target) {
      button.title = 'Mục này chưa được cài đặt hoặc chưa có dữ liệu.';
      return;
    }
    target.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
  });
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', refreshJumps, { once: true });
  } else {
    refreshJumps();
  }
  window.addEventListener('edupath:progress-updated', () => { refresh(); refreshJumps(); });
  window.addEventListener('pageshow', () => { refresh(); refreshJumps(); });
  window.addEventListener('storage', refresh);
  window.addEventListener('focus', refresh);
  window.addEventListener('hashchange', () => { refresh(); refreshJumps(); });
  refresh();
  window.EduPathHomeLayout = Object.freeze({ refresh, ids: ['epHomeLeftSidebar', 'epHomeRightSidebar', 'epHomeBottomSidebar', 'epHomeFooter'] });
  console.info('[EduPath Home Layout] READY — 6-zone home; existing cards untouched');
})();
/* ===== END EDUPATH_HOME_LAYOUT_V1 ===== */
