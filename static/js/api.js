/**
 * SkillZen AI v2.0 - Unified API Client & UI Helpers
 */

(function () {
  function escapeHtml(value) {
    if (value === null || value === undefined) return '';
    return String(value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function safeUrl(url) {
    if (!url) return '#';
    try {
      const parsed = new URL(String(url), window.location.origin);
      if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
        return parsed.href;
      }
    } catch (_) {
      return '#';
    }
    return '#';
  }

  function ensureToastStack() {
    let stack = document.getElementById('sz-toast-stack');
    if (!stack) {
      stack = document.createElement('div');
      stack.id = 'sz-toast-stack';
      stack.className = 'toast-stack';
      document.body.appendChild(stack);
    }
    return stack;
  }

  function toast(message, type = 'info', duration = 3200) {
    const stack = ensureToastStack();
    const el = document.createElement('div');
    el.className = `sz-toast ${type}`;
    const icon =
      type === 'success'
        ? 'fa-check-circle'
        : type === 'error'
        ? 'fa-exclamation-circle'
        : 'fa-info-circle';
    el.innerHTML = `<i class="fas ${icon}"></i><span>${escapeHtml(message)}</span>`;
    stack.appendChild(el);

    setTimeout(() => {
      el.style.opacity = '0';
      el.style.transform = 'translateX(20px)';
      el.style.transition = 'opacity 0.25s ease, transform 0.25s ease';
      setTimeout(() => el.remove(), 260);
    }, duration);
  }

  function animateValue(el, endValue, suffix = '', decimals = 0, duration = 650) {
    if (!el) return;
    const target = Number(endValue) || 0;
    const startTime = performance.now();

    function frame(now) {
      const progress = Math.min(1, (now - startTime) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      const current = target * eased;
      el.textContent = `${current.toFixed(decimals)}${suffix}`;
      if (progress < 1) {
        requestAnimationFrame(frame);
      } else {
        el.textContent = `${target.toFixed(decimals)}${suffix}`;
      }
    }

    requestAnimationFrame(frame);
  }

  window.SkillZenUI = {
    escapeHtml,
    safeUrl,
    toast,
    animateValue,
  };
})();

class SkillZenAPI {
  constructor() {
    this.baseURL = window.location.origin;
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    const isFormData = options.body instanceof FormData;
    const headers = isFormData
      ? { ...(options.headers || {}) }
      : { 'Content-Type': 'application/json', ...(options.headers || {}) };

    const config = {
      credentials: 'same-origin',
      ...options,
      headers,
    };

    const response = await fetch(url, config);
    let data = {};
    try {
      data = await response.json();
    } catch (_) {
      data = {};
    }

    if (!response.ok) {
      const err = new Error(data.error || `HTTP error ${response.status}`);
      err.status = response.status;
      err.data = data;
      throw err;
    }

    return data;
  }

  // Health & Stats
  getHealth() {
    return this.request('/api/health');
  }

  getStats() {
    return this.request('/api/stats');
  }

  // Student & Unified Auth
  unifiedLogin(identifier, password) {
    return this.request('/auth/unified-login', {
      method: 'POST',
      body: JSON.stringify({ identifier, password }),
    });
  }

  getStudentDashboard() {
    return this.request('/api/student/dashboard');
  }

  registerStudent(payload) {
    return this.request('/auth/student/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  loginStudent(identifier, password) {
    return this.request('/auth/student/login', {
      method: 'POST',
      body: JSON.stringify({ identifier, password }),
    });
  }

  demoLoginStudent() {
    return this.request('/auth/student/demo', { method: 'POST' });
  }

  logoutStudent() {
    return this.request('/auth/student/logout', { method: 'POST' });
  }

  getStudentMe() {
    return this.request('/auth/student/me');
  }

  // Skills & Recommendations
  getAllSkills() {
    return this.request('/student/skills/all');
  }

  getRecommendations(studentData) {
    return this.request('/student/recommend', {
      method: 'POST',
      body: JSON.stringify(studentData),
    });
  }

  trackCompanyView(companyId) {
    return this.request(`/api/companies/${companyId}/view`, { method: 'POST' });
  }

  // Profile
  getProfile(userId) {
    return this.request(`/profile/${encodeURIComponent(userId)}`);
  }

  updateProfile(userId, payload) {
    return this.request(`/profile/${encodeURIComponent(userId)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
  }

  uploadAvatar(userId, formData) {
    return this.request(`/profile/${encodeURIComponent(userId)}/avatar`, {
      method: 'POST',
      body: formData,
    });
  }

  uploadResume(userId, formData) {
    return this.request(`/profile/${encodeURIComponent(userId)}/resume`, {
      method: 'POST',
      body: formData,
    });
  }

  // Applications
  createApplication(payload) {
    return this.request('/api/applications', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  getMyApplications() {
    return this.request('/api/applications/me');
  }

  getStudentApplications(studentId) {
    return this.request(`/api/applications/student/${encodeURIComponent(studentId)}`);
  }

  updateApplicationNotes(appId, notes) {
    return this.request(`/api/applications/${appId}/notes`, {
      method: 'PUT',
      body: JSON.stringify({ notes }),
    });
  }

  withdrawApplication(appId) {
    return this.request(`/api/applications/${appId}`, { method: 'DELETE' });
  }

  // Trends & Learning Paths
  getSkillTrends() {
    return this.request('/api/skill-trends');
  }

  getLearningPaths() {
    return this.request('/api/learning-paths');
  }

  saveLearningProgress(pathId, completedSteps, addToProfile = false) {
    return this.request(`/api/learning-paths/${pathId}/progress`, {
      method: 'POST',
      body: JSON.stringify({
        completed_steps: completedSteps,
        add_to_profile: addToProfile,
      }),
    });
  }

  // Analytics
  getPlatformStats() {
    return this.request('/analytics/platform-stats');
  }

  getTrendingSkills() {
    return this.request('/analytics/trending-skills');
  }

  getSkillGapSummary() {
    return this.request('/analytics/skill-gap-summary');
  }

  getTimeline(days = 30) {
    return this.request(`/analytics/timeline?days=${days}`);
  }

  // Admin
  login(username, password) {
    return this.request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
  }

  logout() {
    return this.request('/auth/logout', { method: 'POST' });
  }

  checkAuth() {
    return this.request('/auth/check');
  }

  getCompanies(params = {}) {
    const qs = new URLSearchParams();
    if (params.page) qs.set('page', params.page);
    if (params.per_page) qs.set('per_page', params.per_page);
    if (params.search) qs.set('search', params.search);
    if (params.vtu_only) qs.set('vtu_only', 'true');
    const q = qs.toString();
    return this.request(`/admin/companies${q ? `?${q}` : ''}`);
  }

  addCompany(companyData) {
    return this.request('/admin/companies', {
      method: 'POST',
      body: JSON.stringify(companyData),
    });
  }

  updateCompany(companyId, companyData) {
    return this.request(`/admin/companies/${companyId}`, {
      method: 'PUT',
      body: JSON.stringify(companyData),
    });
  }

  deleteCompany(companyId) {
    return this.request(`/admin/companies/${companyId}`, { method: 'DELETE' });
  }

  importCompaniesCsv(formData) {
    return this.request('/admin/companies/import-csv', {
      method: 'POST',
      body: formData,
    });
  }

  getAdminApplications(status = 'all') {
    const query = status && status !== 'all' ? `?status=${encodeURIComponent(status)}` : '';
    return this.request(`/admin/applications${query}`);
  }

  updateApplicationStatus(appId, status, notes = undefined) {
    const body = { status };
    if (notes !== undefined) body.notes = notes;
    return this.request(`/admin/applications/${appId}/status`, {
      method: 'PUT',
      body: JSON.stringify(body),
    });
  }

  refreshSkillTrends() {
    return this.request('/api/skill-trends/update', { method: 'POST' });
  }
}

window.api = new SkillZenAPI();
