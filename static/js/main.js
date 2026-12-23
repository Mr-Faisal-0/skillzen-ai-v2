/**
 * SkillZen AI v2.2 - Smooth Student Recommendation Matcher
 * Features 1-click career track presets, instant matching, profile autofill,
 * collapsible domain accordions, selected-skills tray, radar breakdown,
 * What-If skill simulator, learning path deep links, and one-click application tracking.
 */

class SkillZenApp {
  constructor() {
    this.currentStep = 1;
    this.totalSteps = 4;
    this.studentData = {
      cgpa: 8.0,
      sgpa: 8.0,
      technical_skills: [],
      non_technical_skills: [],
      programming_languages: [],
    };
    this.allSkills = null;
    this.trackPresets = [];
    this.activeTrackId = null;
    this.expandedDomains = new Set(['Software, AI & Data']);
    this.softExpanded = false;
    this.recommendations = [];
    this.appliedCompanyIds = new Set();
    this.currentStudent = null;
    this.filters = {
      eligible_only: false,
      search: '',
      location: '',
      min_stipend: '',
      domain: 'All',
      sort_by: 'match',
    };
    this.page = 1;
    this.perPage = 18;
    this.pagination = null;
    this.languageFilter = '';
    this.skillFilter = '';
    this.activeSkillDomain = 'All';

    this.init();
  }

  async init() {
    await Promise.all([this.loadSkills(), this.loadCurrentStudent()]);
    this.setupEventListeners();
    this.renderTrackPresets();

    const params = new URLSearchParams(window.location.search);
    const trackId = params.get('track');
    const autoRun = params.get('auto') === '1';
    if (trackId && this.trackPresets.some((t) => t.id === trackId)) {
      this.applyTrackPreset(trackId, false);
      if (autoRun) {
        await this.submitForm(true);
        return;
      }
    }

    this.showStep(1);
  }

  async loadSkills() {
    try {
      this.allSkills = await window.api.getAllSkills();
      this.trackPresets = this.allSkills.track_presets || [];
    } catch (error) {
      window.SkillZenUI.toast('Failed to load skills catalog. Please refresh.', 'error');
    }
  }

  async loadCurrentStudent() {
    try {
      const res = await window.api.getStudentMe();
      if (res.authenticated && res.student) {
        this.currentStudent = res.student;
        this.renderProfileBanner();
      }
    } catch (_) {
      // Anonymous browsing is supported
    }
  }

