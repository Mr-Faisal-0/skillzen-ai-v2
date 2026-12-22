/**
 * SkillZen AI v2.0 - Authenticated Student Profile Manager
 * Supports editing details, skills, projects, certifications, portfolio links,
 * avatar upload, and PDF resume upload with automatic skill detection.
 */

class ProfileManager {
  constructor() {
    this.userId = null;
    this.profile = null;
    this.recentActivity = [];
    this.skillsCatalog = null;
    this.init();
  }

  async init() {
    try {
      const me = await window.api.getStudentMe();
      if (!me.authenticated || !me.student) {
        this.showSignInPrompt();
        return;
      }
      this.userId = me.student.user_id;
      await Promise.all([this.loadProfile(), this.loadSkillsCatalog()]);
      this.setupEventListeners();
    } catch (_) {
      this.showSignInPrompt();
    }
  }

  async loadSkillsCatalog() {
    try {
      this.skillsCatalog = await window.api.getAllSkills();
    } catch (_) {
      this.skillsCatalog = {
        technical_skills: [],
        programming_languages: [],
        non_technical_skills: [],
      };
    }
  }

  async loadProfile() {
    try {
      const data = await window.api.getProfile(this.userId);
      this.profile = data.profile;
      this.recentActivity = data.recent_activity || [];

      this.renderProfile(this.profile);
      this.renderProfileStats(this.profile);
      this.renderSkills(this.profile);
      this.renderProjects(this.profile);
      this.renderCertifications(this.profile);
      this.renderPortfolioLinks(this.profile);
      this.renderRecentActivity();
    } catch (error) {
      if (error.status === 401 || error.status === 404) {
        this.showSignInPrompt();
        return;
      }
      window.SkillZenUI.toast('Failed to load profile', 'error');
    }
  }

  renderProfile(profile) {
    const container = document.getElementById('profile-header-content');
    if (!container) return;
    const { escapeHtml, safeUrl } = window.SkillZenUI;

    const initials = profile.full_name
      ? profile.full_name
          .split(' ')
          .filter(Boolean)
          .slice(0, 2)
          .map((n) => n[0])
          .join('')
          .toUpperCase()
      : '?';

    container.innerHTML = `
      <div class="profile-avatar-wrapper">
        ${
          profile.avatar_url
            ? `<img src="${safeUrl(profile.avatar_url)}" alt="${escapeHtml(profile.full_name)}" class="profile-avatar">`
            : `<div class="profile-avatar">${escapeHtml(initials)}</div>`
        }
        <button type="button" class="avatar-upload-btn" onclick="profileManager.uploadAvatar()" title="Upload Avatar">
          <i class="fas fa-camera"></i>
        </button>
      </div>
      <div class="profile-info">
        <div style="display: flex; justify-content: space-between; align-items: start; flex-wrap: wrap; gap: 1rem;">
          <div>
            <h1 class="profile-name">${escapeHtml(profile.full_name || 'Student Profile')}</h1>
            ${profile.usn ? `<div style="font-size: 0.9rem; opacity: 0.9; font-weight: 600;">USN: ${escapeHtml(profile.usn)}</div>` : ''}
          </div>
          <div style="display: flex; gap: 0.65rem; flex-wrap: wrap;">
            <button type="button" class="btn btn-glass btn-sm" onclick="profileManager.openEditProfileModal()">
              <i class="fas fa-edit"></i> Edit Profile
            </button>
            <a href="/student" class="btn btn-glass btn-sm">
              <i class="fas fa-rocket"></i> Match Internships
            </a>
          </div>
        </div>
        <div class="profile-meta">
          <div class="profile-meta-item">
            <i class="fas fa-graduation-cap"></i>
            <span>${escapeHtml(profile.branch || 'Branch not set')}${profile.semester ? ` • Sem ${escapeHtml(profile.semester)}` : ''}</span>
          </div>
          <div class="profile-meta-item">
            <i class="fas fa-university"></i>
            <span>${escapeHtml(profile.college || 'College not set')}</span>
          </div>
          <div class="profile-meta-item">
            <i class="fas fa-chart-line"></i>
            <span>CGPA: ${profile.cgpa ? Number(profile.cgpa).toFixed(2) : 'N/A'}</span>
          </div>
          ${
            profile.email
              ? `<div class="profile-meta-item"><i class="fas fa-envelope"></i><span>${escapeHtml(profile.email)}</span></div>`
              : ''
          }
        </div>
      </div>
    `;
  }

