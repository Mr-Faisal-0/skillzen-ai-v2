/**
 * SkillZen AI v2.0 - Learning Paths Controller
 * Supports ?skill= query filtering, interactive step checkboxes synced to backend (or localStorage),
 * and adding completed skills directly to the student's profile.
 */

class LearningPathsPage {
  constructor() {
    this.paths = [];
    this.authenticated = false;
    this.difficultyFilter = 'all';
    const params = new URLSearchParams(window.location.search);
    this.searchQuery = (params.get('skill') || '').trim();
    this.init();
  }

  async init() {
    try {
      const me = await window.api.getStudentMe();
      this.authenticated = Boolean(me.authenticated && me.student);
    } catch (_) {
      this.authenticated = false;
    }

    const searchInput = document.getElementById('lp-search-input');
    if (searchInput && this.searchQuery) {
      searchInput.value = this.searchQuery;
    }

    await this.loadPaths();
    this.setupControls();
  }

  async loadPaths() {
    try {
      const data = await window.api.getLearningPaths();
      this.paths = (data.learning_paths || []).map((p) => {
        if (!this.authenticated) {
          const saved = this._loadLocalProgress(p.id);
          if (saved) {
            const total = (p.learning_steps || []).length;
            p.progress = {
              completed_steps: saved,
              status: total && saved.length >= total ? 'completed' : saved.length ? 'in_progress' : 'not_started',
              percent: total ? Math.round((saved.length / total) * 100) : 0,
            };
          }
        }
        return p;
      });
      this.renderPaths();
    } catch (_) {
      window.SkillZenUI.toast('Failed to load learning paths', 'error');
    }
  }

  _loadLocalProgress(pathId) {
    try {
      const raw = localStorage.getItem(`sz_lp_${pathId}`);
      return raw ? JSON.parse(raw) : null;
    } catch (_) {
      return null;
    }
  }

  _saveLocalProgress(pathId, steps) {
    try {
      localStorage.setItem(`sz_lp_${pathId}`, JSON.stringify(steps));
    } catch (_) {}
  }

