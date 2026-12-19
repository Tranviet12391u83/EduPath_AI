(() => {
  'use strict';

  if (window.EduPathMultiMajorUI) return;

  const API = '/api/eaut/multimajor';
  const EXCLUDED = new Set(['IT', 'THERMAL']);
  let majors = [];

  const $ = id => document.getElementById(id);

  function node(tag, text, parent) {
    const element = document.createElement(tag);
    if (text !== undefined && text !== null) {
      element.textContent = String(text);
    }
    if (parent) parent.appendChild(element);
    return element;
  }

  async function request(path, options = {}) {
    const response = await fetch(API + path, {
      cache: 'no-store',
      ...options
    });

    let data;
    try {
      data = await response.json();
    } catch {
      throw new Error('API returned invalid JSON');
    }

    if (!response.ok) {
      throw new Error(
        typeof data.detail === 'string'
          ? data.detail
          : 'HTTP ' + response.status
      );
    }

    return data;
  }

  function clear(element) {
    if (element) element.replaceChildren();
  }

  function status(message, error = false) {
    const target = $('epMultiMajorStatus');
    if (!target) return;
    target.textContent = message;
    target.dataset.error = String(error);
  }

  async function loadMajors() {
    const data = await request('/majors');

    if (!Array.isArray(data.majors)) {
      throw new Error('Invalid major catalog');
    }

    majors = data.majors.filter(
      item => item && !EXCLUDED.has(item.id)
    );

    const select = $('epMultiMajorSelect');
    if (!select) return majors;

    clear(select);
    node('option', 'Chọn ngành học', select).value = '';

    for (const major of majors) {
      const option = node(
        'option',
        major.name || major.name_vi || major.id,
        select
      );
      option.value = major.id;
    }

    return majors;
  }

  async function loadQuestions() {
    const select = $('epMultiMajorSelect');
    const majorId = select?.value;

    const host = $('epMultiMajorQuestions');
    const result = $('epMultiMajorResult');

    clear(host);
    clear(result);

    if (!majorId) {
      status('Vui lòng chọn ngành học.');
      return;
    }

    status('Đang tải câu hỏi...');

    try {
      const data = await request(
        '/' + encodeURIComponent(majorId) + '/questions'
      );

      if (!Array.isArray(data.questions) ||
          data.questions.length !== 9) {
        throw new Error('Expected 9 questions');
      }

      for (const question of data.questions) {
        const wrapper = node('div', '', host);
        wrapper.className = 'ep-mm-question';

        const label = node(
          'label',
          question.label || question.id,
          wrapper
        );

        const input = node('select', '', wrapper);
        input.dataset.questionId = question.id;
        input.setAttribute(
          'aria-label',
          question.label || question.id
        );

        for (let score = 1; score <= 5; score++) {
          const option = node(
            'option',
            score + '/5',
            input
          );
          option.value = String(score);
        }

        input.value = '3';
        label.htmlFor = 'ep-mm-' + question.id;
        input.id = 'ep-mm-' + question.id;
      }

      status('Đã tải 9 câu hỏi. Hãy đánh giá từng kỹ năng.');
    } catch (error) {
      status(error.message, true);
    }
  }

  function answers() {
    const result = {};
    const inputs = document.querySelectorAll(
      '#epMultiMajorQuestions select[data-question-id]'
    );

    if (inputs.length !== 9) {
      throw new Error('Chưa tải đủ 9 câu hỏi.');
    }

    for (const input of inputs) {
      const value = Number(input.value);

      if (!Number.isInteger(value) ||
          value < 1 || value > 5) {
        throw new Error('Điểm đánh giá không hợp lệ.');
      }

      result[input.dataset.questionId] = value;
    }

    return result;
  }

  function showJSON(title, data, host) {
    const section = node('section', '', host);
    section.className = 'ep-mm-output';

    node('h3', title, section);

    const pre = node(
      'pre',
      JSON.stringify(data, null, 2),
      section
    );

    pre.className = 'ep-mm-json';
  }

  async function analyze() {
    const majorId = $('epMultiMajorSelect')?.value;
    if (!majorId) {
      status('Vui lòng chọn ngành.', true);
      return;
    }

    try {
      const payload = {answers: answers()};

      status('Đang phân tích...');

      const data = await request(
        '/' + encodeURIComponent(majorId) + '/analyze',
        {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify(payload)
        }
      );

      const host = $('epMultiMajorResult');
      clear(host);

      const renderer = window.EduPathMultiMajorResultsV1;
      if (!renderer || typeof renderer.render !== 'function') {
        throw new Error('Results renderer missing');
      }
      if (!renderer.render('analysis', data, host)) {
        throw new Error('Analysis rendering failed');
      }

      status('Phân tích hoàn thành.');
    } catch (error) {
      status(error.message, true);
    }
  }

  async function roadmap() {
    const majorId = $('epMultiMajorSelect')?.value;
    if (!majorId) {
      status('Vui lòng chọn ngành.', true);
      return;
    }

    try {
      const duration = Number(
        $('epMultiMajorDuration')?.value || 8
      );

      status('Đang tạo lộ trình...');

      const payloadAnswers = answers();
      const data = await request(
        '/' + encodeURIComponent(majorId) + '/roadmap',
        {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            answers: payloadAnswers,
            duration_weeks: duration
          })
        }
      );

      const host = $('epMultiMajorResult');
      clear(host);

      const renderer = window.EduPathMultiMajorResultsV1;
      if (!renderer || typeof renderer.render !== 'function') {
        throw new Error('Results renderer missing');
      }
      if (!renderer.render('roadmap', data, host)) {
        throw new Error('Roadmap rendering failed');
      }

      const bridge = window.EduPathMultiMajorRoadmapBridge;
      if (!bridge || typeof bridge.capture !== 'function') {
        throw new Error('Multi-Major Roadmap Bridge missing');
      }
      bridge.capture(majorId, payloadAnswers, duration, data, host);
      status('Đã tạo lộ trình học tập.');
    } catch (error) {
      status(error.message, true);
    }
  }

  function mount() {
    if ($('epMultiMajorPanel')) return;

    const aiPage = document.getElementById(
      'epAIAnalysisPage'
    );

    if (!aiPage) return;

    let anchor = document.getElementById(
      'epMultiMajorMount'
    );

    if (!anchor) {
      anchor = document.createElement('div');
      anchor.id = 'epMultiMajorMount';
      aiPage.appendChild(anchor);
    }

    if (!aiPage.contains(anchor)) {
      throw new Error(
        'Multimajor mount outside AI analysis page'
      );
    }

    const panel = node('section', '', anchor);
    panel.id = 'epMultiMajorPanel';

    node('h2', 'Đánh giá kỹ năng đa ngành', panel);

    node(
      'p',
      'Bộ đánh giá dựa trên quy tắc và mức độ tự đánh giá, không phải mô hình AI được huấn luyện cho từng ngành.',
      panel
    );

    const select = node('select', '', panel);
    select.id = 'epMultiMajorSelect';
    select.setAttribute('aria-label', 'Chọn ngành học');

    const questions = node('div', '', panel);
    questions.id = 'epMultiMajorQuestions';

    const duration = node('select', '', panel);
    duration.id = 'epMultiMajorDuration';
    duration.setAttribute('aria-label', 'Thời lượng lộ trình');

    for (const weeks of [4, 8, 12]) {
      const option = node(
        'option',
        weeks + ' tuần',
        duration
      );
      option.value = String(weeks);
    }
    duration.value = '8';

    const analyzeButton = node(
      'button',
      'Phân tích kỹ năng',
      panel
    );
    analyzeButton.type = 'button';

    const roadmapButton = node(
      'button',
      'Tạo lộ trình',
      panel
    );
    roadmapButton.type = 'button';

    const message = node('p', '', panel);
    message.id = 'epMultiMajorStatus';
    message.setAttribute('role', 'status');

    const result = node('div', '', panel);
    result.id = 'epMultiMajorResult';

    select.addEventListener('change', loadQuestions);
    analyzeButton.addEventListener('click', analyze);
    roadmapButton.addEventListener('click', roadmap);

    loadMajors().then(
      () => status('Chọn ngành để bắt đầu đánh giá.'),
      error => status(error.message, true)
    );
  }

  window.EduPathMultiMajorUI = Object.freeze({
    mount,
    loadMajors,
    loadQuestions,
    analyze,
    roadmap
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mount);
  } else {
    mount();
  }
})();