  renderProfileStats(profile) {
    const statsContainer = document.getElementById('profile-stats');
    if (statsContainer) {
      statsContainer.innerHTML = `
        <div class="stat-card">
          <div class="stat-icon"><i class="fas fa-eye"></i></div>
          <div class="stat-value">${profile.profile_views || 0}</div>
          <div class="stat-label">Profile Views</div>
        </div>
        <div class="stat-card">
          <div class="stat-icon"><i class="fas fa-paper-plane"></i></div>
          <div class="stat-value">${profile.applications_sent || 0}</div>
          <div class="stat-label">Applications Sent</div>
        </div>
        <div class="stat-card">
          <div class="stat-icon"><i class="fas fa-check-circle"></i></div>
          <div class="stat-value">${profile.applications_accepted || 0}</div>
          <div class="stat-label">Accepted</div>
        </div>
        <div class="stat-card">
          <div class="stat-icon"><i class="fas fa-percentage"></i></div>
          <div class="stat-value">${Number(profile.profile_completeness || 0).toFixed(0)}%</div>
          <div class="stat-label">Completeness</div>
        </div>
      `;
    }
    this.renderCompletenessCard(profile);
  }

  renderCompletenessCard(profile) {
    const container = document.getElementById('completeness-card');
    if (!container) return;
    const { escapeHtml } = window.SkillZenUI;
    const pct = Number(profile.profile_completeness || 0);
    const missing = this.getMissingFields(profile);

    container.innerHTML = `
      <div class="completeness-header">
        <h3 style="margin: 0;">Profile Completeness</h3>
        <div class="completeness-percentage">${pct.toFixed(0)}%</div>
      </div>
      <div class="completeness-progress-track">
        <div class="completeness-progress-fill" style="width: ${pct}%;"></div>
      </div>
      ${
        missing.length
          ? `<div class="missing-fields">
              <strong>Add next:</strong>
              ${missing.map((f) => `<span class="missing-field-tag">${escapeHtml(f)}</span>`).join('')}
            </div>`
          : `<div style="color: #047857; font-weight: 600;"><i class="fas fa-check-circle"></i> Your profile is 100% ready for recruiters!</div>`
      }
    `;
  }

  getMissingFields(profile) {
    const missing = [];
    if (!profile.avatar_url) missing.push('Avatar');
    if (!profile.phone) missing.push('Phone');
    if (!profile.usn) missing.push('USN');
    if (!profile.github_url) missing.push('GitHub');
    if (!profile.linkedin_url) missing.push('LinkedIn');
    if (!profile.resume_url) missing.push('Resume PDF');
    if (!profile.projects || !profile.projects.length) missing.push('Projects');
    if (!profile.certifications || !profile.certifications.length) missing.push('Certifications');
    return missing;
  }

  renderSkills(profile) {
    const { escapeHtml } = window.SkillZenUI;
    const renderBlock = (id, title, items, verified) => {
      const el = document.getElementById(id);
      if (!el) return;
      el.innerHTML = `
        <h4 style="margin-bottom: 0.75rem; color: var(--text-secondary);">${title}</h4>
        ${
          items && items.length
            ? `<div class="skills-grid">${items.map((s) => `<span class="skill-tag ${verified ? 'verified' : ''}">${escapeHtml(s)}</span>`).join('')}</div>`
            : `<p style="font-size: 0.9rem; color: var(--text-muted);">None added yet.</p>`
        }
      `;
    };

    renderBlock('technical-skills', 'Technical Skills', profile.technical_skills, true);
    renderBlock('programming-languages', 'Programming Languages', profile.programming_languages, false);
    renderBlock('soft-skills', 'Soft Skills', profile.non_technical_skills, false);
  }