  setupControls() {
    document.getElementById('lp-search-input')?.addEventListener('input', (e) => {
      this.searchQuery = e.target.value.trim();
      this.renderPaths();
    });
    document.getElementById('lp-clear-filter')?.addEventListener('click', () => {
      this.searchQuery = '';
      this.difficultyFilter = 'all';
      const input = document.getElementById('lp-search-input');
      if (input) input.value = '';
      document.querySelectorAll('.lp-diff-btn').forEach((b) => {
        b.classList.toggle('active', b.dataset.difficulty === 'all');
      });
      this.renderPaths();
    });
    document.querySelectorAll('.lp-diff-btn').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        document.querySelectorAll('.lp-diff-btn').forEach((b) => b.classList.remove('active'));
        e.currentTarget.classList.add('active');
        this.difficultyFilter = e.currentTarget.dataset.difficulty;
        this.renderPaths();
      });
    });
  }

  renderPaths() {
    const container = document.getElementById('learning-paths-container');
    if (!container) return;
    const { escapeHtml, safeUrl } = window.SkillZenUI;

    const q = this.searchQuery.toLowerCase();
    const filtered = this.paths.filter((p) => {
      if (this.difficultyFilter !== 'all' && p.difficulty !== this.difficultyFilter) {
        return false;
      }
      if (q && !p.skill_name.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });

    if (!filtered.length) {
      container.innerHTML = `
        <div class="glass-card text-center" style="padding: 3rem;">
          <i class="fas fa-book-open" style="font-size: 3rem; color: var(--accent-color); opacity: 0.5; margin-bottom: 1rem;"></i>
          <h3>No learning path matched "${escapeHtml(this.searchQuery)}"</h3>
          <p style="margin-bottom: 1.5rem;">Try clearing the search filter to browse all ${this.paths.length} curated roadmaps.</p>
          <button type="button" class="btn btn-primary" onclick="document.getElementById('lp-clear-filter').click()">Show All Paths</button>
        </div>
      `;
      return;
    }

    container.innerHTML = filtered
      .map((path) => {
        const doneSteps = path.progress?.completed_steps || [];
        const pct = path.progress?.percent || 0;
        const isDone = path.progress?.status === 'completed';

        return `
      <div class="path-card stagger-item" id="path-card-${path.id}">
        <div class="path-header">
          <div>
            <h2 class="path-title">${escapeHtml(path.skill_name)}</h2>
            <div class="path-meta">
              <div class="path-meta-item"><i class="fas fa-clock"></i><span>${escapeHtml(path.estimated_time || '')}</span></div>
              <div class="path-meta-item"><i class="fas fa-users"></i><span>${Number(path.completion_rate || 0)}% community completion</span></div>
              <div class="path-meta-item"><i class="fas fa-check-double"></i><span>Your progress: <strong>${pct}%</strong></span></div>
            </div>
          </div>
          <span class="difficulty-badge ${escapeHtml(path.difficulty)}">${escapeHtml(path.difficulty)}</span>
        </div>

        <div class="completeness-progress-track" style="height: 8px; background: rgba(79,70,229,0.14); border-radius: 999px; overflow: hidden; margin-bottom: 1.25rem;">
          <div style="width: ${pct}%; height: 100%; background: var(--gradient-primary); transition: width 0.5s ease;"></div>
        </div>

        ${
          path.prerequisites && path.prerequisites.length
            ? `<div style="margin-bottom: 1.25rem; display: flex; gap: 0.5rem; flex-wrap: wrap; align-items: center;">
                <strong style="font-size: 0.88rem;">Prerequisites:</strong>
                ${path.prerequisites.map((pr) => `<span class="skill-badge matched">${escapeHtml(pr)}</span>`).join('')}
              </div>`
            : ''
        }

        ${
          path.learning_steps && path.learning_steps.length
            ? `<div class="learning-steps">
                ${path.learning_steps
                  .map((step) => {
                    const checked = doneSteps.includes(step.step);
                    return `
                  <label class="step-item" style="cursor: pointer; ${checked ? 'border-left-color: #34d399; opacity: 0.92;' : ''}">
                    <input type="checkbox" style="width: 18px; height: 18px; accent-color: var(--accent-color); margin-top: 0.5rem;" ${checked ? 'checked' : ''}
                      onchange="learningPathsPage.toggleStep(${path.id}, ${step.step}, this.checked)">
                    <div class="step-number" style="${checked ? 'background: linear-gradient(135deg, #10b981, #34d399);' : ''}">
                      ${checked ? '<i class="fas fa-check"></i>' : step.step}
                    </div>
                    <div class="step-content">
                      <div class="step-title">${escapeHtml(step.title)}</div>
                      <div class="step-duration">${escapeHtml(step.duration || '')}${step.topics ? ` • ${step.topics.map(escapeHtml).join(' • ')}` : ''}</div>
                    </div>
                  </label>
                `;
                  })
                  .join('')}
              </div>`
            : ''
        }

        ${
          path.resources
            ? `<div class="resources-grid">
                ${
                  path.resources.courses?.length
                    ? `<div class="resource-category">
                        <h4><i class="fas fa-graduation-cap"></i> Courses</h4>
                        <div class="resource-list">
                          ${path.resources.courses
                            .map(
                              (c) =>
                                `<a href="${safeUrl(c.url)}" target="_blank" rel="noopener noreferrer" class="resource-link"><i class="fas fa-external-link-alt"></i> ${escapeHtml(c.name)} (${escapeHtml(c.platform || '')})</a>`
                            )
                            .join('')}
                        </div>
                      </div>`
                    : ''
                }
                ${
                  path.resources.videos?.length
                    ? `<div class="resource-category">
                        <h4><i class="fas fa-video"></i> Videos</h4>
                        <div class="resource-list">
                          ${path.resources.videos
                            .map(
                              (v) =>
                                `<a href="${safeUrl(v.url)}" target="_blank" rel="noopener noreferrer" class="resource-link"><i class="fab fa-youtube"></i> ${escapeHtml(v.name)}</a>`
                            )
                            .join('')}
                        </div>
                      </div>`
                    : ''
                }
                ${
                  path.resources.practice?.length
                    ? `<div class="resource-category">
                        <h4><i class="fas fa-code"></i> Practice</h4>
                        <div class="resource-list">
                          ${path.resources.practice
                            .map(
                              (pr) =>
                                `<a href="${safeUrl(pr.url)}" target="_blank" rel="noopener noreferrer" class="resource-link"><i class="fas fa-laptop-code"></i> ${escapeHtml(pr.name)}</a>`
                            )
                            .join('')}
                        </div>
                      </div>`
                    : ''
                }
              </div>`
            : ''
        }

        ${
          isDone && this.authenticated
            ? `<div style="margin-top: 1.5rem; text-align: right;">
                <button type="button" class="btn btn-primary btn-sm" onclick="learningPathsPage.syncSkillToProfile(${path.id})">
                  <i class="fas fa-user-plus"></i> Add "${escapeHtml(path.skill_name)}" to My Profile
                </button>
              </div>`
            : ''
        }
      </div>
    `;
      })
      .join('');
  }

  async toggleStep(pathId, stepNum, isChecked) {
    const path = this.paths.find((p) => p.id === pathId);
    if (!path) return;
    let steps = [...(path.progress?.completed_steps || [])];
    if (isChecked) {
      if (!steps.includes(stepNum)) steps.push(stepNum);
    } else {
      steps = steps.filter((s) => s !== stepNum);
    }

    if (this.authenticated) {
      try {
        const res = await window.api.saveLearningProgress(pathId, steps, false);
        const idx = this.paths.findIndex((p) => p.id === pathId);
        if (idx > -1 && res.learning_path) this.paths[idx] = res.learning_path;
        this.renderPaths();
        return;
      } catch (err) {
        window.SkillZenUI.toast(err.message || 'Could not save progress', 'error');
      }
    }

    this._saveLocalProgress(pathId, steps);
    const total = (path.learning_steps || []).length;
    path.progress = {
      completed_steps: steps,
      status: total && steps.length >= total ? 'completed' : steps.length ? 'in_progress' : 'not_started',
      percent: total ? Math.round((steps.length / total) * 100) : 0,
    };
    this.renderPaths();
  }

  async syncSkillToProfile(pathId) {
    const path = this.paths.find((p) => p.id === pathId);
    if (!path) return;
    try {
      await window.api.saveLearningProgress(pathId, path.progress?.completed_steps || [], true);
      window.SkillZenUI.toast(`${path.skill_name} added to your profile!`, 'success');
    } catch (err) {
      window.SkillZenUI.toast(err.message, 'error');
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  if (document.getElementById('learning-paths-container')) {
    window.learningPathsPage = new LearningPathsPage();
  }
});
