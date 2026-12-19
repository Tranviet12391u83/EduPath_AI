/* SIMPLIFY A4.5 - Student status and personal CSV */
(() => {
  'use strict';
  if (window.EduPathA45StudentTools) return;

  const API = 'http://127.0.0.1:8000/api/simple/students/progress/status';
  const STUDENT = 'edupath_active_student_v1';
  const DEVICE = 'edupath_simple_device_v1:';

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  async function checkStatus(button, output) {
    let id, token;

    try {
      id = sessionStorage.getItem(STUDENT);
      token = /^\d{8}$/.test(id || '')
        ? localStorage.getItem(DEVICE + id)
        : null;
    } catch (_) {
      output.textContent =
        'Trình duyệt không cho phép đọc thông tin hồ sơ.';
      return;
    }

    if (!token) {
      output.textContent =
        'Chưa có hồ sơ sinh viên hoặc mã thiết bị hợp lệ.';
      return;
    }

    button.disabled = true;
    output.textContent =
      'Đang kiểm tra trạng thái với máy chủ…';

    try {
      const response = await fetch(API, {
        method: 'POST',
        cache: 'no-store',
        credentials: 'omit',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          student_id: id,
          device_token: token
        })
      });

      const data = await response.json()
        .catch(() => ({}));

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : 'HTTP ' + response.status
        );
      }

      if (typeof data.sharing !== 'boolean') {
        throw new Error(
          'Phản hồi máy chủ không hợp lệ.'
        );
      }

      const when = data.updated_at
        ? new Date(data.updated_at)
        : null;

      const updated = when &&
        !Number.isNaN(when.getTime())
          ? ' Lần cập nhật: ' +
            when.toLocaleString('vi-VN') + '.'
          : '';

      output.textContent = data.sharing
        ? 'Máy chủ xác nhận: đang chia sẻ tiến độ.' +
          updated
        : 'Máy chủ xác nhận: chưa chia sẻ tiến độ với cố vấn.';

    } catch (error) {
      output.textContent =
        'Không kiểm tra được trạng thái: ' +
        error.message;

    } finally {
      button.disabled = false;
    }
  }

  function exportSummary(output) {
    try {
      const data =
        window.EduPathDashboardController
          ?.getDashboardData?.();

      const summary = data?.summary;
      const total = Number(summary?.total);
      const completed = Number(summary?.completed);
      const planId = String(summary?.planId || '');

      if (
        data?.status !== 'READY' ||
        !Number.isSafeInteger(total) ||
        total < 1 || total > 10000 ||
        !Number.isSafeInteger(completed) ||
        completed < 0 || completed > total ||
        !/^[A-Za-z0-9_-]{1,128}$/.test(planId)
      ) {
        output.textContent =
          'Chưa đủ dữ liệu lộ trình để xuất báo cáo.';
        return;
      }

      const percent =
        (100 * completed / total).toFixed(1);

      const rows = [
        ['Nội dung', 'Giá trị'],
        [
          'Loại báo cáo',
          'Tự theo dõi tiến độ lộ trình, không phải điểm số'
        ],
        ['Mã lộ trình', planId],
        ['Nhiệm vụ hoàn thành', completed],
        ['Tổng nhiệm vụ', total],
        ['Tỷ lệ hoàn thành (%)', percent],
        [
          'Ngày xuất',
          new Date().toLocaleString('vi-VN')
        ]
      ];

      const csv = rows.map(row =>
        row.map(value =>
          '"' +
          String(value).replace(/"/g, '""') +
          '"'
        ).join(';')
      ).join('\r\n') + '\r\n';

      const blob = new Blob(
        ['\uFEFF', csv],
        {type: 'text/csv;charset=utf-8'}
      );

      const url = URL.createObjectURL(blob);
      const link = element('a');

      link.href = url;
      link.download =
        'EduPath_tien_do_ca_nhan_' +
        new Date().toISOString().slice(0, 10) +
        '.csv';

      document.body.appendChild(link);
      link.click();
      link.remove();

      setTimeout(
        () => URL.revokeObjectURL(url),
        30000
      );

      output.textContent =
        'Đã chuẩn bị báo cáo CSV trên thiết bị. ' +
        'Không gửi dữ liệu lên máy chủ.';

    } catch (error) {
      output.textContent =
        'Không thể xuất báo cáo: ' +
        error.message;
    }
  }

  function attach() {
    const box =
      document.getElementById('epSimpleShareBox');

    if (!box || box.querySelector('#epA45Tools')) {
      return;
    }

    const tools = element(
      'div', null, 'ep-a45-tools'
    );
    tools.id = 'epA45Tools';

    const check = element(
      'button',
      'Kiểm tra trạng thái chia sẻ'
    );

    const exportButton = element(
      'button',
      'Xuất tóm tắt CSV'
    );

    check.type = 'button';
    exportButton.type = 'button';

    const output = element(
      'p',
      'Các công cụ này chỉ đọc dữ liệu, ' +
      'không bật hoặc tắt chia sẻ.',
      'ep-a45-message'
    );

    output.setAttribute('role', 'status');
    output.setAttribute('aria-live', 'polite');

    check.addEventListener('click', () =>
      checkStatus(check, output)
    );

    exportButton.addEventListener('click', () =>
      exportSummary(output)
    );

    tools.append(check, exportButton, output);
    box.appendChild(tools);
  }

  function start() {
    attach();

    const observer = new MutationObserver(() => {
      if (!document.getElementById('epA45Tools')) {
        attach();
      }
    });

    observer.observe(document.body, {
      childList: true,
      subtree: true
    });
  }

  window.EduPathA45StudentTools =
    Object.freeze({version: 'A4.5'});

  if (document.readyState === 'loading') {
    document.addEventListener(
      'DOMContentLoaded',
      start,
      {once: true}
    );
  } else {
    start();
  }
})();