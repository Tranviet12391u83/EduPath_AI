/* EduPath AI - SIMPLIFY A1: student 4 fields + authenticated advisor + opt-in roadmap alerts.


   This UI does NOT grant advisor privileges. All advisor data is checked by FastAPI.


*/


(() => {


  'use strict';


  if (window.EduPathSimplePortalV1) return;





  const API = 'http://127.0.0.1:8000';


  const STUDENT = 'edupath_active_student_v1';


  const NAME = 'edupath_student_identity_v1:';


  const COHORT = 'edupath_student_cohort_v1:';


  const DEVICE = 'edupath_simple_device_v1:';


  const SHARE = 'edupath_simple_share_v1:';


  // EDUPATH_PORTAL_20_MAJORS
  const profileCatalog = window.EduPathProfileCatalogV25;

  const portalMajors = (
    profileCatalog?.getMajors?.() || []
  ).filter(item =>
    item.active === true &&
    item.profileSupported === true
  );

  const majors = Object.freeze(
    Object.fromEntries(
      portalMajors.map(item => [item.id, item.name])
    )
  );


  function advisorMajorName(code) {


    const program = eautProgramCatalog.find(


      p => p.code === code


    );


    return profileCatalog?.getMajor?.(code)?.name
      || program?.name_vi || majors[code] || code;


  }





  // EAUT-08 FIX: Load catalog without changing legacy authentication.


  let eautProgramCatalog = [];





  async function loadEautProgramCatalog() {


    try {


      const response = await fetch('/api/eaut/programs', {


        cache: 'no-store'


      });


      if (!response.ok) throw new Error('Catalog API unavailable');





      const data = await response.json();


      if (!Array.isArray(data.programs) || data.programs.length !== 20) {


        throw new Error('Invalid EAUT catalog');


      }





      eautProgramCatalog = data.programs;


      window.dispatchEvent(new Event('eaut:programs-loaded'));





      const select = document.getElementById('epRoleMajor1P2');


      if (select && select.tagName === 'SELECT') {


        const previous = select.value;

        const previousId =
          profileCatalog?.getMajorId?.(previous)
          || previous;

        if (portalMajors.length !== 20) {
          throw new Error('Profile catalog incomplete');
        }

        const placeholder = Array.from(select.options)
          .find(option => !option.value);

        const options = [
          placeholder
            ? placeholder.cloneNode(true)
            : new Option('Chon nganh hoc', '')
        ];

        for (const item of portalMajors) {
          const option = new Option(item.name, item.id);

          option.disabled = false;
          option.dataset.programCode = item.code;

          options.push(option);
        }

        select.replaceChildren(...options);

        select.value = portalMajors.some(
          item => item.id === previousId
        ) ? previousId : '';


      }





      return eautProgramCatalog;


    } catch (error) {


      console.warn('[EAUT-08]', error.message);


      return [];


    }


  }





  window.EduPathEAUTPrograms = {


    load: loadEautProgramCatalog,


    getAll: () => [...eautProgramCatalog]


  };





  loadEautProgramCatalog();





  const $ = id => document.getElementById(id);


  const chooser = $('epRoleChooser1P2');


  const form = $('epRoleForm1P2');


  const idInput = $('epRoleId1P2');


  const nameInput = $('epRoleName1P2');


  const majorInput = $('epRoleMajor1P2');


  const fields = $('epStudentFields1P2');


  const status = $('epRoleStatus1P2');


  const brand = document.querySelector('.ep-brand');


  if (!chooser || !form || !idInput || !nameInput || !majorInput || !fields || !status || !brand) return;





  let role = null;


  let advisorToken = null; // Advisor token is memory-only, never browser storage.


  let advisorId = null;


  let advisorStudents = [];


  let syncTimer = null;


  let shareTask = null;


  let stopPending = false;


  /* SIMPLIFY A4.4 SERVER SYNC */


  const SHARE_CHANGE = 'edupath_simple_share_change_v1';


  let shareServerState = null;


  let shareServerStudentId = null;


  let shareStatusTask = null;


  let shareStatusRevision = 0;


  let pendingProgressChange = false;


  let advisorPanel = null;


  /* SIMPLIFY A1.6 */


  let advisorSelectedId = null;


  let advisorRefreshing = false;


  let advisorFilter = 'all';


  /* SIMPLIFY A1.3 */


  let advisorCohort = 'all';


  let advisorMajor = 'all';


  let advisorSort = 'risk';


  let advisorQuery = '';


  function formatUpdated(value) {


    if (!value) return 'Chưa chia sẻ';


    const d = new Date(value);


    return Number.isNaN(d.getTime()) ? 'Không rõ' :


      d.toLocaleString('vi-VN', {dateStyle: 'short', timeStyle: 'short'});


  }





  function el(tag, text, cls) {


    const node = document.createElement(tag);


    if (text !== undefined && text !== null) node.textContent = String(text);


    if (cls) node.className = cls;


    return node;


  }


  function showMessage(message) { status.textContent = message; }


  function currentStudent() {


    const id = sessionStorage.getItem(STUDENT);


    return /^\d{8}$/.test(id || '') ? id : null;


  }


  function cohortValue(id) {


    const value = localStorage.getItem(COHORT + id) || '';


    return /^K(?:1[3-9]|[2-4]\d|50)$/.test(value) ? value : '';


  }


  function storedName(id) {


    try { return JSON.parse(localStorage.getItem(NAME + id) || '{}').name || 'Sinh viên'; }


    catch { return 'Sinh viên'; }


  }


  function request(path, options = {}) {


    return fetch(API + path, {cache: 'no-store', ...options}).then(async response => {


      const data = await response.json().catch(() => ({}));


      if (!response.ok) {


        const detail = typeof data.detail === 'string' ? data.detail : 'HTTP ' + response.status;


        const error = new Error(detail);


        error.status = response.status;


        throw error;


      }


      return data;


    });


  }


  function jsonPost(path, payload, token) {


    const headers = {'Content-Type': 'application/json'};


    if (token) headers.Authorization = 'Bearer ' + token;


    return request(path, {method: 'POST', headers, body: JSON.stringify(payload)});


  }


  function setupFields() {


    const intro = chooser.querySelector('p');


    if (intro) intro.textContent = 'Sinh viên nhập thông tin để học. Cố vấn đăng nhập riêng để theo dõi tiến độ.';


    const title = chooser.querySelector('h2');


    if (title) title.textContent = 'Hồ sơ EduPath AI';





    const cohortLabel = el('label', 'Khóa học');


    cohortLabel.htmlFor = 'epSimpleCohort';


    const cohort = el('select');


    cohort.id = 'epSimpleCohort';


    cohort.append(new Option('Chọn khóa học', ''));


    for (let n = 13; n <= 30; n++) cohort.append(new Option('K' + n, String(n)));


    fields.append(cohortLabel, cohort);





    const passwordBox = el('div');


    passwordBox.id = 'epSimpleAdvisorPasswordWrap';


    passwordBox.hidden = true;


    const passLabel = el('label', 'Mật khẩu cố vấn');


    passLabel.htmlFor = 'epSimpleAdvisorPassword';


    const pass = el('input');


    pass.id = 'epSimpleAdvisorPassword';


    pass.type = 'password';


    pass.autocomplete = 'current-password';


    pass.maxLength = 256;


    passwordBox.append(passLabel, pass);


    fields.insertAdjacentElement('afterend', passwordBox);





    const privacy = el('p', 'Hồ sơ được lưu trên máy chủ. Cố vấn chỉ nhìn thấy hồ sơ và tiến độ khi bạn chủ động bật chia sẻ. Dừng chia sẻ sẽ ẩn hồ sơ khỏi danh sách cố vấn.', 'ep-simple-note');


    privacy.id = 'epSimplePrivacyNote';


    form.append(privacy);


    const note = chooser.querySelector('.ep-role-note');


    if (note) note.textContent = 'Mã sinh viên là thông tin tự khai, chưa xác minh với nhà trường. Không nhập dữ liệu nhạy cảm.';





    chooser.querySelectorAll('[data-role]').forEach(button => {


      button.addEventListener('click', () => {


        role = button.dataset.role;


        const studentMode = role === 'student';


        if (idLabel) idLabel.textContent = studentMode ? 'Mã sinh viên' : 'Mã cố vấn';


        // Do not carry fields or autofilled values across student/advisor roles.


        idInput.value = '';


        nameInput.value = '';


        majorInput.value = '';


        cohort.value = '';


        pass.value = '';


        passwordBox.hidden = studentMode;


        pass.required = !studentMode;


        cohort.required = studentMode;


        nameInput.required = studentMode;


        majorInput.required = studentMode;


        idInput.placeholder = studentMode ? '8 chữ số' : 'Ví dụ: gv15082006';


        const submit = form.querySelector('button[type="submit"]');


        if (submit) submit.textContent = studentMode ? 'Lưu hồ sơ và tiếp tục' : 'Đăng nhập cố vấn';


        privacy.hidden = !studentMode;


        showMessage('');


      });


    });


    return {cohort, pass};


  }





  const {cohort, pass} = setupFields();


  // A1.2: Keep browser autofill from placing an old account ID in the name field.


  idInput.setAttribute('autocomplete', 'off');


  idInput.setAttribute('name', 'edupath_account_id');


  nameInput.setAttribute('autocomplete', 'off');


  nameInput.setAttribute('name', 'edupath_student_full_name');


  const idLabel = chooser.querySelector('label[for="epRoleId1P2"]');


  const header = el('div');


  header.id = 'epAccountHeader1P3E';


  brand.insertAdjacentElement('afterend', header);





  /* SIMPLIFY A1.5 NO-FLICKER */


  let advisorGuard = null;





  function enforceAdvisorView() {


    if (!advisorToken) return;





    const root = document.documentElement;





    if (!root.classList.contains('ep-simple-advisor-active')) {


      root.classList.add('ep-simple-advisor-active');


    }





    for (const node of [chooser, form]) {


      if (!node.hidden) node.hidden = true;





      if (node.style.getPropertyValue('display') !== 'none' ||


          node.style.getPropertyPriority('display') !== 'important') {


        node.style.setProperty('display', 'none', 'important');


      }


    }


  }





  function setAdvisorMode(active) {


    if (!active && advisorGuard) {


      advisorGuard.disconnect();


      advisorGuard = null;


    }


    document.documentElement.classList.toggle('ep-simple-advisor-active', active);


    if (active) {


      chooser.hidden = true;


      chooser.setAttribute('aria-hidden', 'true');


      form.hidden = true;


      // Legacy K13 profile scripts may reset chooser.display after clicks.


      // Hide the form separately so it cannot appear beneath the advisor panel.


      chooser.style.setProperty('display', 'none', 'important');


      form.style.setProperty('display', 'none', 'important');





      if (!advisorGuard) {


        advisorGuard = new MutationObserver(enforceAdvisorView);





        advisorGuard.observe(document.documentElement, {


          attributes: true,


          attributeFilter: ['class']


        });





        for (const node of [chooser, form]) {


          advisorGuard.observe(node, {


            attributes: true,


            attributeFilter: ['hidden', 'style']


          });


        }


      }





      enforceAdvisorView();


    } else {


      chooser.style.removeProperty('display');


      chooser.removeAttribute('aria-hidden');


      chooser.hidden = false;


      form.style.removeProperty('display');


      form.hidden = true;


    }


  }





  function renderHeader() {


    header.replaceChildren();


    if (advisorToken && advisorId) {


      const info = el('div', null, 'ep-account-info');


      info.append(el('strong', 'Cố vấn học tập'), el('span', advisorId));


      const logout = el('button', 'Đăng xuất cố vấn');


      logout.type = 'button';


      logout.addEventListener('click', advisorLogout);


      header.append(info, logout);


      return;


    }


    const id = currentStudent();


    if (!id) return;


    const profile = window.EduPathStudentProfile?.load();


    if (!profile || profile.studentId !== id) return;


    const info = el('div', null, 'ep-account-info');


    info.append(


      el('strong', storedName(id)),


      el('span', id + ' · ' + (majors[profile.major] || profile.major) +


        (cohortValue(id) ? ' · ' + cohortValue(id) : ''))


    );


    const logout = el('button', 'Thoát hồ sơ');


    logout.type = 'button';


    logout.addEventListener('click', () => {


      sessionStorage.removeItem(STUDENT);


      location.hash = '#profile';


      location.reload();


    });


    header.append(info, logout);


  }





  function checkLocalProfile(id, major, name) {


    const previous = sessionStorage.getItem(STUDENT);


    sessionStorage.setItem(STUDENT, id);


    const existing = window.EduPathStudentProfile?.load();


    if (previous === null) sessionStorage.removeItem(STUDENT);


    else sessionStorage.setItem(STUDENT, previous);


    const saved = localStorage.getItem(NAME + id);


    let oldName = null;


    try { oldName = saved ? JSON.parse(saved).name : null; } catch {}


    if (existing && existing.major !== major) return 'Ngành học không khớp hồ sơ đã lưu trên trình duyệt.';


    if (oldName && oldName !== name && !localStorage.getItem(DEVICE + id)) return 'Họ tên không khớp hồ sơ cục bộ; hãy xác minh thiết bị trước khi thay đổi.';


    return null;


  }





  async function registerStudent() {


    if (advisorToken) {


      showMessage('Hãy đăng xuất cố vấn trước khi đăng ký sinh viên.');


      return;


    }


    const id = idInput.value.trim();


    const name = nameInput.value.trim().replace(/\s+/g, ' ');


    const major =
      profileCatalog?.getMajorId?.(majorInput.value)
      || '';


    const year = Number(cohort.value);


    if (!/^\d{8}$/.test(id) || name.length < 2 || name.length > 100 ||


        !/\p{L}/u.test(name) || !portalMajors.some(item => item.id === major) ||


        !Number.isInteger(year) || year < 13 || year > 30) {


      showMessage('Nhập mã sinh viên 8 chữ số, họ tên có chữ cái, ngành học và khóa K13–K30.');


      return;


    }


    const conflict = checkLocalProfile(id, major, name);


    if (conflict) { showMessage(conflict); return; }


    const probe = '__ep_simple_probe__';


    try { localStorage.setItem(probe, 'ok'); localStorage.removeItem(probe); }


    catch { showMessage('Trình duyệt đang chặn lưu hồ sơ cục bộ.'); return; }


    showMessage('Đang đăng ký hồ sơ...');


    const button = form.querySelector('button[type="submit"]');


    if (button) button.disabled = true;


    try {


      const device = localStorage.getItem(DEVICE + id);


      const data = await jsonPost('/api/simple/students/register', {


        student_id: id, full_name: name, major, cohort: year,


        device_token: device || null


      });


      const token = data.device_token || device;


      if (!token) throw new Error('Không có mã thiết bị để hoàn tất đăng ký.');


      localStorage.setItem(DEVICE + id, token);


      const previous = sessionStorage.getItem(STUDENT);


      sessionStorage.setItem(STUDENT, id);


      const existing = window.EduPathStudentProfile?.load();


      if (!existing && !window.EduPathStudentProfile?.create(id, major)) {


        if (previous === null) sessionStorage.removeItem(STUDENT);


        else sessionStorage.setItem(STUDENT, previous);


        throw new Error('Không thể tạo hồ sơ K13 cục bộ.');


      }


      localStorage.setItem(NAME + id, JSON.stringify({name}));


      localStorage.setItem(COHORT + id, 'K' + year);


      showMessage('Đăng ký thành công. Đang mở Dashboard K13...');


      location.hash = '#profile';


      location.reload();


    } catch (error) {


      showMessage(error.status === 409


        ? 'Mã sinh viên đã được đăng ký trên thiết bị khác. Cần cố vấn xác minh để chuyển thiết bị.'


        : 'Không thể đăng ký: ' + error.message);


    } finally { if (button) button.disabled = false; }


  }





  function currentSummary() {


    const data = window.EduPathDashboardController?.getDashboardData();


    const summary = data?.summary;


    if (data?.status !== 'READY' || !summary) return null;


    const total = Number(summary.total);


    const completed = Number(summary.completed);


    if (!Number.isSafeInteger(total) || total <= 0 || total > 10000 ||


        !Number.isSafeInteger(completed) || completed < 0 || completed > total ||


        !/^[A-Za-z0-9_-]{1,128}$/.test(String(summary.planId || ''))) return null;


    return {plan_id: String(summary.planId), total_tasks: total, completed_tasks: completed};


  }


  function announceShareChange() {


    // Only a change signal: never store a token or student ID here.


    try {


      localStorage.setItem(


        SHARE_CHANGE,


        String(Date.now()) + ':' + Math.random().toString(36).slice(2)


      );


    } catch (_) {


      // Storage may be disabled.


    }


  }





  function refreshStudentShareStatus() {


    const id = currentStudent();


    const device = id && localStorage.getItem(DEVICE + id);





    if (!id || !device || advisorToken || stopPending || shareTask) {


      return Promise.resolve(false);


    }





    if (shareStatusTask) return shareStatusTask;





    const revision = shareStatusRevision;


    shareServerStudentId = id;





    shareStatusTask = (async () => {


      try {


        const result = await jsonPost(


          '/api/simple/students/progress/status',


          {


            student_id: id,


            device_token: device


          }


        );





        if (


          revision !== shareStatusRevision ||


          currentStudent() !== id ||


          stopPending ||


          shareTask


        ) {


          return false;


        }





        if (typeof result.sharing !== 'boolean') {


          throw new Error('Phản hồi trạng thái không hợp lệ.');


        }





        shareServerState = result.sharing;





        if (shareServerState) {


          localStorage.setItem(SHARE + id, '1');


        } else {


          localStorage.removeItem(SHARE + id);


        }





        const output = $('epSimpleShareStatus');





        if (output) {


          output.textContent = shareServerState


            ? 'Máy chủ xác nhận: đang chia sẻ tiến độ với cố vấn.'


            : 'Máy chủ xác nhận: đã tắt chia sẻ; cố vấn không thấy hồ sơ này.';


        }





        renderProfileExtras();





        if (shareServerState && pendingProgressChange) {


          onProgressUpdated();


        }





        if (!shareServerState) {


          pendingProgressChange = false;


        }





        return true;





      } catch (error) {


        if (


          revision === shareStatusRevision &&


          currentStudent() === id


        ) {


          shareServerState = null;





          const output = $('epSimpleShareStatus');





          if (output) {


            output.textContent =


              'Chưa xác minh được trạng thái chia sẻ từ máy chủ: ' +


              error.message;


          }





          renderProfileExtras();


        }





        return false;





      } finally {


        shareStatusTask = null;


      }


    })();





    return shareStatusTask;


  }





  function syncProgress(id, manual = false) {


    const output = $('epSimpleShareStatus');


    if (stopPending) {


      if (output && manual) output.textContent = 'Đang dừng chia sẻ, vui lòng chờ.';


      return Promise.resolve(false);


    }


    if (shareTask) return shareTask;


    const device = localStorage.getItem(DEVICE + id);


    const summary = currentSummary();


    if (!device) {


      if (output) output.textContent = 'Hồ sơ chưa được đăng ký với máy chủ. Hãy thoát và đăng ký lại.';


      return Promise.resolve(false);


    }


    if (!summary) {


      if (output && manual) output.textContent = 'Chưa có lộ trình hợp lệ để chia sẻ.';


      return Promise.resolve(false);


    }


    shareStatusRevision++;


    shareServerStudentId = id;


    shareTask = (async () => {


      try {


        const result = await jsonPost('/api/simple/students/progress', {


          student_id: id, device_token: device, ...summary


        });


        shareServerState = true;


        pendingProgressChange = false;


        localStorage.setItem(SHARE + id, '1');


        announceShareChange();


        if (output) output.textContent = 'Máy chủ đã nhận tiến độ lộ trình: ' + result.progress_percent + '%.';


        return true;


      } catch (error) {


        if (output) output.textContent = 'Chia sẻ thất bại: ' + error.message;


        return false;


      } finally {


        shareTask = null;


        renderProfileExtras();


      }


    })();


    renderProfileExtras();


    return shareTask;


  }


  async function stopSharing(id) {


    if (stopPending) return;


    stopPending = true;


    shareStatusRevision++;


    shareServerStudentId = id;


    if (syncTimer) { clearTimeout(syncTimer); syncTimer = null; }


    const device = localStorage.getItem(DEVICE + id);


    const output = $('epSimpleShareStatus');


    renderProfileExtras();


    try {


      if (!device) throw new Error('Không tìm thấy mã thiết bị của hồ sơ.');


      // Wait for any in-flight update before requesting deletion.


      if (shareTask) await shareTask;


      await jsonPost('/api/simple/students/progress/stop', {student_id: id, device_token: device});


      shareServerState = false;


      pendingProgressChange = false;


      localStorage.removeItem(SHARE + id);


      announceShareChange();


      if (output) output.textContent = 'Máy chủ xác nhận đã dừng chia sẻ. Cố vấn sẽ không thấy hồ sơ khi tải danh sách mới.';


    } catch (error) {


      if (output) output.textContent = 'Không thể dừng chia sẻ: ' + error.message;


    } finally {


      stopPending = false;


      renderProfileExtras();


    }


  }


  function renderProfileExtras() {


    const id = currentStudent();


    if (!id) return;


    const chosenShare =

      shareServerStudentId === id &&

      shareServerState === true;


    const card = $('epProfileView1P4A');


    const grid = card?.querySelector('.ep-1p4f-grid');


    if (!grid) return;


    let cohortField = $('epSimpleCohortField');


    if (!cohortField) {


      cohortField = el('div', null, 'ep-1p4f-field');


      cohortField.id = 'epSimpleCohortField';


      cohortField.append(el('span', 'Khóa học'), el('strong', cohortValue(id) || 'Chưa cập nhật'));


      grid.append(cohortField);


    }


    let share = $('epSimpleShareBox');


    if (!share) {


      share = el('section', null, 'ep-simple-share');


      share.id = 'epSimpleShareBox';


      share.append(


        el('h3', 'Chia sẻ tiến độ lộ trình với cố vấn'),


        el('p', 'Chỉ chia sẻ số nhiệm vụ hoàn thành trong lộ trình, không chia sẻ điểm số. Bạn có thể dừng chia sẻ và xóa tiến độ đã gửi bất cứ lúc nào.', 'ep-simple-note')


      );


      const overview = el('div', null, 'ep-simple-progress-preview');


      overview.id = 'epSimpleProgressPreview';


      overview.setAttribute('role', 'group');


      overview.setAttribute('aria-label', 'Tóm tắt tiến độ và lựa chọn chia sẻ');


      share.append(overview);


      const actions = el('div', null, 'ep-simple-actions');


      const start = el('button', 'Bật chia sẻ / cập nhật tiến độ');


      start.type = 'button';


      start.addEventListener('click', async () => { await syncProgress(id, true); renderProfileExtras(); });


      const stop = el('button', 'Dừng chia sẻ');


      stop.type = 'button';


      stop.addEventListener('click', () => {


        if (window.confirm('Dừng chia sẻ tiến độ với cố vấn? Tiến độ đã gửi sẽ được xóa khỏi máy chủ.')) {


          stopSharing(id);


        }


      });


      actions.append(start, stop);


      share.append(actions);


      const message = el('p', '', 'ep-simple-note');


      message.id = 'epSimpleShareStatus';


      message.setAttribute('role', 'status');


      message.setAttribute('aria-live', 'polite');


      share.append(message);


      card.append(share);


    }


    /* SIMPLIFY A4.3 STUDENT UX */


    const overview = $('epSimpleProgressPreview');





    if (overview) {


      const summary = currentSummary();





      overview.replaceChildren();





      overview.append(el('strong', shareServerStudentId === id && shareServerState !== null


        ? (chosenShare ? 'Máy chủ xác nhận: đang chia sẻ' : 'Máy chủ xác nhận: chưa chia sẻ')


        : (chosenShare ? 'Thiết bị ghi nhận đã bật chia sẻ; đang xác minh với máy chủ'


          : 'Chưa xác minh trạng thái chia sẻ với máy chủ')));





      if (summary) {


        const percent = (


          100 * summary.completed_tasks / summary.total_tasks


        ).toFixed(1);





        overview.append(el('p',


          'Tiến độ lộ trình: ' +


          summary.completed_tasks + '/' +


          summary.total_tasks +


          ' nhiệm vụ (' + percent + '%).',


          'ep-simple-note'


        ));





        const bar = el('progress');


        bar.max = summary.total_tasks;


        bar.value = summary.completed_tasks;





        bar.setAttribute(


          'aria-label',


          'Số nhiệm vụ đã hoàn thành trong lộ trình'


        );





        overview.append(bar);


      } else {


        overview.append(el('p',


          'Chưa đủ dữ liệu lộ trình để tính tiến độ. Bạn vẫn có thể tạo hoặc cập nhật lộ trình trước khi chia sẻ.',


          'ep-simple-note'


        ));


      }


    }





    const buttons = share.querySelectorAll('button');


    if (buttons[0]) {


      buttons[0].disabled = !!shareTask || stopPending;


      buttons[0].textContent = shareTask ? 'Đang cập nhật…' : 'Bật chia sẻ / cập nhật tiến độ';


    }


    if (buttons[1]) {


      buttons[1].hidden = !chosenShare;


      buttons[1].disabled = stopPending;


      buttons[1].textContent = stopPending ? 'Đang dừng…' : 'Dừng chia sẻ';


    }


    const message = $('epSimpleShareStatus');


    if (message && !message.textContent) {


      message.textContent = !localStorage.getItem(DEVICE + id)


        ? 'Hồ sơ K13 cũ: hãy thoát và đăng ký lại để cố vấn có thể theo dõi.'


        : localStorage.getItem(SHARE + id) === '1'


          ? 'Đang bật chia sẻ tiến độ. Có thể dừng bất cứ lúc nào.'


          : 'Chưa chia sẻ tiến độ. Cố vấn chưa nhìn thấy hồ sơ của bạn.';


    }


  }





  function buildAdvisorPanel() {


    if (advisorPanel) return advisorPanel;


    advisorPanel = el('section', null, 'ep-simple-advisor');


    advisorPanel.id = 'epSimpleAdvisorPanel';


    chooser.insertAdjacentElement('afterend', advisorPanel);


    return advisorPanel;


  }


  /* SIMPLIFY A1.4 */


  function riskName(code) {


    return ({high: 'Ưu tiên trao đổi', medium: 'Nên xem kế hoạch', normal: 'Đã cập nhật',


      no_data: 'Chưa đủ dữ liệu', stale: 'Cần cập nhật'})[code] || 'Chưa rõ';


  }


  function riskDetails(student) {


    if (student.risk_code === 'no_data') return 'Chưa có tiến độ được chia sẻ.';


    if (student.risk_code === 'stale') return 'Dữ liệu tiến độ đã quá 30 ngày.';


    return student.completed_tasks + '/' + student.total_tasks + ' nhiệm vụ (' +


      Number(student.progress_percent).toFixed(1) + '%). ' +


      'Chưa có thời hạn mục tiêu nên không thể kết luận tiến độ chậm hay đúng kế hoạch.';


  }


  function renderAdvisor() {


    const panel = buildAdvisorPanel();





    const savedScrollY = panel.childElementCount


      ? window.scrollY


      : null;





    const restoreRefreshFocus =


      panel.contains(document.activeElement) &&


      document.activeElement?.tagName === 'BUTTON' &&


      document.activeElement.dataset.epRefresh === '1';





    panel.replaceChildren();


    const head = el('div', null, 'ep-simple-advisor-head');


    head.append(


      el('h2', 'Cố vấn học tập — Sinh viên đang chia sẻ'),


      el('p', 'Sinh viên tự đăng ký. Gợi ý trao đổi chỉ dựa trên tỷ lệ nhiệm vụ tự chia sẻ và thời điểm cập nhật; chưa có hạn hoàn thành nên không phải kết luận học chậm hay đánh giá học vụ.', 'ep-simple-note')


    );


    panel.append(head);


    const counts = {high: 0, medium: 0, normal: 0, no_data: 0, stale: 0};


    advisorStudents.forEach(s => { if (counts[s.risk_code] !== undefined) counts[s.risk_code]++; });


    const stats = el('div', null, 'ep-simple-stats');


    [


      ['Sinh viên đang chia sẻ', advisorStudents.length],


      ['Ưu tiên trao đổi', counts.high],


      ['Nên xem kế hoạch', counts.medium],


      ['Cần cập nhật', counts.stale]


    ].forEach(([label, value]) => {


      const item = el('div', null, 'ep-simple-stat');


      item.append(el('span', label), el('strong', value));


      stats.append(item);


    });


    panel.append(stats);


    if (!advisorStudents.length) {


      panel.append(el('p',


        'Chưa có sinh viên bật chia sẻ tiến độ. Chỉ những hồ sơ đã đồng ý chia sẻ mới xuất hiện tại đây.',


        'ep-simple-note'));


    }


    const tools = el('div', null, 'ep-simple-tools');


    const search = el('input');


    search.type = 'search';


    search.placeholder = 'Tìm mã, họ tên, ngành hoặc khóa...';


    search.setAttribute('aria-label', 'Tìm sinh viên');


    const filter = el('select');


    [['all','Tất cả trạng thái'],['high','Ưu tiên trao đổi'],['medium','Nên xem kế hoạch'],


      ['normal','Đã cập nhật'],['stale','Cần cập nhật']]


      .forEach(([value, label]) => filter.append(new Option(label, value)));


    filter.value = advisorFilter;


    const cohortFilter = el('select');


    cohortFilter.setAttribute('aria-label', 'Lọc theo khóa');


    cohortFilter.append(new Option('Tất cả khóa', 'all'));


    [...new Set(advisorStudents.map(s => Number(s.cohort))


      .filter(n => Number.isInteger(n) && n >= 13))].sort((a, b) => a - b)


      .forEach(n => cohortFilter.append(new Option('K' + n, String(n))));


    if (![...cohortFilter.options].some(o => o.value === advisorCohort)) advisorCohort = 'all';


    cohortFilter.value = advisorCohort;


    const majorFilter = el('select');


    majorFilter.setAttribute('aria-label', 'Lọc theo ngành');


    [['all', 'Tất cả ngành'], ['IT', 'Công nghệ thông tin'],


      ['THERMAL', 'Công nghệ kỹ thuật nhiệt']]


      .forEach(([v, label]) => majorFilter.append(new Option(label, v)));


    majorFilter.value = advisorMajor;





    // EAUT-09-FIX: Synchronize advisor filter with EAUT catalog.


    const syncEautAdvisorMajors = () => {
      const selected =
        profileCatalog?.getMajorId?.(advisorMajor)
        || advisorMajor;

      const options = [
        new Option('T' + '\u1ea5t c\u1ea3 ng\u00e0nh', 'all')
      ];

      for (const item of portalMajors) {
        options.push(new Option(item.name, item.id));
      }

      majorFilter.replaceChildren(...options);

      advisorMajor = portalMajors.some(
        item => item.id === selected
      ) ? selected : 'all';

      majorFilter.value = advisorMajor;
    };





    syncEautAdvisorMajors();


    window.addEventListener(


      'eaut:programs-loaded',


      syncEautAdvisorMajors


    );





    const order = el('select');


    order.setAttribute('aria-label', 'Sắp xếp danh sách');


    [['risk', 'Ưu tiên hỗ trợ trước'], ['recent', 'Cập nhật gần nhất'],


      ['name', 'Họ tên A–Z']]


      .forEach(([v, label]) => order.append(new Option(label, v)));


    order.value = advisorSort;


    search.value = advisorQuery;


    const refresh = el('button', 'Làm mới');


    refresh.type = 'button';


    refresh.dataset.epRefresh = '1';


    refresh.addEventListener('click', refreshAdvisor);


    const reset = el('button', 'Xóa bộ lọc');


    reset.type = 'button';


    reset.dataset.epResetFilters = '1';


    reset.addEventListener('click', () => {


      search.value = '';


      filter.value = 'all';


      cohortFilter.value = 'all';


      majorFilter.value = 'all';


      order.value = 'risk';


      advisorSelectedId = null;


      draw();


      search.focus({preventScroll: true});


    });


    tools.append(search, filter, cohortFilter, majorFilter, order, refresh, reset);


    panel.append(tools);


    const visible = el('p', '', 'ep-simple-note');


    visible.id = 'epSimpleVisibleCount';


    visible.setAttribute('aria-live', 'polite');


    panel.append(visible);


    const notice = el('p', 'Đã tải danh sách.', 'ep-simple-note');


    notice.id = 'epSimpleAdvisorNotice';


    notice.setAttribute('role', 'status');


    panel.append(notice);


    const warning = el('section', null, 'ep-simple-alerts');


    warning.append(el('h3', 'Gợi ý trao đổi về tiến độ'));


    const alertList = el('div', null, 'ep-simple-alert-list');


    warning.append(alertList);


    panel.append(warning);


    const wrap = el('div', null, 'ep-simple-table-wrap');


    const table = el('table');


    table.append(el('caption', 'Danh sách sinh viên đang chia sẻ tiến độ', 'ep-simple-sr-only'));


    const thead = el('thead');


    const tr = el('tr');


    ['Mã SV', 'Họ và tên', 'Ngành', 'Khóa', 'Tiến độ', 'Trạng thái', 'Cập nhật'].forEach(x => {


      const th = el('th', x);


      th.scope = 'col';


      tr.append(th);


    });


    thead.append(tr);


    const tbody = el('tbody');


    table.append(thead, tbody);


    wrap.append(table);


    panel.append(wrap);


    const emptyFiltered = el('p', 'Không có sinh viên phù hợp bộ lọc. Hãy thử từ khóa khác hoặc xóa bộ lọc.', 'ep-simple-empty-filter ep-simple-note');


    emptyFiltered.id = 'epSimpleEmptyFiltered';


    emptyFiltered.hidden = true;


    panel.append(emptyFiltered);


    const detail = el('p', 'Chọn một sinh viên để xem thông tin tiến độ.', 'ep-simple-note');


    detail.id = 'epSimpleAdvisorDetail';


    panel.append(detail);


    detail.setAttribute('aria-live', 'polite');





    function showAdvisorDetail(s) {


      detail.textContent = s.full_name + ' (' + s.student_id + ') — ' + riskDetails(s) +


        ' Nguồn: nhiệm vụ lộ trình tự chia sẻ.';


    }





    function draw() {


      advisorFilter = filter.value;


      advisorCohort = cohortFilter.value;


      advisorMajor = majorFilter.value;


      advisorSort = order.value;


      advisorQuery = search.value;


      const query = advisorQuery.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');


      const selected = advisorStudents.filter(s => {


        const content = [s.student_id, s.full_name, advisorMajorName(s.major), 'K' + s.cohort]


          .join(' ').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');


        return content.includes(query) && (filter.value === 'all' || s.risk_code === filter.value)


          && (cohortFilter.value === 'all' || String(s.cohort) === cohortFilter.value)


          && (majorFilter.value === 'all' || s.major === majorFilter.value);


      });


      const priority = {high: 0, medium: 1, stale: 2, no_data: 3, normal: 4};


      selected.sort((a, b) => {


        if (advisorSort === 'name') return a.full_name.localeCompare(b.full_name, 'vi');


        if (advisorSort === 'recent') return String(b.progress_updated_at || '')


          .localeCompare(String(a.progress_updated_at || ''));


        return (priority[a.risk_code] ?? 9) - (priority[b.risk_code] ?? 9)


          || a.full_name.localeCompare(b.full_name, 'vi');


      });


      visible.textContent = 'Hiển thị ' + selected.length + '/' + advisorStudents.length + ' sinh viên.';


      emptyFiltered.hidden = selected.length > 0 || advisorStudents.length === 0;


      tbody.replaceChildren();


      selected.forEach(s => {


        const row = el('tr');


        row.tabIndex = 0;


        row.dataset.risk = s.risk_code;


        row.dataset.selected =


          String(s.student_id) === advisorSelectedId ? 'true' : 'false';


        [s.student_id, s.full_name, advisorMajorName(s.major), 'K' + s.cohort,


          s.progress_percent === null ? '—' : Number(s.progress_percent).toFixed(1) + '%',


          riskName(s.risk_code), formatUpdated(s.progress_updated_at)]


          .forEach(v => row.append(el('td', v)));


        const select = () => {


          advisorSelectedId = String(s.student_id);


          tbody.querySelectorAll('tr[data-selected="true"]').forEach(r => {


            r.dataset.selected = 'false';


          });


          row.dataset.selected = 'true';


          showAdvisorDetail(s);


        };


        row.addEventListener('click', select);


        row.addEventListener('keydown', e => {


          if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(); }


        });


        tbody.append(row);


      });


      const chosen = selected.find(


        s => String(s.student_id) === advisorSelectedId


      );





      if (chosen) {


        showAdvisorDetail(chosen);


      } else {


        detail.textContent =


          'Chọn một sinh viên để xem thông tin tiến độ.';


      }





      alertList.replaceChildren();


      selected.filter(s => s.risk_code === 'high' || s.risk_code === 'medium')


        .forEach(s => {


          const card = el('article', null, 'ep-simple-alert');


          card.dataset.risk = s.risk_code;


          card.append(


            el('strong', s.full_name + ' · ' + s.student_id),


            el('p', riskName(s.risk_code)),


            el('p', riskDetails(s)),


            el('p', 'Đề xuất: trao đổi về mục tiêu và thời hạn tự đặt; không suy đoán học chậm chỉ từ tỷ lệ hoàn thành.', 'ep-simple-note')


          );


          alertList.append(card);


        });


      if (!alertList.children.length) alertList.append(el('p', 'Không có cảnh báo phù hợp bộ lọc.', 'ep-simple-note'));


    }


    search.addEventListener('input', draw);


    filter.addEventListener('change', draw);


    cohortFilter.addEventListener('change', draw);


    majorFilter.addEventListener('change', draw);


    order.addEventListener('change', draw);


    draw();





    if (savedScrollY !== null) {


      const maxY = Math.max(


        0,


        document.documentElement.scrollHeight - window.innerHeight


      );





      const desiredY = Math.min(savedScrollY, maxY);





      if (Math.abs(window.scrollY - desiredY) > 1) {


        window.scrollTo(0, desiredY);


      }





      if (restoreRefreshFocus) {


        refresh.focus({preventScroll: true});


      }


    }





    enforceAdvisorView();


  }


  async function refreshAdvisor() {


    if (!advisorToken || advisorRefreshing) return;





    advisorRefreshing = true;


    const requestedToken = advisorToken;





    const button = advisorPanel?.querySelector(


      '[data-ep-refresh="1"]'


    );





    if (button) {


      button.textContent = 'Đang làm mới…';


      button.setAttribute('aria-busy', 'true');


    }





    const notice = $('epSimpleAdvisorNotice');


    if (notice) {


      notice.textContent = 'Đang tải danh sách…';


    }





    try {


      const data = await request('/api/simple/advisors/students', {


        headers: {Authorization: 'Bearer ' + requestedToken}


      });





      if (advisorToken !== requestedToken) return;





      advisorStudents = Array.isArray(data.students)


        ? data.students


        : [];





      if (advisorSelectedId &&


          !advisorStudents.some(


            s => String(s.student_id) === advisorSelectedId


          )) {


        advisorSelectedId = null;


      }





      renderAdvisor();





      const synced = $('epSimpleAdvisorNotice');





      if (synced) {


        synced.textContent =


          'Đã đồng bộ với máy chủ lúc ' +


          new Date().toLocaleTimeString('vi-VN', {


            hour: '2-digit',


            minute: '2-digit'


          }) + '.';


      }





    } catch (error) {


      if (advisorToken !== requestedToken) return;





      if (error.status === 401 || error.status === 403) {


        advisorToken = null;


        advisorId = null;


        advisorStudents = [];


        advisorSelectedId = null;





        setAdvisorMode(false);





        advisorPanel?.remove();


        advisorPanel = null;


        role = null;





        renderHeader();





        showMessage(


          'Phiên cố vấn đã hết hạn hoặc không còn quyền. Vui lòng đăng nhập lại.'


        );





      } else {


        // Do not keep showing a cached list after sharing may have been revoked.


        advisorStudents = [];


        advisorSelectedId = null;


        renderAdvisor();


        const info = $('epSimpleAdvisorNotice');


        if (info) info.textContent =


          'Không tải được dữ liệu mới. Đã ẩn danh sách cũ để bảo vệ quyền riêng tư. ' + error.message;


      }





    } finally {


      advisorRefreshing = false;





      const currentButton = advisorPanel?.querySelector(


        '[data-ep-refresh="1"]'


      );





      if (currentButton) {


        currentButton.textContent = 'Làm mới';


        currentButton.removeAttribute('aria-busy');


      }


    }


  }


  async function loginAdvisor() {


    if (currentStudent()) { showMessage('Vui lòng thoát hồ sơ sinh viên trước.'); return; }


    const id = idInput.value.trim().toLowerCase();


    if (!/^gv\d{8}$/.test(id) || !pass.value) {


      showMessage('Nhập mã cố vấn dạng gv + 8 chữ số và mật khẩu.');


      return;


    }


    const button = form.querySelector('button[type="submit"]');


    if (button) button.disabled = true;


    showMessage('Đang xác thực cố vấn...');


    try {


      const login = await jsonPost('/api/k14/auth/login', {user_id: id, password: pass.value});


      pass.value = '';


      if (login.role !== 'advisor' || !login.access_token) {


        if (login.access_token) await jsonPost('/api/k14/auth/logout', {}, login.access_token).catch(() => {});


        throw new Error('Tài khoản không có quyền cố vấn.');


      }


      const me = await request('/api/k14/auth/me', {


        headers: {Authorization: 'Bearer ' + login.access_token}


      });


      if (me.role !== 'advisor' || me.user_id !== id) {


        await jsonPost('/api/k14/auth/logout', {}, login.access_token).catch(() => {});


        throw new Error('Không xác minh được vai trò cố vấn.');


      }


      advisorToken = login.access_token;


      advisorId = id;


      setAdvisorMode(true);


      location.hash = '#profile';


      renderHeader();


      await refreshAdvisor();


    } catch (error) {


      showMessage('Đăng nhập thất bại: ' + error.message);


    } finally { pass.value = ''; if (button) button.disabled = false; }


  }


  async function advisorLogout() {


    const token = advisorToken;


    advisorToken = null;


    advisorId = null;


    advisorStudents = [];


    advisorSelectedId = null;


    // Clear advisor data from the screen before waiting for the network.


    setAdvisorMode(false);


    advisorPanel?.remove();


    advisorPanel = null;


    role = null;


    form.hidden = true;


    location.hash = '#profile';


    renderHeader();


    let revoked = true;


    if (token) {


      try { await jsonPost('/api/k14/auth/logout', {}, token); }


      catch { revoked = false; }


    }


    showMessage(revoked ? 'Đã đăng xuất cố vấn.' :


      'Đã đóng giao diện cố vấn, nhưng chưa xác nhận được việc thu hồi phiên trên máy chủ.');


  }





  form.addEventListener('submit', event => {


    event.preventDefault();


    event.stopImmediatePropagation(); // Block legacy demo validation handlers.


    if (role === 'student') registerStudent();


    else if (role === 'advisor') loginAdvisor();


    else showMessage('Hãy chọn vai trò trước.');


  }, true);





  function onProgressUpdated() {


    const id = currentStudent();





    if (!id || stopPending) return;





    if (


      shareServerStudentId !== id ||


      shareServerState !== true


    ) {


      pendingProgressChange = true;


      return;


    }





    pendingProgressChange = false;





    if (syncTimer) clearTimeout(syncTimer);


    syncTimer = setTimeout(() => { syncTimer = null; syncProgress(id, false); }, 650);


  }


  window.addEventListener('edupath:progress-updated', onProgressUpdated);


  window.addEventListener('edupath:progress-updated', renderProfileExtras);


  function afterRender() {


    if (advisorToken) setAdvisorMode(true);


    renderHeader();


    renderProfileExtras();


    const id = currentStudent();


    if (id && localStorage.getItem(DEVICE + id)) {
      if (shareServerStudentId !== id || shareServerState === null) {
        const shareNotice = $('epSimpleShareStatus');
        if (shareNotice) {
          shareNotice.textContent =
            '?ang x?c minh tr?ng th?i chia s? v?i m?y ch??';
        }
      }



      refreshStudentShareStatus();


    }


  }


  function init() {


    // Legacy advisor mode was a demo with no server authentication. Retire its session.


    sessionStorage.removeItem('edupath_advisor_demo_v1');


    afterRender();


    setTimeout(afterRender, 80); // K13 profile card is created by a later script.


    window.addEventListener('hashchange', () => setTimeout(renderProfileExtras, 0));





    function syncVisibleView() {


      if (document.visibilityState !== 'visible') return;





      if (advisorToken) {


        const active = document.activeElement;





        if (


          advisorPanel?.contains(active) &&


          /^(INPUT|SELECT|TEXTAREA)$/.test(active?.tagName || '')


        ) {


          return;


        }





        refreshAdvisor();





      } else if (currentStudent()) {


        refreshStudentShareStatus();


      }


    }





    window.addEventListener('focus', syncVisibleView);





    document.addEventListener(


      'visibilitychange',


      syncVisibleView


    );





    window.addEventListener('storage', event => {


      const id = currentStudent();





      if (


        event.key !== SHARE_CHANGE &&


        (!id || event.key !== SHARE + id)


      ) {


        return;


      }





      if (advisorToken) {


        if (document.visibilityState === 'visible') {


          refreshAdvisor();


        }





      } else if (id) {


        // Pause automatic uploads until server status is checked.


        shareServerState = null;


        shareStatusRevision++;

        renderProfileExtras();
        const shareNotice = $('epSimpleShareStatus');
        if (shareNotice) {
          shareNotice.textContent =
            '?ang x?c minh tr?ng th?i chia s? v?i m?y ch??';
        }

        if (syncTimer) {


          clearTimeout(syncTimer);


          syncTimer = null;


        }





        if (shareStatusTask) {


          shareStatusTask.finally(refreshStudentShareStatus);


        } else {


          refreshStudentShareStatus();


        }


      }


    });





    // Other browsers cannot receive same-origin storage events.


    setInterval(syncVisibleView, 30000);


    document.addEventListener('click', () => {


      if (advisorToken) {


        enforceAdvisorView();


      } else {


        setTimeout(renderProfileExtras, 0);


      }


    });


  }


  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, {once: true});


  else init();


  window.EduPathSimplePortalV1 = Object.freeze({refresh: afterRender});


})();