/* EduPath AI - 1P4.K13.C1: Khoa sinh vien (Demo) */
(() => {
  'use strict';

  if (window.EduPathStudentCohort1P4K13C1) return;

  const S = 'edupath_active_student_v1';
  const A = 'edupath_advisor_demo_v1';
  const P = 'edupath_student_cohort_v1:';
  const PENDING = 'edupath_k13_cohort_pending_v1';

  const $ = id => document.getElementById(id);

  const make = (tag, text) => {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;
    return e;
  };

  const session = key => sessionStorage.getItem(key);

  const student = () =>
    /^\d{8}$/.test(session(S) || '') && !session(A)
      ? session(S)
      : null;

  const advisor = () =>
    /^gv\d{8}$/i.test(session(A) || '') && !session(S);

  const normalize = v => {
    const m = /^K?([1-9]\d*)$/i.exec(
      String(v ?? '').trim()
    );

    const n = m ? Number(m[1]) : NaN;

    return Number.isSafeInteger(n) && n >= 13
      ? 'K' + n
      : null;
  };

  const saved = id =>
    normalize(localStorage.getItem(P + id));

  const save = (id, value) => {
    const c = normalize(value);

    if (!/^\d{8}$/.test(id || '') || !c) {
      return false;
    }

    localStorage.setItem(P + id, c);
    return true;
  };

  const demo = id => {
    const m = /^SV-DEMO-(\d{2})$/.exec(id || '');
    const n = m ? Number(m[1]) : 0;

    return n >= 1 && n <= 12
      ? 'K' + (12 + n)
      : null;
  };

  function styles() {
    if ($('epK13C1Style')) return;

    const el = make('style');
    el.id = 'epK13C1Style';

    el.textContent = `
      #epK13C1Login {
        padding: 12px;
        margin: 12px 0;
        border: 1px solid #9581ff;
        border-radius: 12px;
      }

      #epK13C1Login label,
      #epK13C1AdvisorFilterWrap label {
        display: block;
        margin-bottom: 6px;
        font-weight: 600;
      }

      #epK13C1LoginInput,
      #epK13C1ProfileInput {
        padding: 9px;
        border: 1px solid #9581ff;
        border-radius: 8px;
        background: transparent;
        color: inherit;
        max-width: 160px;
      }

      #epK13C1ProfileField button {
        padding: 9px;
        border: 1px solid #9581ff;
        border-radius: 8px;
        cursor: pointer;
      }

      #epK13C1ProfileField .ep-k13c1-edit {
        display: flex;
        gap: 8px;
        flex-wrap: wrap;
        margin-top: 8px;
      }

      #epK13C1HeaderBadge {
        font-size: 12px;
        margin-left: 6px;
      }

      #epAdvisorTableBody1P4K10 .ep-k13c1-hidden {
        display: none !important;
      }

      #epK13C1AdvisorFilterWrap {
        margin: 12px 0;
      }

      #epK13C1AdvisorFilter {
        width: 100%;
      }
    `;

    document.head.append(el);
  }

  function login() {
    const chooser = $('epRoleChooser1P2');

    if (!chooser || $('epK13C1Login')) return;

    const wrap = make('div');
    wrap.id = 'epK13C1Login';

    const label = make(
      'label',
      'Khóa sinh viên (từ K13)'
    );
    label.htmlFor = 'epK13C1LoginInput';

    const input = make('input');
    input.id = 'epK13C1LoginInput';
    input.type = 'number';
    input.min = '13';
    input.step = '1';
    input.placeholder = 'Ví dụ: 21';

    input.value = (
      normalize(session(PENDING)) || ''
    ).replace('K', '');

    input.addEventListener('input', () => {
      const c = normalize(input.value);

      if (c) {
        sessionStorage.setItem(PENDING, c);
      } else {
        sessionStorage.removeItem(PENDING);
      }
    });

    wrap.append(
      label,
      input,
      make(
        'small',
        ' Có thể bổ sung khóa sau trong Hồ sơ.'
      )
    );

    chooser.append(wrap);
  }

  function profile(id) {
    if (!saved(id)) {
      const pending = normalize(session(PENDING));

      if (pending && save(id, pending)) {
        sessionStorage.removeItem(PENDING);
      }
    } else {
      sessionStorage.removeItem(PENDING);
    }

    const grid = $('epProfileView1P4A')
      ?.querySelector('.ep-1p4f-grid');

    if (!grid) return;

    let field = $('epK13C1ProfileField');

    if (!field) {
      field = make('div');
      field.id = 'epK13C1ProfileField';
      field.className = 'ep-1p4f-field';

      const label = make('span', 'Khóa học');

      const value = make(
        'strong',
        saved(id) || 'Chưa cập nhật'
      );

      const editor = make('div');
      editor.className = 'ep-k13c1-edit';

      const input = make('input');
      input.id = 'epK13C1ProfileInput';
      input.type = 'number';
      input.min = '13';
      input.step = '1';
      input.value = (saved(id) || '').slice(1);
      input.placeholder = 'Số khóa, ví dụ 21';

      const button = make('button', 'Lưu khóa');
      button.type = 'button';
      button.id = 'epK13C1ProfileSave';

      const message = make('small');
      message.id = 'epK13C1ProfileMessage';

      editor.append(input, button);

      field.append(
        label,
        value,
        editor,
        message
      );

      field.addEventListener(
        'click',
        e => e.stopPropagation()
      );

      const commit = () => {
        if (student() !== id) return;

        if (!save(id, input.value)) {
          message.textContent =
            'Nhập số nguyên từ 13 trở lên.';
          return;
        }

        value.textContent = saved(id);
        message.textContent = 'Đã lưu khóa.';

        header(id);
      };

      button.addEventListener('click', commit);

      input.addEventListener('keydown', e => {
        if (e.key === 'Enter') {
          e.preventDefault();
          commit();
        }
      });

      grid.append(field);
    }
  }

  function header(id) {
    const info = document.querySelector(
      '#epAccountHeader1P3E .ep-account-info'
    );

    if (!info) return;

    let badge = $('epK13C1HeaderBadge');
    const cohort = saved(id);

    if (!cohort) {
      badge?.remove();
      return;
    }

    if (!badge) {
      badge = make('span');
      badge.id = 'epK13C1HeaderBadge';
      info.append(badge);
    }

    if (badge.textContent !== 'Khóa ' + cohort) {
      badge.textContent = 'Khóa ' + cohort;
    }
  }

  function advisorTable() {
    const tbody = $('epAdvisorTableBody1P4K10');
    const status = $('epAdvisorFilter1P4K10');

    if (!tbody || !status) return;

    const head = tbody.closest('table')
      ?.querySelector('thead tr');

    if (
      head &&
      !head.querySelector('[data-k13-head]')
    ) {
      const th = make('th', 'Khóa (Demo)');
      th.dataset.k13Head = '1';
      head.append(th);
    }

    let filter = $('epK13C1AdvisorFilter');

    if (!filter) {
      const wrap = make('div');
      wrap.id = 'epK13C1AdvisorFilterWrap';

      const label = make(
        'label',
        'Lọc theo khóa Demo'
      );
      label.htmlFor = 'epK13C1AdvisorFilter';

      filter = make('select');
      filter.id = 'epK13C1AdvisorFilter';

      const all = make('option', 'Tất cả khóa');
      all.value = '';
      filter.append(all);

      for (let n = 13; n <= 24; n++) {
        const option = make('option', 'K' + n);
        option.value = 'K' + n;
        filter.append(option);
      }

      filter.addEventListener(
        'change',
        advisorTable
      );

      wrap.append(label, filter);

      status.insertAdjacentElement(
        'afterend',
        wrap
      );
    }

    for (const row of tbody.rows) {
      const cohort = demo(
        row.cells[0]?.textContent.trim()
      );

      if (!cohort) continue;

      if (!row.querySelector('[data-k13-cell]')) {
        const td = make('td', cohort);
        td.dataset.k13Cell = '1';
        row.append(td);
      }

      row.classList.toggle(
        'ep-k13c1-hidden',
        !!filter.value && cohort !== filter.value
      );
    }

    const history = $('epK13StudentSelect');

    if (history) {
      for (const option of history.options) {
        const cohort = demo(option.value);

        if (cohort && !option.dataset.k13Done) {
          option.textContent +=
            ' (' + cohort + ' · Demo)';

          option.dataset.k13Done = '1';
        }
      }
    }

    const detail = $('epAdvisorDetail1P4K11');

    if (detail) {
      const id = detail.textContent
        .match(/SV-DEMO-\d{2}/)?.[0];

      const cohort = demo(id);

      let line = $('epK13C1AdvisorDetail');

      if (!cohort) {
        line?.remove();
      } else {
        if (!line) {
          line = make('p');
          line.id = 'epK13C1AdvisorDetail';
          detail.append(line);
        }

        const text =
          'Khóa học (Demo): ' + cohort;

        if (line.textContent !== text) {
          line.textContent = text;
        }
      }
    }
  }

  function sync() {
    styles();

    const id = student();

    if (id) {
      profile(id);
      header(id);
    } else if (advisor()) {
      $('epK13C1HeaderBadge')?.remove();
      sessionStorage.removeItem(PENDING);
      advisorTable();
    } else {
      $('epK13C1HeaderBadge')?.remove();
      login();
    }
  }

  let scheduled = false;

  const schedule = () => {
    if (scheduled) return;

    scheduled = true;

    queueMicrotask(() => {
      scheduled = false;
      sync();
    });
  };

  function init() {
    sync();

    new MutationObserver(schedule).observe(
      document.body,
      {
        childList: true,
        subtree: true
      }
    );

    window.addEventListener(
      'hashchange',
      schedule
    );

    window.addEventListener(
      'pageshow',
      schedule
    );

    document.addEventListener('click', () => {
      setTimeout(schedule, 0);
      setTimeout(schedule, 150);
    });
  }

  window.EduPathStudentCohort1P4K13C1 =
    Object.freeze({
      refresh: schedule,
      getStudentCohort: saved,
      getDemoCohort: demo
    });

  if (document.readyState === 'loading') {
    document.addEventListener(
      'DOMContentLoaded',
      init,
      { once: true }
    );
  } else {
    init();
  }
})();