(() => {
  "use strict";

  if (window.EduPathMultiMajorResultsV1) return;

  const escapeHTML = value => String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");

  const list = value =>
    Array.isArray(value) ? value : [];

  function analysis(data) {
    const source = data?.analysis || data || {};
    const skills = list(source.skill_gaps);

    return `
      <section class="ep-mm-result-section">
        <h3>Phân tích khoảng cách kỹ năng</h3>
        <div class="ep-mm-result-grid">
          ${skills.map(item => {
            const name = escapeHTML(item.skill);
            const current = Math.max(
              0, Math.min(5, Number(item.current_level) || 0)
            );
            const target = Math.max(
              0, Math.min(5, Number(item.target_level) || 5)
            );
            const gap = Math.max(0, target - current);

            return `
              <article class="ep-mm-result-card">
                <strong>${name}</strong>
                <div class="ep-mm-result-bar">
                  <span style="width:${current * 20}%"></span>
                </div>
                <p>Hiện tại: ${current}/5</p>
                <p>Mục tiêu: ${target}/5</p>
                <p>Khoảng cách: ${gap}</p>
              </article>`;
          }).join("")}
        </div>
      </section>`;
  }

  function recommendations(data) {
    const items = list(
      data?.recommendations?.recommendations ||
      data?.recommendations ||
      []
    );

    return `
      <section class="ep-mm-result-section">
        <h3>Đề xuất cải thiện kỹ năng</h3>
        <div class="ep-mm-result-grid">
          ${items.map((item, index) => {
            const title = typeof item === "string"
              ? `Đề xuất ${index + 1}`
              : item.skill || item.title || `Đề xuất ${index + 1}`;

            const description = typeof item === "string"
              ? item
              : item.suggested_activity ||
                item.activity ||
                item.description ||
                item.recommendation ||
                "";

            return `
              <article class="ep-mm-result-card">
                <strong>${escapeHTML(title)}</strong>
                <p>${escapeHTML(description)}</p>
              </article>`;
          }).join("")}
        </div>
      </section>`;
  }

  function roadmap(data) {
    const weeks = list(data?.weeks);

    return `
      <section class="ep-mm-result-section">
        <h3>Lộ trình ${escapeHTML(data?.duration_weeks)} tuần</h3>
        <p>Tổng nhiệm vụ: ${escapeHTML(data?.total_tasks)}</p>
        <div class="ep-mm-result-grid">
          ${weeks.map(week => `
            <article class="ep-mm-result-card">
              <h4>Tuần ${escapeHTML(week.week)}</h4>
              <ol>
                ${list(week.tasks).map(task => {
                  const value = typeof task === "string"
                    ? task
                    : task.title ||
                      task.task ||
                      task.activity ||
                      task.description ||
                      JSON.stringify(task);

                  return `<li>${escapeHTML(value)}</li>`;
                }).join("")}
              </ol>
            </article>
          `).join("")}
        </div>
      </section>`;
  }

  function render(type, data, container) {
    if (!container) return false;

    let html = "";

    if (type === "analysis") {
      html = analysis(data) + recommendations(data);
    } else if (type === "roadmap") {
      html = roadmap(data);
    } else {
      return false;
    }

    container.innerHTML = html;
    return true;
  }

  window.EduPathMultiMajorResultsV1 = Object.freeze({
    render,
    renderAnalysis: analysis,
    renderRecommendations: recommendations,
    renderRoadmap: roadmap
  });
})();