  renderTrackPresets() {
    const container = document.getElementById('track-presets-container');
    if (!container || !this.trackPresets.length) return;
    const { escapeHtml } = window.SkillZenUI;

    container.innerHTML = this.trackPresets
      .map(
        (preset) => `
      <button type="button" class="track-preset-btn ${this.activeTrackId === preset.id ? 'active' : ''}" data-track-id="${escapeHtml(preset.id)}">
        <i class="${escapeHtml(preset.icon || 'fas fa-sparkles')}"></i>
        <span>${escapeHtml(preset.label)}</span>
      </button>
    `
      )
      .join('');

    container.querySelectorAll('[data-track-id]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.applyTrackPreset(btn.dataset.trackId, true);
      });
    });
  }

  applyTrackPreset(trackId, notify = true) {
    const preset = this.trackPresets.find((t) => t.id === trackId);
    if (!preset) return;
    this.activeTrackId = trackId;
    this.studentData = {
      cgpa: Number(preset.cgpa || 8.0),
      sgpa: Number(preset.sgpa || preset.cgpa || 8.0),
      technical_skills: [...(preset.technical_skills || [])],
      programming_languages: [...(preset.programming_languages || [])],
      non_technical_skills: [...(preset.non_technical_skills || [])],
    };
    if (preset.domain) {
      this.expandedDomains = new Set([preset.domain]);
    }
    this.syncSliders();
    this.renderTrackPresets();
    if (this.currentStep === 2) this.renderLanguages();
    if (this.currentStep === 3) this.renderSkills();
    if (notify) {
      window.SkillZenUI.toast(`${preset.label} track loaded — click Instant Match or customize!`, 'success', 2600);
    }
  }

  syncSliders() {
    const cgpaSlider = document.getElementById('cgpa-slider');
    const sgpaSlider = document.getElementById('sgpa-slider');
    const cgpaVal = document.getElementById('cgpa-value');
    const sgpaVal = document.getElementById('sgpa-value');
    if (cgpaSlider && cgpaVal) {
      cgpaSlider.value = this.studentData.cgpa;
      cgpaVal.textContent = Number(this.studentData.cgpa).toFixed(1);
    }
    if (sgpaSlider && sgpaVal) {
      sgpaSlider.value = this.studentData.sgpa;
      sgpaVal.textContent = Number(this.studentData.sgpa).toFixed(1);
    }
  }

  renderProfileBanner() {
    const banner = document.getElementById('profile-autofill-banner');
    if (!banner || !this.currentStudent) return;
    const { escapeHtml } = window.SkillZenUI;
    banner.classList.remove('hidden');
    banner.innerHTML = `
      <div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem;">
        <div>
          <strong style="color: var(--text-primary);">Signed in as ${escapeHtml(this.currentStudent.full_name || this.currentStudent.email)}</strong>
          <div style="font-size: 0.86rem; color: var(--text-secondary);">
            CGPA ${Number(this.currentStudent.cgpa || 0).toFixed(2)} • ${(this.currentStudent.technical_skills || []).length} technical skills on profile
          </div>
        </div>
        <div style="display: flex; gap: 0.5rem; flex-wrap: wrap;">
          <button type="button" class="btn btn-glass btn-sm" id="autofill-profile-btn">
            <i class="fas fa-magic"></i> Load Profile
          </button>
          <button type="button" class="btn btn-primary btn-sm" id="autofill-match-btn">
            <i class="fas fa-bolt"></i> Match From Profile
          </button>
        </div>
      </div>
    `;

    document.getElementById('autofill-profile-btn')?.addEventListener('click', () => {
      this.applyProfileData(this.currentStudent);
    });
    document.getElementById('autofill-match-btn')?.addEventListener('click', async () => {
      this.applyProfileData(this.currentStudent, false);
      await this.submitForm(true);
    });
  }

  applyProfileData(student, notify = true) {
    this.activeTrackId = null;
    this.studentData = {
      cgpa: Number(student.cgpa || 8.0),
      sgpa: Number(student.sgpa || student.cgpa || 8.0),
      technical_skills: [...(student.technical_skills || [])],
      non_technical_skills: [...(student.non_technical_skills || [])],
      programming_languages: [...(student.programming_languages || [])],
    };
    this.syncSliders();
    this.renderTrackPresets();
    if (this.currentStep === 2) this.renderLanguages();
    if (this.currentStep === 3) this.renderSkills();
    if (notify) window.SkillZenUI.toast('Profile skills and CGPA loaded!', 'success');
  }

  setupEventListeners() {
    const cgpaSlider = document.getElementById('cgpa-slider');
    const cgpaValue = document.getElementById('cgpa-value');
    if (cgpaSlider && cgpaValue) {
      cgpaSlider.addEventListener('input', (e) => {
        const val = parseFloat(e.target.value);
        cgpaValue.textContent = val.toFixed(1);
        this.studentData.cgpa = val;
      });
    }

    const sgpaSlider = document.getElementById('sgpa-slider');
    const sgpaValue = document.getElementById('sgpa-value');
    if (sgpaSlider && sgpaValue) {
      sgpaSlider.addEventListener('input', (e) => {
        const val = parseFloat(e.target.value);
        sgpaValue.textContent = val.toFixed(1);
        this.studentData.sgpa = val;
      });
    }

    document.getElementById('instant-match-btn')?.addEventListener('click', async () => {
      const hasAnySkills =
        this.studentData.technical_skills.length > 0 ||
        this.studentData.programming_languages.length > 0;
      if (!hasAnySkills) {
        if (
          this.currentStudent &&
          ((this.currentStudent.technical_skills || []).length ||
            (this.currentStudent.programming_languages || []).length)
        ) {
          this.applyProfileData(this.currentStudent, false);
        } else if (this.trackPresets.length) {
          this.applyTrackPreset(this.trackPresets[0].id, false);
        }
      }
      await this.submitForm(true);
    });

    document.querySelectorAll('[data-action="next"]').forEach((btn) => {
      btn.addEventListener('click', () => this.nextStep());
    });
    document.querySelectorAll('[data-action="prev"]').forEach((btn) => {
      btn.addEventListener('click', () => this.prevStep());
    });
    document.querySelector('[data-action="submit"]')?.addEventListener('click', () => this.submitForm(true));
    document.querySelectorAll('[data-action="restart"]').forEach((btn) => {
      btn.addEventListener('click', () => this.restart());
    });

    document.getElementById('lang-search-input')?.addEventListener('input', (e) => {
      this.languageFilter = e.target.value.trim().toLowerCase();
      this.renderLanguages();
    });

    document.getElementById('skill-search-input')?.addEventListener('input', (e) => {
      this.skillFilter = e.target.value.trim().toLowerCase();
      this.renderSkills();
    });
  }

  showStep(stepNumber) {
    document.querySelectorAll('.form-step').forEach((step) => step.classList.add('hidden'));
    const currentStepEl = document.querySelector(`[data-step="${stepNumber}"]`);
    if (currentStepEl) {
      currentStepEl.classList.remove('hidden');
      currentStepEl.classList.add('fade-in');
    }

    this.updateProgressBar(stepNumber);
    if (stepNumber === 2) this.renderLanguages();
    if (stepNumber === 3) this.renderSkills();
    this.currentStep = stepNumber;
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  updateProgressBar(step) {
    document.querySelectorAll('.progress-step').forEach((el, index) => {
      const num = index + 1;
      el.classList.remove('active', 'completed');
      if (num === step) el.classList.add('active');
      else if (num < step) el.classList.add('completed');
    });
  }

  renderLanguages() {
    const container = document.getElementById('languages-container');
    if (!container || !this.allSkills) return;
    const { escapeHtml } = window.SkillZenUI;

    const list = this.allSkills.programming_languages.filter(
      (lang) => !this.languageFilter || lang.toLowerCase().includes(this.languageFilter)
    );

    const countEl = document.getElementById('lang-selected-count');
    if (countEl) {
      countEl.textContent = `${this.studentData.programming_languages.length} selected`;
    }

    container.innerHTML = list.length
      ? ''
      : '<p style="grid-column: 1 / -1; text-align: center;">No matching languages</p>';

    list.forEach((lang) => {
      const isChecked = this.studentData.programming_languages.includes(lang);
      const id = `lang-${lang.replace(/[^a-zA-Z0-9]/g, '_')}`;
      const div = document.createElement('div');
      div.className = 'checkbox-item';
      div.innerHTML = `
        <input type="checkbox" id="${id}" value="${escapeHtml(lang)}" ${isChecked ? 'checked' : ''}>
        <label for="${id}" class="checkbox-label">${escapeHtml(lang)}</label>
      `;
      div.querySelector('input').addEventListener('change', (e) => {
        if (e.target.checked) {
          if (!this.studentData.programming_languages.includes(lang)) {
            this.studentData.programming_languages.push(lang);
          }
        } else {
          this.studentData.programming_languages = this.studentData.programming_languages.filter(
            (item) => item !== lang
          );
        }
        if (countEl) {
          countEl.textContent = `${this.studentData.programming_languages.length} selected`;
        }
      });
      container.appendChild(div);
    });
  }

  renderSelectedSkillsTray() {
    const tray = document.getElementById('selected-skills-tray');
    if (!tray) return;
    const { escapeHtml } = window.SkillZenUI;

    const items = [
      ...this.studentData.programming_languages.map((s) => ({ type: 'lang', name: s })),
      ...this.studentData.technical_skills.map((s) => ({ type: 'tech', name: s })),
      ...this.studentData.non_technical_skills.map((s) => ({ type: 'soft', name: s })),
    ];

    if (!items.length) {
      tray.classList.add('hidden');
      tray.innerHTML = '';
      return;
    }

    tray.classList.remove('hidden');
    tray.innerHTML = `
      <span style="font-size: 0.78rem; font-weight: 700; color: var(--text-secondary); margin-right: 0.25rem;">
        Selected (${items.length}):
      </span>
      ${items
        .map(
          (item) => `
        <button type="button" class="selected-pill" data-remove-type="${item.type}" data-remove-name="${escapeHtml(item.name)}" title="Remove ${escapeHtml(item.name)}">
          ${escapeHtml(item.name)} <i class="fas fa-times" style="font-size: 0.68rem;"></i>
        </button>
      `
        )
        .join('')}
      <button type="button" class="btn btn-glass btn-sm" id="clear-all-skills-btn" style="padding: 0.2rem 0.55rem; font-size: 0.76rem; margin-left: auto;">
        Clear
      </button>
    `;

    tray.querySelectorAll('[data-remove-name]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const { removeType, removeName } = btn.dataset;
        if (removeType === 'lang') {
          this.studentData.programming_languages = this.studentData.programming_languages.filter((x) => x !== removeName);
        } else if (removeType === 'tech') {
          this.studentData.technical_skills = this.studentData.technical_skills.filter((x) => x !== removeName);
        } else {
          this.studentData.non_technical_skills = this.studentData.non_technical_skills.filter((x) => x !== removeName);
        }
        this.renderSkills();
      });
    });

    document.getElementById('clear-all-skills-btn')?.addEventListener('click', () => {
      this.studentData.programming_languages = [];
      this.studentData.technical_skills = [];
      this.studentData.non_technical_skills = [];
      this.renderSkills();
    });
  }

  renderSkills() {
    this.renderSelectedSkillsTray();
    this.renderSkillDomainTabs();
    this.renderTechnicalDomains();
    this.renderSoftSkillsAccordion();
  }

  renderSkillDomainTabs() {
    const tabsEl = document.getElementById('skill-domain-tabs');
    if (!tabsEl || !this.allSkills?.technical_categories) return;
    const { escapeHtml } = window.SkillZenUI;
    const domains = ['All', ...Object.keys(this.allSkills.technical_categories)];
    tabsEl.innerHTML = domains
      .map(
        (d) => `
      <button type="button" class="btn btn-sm ${this.activeSkillDomain === d ? 'btn-primary' : 'btn-glass'}" data-domain="${escapeHtml(d)}">
        ${escapeHtml(d)}
      </button>
    `
      )
      .join('');

    tabsEl.querySelectorAll('button').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        const domain = e.currentTarget.dataset.domain;
        this.activeSkillDomain = domain;
        if (domain !== 'All') {
          this.expandedDomains.add(domain);
        }
        this.renderSkills();
      });
    });
  }

  renderTechnicalDomains() {
    const container = document.getElementById('technical-skills-container');
    if (!container || !this.allSkills) return;
    const categories = this.allSkills.technical_categories;
    if (!categories) return;

    const { escapeHtml } = window.SkillZenUI;
    const selected = this.studentData.technical_skills;

    container.innerHTML = `
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem;">
        <h3 style="margin: 0; font-size: 1.15rem;">Technical &amp; Domain Skills</h3>
        <span id="tech-selected-badge" style="font-size: 0.85rem; color: var(--accent-color); font-weight: 700;">${selected.length} selected</span>
      </div>
    `;

    let totalRendered = 0;
    Object.entries(categories).forEach(([domainName, subcats]) => {
      if (this.activeSkillDomain !== 'All' && this.activeSkillDomain !== domainName) return;

      const matchingSubcats = [];
      let domainSelectedCount = 0;
      let domainSkillCount = 0;

      Object.entries(subcats).forEach(([subName, skills]) => {
        skills.forEach((s) => {
          if (selected.includes(s)) domainSelectedCount += 1;
        });
        const filtered = skills.filter(
          (s) => !this.skillFilter || s.toLowerCase().includes(this.skillFilter) || subName.toLowerCase().includes(this.skillFilter)
        );
        if (filtered.length) {
          matchingSubcats.push([subName, filtered]);
          domainSkillCount += filtered.length;
        }
      });

      if (!matchingSubcats.length) return;
      totalRendered += domainSkillCount;

      const isExpanded =
        Boolean(this.skillFilter) ||
        this.activeSkillDomain !== 'All' ||
        this.expandedDomains.has(domainName);

      const domainWrapper = document.createElement('div');
      domainWrapper.className = 'domain-card-box';

      const headerBtn = document.createElement('button');
      headerBtn.type = 'button';
      headerBtn.className = 'domain-card-header';
      headerBtn.innerHTML = `
        <span>${escapeHtml(domainName)}</span>
        <span style="display: inline-flex; align-items: center; gap: 0.5rem; font-size: 0.8rem; color: var(--text-secondary);">
          ${domainSelectedCount > 0 ? `<span class="skill-badge matched" style="padding: 0.15rem 0.55rem;">${domainSelectedCount} picked</span>` : `${domainSkillCount} skills`}
          <i class="fas fa-chevron-${isExpanded ? 'up' : 'down'}"></i>
        </span>
      `;
      headerBtn.addEventListener('click', () => {
        if (this.expandedDomains.has(domainName)) this.expandedDomains.delete(domainName);
        else this.expandedDomains.add(domainName);
        this.renderTechnicalDomains();
      });
      domainWrapper.appendChild(headerBtn);

      if (isExpanded) {
        const body = document.createElement('div');
        body.style.marginTop = '0.85rem';
        matchingSubcats.forEach(([subName, filtered]) => {
          const subHeader = document.createElement('div');
          subHeader.style.cssText = 'font-size: 0.78rem; font-weight: 700; color: var(--text-secondary); margin: 0.65rem 0 0.35rem; text-transform: uppercase; letter-spacing: 0.04em;';
          subHeader.textContent = subName;
          body.appendChild(subHeader);

          const grid = document.createElement('div');
          grid.className = 'skill-grid';
          grid.style.margin = '0 0 0.45rem 0';

          filtered.forEach((skill) => {
            const isChecked = selected.includes(skill);
            const id = `tech-${skill.replace(/[^a-zA-Z0-9]/g, '_')}`;
            const div = document.createElement('div');
            div.className = 'skill-chip';
            div.innerHTML = `
              <input type="checkbox" id="${id}" value="${escapeHtml(skill)}" ${isChecked ? 'checked' : ''}>
              <label for="${id}" class="skill-label">${escapeHtml(skill)}</label>
            `;
            div.querySelector('input').addEventListener('change', (e) => {
              if (e.target.checked) {
                if (!selected.includes(skill)) selected.push(skill);
              } else {
                const idx = selected.indexOf(skill);
                if (idx > -1) selected.splice(idx, 1);
              }
              this.renderSelectedSkillsTray();
              const badge = document.getElementById('tech-selected-badge');
              if (badge) badge.textContent = `${selected.length} selected`;
            });
            grid.appendChild(div);
          });
          body.appendChild(grid);
        });
        domainWrapper.appendChild(body);
      }

      container.appendChild(domainWrapper);
    });

    if (totalRendered === 0) {
      const empty = document.createElement('p');
      empty.style.color = 'var(--text-muted)';
      empty.textContent = 'No technical skills match your search filter.';
      container.appendChild(empty);
    }
  }

  renderSoftSkillsAccordion() {
    const container = document.getElementById('non-technical-skills-container');
    if (!container || !this.allSkills) return;
    const { escapeHtml } = window.SkillZenUI;

    const skillsArray = (this.allSkills.non_technical_skills || []).filter(
      (s) => !this.skillFilter || s.toLowerCase().includes(this.skillFilter)
    );
    const selected = this.studentData.non_technical_skills;
    const isExpanded = this.softExpanded || Boolean(this.skillFilter);

    container.innerHTML = '';
    const wrapper = document.createElement('div');
    wrapper.className = 'domain-card-box';

    const headerBtn = document.createElement('button');
    headerBtn.type = 'button';
    headerBtn.className = 'domain-card-header';
    headerBtn.innerHTML = `
      <span>Soft &amp; Workplace Skills (Optional)</span>
      <span style="display: inline-flex; align-items: center; gap: 0.5rem; font-size: 0.8rem; color: var(--text-secondary);">
        ${selected.length > 0 ? `<span class="skill-badge matched" style="padding: 0.15rem 0.55rem;">${selected.length} picked</span>` : `${skillsArray.length} skills`}
        <i class="fas fa-chevron-${isExpanded ? 'up' : 'down'}"></i>
      </span>
    `;
    headerBtn.addEventListener('click', () => {
      this.softExpanded = !this.softExpanded;
      this.renderSoftSkillsAccordion();
    });
    wrapper.appendChild(headerBtn);

    if (isExpanded) {
      const grid = document.createElement('div');
      grid.className = 'skill-grid';
      grid.style.marginTop = '0.85rem';
      skillsArray.forEach((skill) => {
        const isChecked = selected.includes(skill);
        const id = `soft-${skill.replace(/[^a-zA-Z0-9]/g, '_')}`;
        const div = document.createElement('div');
        div.className = 'skill-chip';
        div.innerHTML = `
          <input type="checkbox" id="${id}" value="${escapeHtml(skill)}" ${isChecked ? 'checked' : ''}>
          <label for="${id}" class="skill-label">${escapeHtml(skill)}</label>
        `;
        div.querySelector('input').addEventListener('change', (e) => {
          if (e.target.checked) {
            if (!selected.includes(skill)) selected.push(skill);
          } else {
            const idx = selected.indexOf(skill);
            if (idx > -1) selected.splice(idx, 1);
          }
          this.renderSelectedSkillsTray();
        });
        grid.appendChild(div);
      });
      wrapper.appendChild(grid);
    }

    container.appendChild(wrapper);
  }

  validateStep(step) {
    if (step === 1) {
      if (this.studentData.cgpa < 0 || this.studentData.cgpa > 10) {
        window.SkillZenUI.toast('Please choose a CGPA between 0 and 10', 'error');
        return false;
      }
      return true;
    }
    if (step === 3) {
      if (
        this.studentData.technical_skills.length === 0 &&
        this.studentData.programming_languages.length === 0
      ) {
        window.SkillZenUI.toast('Select at least one technical skill or programming language', 'error');
        return false;
      }
    }
    return true;
  }

  nextStep() {
    if (this.validateStep(this.currentStep) && this.currentStep < this.totalSteps) {
      this.showStep(this.currentStep + 1);
    }
  }

  prevStep() {
    if (this.currentStep > 1) {
      this.showStep(this.currentStep - 1);
    }
  }

  async submitForm(resetPage = true) {
    if (!this.validateStep(3)) return;
    if (resetPage) this.page = 1;
    this.showLoading(true);
    try {
      const response = await window.api.getRecommendations({
        ...this.studentData,
        filters: this.filters,
        page: this.page,
        per_page: this.perPage,
      });
      this.recommendations = response.recommendations || [];
      this.pagination = response.pagination || null;
      this.appliedCompanyIds = new Set(response.applied_company_ids || []);
      this.renderResults(response);
      this.showStep(4);
      window.SkillZenUI.toast(
        `Matched ${response.matched_companies ?? this.recommendations.length} companies with ${response.ai_engine}!`,
        'success'
      );
    } catch (error) {
      window.SkillZenUI.toast(error.message || 'Failed to get recommendations.', 'error');
    } finally {
      this.showLoading(false);
    }
  }

  async applyResultFilters() {
    await this.submitForm(true);
  }

  renderResults(response) {
    const container = document.getElementById('results-container');
    if (!container) return;
    const { escapeHtml } = window.SkillZenUI;

    const topScore = Number(response.top_score ?? this.recommendations[0]?.scores?.total_score ?? 0);
    const domainNames = ['All', ...Object.keys(this.allSkills?.technical_categories || {})];
    const statsHtml = `
      <div class="glass-card mb-3 text-center">
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(145px, 1fr)); gap: 1rem;">
          <div>
            <div style="font-size: 2rem; font-weight: 800; color: var(--text-primary);">${response.matched_companies ?? this.recommendations.length}</div>
            <div style="color: var(--text-secondary); font-size: 0.86rem;">Matched Companies</div>
          </div>
          <div>
            <div style="font-size: 2rem; font-weight: 800; color: #059669;">${response.eligible_companies || 0}</div>
            <div style="color: var(--text-secondary); font-size: 0.86rem;">Eligible For You</div>
          </div>
          <div>
            <div style="font-size: 2rem; font-weight: 800; color: var(--accent-color);">${topScore.toFixed(1)}%</div>
            <div style="color: var(--text-secondary); font-size: 0.86rem;">Top Match Score</div>
          </div>
          <div>
            <div style="font-size: 1.25rem; font-weight: 700; color: var(--text-primary); margin-top: 0.35rem;">${escapeHtml(response.ai_engine || 'Hybrid AI')}</div>
            <div style="color: var(--text-secondary); font-size: 0.86rem;">Matching Engine</div>
          </div>
        </div>
      </div>

      <div class="glass-card glass-card-sm mb-3" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 0.8rem; align-items: end;">
        <div>
          <label class="form-label" style="font-size: 0.8rem;">Search Company / Skill</label>
          <input type="text" id="filter-search" class="form-input" placeholder="e.g. Amazon, VLSI" value="${escapeHtml(this.filters.search)}">
        </div>
        <div>
          <label class="form-label" style="font-size: 0.8rem;">VTU Domain</label>
          <select id="filter-domain" class="form-input">
            ${domainNames.map((d) => `<option value="${escapeHtml(d)}" ${this.filters.domain === d ? 'selected' : ''}>${escapeHtml(d === 'All' ? 'All VTU Domains' : d)}</option>`).join('')}
          </select>
        </div>
        <div>
          <label class="form-label" style="font-size: 0.8rem;">Location</label>
          <input type="text" id="filter-location" class="form-input" placeholder="e.g. Bangalore" value="${escapeHtml(this.filters.location)}">
        </div>
        <div>
          <label class="form-label" style="font-size: 0.8rem;">Min Stipend (INR)</label>
          <input type="number" id="filter-stipend" class="form-input" placeholder="e.g. 15000" value="${escapeHtml(this.filters.min_stipend)}">
        </div>
        <div>
          <label class="form-label" style="font-size: 0.8rem;">Sort By</label>
          <select id="filter-sort" class="form-input">
            <option value="match" ${this.filters.sort_by === 'match' ? 'selected' : ''}>Best Eligible Match</option>
            <option value="score" ${this.filters.sort_by === 'score' ? 'selected' : ''}>Highest Raw Score</option>
            <option value="stipend" ${this.filters.sort_by === 'stipend' ? 'selected' : ''}>Highest Stipend</option>
          </select>
        </div>
        <div style="display: flex; flex-direction: column; gap: 0.5rem;">
          <label style="display: flex; align-items: center; gap: 0.5rem; font-size: 0.88rem; cursor: pointer;">
            <input type="checkbox" id="filter-eligible-only" ${this.filters.eligible_only ? 'checked' : ''}>
            Eligible Only
          </label>
          <button type="button" class="btn btn-primary btn-sm" id="apply-filters-btn">
            <i class="fas fa-filter"></i> Apply Filters
          </button>
        </div>
      </div>
    `;

    const companiesHtml = this.recommendations.length
      ? this.recommendations.map((rec, index) => this.createCompanyCard(rec, index)).join('')
      : '<div class="glass-card text-center"><p>No companies match your current filters. Try relaxing the stipend or eligibility filter.</p></div>';

    const p = this.pagination;
    const paginationHtml = p && p.total_pages > 1
      ? `<div class="glass-card glass-card-sm mt-3" style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.75rem;">
          <span style="color: var(--text-secondary); font-size: 0.9rem;">Showing page <strong>${p.page}</strong> of <strong>${p.total_pages}</strong> (${p.total_items} matched companies)</span>
          <div style="display: flex; gap: 0.65rem;">
            <button type="button" class="btn btn-glass btn-sm" id="rec-prev-page" ${!p.has_prev ? 'disabled' : ''}>&larr; Previous</button>
            <button type="button" class="btn btn-glass btn-sm" id="rec-next-page" ${!p.has_next ? 'disabled' : ''}>Next &rarr;</button>
          </div>
        </div>`
      : '';

    container.innerHTML = statsHtml + companiesHtml + paginationHtml;

    document.getElementById('apply-filters-btn')?.addEventListener('click', () => {
      this.filters.search = document.getElementById('filter-search')?.value.trim() || '';
      this.filters.domain = document.getElementById('filter-domain')?.value || 'All';
      this.filters.location = document.getElementById('filter-location')?.value.trim() || '';
      this.filters.min_stipend = document.getElementById('filter-stipend')?.value.trim() || '';
      this.filters.sort_by = document.getElementById('filter-sort')?.value || 'match';
      this.filters.eligible_only = !!document.getElementById('filter-eligible-only')?.checked;
      this.applyResultFilters();
    });

    document.getElementById('rec-prev-page')?.addEventListener('click', () => {
      if (this.page > 1) {
        this.page -= 1;
        this.submitForm(false);
      }
    });
    document.getElementById('rec-next-page')?.addEventListener('click', () => {
      if (p && p.has_next) {
        this.page += 1;
        this.submitForm(false);
      }
    });
  }

  createCompanyCard(recommendation, index) {
    const { escapeHtml, safeUrl } = window.SkillZenUI;
    const { company, scores, gap_analysis, eligible } = recommendation;

    const score = Number(scores.total_score || 0);
    const ringColor = score >= 75 ? '#059669' : score >= 55 ? '#4f46e5' : '#e11d48';
    const radius = 26;
    const circumference = 2 * Math.PI * radius;
    const dashOffset = circumference - (Math.min(100, Math.max(0, score)) / 100) * circumference;

    const isApplied = this.appliedCompanyIds.has(company.id);
    const websiteHref = safeUrl(company.website);
    const vtuHref = safeUrl(
      company.apply_url ||
        company.internyet_url ||
        (company.vtu_approved ? 'https://vtu.internyet.in/companies' : company.website)
    );

    return `
      <div class="company-card liquid-glass stagger-item" data-index="${index}">
        <div class="company-header">
          <div>
            <div style="display: flex; align-items: center; gap: 0.65rem; flex-wrap: wrap;">
              <h3 class="company-name">${escapeHtml(company.name)}</h3>
              <span class="skill-badge ${eligible ? 'matched' : 'missing'}">
                ${eligible ? '✓ VTU Eligible' : `CGPA Req: ${company.min_cgpa}`}
              </span>
            </div>
            <p style="color: var(--text-secondary); margin: 0.35rem 0 0; font-size: 0.9rem;">
              <i class="fas fa-map-marker-alt"></i> ${escapeHtml(company.location || 'Location flexible')}
              ${company.duration ? ` • <i class="fas fa-clock"></i> ${escapeHtml(company.duration)}` : ''}
              ${company.stipend_range ? ` • <i class="fas fa-rupee-sign"></i> ₹${escapeHtml(company.stipend_range)}/mo` : ''}
            </p>
          </div>

          <div style="display: flex; align-items: center; gap: 0.75rem;">
            <div style="position: relative; width: 64px; height: 64px; flex-shrink: 0;">
              <svg width="64" height="64" viewBox="0 0 64 64" style="transform: rotate(-90deg);">
                <circle cx="32" cy="32" r="${radius}" stroke="rgba(79,70,229,0.14)" stroke-width="5" fill="none"></circle>
                <circle cx="32" cy="32" r="${radius}" stroke="${ringColor}" stroke-width="5" fill="none"
                  stroke-dasharray="${circumference.toFixed(1)}" stroke-dashoffset="${dashOffset.toFixed(1)}" stroke-linecap="round"></circle>
              </svg>
              <span style="position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 0.86rem; color: ${ringColor};">
                ${score.toFixed(0)}%
              </span>
            </div>
          </div>
        </div>

        <p style="margin-bottom: 1rem;">${escapeHtml(company.description || '')}</p>

        <div style="margin: 1rem 0;">
          <strong style="display: block; margin-bottom: 0.5rem; font-size: 0.9rem;">Skills Alignment (click missing skills to learn):</strong>
          <div style="display: flex; flex-wrap: wrap; gap: 0.45rem;">
            ${(scores.tech_skills_matched || []).map((s) => `<span class="skill-badge matched">✓ ${escapeHtml(s)}</span>`).join('')}
            ${(scores.lang_matched || []).map((l) => `<span class="skill-badge matched">✓ ${escapeHtml(l)}</span>`).join('')}
            ${(scores.tech_skills_missing || []).map((s) => `<a href="/learning-paths?skill=${encodeURIComponent(s)}" class="skill-badge missing" title="Open learning path for ${escapeHtml(s)}">✗ ${escapeHtml(s)} <i class="fas fa-arrow-up-right-from-square" style="font-size:0.65rem;"></i></a>`).join('')}
            ${(scores.lang_missing || []).map((l) => `<a href="/learning-paths?skill=${encodeURIComponent(l)}" class="skill-badge missing" title="Open learning path for ${escapeHtml(l)}">✗ ${escapeHtml(l)}</a>`).join('')}
          </div>
        </div>

        ${this.createGapAnalysisHTML(gap_analysis)}

        <div style="margin-top: 1.25rem; display: flex; flex-wrap: wrap; gap: 0.65rem;">
          <button type="button" class="btn ${isApplied ? 'btn-glass' : 'btn-primary'} btn-sm" id="apply-btn-${company.id}" onclick="app.applyToCompany(${index})" ${isApplied ? 'disabled' : ''}>
            <i class="fas ${isApplied ? 'fa-check-circle' : 'fa-paper-plane'}"></i>
            ${isApplied ? 'Tracked in Applications' : 'Apply & Track'}
          </button>
          ${company.vtu_approved ? `<a href="${vtuHref}" target="_blank" rel="noopener noreferrer" class="btn btn-glass btn-sm">
            <i class="fas fa-graduation-cap"></i> Apply on VTU Internyet
          </a>` : ''}
          ${websiteHref !== '#' ? `<a href="${websiteHref}" target="_blank" rel="noopener noreferrer" class="btn btn-glass btn-sm">
            <i class="fas fa-external-link-alt"></i> Company Site
          </a>` : ''}
          <button type="button" class="btn btn-glass btn-sm" onclick="app.toggleDetails(${index})">
            <i class="fas fa-chart-pie"></i> Breakdown &amp; What-If
          </button>
        </div>

        <div id="details-${index}" class="hidden" style="margin-top: 1.35rem; padding-top: 1.35rem; border-top: 1px solid var(--glass-border);">
          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 1.35rem; align-items: center;">
            <div style="height: 230px;">
              <canvas id="radar-${index}"></canvas>
            </div>
            <div>
              <h4 style="margin-bottom: 0.45rem;">What-If Skill Simulator</h4>
              <p style="font-size: 0.85rem; margin-bottom: 0.7rem;">Toggle missing skills to preview your projected match score:</p>
              <div id="whatif-controls-${index}" style="display: flex; flex-wrap: wrap; gap: 0.45rem; margin-bottom: 0.9rem;">
                ${this.renderWhatIfChips(recommendation, index)}
              </div>
              <div id="whatif-preview-${index}" style="padding: 0.75rem 1rem; border-radius: 12px; background: var(--glass-bg-secondary); border: 1px solid var(--glass-border);">
                Current Match: <strong>${score.toFixed(1)}%</strong>
              </div>
              <div style="margin-top: 0.9rem; font-size: 0.86rem; color: var(--text-secondary);">
                <div><strong>Email:</strong> ${escapeHtml(company.email || 'Not provided')}</div>
                <div><strong>Phone:</strong> ${escapeHtml(company.phone || 'Not provided')}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;
  }

  renderWhatIfChips(rec, index) {
    const { escapeHtml } = window.SkillZenUI;
    const missing = [
      ...(rec.scores.tech_skills_missing || []).map((s) => ({ name: s, type: 'tech' })),
      ...(rec.scores.lang_missing || []).map((l) => ({ name: l, type: 'lang' })),
    ];
    if (!missing.length) {
      return '<span style="font-size: 0.85rem; color: #047857;">You already match every listed technical skill &amp; language!</span>';
    }
    return missing
      .map(
        (item, idx) => `
      <label style="display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.35rem 0.7rem; border-radius: 999px; background: var(--glass-bg-secondary); border: 1px solid var(--glass-border); font-size: 0.8rem; cursor: pointer;">
        <input type="checkbox" data-whatif-index="${index}" data-skill-type="${item.type}" onchange="app.recalculateWhatIf(${index})" id="whatif-${index}-${idx}">
        + ${escapeHtml(item.name)}
      </label>
    `
      )
      .join('');
  }

  recalculateWhatIf(index) {
    const rec = this.recommendations[index];
    if (!rec) return;
    const checkboxes = document.querySelectorAll(`[data-whatif-index="${index}"]`);
    let extraTech = 0;
    let extraLang = 0;
    checkboxes.forEach((cb) => {
      if (cb.checked) {
        if (cb.dataset.skillType === 'tech') extraTech += 1;
        else extraLang += 1;
      }
    });

    const totalAdded = extraTech + extraLang;
    const totalTech = (rec.scores.tech_skills_matched?.length || 0) + (rec.scores.tech_skills_missing?.length || 0);
    const totalLang = (rec.scores.lang_matched?.length || 0) + (rec.scores.lang_missing?.length || 0);

    const newTechScore = totalTech > 0
      ? Math.min(100, ((rec.scores.tech_skills_matched.length + extraTech) / totalTech) * 100)
      : 100;
    const newLangScore = totalLang > 0
      ? Math.min(100, ((rec.scores.lang_matched.length + extraLang) / totalLang) * 100)
      : 100;

    const cgpaScore = rec.scores.cgpa_score || 0;
    const softScore = rec.scores.soft_skills_score || 75;
    const calibratedTrad = cgpaScore * 0.25 + newTechScore * 0.45 + newLangScore * 0.20 + softScore * 0.10;
    const baseSemantic = rec.scores.semantic_similarity || 0;
    const boostedSemantic = Math.min(99, baseSemantic + totalAdded * 7.5);
    let projected = boostedSemantic * 0.35 + calibratedTrad * 0.65;
    if (!rec.eligible) projected *= 0.80;
    projected = Math.min(99.5, totalAdded > 0 ? Math.max(rec.scores.total_score + totalAdded * 1.5, projected) : rec.scores.total_score);
    const delta = Math.max(0, projected - rec.scores.total_score);

    const preview = document.getElementById(`whatif-preview-${index}`);
    if (preview) {
      preview.innerHTML =
        totalAdded === 0
          ? `Current Match: <strong>${rec.scores.total_score.toFixed(1)}%</strong>`
          : `Projected Match: <strong style="color: #047857;">${projected.toFixed(1)}%</strong>
             <span style="margin-left: 0.5rem; color: #047857;">(+${delta.toFixed(1)}%)</span>`;
    }
  }

  createGapAnalysisHTML(gap) {
    if (!gap) return '';
    const { escapeHtml } = window.SkillZenUI;
    const actions = gap.priority_actions || [];
    if (!actions.length) {
      return `
        <div style="padding: 0.9rem 1rem; background: rgba(14, 165, 233, 0.1); border-left: 4px solid #0284c7; border-radius: 10px;">
          <strong style="color: #0369a1;">Strong Match!</strong> ${escapeHtml(gap.recommendation || '')}
        </div>
      `;
    }

    const colorMap = { CRITICAL: '#be123c', HIGH: '#dc2626', MEDIUM: '#4f46e5', LOW: '#0284c7' };
    return `
      <div style="margin-top: 1rem; padding: 0.95rem; background: var(--glass-bg-secondary); border-left: 4px solid var(--accent-color); border-radius: 12px;">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 0.65rem;">
          <strong><i class="fas fa-bullseye"></i> Skill Gap Insights</strong>
          ${gap.estimated_improvement_time ? `<span style="font-size: 0.82rem; color: var(--text-muted);">Est. prep: ${escapeHtml(gap.estimated_improvement_time)}</span>` : ''}
        </div>
        ${actions
          .slice(0, 3)
          .map((action) => {
            const color = colorMap[action.priority] || '#4f46e5';
            return `
            <div style="padding: 0.55rem 0.8rem; margin-bottom: 0.45rem; background: var(--glass-bg-primary); border-radius: 8px; display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap;">
              <span>
                <span style="padding: 0.15rem 0.5rem; background: ${color}25; color: ${color}; border-radius: 6px; font-size: 0.72rem; font-weight: 700; margin-right: 0.45rem;">${escapeHtml(action.priority)}</span>
                ${escapeHtml(action.action)}
              </span>
              <span style="display: flex; align-items: center; gap: 0.6rem; font-size: 0.82rem; color: var(--text-muted);">
                ${escapeHtml(action.impact)}
                ${action.has_learning_path && action.skill ? `<a href="/learning-paths?skill=${encodeURIComponent(action.skill)}" style="color: var(--accent-color); font-weight: 600;">Path →</a>` : ''}
              </span>
            </div>
          `;
          })
          .join('')}
      </div>
    `;
  }

  toggleDetails(index) {
    const details = document.getElementById(`details-${index}`);
    if (!details) return;
    const willShow = details.classList.contains('hidden');
    details.classList.toggle('hidden');

    if (willShow) {
      const rec = this.recommendations[index];
      if (rec) {
        window.api.trackCompanyView(rec.company.id).catch(() => {});
        if (window.chartManager) {
          const accent = getComputedStyle(document.documentElement).getPropertyValue('--accent-color').trim() || '#4f46e5';
          window.chartManager.createRadarChart(`radar-${index}`, {
            labels: ['CGPA', 'Technical', 'Languages', 'Soft Skills', 'Semantic AI'],
            datasets: [
              {
                label: rec.company.name,
                data: [
                  rec.scores.cgpa_score || 0,
                  rec.scores.technical_score || rec.scores.technical_skills_score || 0,
                  rec.scores.language_score || rec.scores.programming_languages_score || 0,
                  rec.scores.soft_skills_score || rec.scores.non_technical_skills_score || 0,
                  rec.scores.semantic_similarity || 0,
                ],
                backgroundColor: 'rgba(79, 70, 229, 0.2)',
                borderColor: accent,
                pointBackgroundColor: accent,
                borderWidth: 2,
              },
            ],
          });
        }
      }
    }
  }

  async applyToCompany(index) {
    const rec = this.recommendations[index];
    if (!rec) return;

    if (!this.currentStudent) {
      window.SkillZenUI.toast('Please sign in first to track your applications!', 'info', 3500);
      setTimeout(() => {
        window.location.href = '/login?next=/student';
      }, 900);
      return;
    }

    try {
      await window.api.createApplication({
        company_id: rec.company.id,
        match_score: rec.scores.total_score,
      });
      this.appliedCompanyIds.add(rec.company.id);
      const btn = document.getElementById(`apply-btn-${rec.company.id}`);
      if (btn) {
        btn.disabled = true;
        btn.className = 'btn btn-glass btn-sm';
        btn.innerHTML = '<i class="fas fa-check-circle"></i> Tracked in Applications';
      }
      window.SkillZenUI.toast(`Application saved for ${rec.company.name}!`, 'success');
    } catch (error) {
      window.SkillZenUI.toast(error.message || 'Could not track application', 'error');
    }
  }

  showLoading(show) {
    let overlay = document.getElementById('loading-overlay');
    if (show) {
      if (!overlay) {
        overlay = document.createElement('div');
        overlay.id = 'loading-overlay';
        overlay.className = 'loading-overlay';
        overlay.innerHTML = `
          <div class="spinner"></div>
          <div class="loading-text">Analyzing skills &amp; matching VTU companies<span class="loading-dots"></span></div>
        `;
        document.body.appendChild(overlay);
      }
      overlay.classList.remove('hidden');
    } else if (overlay) {
      overlay.classList.add('hidden');
    }
  }

  restart() {
    this.activeTrackId = null;
    this.studentData = {
      cgpa: 8.0,
      sgpa: 8.0,
      technical_skills: [],
      non_technical_skills: [],
      programming_languages: [],
    };
    this.recommendations = [];
    this.skillFilter = '';
    this.languageFilter = '';
    this.activeSkillDomain = 'All';
    this.expandedDomains = new Set(['Software, AI & Data']);
    this.syncSliders();
    this.renderTrackPresets();
    this.showStep(1);
  }
}

document.addEventListener('DOMContentLoaded', () => {
  if (document.querySelector('[data-step="1"]')) {
    window.app = new SkillZenApp();
  }
});
