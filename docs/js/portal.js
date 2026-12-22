/**
 * SkillZen AI v2.0 - Unified Web Application Controller
 * Full multi-view portal, multi-domain AI matching, interactive charts, and persistent storage.
 */

(function () {
  'use strict';

  const SEED = window.SKILLZEN_SEED || {};
  const ADMIN_EMAIL = 'admin@skillzen.com';
  const ADMIN_DIGEST = 'b2fb3c024458aea4ece1175b30c4b045cfb77081b5e7f531f88574be2fc92110';

  const STORAGE_KEYS = {
    students: 'skillzen_v2_students',
    session: 'skillzen_v2_session',
    companies: 'skillzen_v2_companies',
    applications: 'skillzen_v2_applications',
    progress: 'skillzen_v2_learning_progress',
  };

  function sha256Hex(ascii) {
    function rightRotate(value, amount) {
      return (value >>> amount) | (value << (32 - amount));
    }
    const maxWord = Math.pow(2, 32);
    const words = [];
    const asciiBitLength = ascii.length * 8;
    let hash = (sha256Hex.h = sha256Hex.h || []);
    let k = (sha256Hex.k = sha256Hex.k || []);
    let primeCounter = k.length;
    const isComposite = {};
    for (let candidate = 2; primeCounter < 64; candidate++) {
      if (!isComposite[candidate]) {
        for (let i = 0; i < 313; i += candidate) isComposite[i] = candidate;
        hash[primeCounter] = (Math.pow(candidate, 0.5) * maxWord) | 0;
        k[primeCounter++] = (Math.pow(candidate, 1 / 3) * maxWord) | 0;
      }
    }
    ascii += '\x80';
    while ((ascii.length % 64) - 56) ascii += '\x00';
    for (let i = 0; i < ascii.length; i++) {
      const j = ascii.charCodeAt(i);
      if (j >> 8) return '';
      words[i >> 2] |= j << (((3 - i) % 4) * 8);
    }
    words[words.length] = (asciiBitLength / maxWord) | 0;
    words[words.length] = asciiBitLength;
    const state = hash.slice(0);
    for (let j = 0; j < words.length;) {
      const w = words.slice(j, (j += 16));
      const oldHash = state.slice(0);
      for (let i = 0; i < 64; i++) {
        const w15 = w[i - 15];
        const w2 = w[i - 2];
        const a = state[0];
        const e = state[4];
        const temp1 =
          state[7] +
          (rightRotate(e, 6) ^ rightRotate(e, 11) ^ rightRotate(e, 25)) +
          ((e & state[5]) ^ (~e & state[6])) +
          k[i] +
          (w[i] =
            i < 16
              ? w[i]
              : (w[i - 16] +
                  (rightRotate(w15, 7) ^ rightRotate(w15, 18) ^ (w15 >>> 3)) +
                  w[i - 7] +
                  (rightRotate(w2, 17) ^ rightRotate(w2, 19) ^ (w2 >>> 10))) |
                0);
        const temp2 =
          (rightRotate(a, 2) ^ rightRotate(a, 13) ^ rightRotate(a, 22)) +
          ((a & state[1]) ^ (a & state[2]) ^ (state[1] & state[2]));
        state.unshift((temp1 + temp2) | 0);
        state[4] = (state[4] + temp1) | 0;
        state.pop();
      }
      for (let i = 0; i < 8; i++) state[i] = (state[i] + oldHash[i]) | 0;
    }
    let result = '';
    for (let i = 0; i < 8; i++) {
      for (let j = 3; j >= 0; j--) {
        const b = (state[i] >> (j * 8)) & 255;
        result += (b < 16 ? '0' : '') + b.toString(16);
      }
    }
    return result;
  }

  function escapeHtml(val) {
    return String(val ?? '')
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
    } catch (_) {}
    return '#';
  }

  window.SkillZenUI = {
    escapeHtml,
    safeUrl,
    toast(message, type = 'info', duration = 3400) {
      const container = document.getElementById('toast-container');
      if (!container) return;
      const icons = {
        success: 'fa-check-circle',
        error: 'fa-exclamation-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle',
      };
      const el = document.createElement('div');
      el.className = `toast toast-${type}`;
      el.innerHTML = `<i class="fas ${icons[type] || icons.info}"></i><span>${escapeHtml(message)}</span>`;
      container.appendChild(el);
      setTimeout(() => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(12px)';
        setTimeout(() => el.remove(), 260);
      }, duration);
    },
  };

  function readStorage(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (_) {
      return fallback;
    }
  }

  function writeStorage(key, val) {
    try {
      localStorage.setItem(key, JSON.stringify(val));
    } catch (_) {}
  }

  function ensureInitialStore() {
    if (!readStorage(STORAGE_KEYS.companies, null)) {
      writeStorage(STORAGE_KEYS.companies, SEED.companies || []);
    }
    if (!readStorage(STORAGE_KEYS.students, null)) {
      const demo = Object.assign(
        {
          user_id: 'demo_rahul',
          full_name: 'Rahul Sharma',
          email: 'rahul.sharma@vtu.ac.in',
          usn: '1RV21CS042',
          branch: 'Computer Science & Engineering',
          semester: 7,
          college: 'RV College of Engineering',
          cgpa: 8.6,
          sgpa: 8.8,
          programming_languages: ['Python', 'JavaScript', 'SQL'],
          technical_skills: ['Machine Learning', 'Generative AI', 'REST APIs', 'React', 'Data Analysis'],
          non_technical_skills: ['Problem Solving', 'Teamwork', 'Communication Skills'],
          passHash: sha256Hex('demo123'),
        },
        SEED.demoStudent || {}
      );
      demo.passHash = demo.passHash || sha256Hex('demo123');
      writeStorage(STORAGE_KEYS.students, [demo]);
    }
    if (!readStorage(STORAGE_KEYS.applications, null)) {
      const firstComp = (SEED.companies || [])[0];
      const seedApps = firstComp
        ? [
            {
              id: 1,
              student_id: (SEED.demoStudent && SEED.demoStudent.user_id) || 'demo_rahul',
              company_id: firstComp.id,
              company_name: firstComp.name,
              location: firstComp.location,
              stipend_range: firstComp.stipend_range,
              status: 'shortlisted',
              match_score: 86,
              notes: 'Prepared DSA and Python portfolio walkthrough.',
              applied_at: new Date().toISOString(),
            },
          ]
        : [];
      writeStorage(STORAGE_KEYS.applications, seedApps);
    }
    if (!readStorage(STORAGE_KEYS.progress, null)) {
      writeStorage(STORAGE_KEYS.progress, {});
    }
  }

  const State = {
    wizStep: 1,
    activeDomain: 'All Domains',
    skillSearch: '',
    resultsSearch: '',
    matcherPage: 1,
    matcherPerPage: 18,
    adminPage: 1,
    adminPerPage: 25,
    adminSearch: '',
    lastRecs: [],
    lastInput: null,
    selectedLangs: new Set(['Python']),
    selectedTech: new Set(['Machine Learning', 'Generative AI', 'SQL']),
    selectedSoft: new Set(['Problem Solving', 'Teamwork']),
  };

  function getSession() {
    return readStorage(STORAGE_KEYS.session, { role: 'guest', userId: null });
  }

  function setSession(sessionObj) {
    writeStorage(STORAGE_KEYS.session, sessionObj);
    updateNavbarAuth();
  }

  function getStudents() {
    return readStorage(STORAGE_KEYS.students, []);
  }

  function getActiveStudent() {
    const sess = getSession();
    const students = getStudents();
    if (sess.role === 'student' && sess.userId) {
      return students.find((s) => s.user_id === sess.userId) || students[0];
    }
    return students[0];
  }

  function getCompanies() {
    return readStorage(STORAGE_KEYS.companies, SEED.companies || []);
  }

  function getApplications() {
    return readStorage(STORAGE_KEYS.applications, []);
  }

  const SYNONYM_LOOKUP = {};
  Object.entries(SEED.skillSynonyms || {}).forEach(([canonical, aliases]) => {
    SYNONYM_LOOKUP[canonical.toLowerCase()] = canonical.toLowerCase();
    if (Array.isArray(aliases)) {
      aliases.forEach((a) => {
        SYNONYM_LOOKUP[String(a).toLowerCase()] = canonical.toLowerCase();
      });
    } else if (typeof aliases === 'string') {
      SYNONYM_LOOKUP[canonical.toLowerCase()] = aliases.toLowerCase();
    }
  });

  function normalizeSkill(raw) {
    const cleaned = String(raw || '').trim().toLowerCase();
    return SYNONYM_LOOKUP[cleaned] || cleaned;
  }

  function parseMinStipend(stipendRange) {
    const nums = String(stipendRange || '').replace(/,/g, '').match(/\d+/g);
    if (!nums || !nums.length) return 0;
    return parseInt(nums[0], 10) || 0;
  }

  function scoreCompanies(profile) {
    const companies = getCompanies();
    const cgpa = Number(profile.cgpa || 0);
    const sgpa = Number(profile.sgpa || 0);
    const prefLoc = String(profile.location || 'Any').toLowerCase();
    const minStip = Number(profile.minStipend || 0);

    const userLangs = new Set((profile.programming_languages || []).map(normalizeSkill));
    const userTech = new Set((profile.technical_skills || []).map(normalizeSkill));
    const userSoft = new Set((profile.non_technical_skills || []).map(normalizeSkill));
    const allUserTokens = new Set([...userLangs, ...userTech, ...userSoft]);

    // Build corpus IDF across companies for semantic weighting
    const docFreq = {};
    companies.forEach((c) => {
      const cTokens = new Set([
        ...(c.programming_languages || []).map(normalizeSkill),
        ...(c.technical_skills || []).map(normalizeSkill),
        ...(c.non_technical_skills || []).map(normalizeSkill),
      ]);
      cTokens.forEach((t) => {
        docFreq[t] = (docFreq[t] || 0) + 1;
      });
    });

    const N = Math.max(companies.length, 1);

    const results = companies
      .filter((c) => c.is_active !== false)
      .filter((c) => minStip <= 0 || parseMinStipend(c.stipend_range) >= minStip)
      .filter((c) => prefLoc === 'any' || !prefLoc || String(c.location || '').toLowerCase().includes(prefLoc))
      .map((c) => {
        const reqLangs = c.programming_languages || [];
        const reqTech = c.technical_skills || [];
        const reqSoft = c.non_technical_skills || [];

        const overlap = (reqList, userSet) => {
          const matched = [];
          const missing = [];
          reqList.forEach((item) => {
            if (userSet.has(normalizeSkill(item))) matched.push(item);
            else missing.push(item);
          });
          const pct = reqList.length ? (matched.length / reqList.length) * 100 : 100;
          return { matched, missing, pct };
        };

        const techRes = overlap(reqTech, userTech);
        const langRes = overlap(reqLangs, userLangs);
        const softRes = overlap(reqSoft, userSoft);

        const reqAll = [...reqLangs, ...reqTech, ...reqSoft].map(normalizeSkill);
        let idfNum = 0;
        let idfDen = 0;
        reqAll.forEach((tok) => {
          const w = Math.log((N + 1) / ((docFreq[tok] || 0) + 1)) + 1;
          idfDen += w;
          if (allUserTokens.has(tok)) idfNum += w;
        });
        const semanticPct = idfDen > 0 ? (idfNum / idfDen) * 100 : 0;

        const eligible = cgpa >= Number(c.min_cgpa || 0) && sgpa >= Number(c.min_sgpa || 0);
        const academicPct = eligible
          ? Math.min(100, 72 + Math.max(0, cgpa - Number(c.min_cgpa || 0)) * 12)
          : Math.max(20, (cgpa / Math.max(Number(c.min_cgpa || 1), 1)) * 60);

        const rawOverall =
          techRes.pct * 0.36 +
          semanticPct * 0.28 +
          langRes.pct * 0.16 +
          softRes.pct * 0.1 +
          academicPct * 0.1;

        const overall = Math.round((eligible ? rawOverall : rawOverall * 0.65) * 10) / 10;

        return {
          company: c,
          eligible,
          overall_score: Math.min(99, overall),
          scores: {
            overall: Math.min(99, overall),
            technical: Math.round(techRes.pct),
            semantic: Math.round(semanticPct),
            languages: Math.round(langRes.pct),
            soft: Math.round(softRes.pct),
            academic: Math.round(academicPct),
          },
          matched: [...techRes.matched, ...langRes.matched, ...softRes.matched],
          missing: [...techRes.missing, ...langRes.missing],
        };
      });

    results.sort((a, b) => Number(b.eligible) - Number(a.eligible) || b.overall_score - a.overall_score);
    return results;
  }

  function updateNavbarAuth() {
    const sess = getSession();
    const pill = document.getElementById('nav-auth-pill');
    const logoutBtn = document.getElementById('nav-logout-btn');
    const adminLink = document.getElementById('nav-admin-link');

    if (sess.role === 'admin') {
      adminLink.classList.remove('hidden');
      pill.href = '#admin';
      pill.dataset.route = 'admin';
      pill.innerHTML = '<span class="nav-user-dot"></span><span>Admin</span>';
      logoutBtn.classList.remove('hidden');
    } else if (sess.role === 'student') {
      adminLink.classList.add('hidden');
      const stu = getActiveStudent();
      const first = (stu && stu.full_name ? stu.full_name : 'Student').split(' ')[0];
      pill.href = '#student-dashboard';
      pill.dataset.route = 'student-dashboard';
      pill.innerHTML = `<span class="nav-user-dot"></span><span>${escapeHtml(first)}</span>`;
      logoutBtn.classList.remove('hidden');
    } else {
      adminLink.classList.add('hidden');
      pill.href = '#login';
      pill.dataset.route = 'login';
      pill.innerHTML = '<i class="fas fa-sign-in-alt"></i><span>Log in</span>';
      logoutBtn.classList.add('hidden');
    }
  }

  function navigateTo(route) {
    const clean = (route || 'home').replace(/^#/, '') || 'home';
    const sess = getSession();

    if (clean === 'admin' && sess.role !== 'admin') {
      window.SkillZenUI.toast('Please sign in with authorized admin credentials first', 'warning');
      window.location.hash = '#login';
      return;
    }

    document.querySelectorAll('.app-view').forEach((v) => v.classList.remove('active'));
    const target = document.getElementById(`view-${clean}`) || document.getElementById('view-home');
    target.classList.add('active');

    document.querySelectorAll('#nav-menu .nav-link').forEach((a) => {
      a.classList.toggle('active', a.dataset.route === clean);
    });
    document.getElementById('nav-menu')?.classList.remove('active');
    window.scrollTo({ top: 0, behavior: 'smooth' });

    if (clean === 'home') renderHomeStats();
    if (clean === 'student-dashboard') renderStudentDashboard();
    if (clean === 'student') initWizard();
    if (clean === 'dashboard') renderPlatformAnalytics();
    if (clean === 'skill-trends') renderSkillTrends();
    if (clean === 'learning-paths') renderLearningPaths();
    if (clean === 'applications') renderApplications();
    if (clean === 'profile') renderProfile();
    if (clean === 'admin') renderAdminConsole();
  }

  function renderHomeStats() {
    const catCount = (SEED.programmingLanguages || []).length +
      (SEED.nonTechnicalSkills || []).length +
      Object.values(SEED.technicalCategories || {}).reduce(
        (acc, subs) => acc + Object.values(subs).reduce((a, arr) => a + arr.length, 0),
        0
      );
    const domainCount = Object.keys(SEED.technicalCategories || {}).length;
    document.getElementById('home-skills-count').textContent = `${catCount}+`;
    document.getElementById('home-paths-count').textContent = `${(SEED.learningPaths || []).length}`;
    const domEl = document.getElementById('home-domains-count');
    if (domEl && domainCount > 0) domEl.textContent = `${domainCount}`;
  }

  function setWizardStep(step) {
    State.wizStep = step;
    document.querySelectorAll('.wizard-step').forEach((el, idx) => {
      el.classList.toggle('active', idx + 1 === step);
    });
    document.querySelectorAll('#wizard-progress .progress-step').forEach((el) => {
      const s = Number(el.dataset.step);
      el.classList.toggle('active', s === step);
      el.classList.toggle('completed', s < step);
    });
  }

  function renderChipGrid(containerId, items, selectedSet, prefix) {
    const box = document.getElementById(containerId);
    if (!box) return;
    box.innerHTML = items
      .map((item, i) => {
        const id = `${prefix}-${i}`;
        const checked = selectedSet.has(item) ? 'checked' : '';
        return `<div class="skill-chip">
          <input type="checkbox" id="${id}" value="${escapeHtml(item)}" ${checked}>
          <label class="skill-label" for="${id}">${escapeHtml(item)}</label>
        </div>`;
      })
      .join('');
    box.querySelectorAll('input[type="checkbox"]').forEach((cb) => {
      cb.addEventListener('change', () => {
        if (cb.checked) selectedSet.add(cb.value);
        else selectedSet.delete(cb.value);
      });
    });
  }

  function renderTechnicalDomains() {
    const cats = SEED.technicalCategories || {};
    const domainNames = ['All Domains', ...Object.keys(cats)];
    const tabsBox = document.getElementById('wiz-domain-tabs');
    tabsBox.innerHTML = domainNames
      .map(
        (name) =>
          `<button type="button" class="domain-tab ${State.activeDomain === name ? 'active' : ''}" data-domain="${escapeHtml(name)}">${escapeHtml(name)}</button>`
      )
      .join('');

    tabsBox.querySelectorAll('.domain-tab').forEach((btn) => {
      btn.addEventListener('click', () => {
        State.activeDomain = btn.dataset.domain;
        renderTechnicalDomains();
      });
    });

    const container = document.getElementById('wiz-tech-container');
    const q = State.skillSearch.trim().toLowerCase();
    const visibleDomains = State.activeDomain === 'All Domains' ? Object.keys(cats) : [State.activeDomain];

    let html = '';
    let idx = 0;
    visibleDomains.forEach((dName) => {
      const subs = cats[dName] || {};
      Object.entries(subs).forEach(([subName, skills]) => {
        const filtered = skills.filter((s) => !q || s.toLowerCase().includes(q) || subName.toLowerCase().includes(q));
        if (!filtered.length) return;
        html += `<div class="subdomain-block">
          <div class="subdomain-title">${escapeHtml(dName)} • ${escapeHtml(subName)}</div>
          <div class="skill-grid">
            ${filtered
              .map((skill) => {
                const id = `tech-opt-${idx++}`;
                const checked = State.selectedTech.has(skill) ? 'checked' : '';
                return `<div class="skill-chip">
                  <input type="checkbox" id="${id}" value="${escapeHtml(skill)}" ${checked}>
                  <label class="skill-label" for="${id}">${escapeHtml(skill)}</label>
                </div>`;
              })
              .join('')}
          </div>
        </div>`;
      });
    });

    container.innerHTML = html || '<p style="color: var(--text-muted);">No matching skills found.</p>';
    container.querySelectorAll('input[type="checkbox"]').forEach((cb) => {
      cb.addEventListener('change', () => {
        if (cb.checked) State.selectedTech.add(cb.value);
        else State.selectedTech.delete(cb.value);
      });
    });
  }

  let wizInitialized = false;
  function initWizard() {
    if (!wizInitialized) {
      wizInitialized = true;
      const stu = getActiveStudent();
      if (stu) {
        if (stu.cgpa) document.getElementById('wiz-cgpa').value = stu.cgpa;
        if (stu.sgpa) document.getElementById('wiz-sgpa').value = stu.sgpa;
        if (Array.isArray(stu.programming_languages)) State.selectedLangs = new Set(stu.programming_languages);
        if (Array.isArray(stu.technical_skills)) State.selectedTech = new Set(stu.technical_skills);
        if (Array.isArray(stu.non_technical_skills)) State.selectedSoft = new Set(stu.non_technical_skills);
      }

      document.getElementById('wiz-cgpa').addEventListener('input', (e) => {
        document.getElementById('wiz-cgpa-val').textContent = Number(e.target.value).toFixed(1);
      });
      document.getElementById('wiz-sgpa').addEventListener('input', (e) => {
        document.getElementById('wiz-sgpa-val').textContent = Number(e.target.value).toFixed(1);
      });

      document.getElementById('wiz-next-1').addEventListener('click', () => setWizardStep(2));
      document.getElementById('wiz-prev-2').addEventListener('click', () => setWizardStep(1));
      document.getElementById('wiz-next-2').addEventListener('click', () => setWizardStep(3));
      document.getElementById('wiz-prev-3').addEventListener('click', () => setWizardStep(2));
      document.getElementById('wiz-next-3').addEventListener('click', () => setWizardStep(4));
      document.getElementById('wiz-prev-4').addEventListener('click', () => setWizardStep(3));

      document.getElementById('wiz-skill-search').addEventListener('input', (e) => {
        State.skillSearch = e.target.value;
        renderTechnicalDomains();
      });

      document.getElementById('wiz-reset-btn').addEventListener('click', () => {
        State.selectedLangs.clear();
        State.selectedTech.clear();
        State.selectedSoft.clear();
        State.skillSearch = '';
        document.getElementById('wiz-skill-search').value = '';
        document.getElementById('wiz-cgpa').value = 8.0;
        document.getElementById('wiz-cgpa-val').textContent = '8.0';
        document.getElementById('wiz-sgpa').value = 8.2;
        document.getElementById('wiz-sgpa-val').textContent = '8.2';
        document.getElementById('wiz-location').value = 'Any';
        document.getElementById('wiz-stipend').value = 0;
        document.getElementById('wiz-results-section').classList.add('hidden');
        renderChipGrid('wiz-lang-grid', SEED.programmingLanguages || [], State.selectedLangs, 'lang');
        renderTechnicalDomains();
        renderChipGrid('wiz-soft-grid', SEED.nonTechnicalSkills || [], State.selectedSoft, 'soft');
        setWizardStep(1);
      });

      document.getElementById('wiz-submit-btn').addEventListener('click', runMatcher);
      document.getElementById('filter-eligible-only').addEventListener('change', () => {
        State.matcherPage = 1;
        renderMatcherResults();
      });
      document.getElementById('filter-results-search')?.addEventListener('input', (e) => {
        State.resultsSearch = e.target.value.trim().toLowerCase();
        State.matcherPage = 1;
        renderMatcherResults();
      });
      document.getElementById('open-simulator-btn').addEventListener('click', openWhatIfSimulator);
    }

    document.getElementById('wiz-cgpa-val').textContent = Number(document.getElementById('wiz-cgpa').value).toFixed(1);
    document.getElementById('wiz-sgpa-val').textContent = Number(document.getElementById('wiz-sgpa').value).toFixed(1);
    renderChipGrid('wiz-lang-grid', SEED.programmingLanguages || [], State.selectedLangs, 'lang');
    renderTechnicalDomains();
    renderChipGrid('wiz-soft-grid', SEED.nonTechnicalSkills || [], State.selectedSoft, 'soft');
  }

  function runMatcher() {
    const profile = {
      cgpa: Number(document.getElementById('wiz-cgpa').value),
      sgpa: Number(document.getElementById('wiz-sgpa').value),
      location: document.getElementById('wiz-location').value,
      minStipend: Number(document.getElementById('wiz-stipend').value || 0),
      programming_languages: Array.from(State.selectedLangs),
      technical_skills: Array.from(State.selectedTech),
      non_technical_skills: Array.from(State.selectedSoft),
    };
    State.lastInput = profile;
    State.matcherPage = 1;
    State.lastRecs = scoreCompanies(profile);
    document.getElementById('wiz-results-section').classList.remove('hidden');
    renderMatcherResults();
    document.getElementById('wiz-results-section').scrollIntoView({ behavior: 'smooth' });
  }

  function buildCompanyCardHtml(rec, index) {
    const c = rec.company;
    const apps = getApplications();
    const applied = apps.some((a) => a.company_id === c.id);
    const vtuHref = safeUrl(
      c.apply_url || c.internyet_url || (c.vtu_approved !== false ? 'https://vtu.internyet.in/companies' : c.website)
    );
    const matchedHtml = rec.matched.slice(0, 6).map((s) => `<span class="gap-pill gap-ok"><i class="fas fa-check"></i> ${escapeHtml(s)}</span>`).join('');
    const missingHtml = rec.missing.slice(0, 4).map((s) => `<span class="gap-pill gap-miss"><i class="fas fa-plus"></i> ${escapeHtml(s)}</span>`).join('');

    return `<div class="company-card">
      <div class="company-header">
        <div>
          <div class="company-name">${escapeHtml(c.name)}</div>
          <div style="color: var(--text-secondary); font-size: 0.85rem;">
            <i class="fas fa-map-marker-alt"></i> ${escapeHtml(c.location)} • <i class="fas fa-rupee-sign"></i> ${escapeHtml(c.stipend_range)}
          </div>
        </div>
        <span class="match-ring">${rec.overall_score}%</span>
      </div>
      <p style="color: var(--text-secondary); font-size: 0.88rem; margin: 0.7rem 0;">${escapeHtml(c.description || '')}</p>
      <div style="font-size: 0.82rem; color: var(--text-muted); margin-bottom: 0.65rem;">
        <span style="color: ${rec.eligible ? '#047857' : '#be123c'}; font-weight: 700;">
          ${rec.eligible ? '✓ CGPA Eligible' : `✗ Needs CGPA ≥ ${c.min_cgpa}`}
        </span>
        • Duration: ${escapeHtml(c.duration || '6 Months')}
      </div>
      <div style="margin-bottom: 0.75rem;">${matchedHtml}${missingHtml}</div>
      <div style="display: flex; gap: 0.5rem; flex-wrap: wrap;">
        <button type="button" class="btn btn-sm btn-primary" data-apply-id="${c.id}" data-score="${rec.overall_score}" ${applied ? 'disabled' : ''}>
          <i class="fas ${applied ? 'fa-check' : 'fa-paper-plane'}"></i> ${applied ? 'Applied' : 'Apply & Track'}
        </button>
        ${c.vtu_approved !== false ? `<a href="${vtuHref}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-glass">
          <i class="fas fa-graduation-cap"></i> Apply on VTU Internyet
        </a>` : ''}
        <button type="button" class="btn btn-sm btn-glass" data-radar-idx="${index}">
          <i class="fas fa-chart-area"></i> Score Radar
        </button>
      </div>
    </div>`;
  }

  function attachResultActions(rootEl, recs) {
    rootEl.querySelectorAll('[data-apply-id]').forEach((btn) => {
      btn.addEventListener('click', () => {
        applyToCompany(Number(btn.dataset.applyId), Number(btn.dataset.score));
        btn.disabled = true;
        btn.innerHTML = '<i class="fas fa-check"></i> Applied';
      });
    });
    rootEl.querySelectorAll('[data-radar-idx]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const rec = recs[Number(btn.dataset.radarIdx)];
        if (rec) openScoreRadarModal(rec);
      });
    });
  }

  function renderMatcherResults() {
    const eligibleOnly = document.getElementById('filter-eligible-only').checked;
    const q = State.resultsSearch || '';
    const filtered = State.lastRecs
      .filter((r) => !eligibleOnly || r.eligible)
      .filter((r) => {
        if (!q) return true;
        const c = r.company;
        const hay = [
          c.name,
          c.location,
          c.description,
          ...(c.technical_skills || []),
          ...(c.programming_languages || []),
        ]
          .join(' ')
          .toLowerCase();
        return hay.includes(q);
      });

    const totalItems = filtered.length;
    const perPage = State.matcherPerPage;
    const totalPages = Math.max(1, Math.ceil(totalItems / perPage));
    State.matcherPage = Math.max(1, Math.min(State.matcherPage, totalPages));
    const start = (State.matcherPage - 1) * perPage;
    const pageSlice = filtered.slice(start, start + perPage);

    document.getElementById('wiz-results-meta').textContent = `Showing ${pageSlice.length} of ${totalItems} ranked VTU opportunities`;
    const grid = document.getElementById('wiz-results-grid');
    grid.innerHTML = pageSlice.length
      ? pageSlice.map((r, i) => buildCompanyCardHtml(r, i)).join('')
      : '<div class="glass-card"><p style="color: var(--text-secondary);">No companies matched the selected filters. Adjust location, stipend, or eligibility filter.</p></div>';
    attachResultActions(grid, pageSlice);

    const pagEl = document.getElementById('wiz-results-pagination');
    if (pagEl) {
      pagEl.innerHTML =
        totalPages > 1
          ? `<span style="color: var(--text-secondary); font-size: 0.9rem;">Page <strong>${State.matcherPage}</strong> of <strong>${totalPages}</strong> (${totalItems} matched)</span>
             <div style="display:flex; gap:0.5rem;">
               <button type="button" class="btn btn-sm btn-glass" id="wiz-page-prev" ${State.matcherPage <= 1 ? 'disabled' : ''}>&larr; Prev</button>
               <button type="button" class="btn btn-sm btn-glass" id="wiz-page-next" ${State.matcherPage >= totalPages ? 'disabled' : ''}>Next &rarr;</button>
             </div>`
          : '';
      document.getElementById('wiz-page-prev')?.addEventListener('click', () => {
        if (State.matcherPage > 1) {
          State.matcherPage -= 1;
          renderMatcherResults();
        }
      });
      document.getElementById('wiz-page-next')?.addEventListener('click', () => {
        if (State.matcherPage < totalPages) {
          State.matcherPage += 1;
          renderMatcherResults();
        }
      });
    }
  }

  function applyToCompany(companyId, matchScore) {
    const comp = getCompanies().find((c) => c.id === companyId);
    if (!comp) return;
    const apps = getApplications();
    if (apps.some((a) => a.company_id === companyId)) {
      window.SkillZenUI.toast('Already applied to this company', 'info');
      return;
    }
    const stu = getActiveStudent();
    apps.unshift({
      id: Date.now(),
      student_id: stu ? stu.user_id : 'demo_rahul',
      student_name: stu ? stu.full_name : 'Student',
      company_id: comp.id,
      company_name: comp.name,
      location: comp.location,
      stipend_range: comp.stipend_range,
      status: 'applied',
      match_score: matchScore,
      notes: '',
      applied_at: new Date().toISOString(),
    });
    writeStorage(STORAGE_KEYS.applications, apps);
    window.SkillZenUI.toast(`Applied to ${comp.name}! Track it in Applications.`, 'success');
  }

  function openModal(html) {
    const root = document.getElementById('portal-modal-root');
    root.innerHTML = `<div class="glass-card portal-modal-card">${html}</div>`;
    root.classList.remove('hidden');
    root.onclick = (e) => {
      if (e.target === root) closeModal();
    };
    root.querySelectorAll('[data-close-modal]').forEach((b) => b.addEventListener('click', closeModal));
  }

  function closeModal() {
    document.getElementById('portal-modal-root').classList.add('hidden');
  }

  function openScoreRadarModal(rec) {
    openModal(`
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
        <h3>${escapeHtml(rec.company.name)} • Compatibility Breakdown</h3>
        <button type="button" class="btn btn-sm btn-glass" data-close-modal><i class="fas fa-times"></i></button>
      </div>
      <div style="height:290px; position:relative;"><canvas id="modal-radar-canvas"></canvas></div>
    `);
    window.chartManager.createRadarChart('modal-radar-canvas', {
      labels: ['Technical', 'Semantic AI', 'Languages', 'Soft Skills', 'Academic'],
      datasets: [
        {
          label: `${rec.company.name} (${rec.overall_score}%)`,
          data: [rec.scores.technical, rec.scores.semantic, rec.scores.languages, rec.scores.soft, rec.scores.academic],
          backgroundColor: 'rgba(167, 139, 250, 0.28)',
          borderColor: '#a78bfa',
          pointBackgroundColor: '#e28fa0',
        },
      ],
    });
  }

  function openWhatIfSimulator() {
    const base = State.lastInput || {
      cgpa: 8.0,
      sgpa: 8.2,
      location: 'Any',
      minStipend: 0,
      programming_languages: Array.from(State.selectedLangs),
      technical_skills: Array.from(State.selectedTech),
      non_technical_skills: Array.from(State.selectedSoft),
    };
    const topSuggested = ['Generative AI', 'Cybersecurity', 'Data Engineering', 'Cloud Computing', 'UI/UX Design', 'Kubernetes'];
    openModal(`
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.85rem;">
        <h3><i class="fas fa-flask"></i> What-If Skill Simulator</h3>
        <button type="button" class="btn btn-sm btn-glass" data-close-modal><i class="fas fa-times"></i></button>
      </div>
      <p style="color:var(--text-secondary); font-size:0.9rem; margin-bottom:0.9rem;">Toggle high-demand skills below to see how your top match scores change:</p>
      <div style="display:flex; flex-wrap:wrap; gap:0.5rem; margin-bottom:1rem;" id="sim-skills-box">
        ${topSuggested.map((s) => `<button type="button" class="domain-tab" data-sim-skill="${escapeHtml(s)}">+ ${escapeHtml(s)}</button>`).join('')}
      </div>
      <div id="sim-preview-list" style="display:flex; flex-direction:column; gap:0.65rem;"></div>
    `);

    const added = new Set();
    const renderSim = () => {
      const simProfile = Object.assign({}, base, {
        technical_skills: Array.from(new Set([...(base.technical_skills || []), ...added])),
      });
      const baseTop = scoreCompanies(base).slice(0, 4);
      const baseMap = {};
      baseTop.forEach((b) => (baseMap[b.company.id] = b.overall_score));
      const newTop = scoreCompanies(simProfile).slice(0, 4);
      document.getElementById('sim-preview-list').innerHTML = newTop
        .map((r) => {
          const prev = baseMap[r.company.id] ?? r.overall_score;
          const delta = Math.round((r.overall_score - prev) * 10) / 10;
          return `<div class="glass-card-sm" style="display:flex; justify-content:space-between; align-items:center;">
            <strong>${escapeHtml(r.company.name)}</strong>
            <span><strong>${r.overall_score}%</strong> ${delta > 0 ? `<span style="color:#047857;">(+${delta}%)</span>` : ''}</span>
          </div>`;
        })
        .join('');
    };

    document.querySelectorAll('[data-sim-skill]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const sk = btn.dataset.simSkill;
        if (added.has(sk)) added.delete(sk);
        else added.add(sk);
        btn.classList.toggle('active', added.has(sk));
        renderSim();
      });
    });
    renderSim();
  }

  function calcCompleteness(stu) {
    if (!stu) return 0;
    const checks = [
      stu.full_name,
      stu.email,
      stu.usn,
      stu.branch,
      stu.college,
      stu.semester,
      stu.cgpa,
      stu.sgpa,
      (stu.programming_languages || []).length,
      (stu.technical_skills || []).length,
      (stu.non_technical_skills || []).length,
      stu.github_url,
      stu.linkedin_url,
    ];
    const done = checks.filter(Boolean).length;
    return Math.round((done / checks.length) * 100);
  }

  function renderStudentDashboard() {
    const stu = getActiveStudent();
    const apps = getApplications();
    const progress = readStorage(STORAGE_KEYS.progress, {});
    const paths = SEED.learningPaths || [];
    const compPct = calcCompleteness(stu);
    const recs = scoreCompanies(stu || {});

    document.getElementById('sd-subtitle').textContent = stu
      ? `Welcome back, ${stu.full_name} (${stu.usn || stu.branch || 'VTU'})`
      : 'Your personalized matches and career roadmap';

    document.getElementById('sd-kpis').innerHTML = `
      <div class="stat-card"><div class="stat-value">${compPct}%</div><div class="stat-label">Profile Completeness</div></div>
      <div class="stat-card"><div class="stat-value">${apps.length}</div><div class="stat-label">Applications Sent</div></div>
      <div class="stat-card"><div class="stat-value">${recs.filter((r) => r.eligible).length}</div><div class="stat-label">Eligible Companies</div></div>
      <div class="stat-card"><div class="stat-value">${Object.keys(progress).length}</div><div class="stat-label">Active Roadmaps</div></div>
    `;

    const statusCounts = { applied: 0, viewed: 0, shortlisted: 0, interview: 0, accepted: 0, rejected: 0 };
    apps.forEach((a) => {
      statusCounts[a.status] = (statusCounts[a.status] || 0) + 1;
    });
    window.chartManager.createDoughnutChart('sd-pipeline-chart', {
      labels: ['Applied', 'Viewed', 'Shortlisted', 'Interview', 'Accepted', 'Rejected'],
      datasets: [
        {
          data: Object.values(statusCounts),
          backgroundColor: ['#667eea', '#38bdf8', '#a78bfa', '#fbbf24', '#10b981', '#f43f5e'],
          borderWidth: 0,
        },
      ],
    });

    document.getElementById('sd-roadmaps-list').innerHTML = paths
      .slice(0, 4)
      .map((p) => {
        const done = (progress[p.id] || []).length;
        const total = (p.learning_steps || []).length || 1;
        const pct = Math.round((done / total) * 100);
        return `<div class="glass-card-sm">
          <div style="display:flex; justify-content:space-between; font-weight:600; margin-bottom:0.35rem;">
            <span>${escapeHtml(p.skill_name)}</span>
            <span style="color:var(--accent-color);">${pct}%</span>
          </div>
          <div style="height:6px; background:rgba(79,70,229,0.14); border-radius:99px; overflow:hidden;">
            <div style="width:${pct}%; height:100%; background:var(--gradient-primary);"></div>
          </div>
        </div>`;
      })
      .join('');

    const topEl = document.getElementById('sd-top-matches');
    const topRecs = recs.slice(0, 4);
    topEl.innerHTML = topRecs.map((r, i) => buildCompanyCardHtml(r, i)).join('');
    attachResultActions(topEl, topRecs);
  }

  function renderPlatformAnalytics() {
    const companies = getCompanies();
    const trends = SEED.skillTrends || [];
    const apps = getApplications();

    document.getElementById('analytics-kpis').innerHTML = `
      <div class="stat-card"><div class="stat-value">${companies.length}</div><div class="stat-label">Active Companies</div></div>
      <div class="stat-card"><div class="stat-value">${trends.length}</div><div class="stat-label">Tracked Skills</div></div>
      <div class="stat-card"><div class="stat-value">${(SEED.learningPaths || []).length}</div><div class="stat-label">Learning Roadmaps</div></div>
      <div class="stat-card"><div class="stat-value">${apps.length}</div><div class="stat-label">Tracked Applications</div></div>
    `;

    const top8 = trends.slice(0, 8);
    window.chartManager.createBarChart('analytics-demand-chart', {
      labels: top8.map((t) => t.name),
      datasets: [
        { label: 'Company Demand', data: top8.map((t) => t.demand || t.demand_count || 0), backgroundColor: '#667eea' },
        { label: 'Student Supply', data: top8.map((t) => t.students || t.student_count || 0), backgroundColor: '#e28fa0' },
      ],
    });

    const catMap = {};
    trends.forEach((t) => {
      const cat = t.category || 'Technical';
      catMap[cat] = (catMap[cat] || 0) + (t.demand || t.demand_count || 1);
    });
    window.chartManager.createDoughnutChart('analytics-category-chart', {
      labels: Object.keys(catMap),
      datasets: [
        {
          data: Object.values(catMap),
          backgroundColor: ['#667eea', '#e28fa0', '#38bdf8', '#10b981', '#fbbf24', '#a78bfa'],
          borderWidth: 0,
        },
      ],
    });
  }

  let trendsInit = false;
  function renderSkillTrends() {
    const trends = SEED.skillTrends || [];
    const catSelect = document.getElementById('trends-category');
    if (!trendsInit) {
      trendsInit = true;
      const cats = Array.from(new Set(trends.map((t) => t.category || 'Technical')));
      catSelect.innerHTML = '<option value="all">All Categories</option>' + cats.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join('');
      document.getElementById('trends-search').addEventListener('input', renderSkillTrends);
      catSelect.addEventListener('change', renderSkillTrends);
    }

    const q = document.getElementById('trends-search').value.trim().toLowerCase();
    const cat = catSelect.value;
    const filtered = trends.filter(
      (t) => (cat === 'all' || (t.category || 'Technical') === cat) && (!q || String(t.name).toLowerCase().includes(q))
    );

    document.getElementById('trends-grid').innerHTML = filtered
      .map(
        (t) => `<div class="glass-card">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.45rem;">
            <strong style="font-size:1.05rem;">${escapeHtml(t.name)}</strong>
            <span class="skill-badge">${escapeHtml(t.status || t.trend || 'Rising')}</span>
          </div>
          <p style="color:var(--text-secondary); font-size:0.86rem; margin-bottom:0.7rem;">${escapeHtml(t.category || 'Technical')} • ${escapeHtml(t.difficulty || 'Intermediate')}</p>
          <div style="display:flex; justify-content:space-between; font-size:0.85rem; color:var(--text-muted);">
            <span>Demand: <strong style="color:var(--accent-color);">${t.demand || t.demand_count || 0}</strong></span>
            <span>Growth: <strong style="color:#047857;">+${t.growth || t.growth_rate || 18}%</strong></span>
          </div>
        </div>`
      )
      .join('');
  }

  let pathsInit = false;
  function renderLearningPaths() {
    if (!pathsInit) {
      pathsInit = true;
      document.getElementById('paths-difficulty').addEventListener('change', renderLearningPaths);
    }
    const diff = document.getElementById('paths-difficulty').value;
    const progress = readStorage(STORAGE_KEYS.progress, {});
    const paths = (SEED.learningPaths || []).filter((p) => diff === 'all' || p.difficulty === diff);

    document.getElementById('paths-grid').innerHTML = paths
      .map((p) => {
        const doneSteps = new Set(progress[p.id] || []);
        const steps = p.learning_steps || [];
        const pct = steps.length ? Math.round((doneSteps.size / steps.length) * 100) : 0;
        return `<div class="glass-card">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.45rem;">
            <h3>${escapeHtml(p.skill_name)}</h3>
            <span class="match-ring" style="font-size:0.85rem;">${pct}%</span>
          </div>
          <p style="color:var(--text-secondary); font-size:0.86rem; margin-bottom:0.75rem;">
            ${escapeHtml(p.difficulty)} • ${escapeHtml(p.estimated_time || '4-6 weeks')}
          </p>
          <div style="display:flex; flex-direction:column; gap:0.4rem;">
            ${steps
              .map(
                (step, i) => `<label style="display:flex; align-items:center; gap:0.5rem; font-size:0.87rem; cursor:pointer;">
                  <input type="checkbox" data-path-id="${p.id}" data-step-idx="${i}" ${doneSteps.has(i) ? 'checked' : ''}>
                  <span>${escapeHtml(typeof step === 'string' ? step : step.title || step.name || `Step ${i + 1}`)}</span>
                </label>`
              )
              .join('')}
          </div>
        </div>`;
      })
      .join('');

    document.querySelectorAll('#paths-grid input[type="checkbox"]').forEach((cb) => {
      cb.addEventListener('change', () => {
        const pid = Number(cb.dataset.pathId);
        const sidx = Number(cb.dataset.stepIdx);
        const map = readStorage(STORAGE_KEYS.progress, {});
        const arr = new Set(map[pid] || []);
        if (cb.checked) arr.add(sidx);
        else arr.delete(sidx);
        map[pid] = Array.from(arr);
        writeStorage(STORAGE_KEYS.progress, map);
        renderLearningPaths();
      });
    });
  }

  let appsInit = false;
  function renderApplications() {
    if (!appsInit) {
      appsInit = true;
      document.getElementById('apps-status-filter').addEventListener('change', renderApplications);
    }
    const filter = document.getElementById('apps-status-filter').value;
    const apps = getApplications().filter((a) => filter === 'all' || a.status === filter);
    const list = document.getElementById('applications-list');

    if (!apps.length) {
      list.innerHTML = `<div class="glass-card" style="text-align:center;">
        <p style="color:var(--text-secondary); margin-bottom:1rem;">No applications match this view yet.</p>
        <a href="#student" class="btn btn-primary" data-route="student">Find Internships</a>
      </div>`;
      return;
    }

    list.innerHTML = apps
      .map(
        (a) => `<div class="glass-card">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.75rem; margin-bottom:0.75rem;">
            <div>
              <h3>${escapeHtml(a.company_name)}</h3>
              <p style="color:var(--text-secondary); font-size:0.86rem;">${escapeHtml(a.location || '')} • Stipend: ${escapeHtml(a.stipend_range || '')} • Match: ${a.match_score}%</p>
            </div>
            <span class="skill-badge" style="text-transform:capitalize;">${escapeHtml(a.status)}</span>
          </div>
          <div style="display:flex; gap:0.65rem; flex-wrap:wrap; align-items:center;">
            <input type="text" class="form-input" data-notes-id="${a.id}" value="${escapeHtml(a.notes || '')}" placeholder="Add interview or preparation notes..." style="flex:1; min-width:220px;">
            <button type="button" class="btn btn-sm btn-glass" data-save-notes="${a.id}">Save Note</button>
            <button type="button" class="btn btn-sm btn-danger" data-withdraw="${a.id}">Withdraw</button>
          </div>
        </div>`
      )
      .join('');

    list.querySelectorAll('[data-save-notes]').forEach((b) => {
      b.addEventListener('click', () => {
        const id = Number(b.dataset.saveNotes);
        const noteVal = list.querySelector(`[data-notes-id="${id}"]`).value;
        const all = getApplications().map((a) => (a.id === id ? Object.assign({}, a, { notes: noteVal }) : a));
        writeStorage(STORAGE_KEYS.applications, all);
        window.SkillZenUI.toast('Application note saved', 'success');
      });
    });

    list.querySelectorAll('[data-withdraw]').forEach((b) => {
      b.addEventListener('click', () => {
        const id = Number(b.dataset.withdraw);
        writeStorage(STORAGE_KEYS.applications, getApplications().filter((a) => a.id !== id));
        renderApplications();
        window.SkillZenUI.toast('Application withdrawn', 'info');
      });
    });
  }

  let profileInit = false;
  function renderProfile() {
    const stu = getActiveStudent();
    if (!stu) return;
    document.getElementById('prof-name').value = stu.full_name || '';
    document.getElementById('prof-usn').value = stu.usn || '';
    document.getElementById('prof-email').value = stu.email || '';
    document.getElementById('prof-branch').value = stu.branch || '';
    document.getElementById('prof-college').value = stu.college || '';
    document.getElementById('prof-semester').value = stu.semester || 6;
    document.getElementById('prof-cgpa').value = stu.cgpa || 8.0;
    document.getElementById('prof-sgpa').value = stu.sgpa || 8.0;
    document.getElementById('prof-github').value = stu.github_url || '';
    document.getElementById('prof-linkedin').value = stu.linkedin_url || '';
    document.getElementById('prof-langs').value = (stu.programming_languages || []).join(', ');
    document.getElementById('prof-tech').value = (stu.technical_skills || []).join(', ');
    document.getElementById('prof-soft').value = (stu.non_technical_skills || []).join(', ');
    document.getElementById('profile-completeness-pct').textContent = `${calcCompleteness(stu)}%`;

    if (!profileInit) {
      profileInit = true;
      document.getElementById('portal-profile-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const splitCsv = (id) =>
          document
            .getElementById(id)
            .value.split(',')
            .map((s) => s.trim())
            .filter(Boolean);
        const students = getStudents();
        const cur = getActiveStudent();
        const updated = Object.assign({}, cur, {
          full_name: document.getElementById('prof-name').value.trim(),
          usn: document.getElementById('prof-usn').value.trim().toUpperCase(),
          email: document.getElementById('prof-email').value.trim().toLowerCase(),
          branch: document.getElementById('prof-branch').value.trim(),
          college: document.getElementById('prof-college').value.trim(),
          semester: Number(document.getElementById('prof-semester').value || 6),
          cgpa: Number(document.getElementById('prof-cgpa').value || 8.0),
          sgpa: Number(document.getElementById('prof-sgpa').value || 8.0),
          github_url: document.getElementById('prof-github').value.trim(),
          linkedin_url: document.getElementById('prof-linkedin').value.trim(),
          programming_languages: splitCsv('prof-langs'),
          technical_skills: splitCsv('prof-tech'),
          non_technical_skills: splitCsv('prof-soft'),
        });
        const nextList = students.map((s) => (s.user_id === cur.user_id ? updated : s));
        writeStorage(STORAGE_KEYS.students, nextList);
        document.getElementById('profile-completeness-pct').textContent = `${calcCompleteness(updated)}%`;
        updateNavbarAuth();
        window.SkillZenUI.toast('Profile saved cleanly!', 'success');
      });
    }
  }

  function parseCsvText(csvText) {
    const rows = [];
    let row = [];
    let cell = '';
    let inQuotes = false;
    for (let i = 0; i < csvText.length; i++) {
      const ch = csvText[i];
      if (inQuotes) {
        if (ch === '"' && csvText[i + 1] === '"') {
          cell += '"';
          i++;
        } else if (ch === '"') {
          inQuotes = false;
        } else {
          cell += ch;
        }
      } else if (ch === '"') {
        inQuotes = true;
      } else if (ch === ',') {
        row.push(cell.trim());
        cell = '';
      } else if (ch === '\n' || ch === '\r') {
        if (ch === '\r' && csvText[i + 1] === '\n') i++;
        row.push(cell.trim());
        if (row.some(Boolean)) rows.push(row);
        row = [];
        cell = '';
      } else {
        cell += ch;
      }
    }
    row.push(cell.trim());
    if (row.some(Boolean)) rows.push(row);
    if (rows.length < 2) return [];
    const headers = rows[0].map((h) => h.replace(/^\uFEFF/, '').trim().toLowerCase());
    return rows.slice(1).map((vals) => {
      const obj = {};
      headers.forEach((h, idx) => {
        obj[h] = vals[idx] ?? '';
      });
      return obj;
    });
  }

  function inferStaticDomainSkills(domainText) {
    const t = String(domainText || '').toLowerCase();
    if (/ai|ml|data|genai|nlp/.test(t)) return [['Machine Learning', 'Generative AI', 'Data Analysis', 'SQL'], ['Python', 'SQL']];
    if (/embedded|vlsi|iot|ece|pcb|fpga/.test(t)) return [['Embedded Systems', 'IoT', 'VLSI Design', 'PCB Design'], ['Embedded C', 'C', 'Verilog']];
    if (/mech|cad|solidworks|ansys|ev|robot/.test(t)) return [['AutoCAD', 'SolidWorks', 'CAD/Design Tools', 'EV Technology'], ['MATLAB', 'Python']];
    if (/civil|bim|staad|revit/.test(t)) return [['AutoCAD', 'STAAD.Pro', 'Revit & BIM', 'Safety Compliance'], ['MATLAB', 'Python']];
    if (/cloud|devops|kubernetes|aws/.test(t)) return [['Cloud Computing', 'AWS', 'Docker', 'Kubernetes', 'CI/CD'], ['Python', 'Shell Script']];
    if (/cyber|security|infosec/.test(t)) return [['Cybersecurity', 'Network & System Defense', 'Ethical Hacking'], ['Python', 'Shell Script']];
    if (/finance|mba|erp|business|hr/.test(t)) return [['Financial Modeling', 'Business Analytics', 'Microsoft Excel'], ['SQL', 'VBA']];
    return [['Web Development', 'React', 'REST API', 'SQL'], ['JavaScript', 'Python', 'Java']];
  }

  function downloadStaticCsvTemplate() {
    const csv =
      'Name,Domain,Location,Description,Min CGPA,Min SGPA,Duration,Stipend,Technical Skills,Programming Languages,Non-Technical Skills,Website,Internyet URL,Active,VTU Approved\n' +
      'Sample VTU AI Tech Pvt Ltd,AI & Data Science,"Bangalore, Karnataka","GenAI and Python internships",7.0,7.0,6 months,"25,000 - 35,000","Generative AI, RAG & Vector DBs, FastAPI","Python, SQL","Communication, Problem Solving",https://example-vtu-partner.in,https://vtu.internyet.in/companies,True,True\n';
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'vtu_companies_template.csv';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  let adminInit = false;
  function renderAdminConsole() {
    if (getSession().role !== 'admin') return;
    if (!adminInit) {
      adminInit = true;
      document.getElementById('admin-add-company-btn').addEventListener('click', () => openAdminCompanyModal(null));
      document.getElementById('admin-csv-template-btn')?.addEventListener('click', downloadStaticCsvTemplate);
      document.getElementById('admin-import-csv-btn')?.addEventListener('click', () => {
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = '.csv';
        input.onchange = (e) => {
          const file = e.target.files[0];
          if (!file) return;
          const reader = new FileReader();
          reader.onload = () => {
            const parsed = parseCsvText(String(reader.result || ''));
            const existing = getCompanies();
            const byName = new Map(existing.map((c) => [String(c.name || '').toLowerCase(), c]));
            let added = 0;
            let updated = 0;
            parsed.forEach((row, idx) => {
              const name = row['name'] || row['company name'] || row['company'] || '';
              if (!name) return;
              const splitList = (raw) => String(raw || '').split(',').map((s) => s.trim()).filter(Boolean);
              const dom = row['domain'] || row['category'] || row['description'] || '';
              let tech = splitList(row['technical skills'] || row['skills']);
              let langs = splitList(row['programming languages'] || row['languages']);
              if (!tech.length) {
                const inf = inferStaticDomainSkills(dom);
                tech = inf[0];
                if (!langs.length) langs = inf[1];
              }
              const soft = splitList(row['non-technical skills'] || row['soft skills']);
              const record = {
                name,
                location: row['location'] || row['city'] || 'Karnataka',
                description: row['description'] || (dom ? `${dom} internship opportunity` : ''),
                min_cgpa: Number(row['min cgpa'] || row['cgpa'] || 6.0) || 6.0,
                min_sgpa: Number(row['min sgpa'] || row['sgpa'] || 6.0) || 6.0,
                duration: row['duration'] || '6 months',
                stipend_range: row['stipend'] || row['stipend range'] || 'Negotiable',
                website: row['website'] || row['url'] || '',
                internyet_url: row['internyet url'] || row['vtu url'] || row['apply url'] || 'https://vtu.internyet.in/companies',
                technical_skills: tech,
                programming_languages: langs,
                non_technical_skills: soft.length ? soft : ['Communication', 'Teamwork'],
                is_active: String(row['active'] || 'true').toLowerCase() !== 'false',
                vtu_approved: String(row['vtu approved'] || 'true').toLowerCase() !== 'false',
              };
              const match = byName.get(name.toLowerCase());
              if (match) {
                Object.assign(match, record);
                updated++;
              } else {
                const nextObj = Object.assign({ id: Date.now() + idx }, record);
                existing.push(nextObj);
                byName.set(name.toLowerCase(), nextObj);
                added++;
              }
            });
            writeStorage(STORAGE_KEYS.companies, existing);
            State.adminPage = 1;
            renderAdminConsole();
            window.SkillZenUI.toast(`Imported ${added} new, updated ${updated} VTU companies!`, 'success');
          };
          reader.readAsText(file);
        };
        input.click();
      });
      document.getElementById('admin-company-search')?.addEventListener('input', (e) => {
        State.adminSearch = e.target.value.trim().toLowerCase();
        State.adminPage = 1;
        renderAdminConsole();
      });
    }

    const allCompanies = getCompanies();
    const filtered = allCompanies.filter((c) => {
      if (!State.adminSearch) return true;
      return `${c.name} ${c.location} ${(c.technical_skills || []).join(' ')}`.toLowerCase().includes(State.adminSearch);
    });
    const totalPages = Math.max(1, Math.ceil(filtered.length / State.adminPerPage));
    State.adminPage = Math.max(1, Math.min(State.adminPage, totalPages));
    const start = (State.adminPage - 1) * State.adminPerPage;
    const companies = filtered.slice(start, start + State.adminPerPage);

    document.getElementById('admin-companies-tbody').innerHTML = companies
      .map(
        (c) => `<tr>
          <td><strong>${escapeHtml(c.name)}</strong></td>
          <td>${escapeHtml(c.location)}</td>
          <td>${c.min_cgpa}</td>
          <td>${escapeHtml(c.stipend_range)}</td>
          <td>${escapeHtml((c.technical_skills || []).slice(0, 4).join(', '))}</td>
          <td>
            <a href="${safeUrl(c.apply_url || c.internyet_url || 'https://vtu.internyet.in/companies')}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-glass" title="Open VTU Internyet"><i class="fas fa-graduation-cap"></i></a>
            <button type="button" class="btn btn-sm btn-glass" data-edit-comp="${c.id}"><i class="fas fa-edit"></i></button>
            <button type="button" class="btn btn-sm btn-danger" data-del-comp="${c.id}"><i class="fas fa-trash"></i></button>
          </td>
        </tr>`
      )
      .join('');

    const pagBox = document.getElementById('admin-companies-pagination');
    if (pagBox) {
      pagBox.innerHTML = `<span style="color: var(--text-secondary); font-size: 0.85rem;">Showing ${companies.length} of ${filtered.length} companies (Page ${State.adminPage}/${totalPages})</span>
        ${totalPages > 1 ? `<div style="display:flex; gap:0.5rem;">
          <button type="button" class="btn btn-sm btn-glass" id="admin-static-prev" ${State.adminPage <= 1 ? 'disabled' : ''}>Prev</button>
          <button type="button" class="btn btn-sm btn-glass" id="admin-static-next" ${State.adminPage >= totalPages ? 'disabled' : ''}>Next</button>
        </div>` : ''}`;
      document.getElementById('admin-static-prev')?.addEventListener('click', () => {
        if (State.adminPage > 1) {
          State.adminPage -= 1;
          renderAdminConsole();
        }
      });
      document.getElementById('admin-static-next')?.addEventListener('click', () => {
        if (State.adminPage < totalPages) {
          State.adminPage += 1;
          renderAdminConsole();
        }
      });
    }

    document.querySelectorAll('[data-edit-comp]').forEach((b) => {
      b.addEventListener('click', () => {
        const comp = getCompanies().find((x) => x.id === Number(b.dataset.editComp));
        if (comp) openAdminCompanyModal(comp);
      });
    });

    document.querySelectorAll('[data-del-comp]').forEach((b) => {
      b.addEventListener('click', () => {
        const id = Number(b.dataset.delComp);
        writeStorage(STORAGE_KEYS.companies, getCompanies().filter((c) => c.id !== id));
        renderAdminConsole();
        window.SkillZenUI.toast('Company removed', 'info');
      });
    });

    const apps = getApplications();
    document.getElementById('admin-apps-tbody').innerHTML = apps.length
      ? apps
          .map(
            (a) => `<tr>
              <td>${escapeHtml(a.student_name || a.student_id)}</td>
              <td>${escapeHtml(a.company_name)}</td>
              <td>${a.match_score}%</td>
              <td><span class="skill-badge">${escapeHtml(a.status)}</span></td>
              <td>
                <select class="form-input" data-app-status="${a.id}" style="padding:0.35rem 0.6rem; min-width:130px;">
                  ${['applied', 'viewed', 'shortlisted', 'interview', 'accepted', 'rejected']
                    .map((st) => `<option value="${st}" ${a.status === st ? 'selected' : ''}>${st}</option>`)
                    .join('')}
                </select>
              </td>
            </tr>`
          )
          .join('')
      : '<tr><td colspan="5" style="color:var(--text-muted);">No applications submitted yet.</td></tr>';

    document.querySelectorAll('[data-app-status]').forEach((sel) => {
      sel.addEventListener('change', () => {
        const id = Number(sel.dataset.appStatus);
        const updated = getApplications().map((a) => (a.id === id ? Object.assign({}, a, { status: sel.value }) : a));
        writeStorage(STORAGE_KEYS.applications, updated);
        renderAdminConsole();
        window.SkillZenUI.toast(`Application marked as ${sel.value}`, 'success');
      });
    });
  }

  function openAdminCompanyModal(existing) {
    const isEdit = Boolean(existing);
    openModal(`
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1rem;">
        <h3>${isEdit ? 'Edit Company' : 'Add Partner Company'}</h3>
        <button type="button" class="btn btn-sm btn-glass" data-close-modal><i class="fas fa-times"></i></button>
      </div>
      <form id="admin-company-form">
        <div class="form-group"><label class="form-label">Company Name *</label><input id="ac-name" class="form-input" value="${escapeHtml(existing?.name || '')}" required></div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.75rem;">
          <div class="form-group"><label class="form-label">Location *</label><input id="ac-loc" class="form-input" value="${escapeHtml(existing?.location || 'Bangalore, Karnataka')}" required></div>
          <div class="form-group"><label class="form-label">Min CGPA *</label><input id="ac-cgpa" type="number" step="0.1" min="0" max="10" class="form-input" value="${existing?.min_cgpa ?? 7.0}" required></div>
        </div>
        <div class="form-group"><label class="form-label">Stipend Range</label><input id="ac-stipend" class="form-input" value="${escapeHtml(existing?.stipend_range || '25,000 - 35,000')}"></div>
        <div class="form-group"><label class="form-label">VTU Internyet URL</label><input id="ac-internyet" type="url" class="form-input" value="${escapeHtml(existing?.internyet_url || '')}" placeholder="https://vtu.internyet.in/companies"></div>
        <div class="form-group"><label class="form-label">Technical Skills (comma-separated)</label><input id="ac-tech" class="form-input" value="${escapeHtml((existing?.technical_skills || []).join(', '))}"></div>
        <div class="form-group"><label class="form-label">Programming Languages (comma-separated)</label><input id="ac-langs" class="form-input" value="${escapeHtml((existing?.programming_languages || []).join(', '))}"></div>
        <div class="form-group"><label class="form-label">Description</label><textarea id="ac-desc" class="form-input" rows="2">${escapeHtml(existing?.description || '')}</textarea></div>
        <button type="submit" class="btn btn-primary" style="width:100%;">${isEdit ? 'Save Changes' : 'Add Company'}</button>
      </form>
    `);

    document.getElementById('admin-company-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const splitCsv = (id) =>
        document
          .getElementById(id)
          .value.split(',')
          .map((s) => s.trim())
          .filter(Boolean);
      const list = getCompanies();
      if (isEdit) {
        const next = list.map((c) =>
          c.id === existing.id
            ? Object.assign({}, c, {
                name: document.getElementById('ac-name').value.trim(),
                location: document.getElementById('ac-loc').value.trim(),
                min_cgpa: Number(document.getElementById('ac-cgpa').value),
                stipend_range: document.getElementById('ac-stipend').value.trim(),
                internyet_url: document.getElementById('ac-internyet').value.trim(),
                technical_skills: splitCsv('ac-tech'),
                programming_languages: splitCsv('ac-langs'),
                description: document.getElementById('ac-desc').value.trim(),
              })
            : c
        );
        writeStorage(STORAGE_KEYS.companies, next);
      } else {
        list.push({
          id: Date.now(),
          name: document.getElementById('ac-name').value.trim(),
          location: document.getElementById('ac-loc').value.trim(),
          min_cgpa: Number(document.getElementById('ac-cgpa').value),
          min_sgpa: 6.5,
          stipend_range: document.getElementById('ac-stipend').value.trim(),
          internyet_url: document.getElementById('ac-internyet').value.trim() || 'https://vtu.internyet.in/companies',
          duration: '6 Months',
          vtu_approved: true,
          technical_skills: splitCsv('ac-tech'),
          programming_languages: splitCsv('ac-langs'),
          non_technical_skills: ['Problem Solving', 'Teamwork'],
          description: document.getElementById('ac-desc').value.trim(),
          is_active: true,
        });
        writeStorage(STORAGE_KEYS.companies, list);
      }
      closeModal();
      renderAdminConsole();
      window.SkillZenUI.toast(isEdit ? 'Company updated' : 'Company added!', 'success');
    });
  }

  function setupAuthForms() {
    const loginForm = document.getElementById('portal-login-form');
    const regForm = document.getElementById('portal-register-form');

    document.querySelectorAll('.auth-tab').forEach((tab) => {
      tab.addEventListener('click', () => {
        document.querySelectorAll('.auth-tab').forEach((t) => t.classList.remove('active'));
        tab.classList.add('active');
        const mode = tab.dataset.authTab;
        loginForm.classList.toggle('hidden', mode !== 'login');
        regForm.classList.toggle('hidden', mode !== 'register');
      });
    });

    loginForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const ident = document.getElementById('login-identifier').value.trim();
      const pass = document.getElementById('login-password').value;

      if (ident.toLowerCase() === ADMIN_EMAIL) {
        if (sha256Hex(pass) === ADMIN_DIGEST) {
          setSession({ role: 'admin', userId: 'admin' });
          window.SkillZenUI.toast('Admin sign-in successful!', 'success');
          window.location.hash = '#admin';
          return;
        }
        window.SkillZenUI.toast('Invalid admin credentials', 'error');
        return;
      }

      const students = getStudents();
      const match = students.find(
        (s) =>
          (s.email && s.email.toLowerCase() === ident.toLowerCase()) ||
          (s.usn && s.usn.toUpperCase() === ident.toUpperCase())
      );
      if (match && match.passHash === sha256Hex(pass)) {
        setSession({ role: 'student', userId: match.user_id });
        window.SkillZenUI.toast(`Welcome back, ${match.full_name}!`, 'success');
        window.location.hash = '#student-dashboard';
        return;
      }
      window.SkillZenUI.toast('Invalid credentials or password', 'error');
    });

    document.getElementById('demo-student-btn').addEventListener('click', () => {
      const demo = getStudents()[0];
      setSession({ role: 'student', userId: demo.user_id });
      window.SkillZenUI.toast('Signed in as Rahul Sharma', 'success');
      window.location.hash = '#student-dashboard';
    });

    regForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const students = getStudents();
      const email = document.getElementById('reg-email').value.trim().toLowerCase();
      if (students.some((s) => s.email === email) || email === ADMIN_EMAIL) {
        window.SkillZenUI.toast('An account with this email already exists', 'error');
        return;
      }
      const userId = `stu_${Date.now()}`;
      students.push({
        user_id: userId,
        full_name: document.getElementById('reg-name').value.trim(),
        usn: document.getElementById('reg-usn').value.trim().toUpperCase(),
        email,
        branch: document.getElementById('reg-branch').value.trim(),
        semester: Number(document.getElementById('reg-semester').value || 6),
        college: document.getElementById('reg-college').value.trim(),
        cgpa: Number(document.getElementById('reg-cgpa').value || 8.0),
        sgpa: Number(document.getElementById('reg-cgpa').value || 8.0),
        programming_languages: ['Python'],
        technical_skills: ['Machine Learning', 'SQL'],
        non_technical_skills: ['Problem Solving'],
        passHash: sha256Hex(document.getElementById('reg-password').value),
      });
      writeStorage(STORAGE_KEYS.students, students);
      setSession({ role: 'student', userId });
      window.SkillZenUI.toast('Student account created!', 'success');
      window.location.hash = '#student-dashboard';
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    ensureInitialStore();
    window.chartManager = new ChartManager();
    updateNavbarAuth();
    setupAuthForms();

    const navbar = document.getElementById('main-navbar');
    window.addEventListener('scroll', () => navbar?.classList.toggle('scrolled', window.scrollY > 20));
    document.getElementById('nav-toggle')?.addEventListener('click', () => {
      document.getElementById('nav-menu')?.classList.toggle('active');
    });
    document.getElementById('nav-logout-btn')?.addEventListener('click', () => {
      setSession({ role: 'guest', userId: null });
      window.SkillZenUI.toast('Signed out successfully', 'info');
      window.location.hash = '#home';
    });

    window.addEventListener('hashchange', () => navigateTo(window.location.hash));
    navigateTo(window.location.hash || '#home');
  });
})();
