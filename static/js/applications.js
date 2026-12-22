/**
 * SkillZen AI v2.0 - Student Applications Tracker
 */

class ApplicationsController {
  constructor() {
    this.applications = [];
    this.activeStatus = 'all';
    this.init();
  }

  async init() {
    try {
      const me = await window.api.getStudentMe();
      if (!me.authenticated || !me.student) {
        this.showSignInPrompt();
        return;
      }
      await this.loadApplications();
      this.setupTabs();
    } catch (_) {
      this.showSignInPrompt();
    }
  }

  async loadApplications() {
    try {
      const res = await window.api.getMyApplications();
      this.applications = res.applications || [];
      this.updateTabCounts();
      this.renderApplications();
    } catch (err) {
      window.SkillZenUI.toast(err.message || 'Failed to load applications', 'error');
    }
  }

  updateTabCounts() {
    const counts = { all: this.applications.length };
    this.applications.forEach((a) => {
      counts[a.status] = (counts[a.status] || 0) + 1;
    });
    document.querySelectorAll('.status-tab').forEach((tab) => {
      const status = tab.dataset.status;
      const badge = tab.querySelector('.badge');
      if (badge) badge.textContent = counts[status] || 0;
    });
  }

  renderApplications() {
    const container = document.getElementById('applications-list');
    if (!container) return;
    const { escapeHtml, safeUrl } = window.SkillZenUI;

    const list =
      this.activeStatus === 'all'
        ? this.applications
        : this.applications.filter((a) => a.status === this.activeStatus);

    if (!list.length) {
      container.innerHTML = `
        <div class="glass-card text-center" style="padding: 3rem;">
          <i class="fas fa-inbox" style="font-size: 3rem; color: var(--accent-color); opacity: 0.6; margin-bottom: 1rem;"></i>
          <h3>No ${this.activeStatus === 'all' ? '' : escapeHtml(this.activeStatus) + ' '}applications yet</h3>
          <p style="margin-bottom: 1.5rem;">Run the AI Internship Matcher and click "Apply & Track" on matching companies.</p>
          <a href="/student" class="btn btn-primary"><i class="fas fa-search"></i> Find Internships</a>
        </div>
      `;
      return;
    }

    container.innerHTML = list
      .map((app) => {
        const company = app.company || {};
        const appliedDate = app.applied_at ? new Date(app.applied_at).toLocaleDateString() : 'Recently';
        const score = app.match_score !== null && app.match_score !== undefined ? `${Number(app.match_score).toFixed(1)}%` : 'N/A';

        return `
      <div class="application-card stagger-item">
        <div class="app-header">
          <div class="company-info">
            <h3>${escapeHtml(company.name || 'Company')}</h3>
            <div class="company-meta">
              <span><i class="fas fa-map-marker-alt"></i> ${escapeHtml(company.location || 'Location flexible')}</span>
              <span><i class="fas fa-calendar"></i> Applied ${escapeHtml(appliedDate)}</span>
              ${company.duration ? `<span><i class="fas fa-clock"></i> ${escapeHtml(company.duration)}</span>` : ''}
            </div>
          </div>
          <span class="status-badge ${escapeHtml(app.status)}">${escapeHtml(app.status.toUpperCase())}</span>
        </div>

        ${
          company.stipend_range
            ? `<p style="color: var(--text-secondary); margin: 0.5rem 0;">Stipend: ₹${escapeHtml(company.stipend_range)}/month</p>`
            : ''
        }

        <div style="margin: 0.85rem 0;">
          <label style="font-size: 0.82rem; color: var(--text-muted); display: block; margin-bottom: 0.3rem;">Personal Notes</label>
          <div style="display: flex; gap: 0.5rem;">
            <input type="text" class="form-input" id="note-${app.id}" value="${escapeHtml(app.notes || '')}" placeholder="Interview prep, referral contact, follow-up date...">
            <button type="button" class="btn btn-glass btn-sm" onclick="applicationsController.saveNotes(${app.id})">Save</button>
          </div>
        </div>

        <div class="app-footer">
          <div>
            <div style="font-size: 0.8rem; color: var(--text-muted);">AI Match Score</div>
            <div class="match-score">${score}</div>
          </div>
          <div style="display: flex; gap: 0.65rem; flex-wrap: wrap;">
            ${
              company.website
                ? `<a href="${safeUrl(company.website)}" target="_blank" rel="noopener noreferrer" class="btn btn-glass btn-sm"><i class="fas fa-external-link-alt"></i> Company Site</a>`
                : ''
            }
            <button type="button" class="btn btn-danger btn-sm" onclick="applicationsController.withdraw(${app.id})">
              <i class="fas fa-trash"></i> Withdraw
            </button>
          </div>
        </div>
      </div>
    `;
      })
      .join('');
  }

  setupTabs() {
    document.querySelectorAll('.status-tab').forEach((tab) => {
      tab.addEventListener('click', (e) => {
        document.querySelectorAll('.status-tab').forEach((t) => t.classList.remove('active'));
        e.currentTarget.classList.add('active');
        this.activeStatus = e.currentTarget.dataset.status;
        this.renderApplications();
      });
    });
  }

  async saveNotes(appId) {
    const input = document.getElementById(`note-${appId}`);
    if (!input) return;
    try {
      await window.api.updateApplicationNotes(appId, input.value);
      window.SkillZenUI.toast('Notes saved', 'success');
    } catch (err) {
      window.SkillZenUI.toast(err.message, 'error');
    }
  }

  async withdraw(appId) {
    if (!confirm('Withdraw this application from your tracker?')) return;
    try {
      await window.api.withdrawApplication(appId);
      window.SkillZenUI.toast('Application withdrawn', 'info');
      await this.loadApplications();
    } catch (err) {
      window.SkillZenUI.toast(err.message, 'error');
    }
  }

  showSignInPrompt() {
    const container = document.getElementById('applications-list');
    if (!container) return;
    container.innerHTML = `
      <div class="glass-card text-center" style="padding: 3rem;">
        <h3>Sign In to Track Your Applications</h3>
        <p style="margin: 0.75rem 0 1.5rem;">Sign in or register your VTU student account to view and manage applications.</p>
        <div style="display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap;">
          <a href="/login?next=/applications" class="btn btn-primary">Student Sign In</a>
        </div>
      </div>
    `;
  }
}

document.addEventListener('DOMContentLoaded', () => {
  if (document.getElementById('applications-list')) {
    window.applicationsController = new ApplicationsController();
  }
});