  renderProjects(profile) {
    const container = document.getElementById('projects-list');
    if (!container) return;
    const { escapeHtml, safeUrl } = window.SkillZenUI;

    if (!profile.projects || !profile.projects.length) {
      container.innerHTML = `
        <div style="text-align: center; padding: 1.5rem; color: var(--text-muted);">
          <i class="fas fa-folder-open" style="font-size: 2.4rem; margin-bottom: 0.75rem; opacity: 0.4;"></i>
          <p>No projects added yet</p>
          <button type="button" class="btn btn-primary btn-sm" onclick="profileManager.addProject()">
            <i class="fas fa-plus"></i> Add Project
          </button>
        </div>
      `;
      return;
    }

    container.innerHTML = profile.projects
      .map(
        (project, idx) => `
      <div class="project-item">
        <div class="project-header">
          <h4 class="project-title">${escapeHtml(project.name)}</h4>
          <div style="display: flex; gap: 0.6rem; align-items: center;">
            ${
              project.link
                ? `<a href="${safeUrl(project.link)}" target="_blank" rel="noopener noreferrer" class="project-link" title="Open project"><i class="fas fa-external-link-alt"></i></a>`
                : ''
            }
            <button type="button" class="btn btn-danger btn-sm" style="padding: 0.25rem 0.55rem;" onclick="profileManager.removeProject(${idx})" title="Remove">
              <i class="fas fa-trash"></i>
            </button>
          </div>
        </div>
        <p class="project-description">${escapeHtml(project.description || '')}</p>
        ${
          project.technologies && project.technologies.length
            ? `<div class="project-tech">${project.technologies.map((t) => `<span class="tech-badge">${escapeHtml(t)}</span>`).join('')}</div>`
            : ''
        }
      </div>
    `
      )
      .join('');
  }

  renderCertifications(profile) {
    const container = document.getElementById('certifications-list');
    if (!container) return;
    const { escapeHtml } = window.SkillZenUI;

    if (!profile.certifications || !profile.certifications.length) {
      container.innerHTML = `
        <div style="text-align: center; padding: 1.5rem; color: var(--text-muted);">
          <i class="fas fa-certificate" style="font-size: 2.4rem; margin-bottom: 0.75rem; opacity: 0.4;"></i>
          <p>No certifications added yet</p>
          <button type="button" class="btn btn-primary btn-sm" onclick="profileManager.addCertification()">
            <i class="fas fa-plus"></i> Add Certification
          </button>
        </div>
      `;
      return;
    }

    container.innerHTML = profile.certifications
      .map(
        (cert, idx) => `
      <div class="certification-item">
        <div class="cert-icon"><i class="fas fa-award"></i></div>
        <div class="cert-info">
          <div class="cert-name">${escapeHtml(cert.name)}</div>
          <div class="cert-issuer">${escapeHtml(cert.issuer || '')}${cert.date ? ` • ${escapeHtml(cert.date)}` : ''}</div>
        </div>
        <button type="button" class="btn btn-danger btn-sm" style="padding: 0.25rem 0.55rem;" onclick="profileManager.removeCertification(${idx})" title="Remove">
          <i class="fas fa-trash"></i>
        </button>
      </div>
    `
      )
      .join('');
  }

