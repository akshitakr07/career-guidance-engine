const form = document.getElementById('career-form');
const steps = Array.from(document.querySelectorAll('#career-form .step'));
const routeStops = Array.from(document.querySelectorAll('.route-stop'));
const loadingStep = document.getElementById('loading-step');
const reportStep = document.getElementById('report-step');
const reportContent = document.getElementById('report-content');

let currentStep = 0;

function showStep(index) {
  steps.forEach(s => s.classList.remove('active'));
  steps[index].classList.add('active');
  currentStep = index;
  routeStops.forEach((stop, i) => {
    stop.classList.toggle('active', i === index);
    stop.classList.toggle('done', i < index);
  });
}

document.querySelectorAll('.next-btn:not(.submit-btn)').forEach(btn => {
  btn.addEventListener('click', () => {
    const required = steps[currentStep].querySelectorAll('[required]');
    for (const field of required) {
      if (!field.value.trim()) {
        field.reportValidity();
        return;
      }
    }
    if (currentStep < steps.length - 1) showStep(currentStep + 1);
  });
});

document.querySelectorAll('.back-btn').forEach(btn => {
  if (btn.id === 'restart-btn') return;
  btn.addEventListener('click', () => {
    if (currentStep > 0) showStep(currentStep - 1);
  });
});

form.addEventListener('submit', async (e) => {
  e.preventDefault();

  const formData = new FormData(form);
  const payload = {};
  for (const [key, value] of formData.entries()) payload[key] = value;

  // Convert comma-separated fields into arrays for cleaner AI input
  ['skills', 'interests'].forEach(key => {
    if (payload[key]) {
      payload[key] = payload[key].split(',').map(s => s.trim()).filter(Boolean);
    }
  });

  steps.forEach(s => s.classList.remove('active'));
  loadingStep.classList.add('active');

  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 120000);
    const res = await fetch('/api/submit', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal: controller.signal
    });
    clearTimeout(timeoutId);
    const data = await res.json();

    loadingStep.classList.remove('active');

    if (!res.ok) {
      renderError(data.error || 'Something went wrong. Please try again.');
    } else {
      renderReport(data);
    }
    reportStep.classList.add('active');
    routeStops.forEach((stop, i) => {
      stop.classList.toggle('active', i === 4);
      stop.classList.toggle('done', i < 4);
    });
  } catch (err) {
    loadingStep.classList.remove('active');
    const msg = err && err.name === 'AbortError'
      ? 'The request timed out. This usually means the AI is taking longer than expected — please try again.'
      : 'Could not reach the server. Please check your connection and try again. (Tip: open http://127.0.0.1:5000 in a regular browser tab if the preview fails.)';
    renderError(msg);
    reportStep.classList.add('active');
  }
});

function renderError(message) {
  reportContent.innerHTML = `
    <p class="eyebrow">Something went wrong</p>
    <h1>We hit a snag</h1>
    <div class="error-box">${escapeHtml(message)}</div>
  `;
}

function listToHtml(arr) {
  if (!arr || arr.length === 0) return '<p>Not available.</p>';
  return `<ul>${arr.map(item => `<li>${escapeHtml(item)}</li>`).join('')}</ul>`;
}

function pillsToHtml(arr) {
  if (!arr || arr.length === 0) return '<p>Not available.</p>';
  return arr.map(item => `<span class="pill">${escapeHtml(item)}</span>`).join('');
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = String(str);
  return div.innerHTML;
}

function renderReport(data) {
  const report = data.pipeline && data.pipeline.final_report;

  if (!report || report.error) {
    renderError((report && report.raw_response) || 'The AI could not generate a report. Please try again.');
    return;
  }

  const leadNote = data.lead && data.lead.qualified
    ? `<p class="eyebrow">✓ You've been flagged for counseling follow-up (${escapeHtml(data.lead.lead_type)})</p>`
    : '';

  reportContent.innerHTML = `
    <p class="eyebrow">Your report</p>
    <h1>Your Career Compass</h1>
    ${leadNote}

    <div class="report-card">
      <h2>Career profile</h2>
      <p>${escapeHtml(report.career_profile_summary || '')}</p>
    </div>

    <div class="report-card">
      <h2>Recommended career paths</h2>
      ${listToHtml(report.recommended_career_paths)}
    </div>

    <div class="report-card">
      <h2>Suitable job roles</h2>
      ${pillsToHtml(report.suitable_job_roles)}
    </div>

    <div class="report-card">
      <h2>Skills to learn</h2>
      ${pillsToHtml(report.skills_to_learn)}
    </div>

    <div class="report-card">
      <h2>Recommended degree programs</h2>
      ${listToHtml(report.recommended_degree_programs)}
    </div>

    <div class="report-card">
      <h2>Recommended universities</h2>
      ${listToHtml(report.recommended_universities)}
    </div>

    <div class="report-card">
      <h2>Short-term plan (3–6 months)</h2>
      ${listToHtml(report.short_term_action_plan)}
    </div>

    <div class="report-card">
      <h2>Long-term plan (1–3 years)</h2>
      ${listToHtml(report.long_term_action_plan)}
    </div>

    <div class="recommendation-box">
      <p class="eyebrow">AI's overall recommendation</p>
      <p>${escapeHtml(report.ai_overall_recommendation || '')}</p>
    </div>
  `;
}

document.getElementById('restart-btn').addEventListener('click', () => {
  form.reset();
  reportStep.classList.remove('active');
  showStep(0);
});
