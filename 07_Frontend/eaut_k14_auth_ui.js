(() => {
  'use strict';

  const API = 'http://127.0.0.1:8000';

  function start() {
    if (document.getElementById('k14-auth-root')) return;

    const root = document.createElement('section');
    root.id = 'k14-auth-root';

    root.innerHTML = `
      <button id="k14-auth-open" type="button"
        aria-expanded="false">Tài khoản K14</button>

      <div id="k14-auth-panel" role="dialog"
        aria-label="Tài khoản EduPath" hidden>

        <header>
          <strong>EduPath AI · Đăng nhập</strong>
          <button id="k14-auth-close" type="button"
            aria-label="Đóng">×</button>
        </header>

        <p id="k14-auth-message" role="status"
          aria-live="polite">
          Đăng nhập để xem dữ liệu theo quyền.
        </p>

        <form id="k14-auth-form">
          <label for="k14-auth-id">
            Mã sinh viên / cố vấn
          </label>
          <input id="k14-auth-id"
            autocomplete="username"
            maxlength="64" required>

          <label for="k14-auth-pass">Mật khẩu</label>
          <input id="k14-auth-pass" type="password"
            autocomplete="current-password" required>

          <button id="k14-auth-login" type="submit">
            Đăng nhập
          </button>
        </form>

        <section id="k14-auth-private" hidden>
          <p id="k14-auth-identity"></p>

          <div class="k14-auth-actions">
            <button id="k14-auth-reload" type="button">
              Tải dữ liệu
            </button>
            <button id="k14-auth-logout" type="button">
              Đăng xuất
            </button>
          </div>

          <div id="k14-auth-data"></div>
        </section>
      </div>`;

    document.body.appendChild(root);

    const el = id => document.getElementById(id);
    const panel = el('k14-auth-panel');
    const form = el('k14-auth-form');
    const privatePanel = el('k14-auth-private');
    const output = el('k14-auth-data');

    let token = null;
    let identity = null;
    let busy = false;

    function message(text, error = false) {
      el('k14-auth-message').textContent = text;
      el('k14-auth-message')
        .classList.toggle('k14-auth-error', error);
    }

    function add(parent, tag, value) {
      const node = document.createElement(tag);
      node.textContent = String(value ?? '');
      parent.appendChild(node);
      return node;
    }

    function field(label, value, parent = output) {
      if (
        value !== undefined &&
        value !== null &&
        value !== ''
      ) {
        add(parent, 'p', `${label}: ${value}`);
      }
    }

    function busyMode(value) {
      busy = value;

      [
        'k14-auth-login',
        'k14-auth-reload',
        'k14-auth-logout'
      ].forEach(id => {
        el(id).disabled = value;
      });
    }

    function clear(text) {
      token = null;
      identity = null;

      el('k14-auth-pass').value = '';
      form.hidden = false;
      privatePanel.hidden = true;
      output.replaceChildren();

      message(text);
    }

    async function request(path, method = 'GET', body) {
      const headers = {
        Accept: 'application/json'
      };

      if (body !== undefined) {
        headers['Content-Type'] = 'application/json';
      }

      if (token) {
        headers.Authorization = `Bearer ${token}`;
      }

      const response = await fetch(API + path, {
        method,
        headers,
        cache: 'no-store',
        credentials: 'omit',
        body: body === undefined
          ? undefined
          : JSON.stringify(body)
      });

      let result = {};

      try {
        result = await response.json();
      } catch (_) {
        // Empty response.
      }

      if (!response.ok) {
        const error = new Error(
          'HTTP ' + response.status
        );

        error.status = response.status;
        error.retry = response.headers.get(
          'retry-after'
        );

        throw error;
      }

      return result;
    }

    function showError(error) {
      if (error.status === 401) {
        clear(
          'Sai thông tin đăng nhập hoặc phiên đã hết hạn.'
        );
      } else if (error.status === 429) {
        message(
          'Đăng nhập bị giới hạn. Hãy thử lại sau.',
          true
        );
      } else if (
        error.status === 403 ||
        error.status === 404
      ) {
        message(
          'Không có quyền xem dữ liệu này.',
          true
        );
      } else {
        message(
          'Không kết nối được Backend hoặc không tải được dữ liệu.',
          true
        );
      }
    }

    async function loadData() {
      if (!token || !identity) return;

      output.replaceChildren();
      message('Đang tải dữ liệu...');

      try {
        if (identity.role === 'student') {
          const response = await request(
            '/api/k14/data/students/me'
          );

          const s = response.student || response;

          add(output, 'h3', 'Hồ sơ sinh viên');

          field('Mã sinh viên', s.student_id);
          field('Họ tên', s.full_name);
          field('Ngành', s.major);
          field('Khóa', s.cohort);

          if (s.progress_percent != null) {
            field(
              'Tiến độ',
              `${s.progress_percent}%`
            );
          }

        } else if (identity.role === 'advisor') {
          const response = await request(
            '/api/k14/data/advisors/me/students'
          );

          const students = Array.isArray(
            response.students
          ) ? response.students : [];

          add(
            output,
            'h3',
            `Sinh viên được phân công (${students.length})`
          );

          if (!students.length) {
            add(
              output,
              'p',
              'Chưa có sinh viên được phân công.'
            );
          }

          students.forEach(s => {
            const item = add(output, 'div', '');
            item.className = 'k14-auth-student';

            field('Mã sinh viên', s.student_id, item);
            field('Họ tên', s.full_name, item);
          });
        }

        message('Đã tải dữ liệu theo quyền.');

      } catch (error) {
        showError(error);
      }
    }

    form.addEventListener('submit', async event => {
      event.preventDefault();

      if (busy) return;

      const userId = el('k14-auth-id').value.trim();
      const password = el('k14-auth-pass').value;

      el('k14-auth-pass').value = '';

      busyMode(true);
      message('Đang xác thực...');

      try {
        const login = await request(
          '/api/k14/auth/login',
          'POST',
          {
            user_id: userId,
            password
          }
        );

        if (
          typeof login.access_token !== 'string'
        ) {
          throw new Error('Missing access token');
        }

        token = login.access_token;

        identity = await request(
          '/api/k14/auth/me'
        );

        if (
          !['student', 'advisor'].includes(
            identity.role
          )
        ) {
          throw new Error('Invalid role');
        }

        form.hidden = true;
        privatePanel.hidden = false;

        el('k14-auth-identity').textContent =
          `Đã đăng nhập: ${identity.user_id} (` +
          (identity.role === 'student'
            ? 'Sinh viên'
            : 'Cố vấn') +
          ')';

        await loadData();

      } catch (error) {
        clear('Chưa đăng nhập.');
        showError(error);

      } finally {
        busyMode(false);
      }
    });

    el('k14-auth-reload').addEventListener(
      'click',
      async () => {
        if (busy) return;

        busyMode(true);

        try {
          await loadData();
        } finally {
          busyMode(false);
        }
      }
    );

    el('k14-auth-logout').addEventListener(
      'click',
      async () => {
        if (busy) return;

        busyMode(true);

        let revoked = false;

        try {
          await request(
            '/api/k14/auth/logout',
            'POST'
          );

          revoked = true;
        } catch (_) {
          // Local token is still cleared.
        }

        clear(
          revoked
            ? 'Đã đăng xuất.'
            : 'Đã xóa phiên cục bộ; chưa xác nhận thu hồi phiên máy chủ.'
        );

        busyMode(false);
      }
    );

    function setOpen(open) {
      panel.hidden = !open;

      el('k14-auth-open').setAttribute(
        'aria-expanded',
        String(open)
      );

      if (open) {
        (
          token
            ? el('k14-auth-reload')
            : el('k14-auth-id')
        ).focus();
      } else {
        el('k14-auth-open').focus();
      }
    }

    el('k14-auth-open').addEventListener(
      'click',
      () => setOpen(panel.hidden)
    );

    el('k14-auth-close').addEventListener(
      'click',
      () => setOpen(false)
    );

    document.addEventListener(
      'keydown',
      event => {
        if (
          event.key === 'Escape' &&
          !panel.hidden
        ) {
          setOpen(false);
        }
      }
    );
  }

  if (document.readyState === 'loading') {
    document.addEventListener(
      'DOMContentLoaded',
      start
    );
  } else {
    start();
  }
})();