  renderPortfolioLinks(profile) {
    const container = document.getElementById('portfolio-links');
    if (!container) return;
    const { escapeHtml, safeUrl } = window.SkillZenUI;

    const links = [
      {
        name: 'GitHub',
        url: profile.github_url,
        icon: 'fab fa-github',
        gradient: 'linear-gradient(135deg, #333 0%, #000 100%)',
        placeholder: 'Connect GitHub',
      },
      {
        name: 'LinkedIn',
        url: profile.linkedin_url,
        icon: 'fab fa-linkedin',
        gradient: 'linear-gradient(135deg, #0077b5 0%, #00a0dc 100%)',
        placeholder: 'Connect LinkedIn',
      },
      {
        name: 'Portfolio',
        url: profile.portfolio_url,
        icon: 'fas fa-globe',
        gradient: 'var(--gradient-primary)',
        placeholder: 'Add website',
      },
    ];

    container.innerHTML =
      links
        .map((item) => {
          const hasUrl = Boolean(item.url);
          const href = hasUrl ? safeUrl(item.url) : '#';
          return `
        <a href="${href}" ${hasUrl ? 'target="_blank" rel="noopener noreferrer"' : 'onclick="event.preventDefault(); profileManager.openEditProfileModal();"'} class="portfolio-link-item">
          <div class="portfolio-icon" style="background: ${item.gradient};"><i class="${item.icon}"></i></div>
          <div class="portfolio-link-info">
            <div class="portfolio-link-name">${item.name}</div>
            <div class="portfolio-link-url">${hasUrl ? escapeHtml(item.url) : item.placeholder}</div>
          </div>
        </a>
      `;
        })
        .join('') +
      `
      <div class="portfolio-link-item" style="cursor: pointer;" onclick="profileManager.uploadResume()">
        <div class="portfolio-icon" style="background: linear-gradient(135deg, #ea4335 0%, #fbbc04 100%);">
          <i class="fas fa-file-pdf"></i>
        </div>
        <div class="portfolio-link-info">
          <div class="portfolio-link-name">Resume (PDF)</div>
          <div class="portfolio-link-url">${profile.resume_url ? 'Uploaded — click to replace' : 'Upload PDF to auto-detect skills'}</div>
        </div>
        ${
          profile.resume_url
            ? `<a href="${safeUrl(profile.resume_url)}" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation();" class="btn btn-glass btn-sm">View</a>`
            : ''
        }
      </div>
    `;
  }

  renderRecentActivity() {
    const container = document.getElementById('recent-activity-list');
    if (!container) return;
    const { escapeHtml } = window.SkillZenUI;

    if (!this.recentActivity.length) {
      container.innerHTML = `
        <div class="activity-item">
          <div class="activity-icon"><i class="fas fa-sparkles"></i></div>
          <div class="activity-content">
            <div class="activity-text">Profile active — explore AI matches to start applying</div>
            <div class="activity-time">Just now</div>
          </div>
        </div>
      `;
      return;
    }

    container.innerHTML = this.recentActivity
      .map(
        (act) => `
      <div class="activity-item">
        <div class="activity-icon"><i class="${escapeHtml(act.icon || 'fas fa-bell')}"></i></div>
        <div class="activity-content">
          <div class="activity-text">${escapeHtml(act.text)}</div>
          <div class="activity-time">${act.time ? new Date(act.time).toLocaleDateString() : 'Recently'}</div>
        </div>
      </div>
    `
      )
      .join('');
  }

  _openModal(title, bodyHtml, onSubmit) {
    this.closeModal();
    const backdrop = document.createElement('div');
    backdrop.className = 'sz-modal-backdrop';
    backdrop.id = 'profile-modal-backdrop';
    backdrop.innerHTML = `
      <div class="sz-modal">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.25rem;">
          <h3 style="margin: 0;">${window.SkillZenUI.escapeHtml(title)}</h3>
          <button type="button" class="btn btn-glass btn-sm" id="modal-close-x"><i class="fas fa-times"></i></button>
        </div>
        <form id="profile-modal-form">${bodyHtml}</form>
      </div>
    `;
    document.body.appendChild(backdrop);

    document.getElementById('modal-close-x')?.addEventListener('click', () => this.closeModal());
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) this.closeModal();
    });
    document.getElementById('profile-modal-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      await onSubmit(e.target);
    });
  }

  closeModal() {
    document.getElementById('profile-modal-backdrop')?.remove();
  }

  openEditProfileModal() {
    if (!this.profile) return;
    const { escapeHtml } = window.SkillZenUI;
    const p = this.profile;
    this._openModal(
      'Edit Profile & Preferences',
      `
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;">
        <div class="form-group">
          <label class="form-label">Full Name</label>
          <input type="text" name="full_name" class="form-input" value="${escapeHtml(p.full_name || '')}" required>
        </div>
        <div class="form-group">
          <label class="form-label">USN</label>
          <input type="text" name="usn" class="form-input" value="${escapeHtml(p.usn || '')}" placeholder="1BM22CS001">
        </div>
        <div class="form-group">
          <label class="form-label">Phone</label>
          <input type="text" name="phone" class="form-input" value="${escapeHtml(p.phone || '')}">
        </div>
        <div class="form-group">
          <label class="form-label">College</label>
          <input type="text" name="college" class="form-input" value="${escapeHtml(p.college || '')}">
        </div>
        <div class="form-group">
          <label class="form-label">Branch</label>
          <input type="text" name="branch" class="form-input" value="${escapeHtml(p.branch || '')}">
        </div>
        <div class="form-group">
          <label class="form-label">Semester</label>
          <input type="number" name="semester" min="1" max="8" class="form-input" value="${escapeHtml(p.semester || '')}">
        </div>
        <div class="form-group">
          <label class="form-label">CGPA</label>
          <input type="number" name="cgpa" min="0" max="10" step="0.01" class="form-input" value="${escapeHtml(p.cgpa ?? 7.5)}" required>
        </div>
        <div class="form-group">
          <label class="form-label">SGPA</label>
          <input type="number" name="sgpa" min="0" max="10" step="0.01" class="form-input" value="${escapeHtml(p.sgpa ?? p.cgpa ?? 7.5)}">
        </div>
      </div>
      <div class="form-group">
        <label class="form-label">GitHub URL</label>
        <input type="url" name="github_url" class="form-input" placeholder="https://github.com/username" value="${escapeHtml(p.github_url || '')}">
      </div>
      <div class="form-group">
        <label class="form-label">LinkedIn URL</label>
        <input type="url" name="linkedin_url" class="form-input" placeholder="https://linkedin.com/in/username" value="${escapeHtml(p.linkedin_url || '')}">
      </div>
      <div class="form-group">
        <label class="form-label">Portfolio URL</label>
        <input type="url" name="portfolio_url" class="form-input" placeholder="https://your-site.com" value="${escapeHtml(p.portfolio_url || '')}">
      </div>
      <div style="display: flex; gap: 0.75rem; justify-content: flex-end;">
        <button type="button" class="btn btn-glass" onclick="profileManager.closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Save Changes</button>
      </div>
    `,
      async (form) => {
        const fd = new FormData(form);
        const payload = Object.fromEntries(fd.entries());
        try {
          await window.api.updateProfile(this.userId, payload);
          this.closeModal();
          window.SkillZenUI.toast('Profile updated!', 'success');
          await this.loadProfile();
        } catch (err) {
          window.SkillZenUI.toast(err.message, 'error');
        }
      }
    );
  }

  editSkills() {
    if (!this.profile || !this.skillsCatalog) return;
    const { escapeHtml } = window.SkillZenUI;

    const renderPickers = (name, title, catalog, selected) => `
      <div class="form-group">
        <label class="form-label">${title}</label>
        <div style="display: flex; flex-wrap: wrap; gap: 0.45rem; max-height: 165px; overflow-y: auto; padding: 0.65rem; border-radius: 12px; border: 1px solid var(--glass-border); background: var(--glass-bg-secondary);">
          ${catalog
            .map(
              (skill) => `
            <label style="display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.3rem 0.65rem; border-radius: 999px; background: var(--glass-bg-primary); font-size: 0.82rem; cursor: pointer;">
              <input type="checkbox" name="${name}" value="${escapeHtml(skill)}" ${selected.includes(skill) ? 'checked' : ''}>
              ${escapeHtml(skill)}
            </label>
          `
            )
            .join('')}
        </div>
      </div>
    `;

    this._openModal(
      'Update Your Skills',
      renderPickers('technical_skills', 'Technical Skills', this.skillsCatalog.technical_skills, this.profile.technical_skills || []) +
        renderPickers('programming_languages', 'Programming Languages', this.skillsCatalog.programming_languages, this.profile.programming_languages || []) +
        renderPickers('non_technical_skills', 'Soft Skills', this.skillsCatalog.non_technical_skills, this.profile.non_technical_skills || []) +
        `<div style="display: flex; gap: 0.75rem; justify-content: flex-end;">
          <button type="button" class="btn btn-glass" onclick="profileManager.closeModal()">Cancel</button>
          <button type="submit" class="btn btn-primary">Save Skills</button>
        </div>`,
      async (form) => {
        const fd = new FormData(form);
        const payload = {
          technical_skills: fd.getAll('technical_skills'),
          programming_languages: fd.getAll('programming_languages'),
          non_technical_skills: fd.getAll('non_technical_skills'),
        };
        try {
          await window.api.updateProfile(this.userId, payload);
          this.closeModal();
          window.SkillZenUI.toast('Skills updated!', 'success');
          await this.loadProfile();
        } catch (err) {
          window.SkillZenUI.toast(err.message, 'error');
        }
      }
    );
  }

  addProject() {
    this._openModal(
      'Add Project',
      `
      <div class="form-group">
        <label class="form-label">Project Name *</label>
        <input type="text" name="name" class="form-input" required>
      </div>
      <div class="form-group">
        <label class="form-label">Description</label>
        <textarea name="description" rows="3" class="form-input"></textarea>
      </div>
      <div class="form-group">
        <label class="form-label">Technologies (comma-separated)</label>
        <input type="text" name="technologies" class="form-input" placeholder="Python, Flask, React">
      </div>
      <div class="form-group">
        <label class="form-label">Project URL</label>
        <input type="url" name="link" class="form-input" placeholder="https://github.com/...">
      </div>
      <div style="display: flex; gap: 0.75rem; justify-content: flex-end;">
        <button type="button" class="btn btn-glass" onclick="profileManager.closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Add Project</button>
      </div>
    `,
      async (form) => {
        const fd = new FormData(form);
        const projects = [...(this.profile.projects || [])];
        projects.push({
          name: fd.get('name').trim(),
          description: fd.get('description').trim(),
          technologies: fd
            .get('technologies')
            .split(',')
            .map((t) => t.trim())
            .filter(Boolean),
          link: fd.get('link').trim() || null,
        });
        try {
          await window.api.updateProfile(this.userId, { projects });
          this.closeModal();
          window.SkillZenUI.toast('Project added!', 'success');
          await this.loadProfile();
        } catch (err) {
          window.SkillZenUI.toast(err.message, 'error');
        }
      }
    );
  }

  async removeProject(idx) {
    const projects = [...(this.profile.projects || [])];
    projects.splice(idx, 1);
    try {
      await window.api.updateProfile(this.userId, { projects });
      window.SkillZenUI.toast('Project removed', 'info');
      await this.loadProfile();
    } catch (err) {
      window.SkillZenUI.toast(err.message, 'error');
    }
  }

  addCertification() {
    this._openModal(
      'Add Certification',
      `
      <div class="form-group">
        <label class="form-label">Certification Name *</label>
        <input type="text" name="name" class="form-input" required>
      </div>
      <div class="form-group">
        <label class="form-label">Issuer</label>
        <input type="text" name="issuer" class="form-input" placeholder="AWS, Coursera, NPTEL...">
      </div>
      <div class="form-group">
        <label class="form-label">Year / Date</label>
        <input type="text" name="date" class="form-input" placeholder="2026">
      </div>
      <div style="display: flex; gap: 0.75rem; justify-content: flex-end;">
        <button type="button" class="btn btn-glass" onclick="profileManager.closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Add Certification</button>
      </div>
    `,
      async (form) => {
        const fd = new FormData(form);
        const certifications = [...(this.profile.certifications || [])];
        certifications.push({
          name: fd.get('name').trim(),
          issuer: fd.get('issuer').trim(),
          date: fd.get('date').trim(),
        });
        try {
          await window.api.updateProfile(this.userId, { certifications });
          this.closeModal();
          window.SkillZenUI.toast('Certification added!', 'success');
          await this.loadProfile();
        } catch (err) {
          window.SkillZenUI.toast(err.message, 'error');
        }
      }
    );
  }

  async removeCertification(idx) {
    const certifications = [...(this.profile.certifications || [])];
    certifications.splice(idx, 1);
    try {
      await window.api.updateProfile(this.userId, { certifications });
      window.SkillZenUI.toast('Certification removed', 'info');
      await this.loadProfile();
    } catch (err) {
      window.SkillZenUI.toast(err.message, 'error');
    }
  }

  uploadAvatar() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'image/png,image/jpeg,image/gif,image/webp';
    input.onchange = async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const formData = new FormData();
      formData.append('avatar', file);
      try {
        await window.api.uploadAvatar(this.userId, formData);
        window.SkillZenUI.toast('Avatar updated!', 'success');
        await this.loadProfile();
      } catch (err) {
        window.SkillZenUI.toast(err.message || 'Avatar upload failed', 'error');
      }
    };
    input.click();
  }

  uploadResume() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'application/pdf,.pdf';
    input.onchange = async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const formData = new FormData();
      formData.append('resume', file);
      try {
        const res = await window.api.uploadResume(this.userId, formData);
        const foundTech = res.detected_skills?.technical_skills || [];
        const foundLang = res.detected_skills?.programming_languages || [];
        window.SkillZenUI.toast('Resume uploaded!', 'success');

        if (foundTech.length || foundLang.length) {
          const mergedTech = Array.from(new Set([...(this.profile.technical_skills || []), ...foundTech]));
          const mergedLang = Array.from(new Set([...(this.profile.programming_languages || []), ...foundLang]));
          await window.api.updateProfile(this.userId, {
            technical_skills: mergedTech,
            programming_languages: mergedLang,
          });
          window.SkillZenUI.toast(
            `Detected & synced ${foundTech.length + foundLang.length} skills from your PDF!`,
            'info'
          );
        }
        await this.loadProfile();
      } catch (err) {
        window.SkillZenUI.toast(err.message || 'Resume upload failed', 'error');
      }
    };
    input.click();
  }

  setupEventListeners() {
    document.getElementById('edit-mode-toggle')?.addEventListener('click', () => {
      this.openEditProfileModal();
    });
  }

  showSignInPrompt() {
    const container = document.getElementById('profile-root');
    if (!container) return;
    container.innerHTML = `
      <div class="glass-card text-center" style="max-width: 560px; margin: 3rem auto; padding: 3rem;">
        <div style="width: 76px; height: 76px; border-radius: 20px; background: var(--gradient-primary); display: flex; align-items: center; justify-content: center; margin: 0 auto 1.5rem; font-size: 2rem; color: #fff;">
          <i class="fas fa-user-graduate"></i>
        </div>
        <h2>Sign In to View Your Profile</h2>
        <p style="margin: 0.75rem 0 2rem;">Create a VTU student account or use the instant demo account to manage skills, projects, resumes, and applications.</p>
        <div style="display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap;">
          <a href="/login?next=/profile" class="btn btn-primary">
            <i class="fas fa-sign-in-alt"></i> Student Sign In / Register
          </a>
          <button type="button" class="btn btn-glass" id="quick-demo-profile-btn">
            <i class="fas fa-bolt"></i> Try Demo Student
          </button>
        </div>
      </div>
    `;
    document.getElementById('quick-demo-profile-btn')?.addEventListener('click', async () => {
      try {
        await window.api.demoLoginStudent();
        window.location.reload();
      } catch (err) {
        window.SkillZenUI.toast(err.message || 'Demo login unavailable', 'error');
      }
    });
  }
}

document.addEventListener('DOMContentLoaded', () => {
  if (document.getElementById('profile-root')) {
    window.profileManager = new ProfileManager();
  }
});
