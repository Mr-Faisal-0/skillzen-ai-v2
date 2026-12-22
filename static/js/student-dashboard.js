/**
 * SkillZen AI v2.0 - Personalized Student Dashboard Controller
 */

class StudentDashboardController {
  constructor() {
    this.bundle = null;
    this.recsById = {};
    this.appliedIds = new Set();
    this.init();
  }

  async init() {
    try {
      const data = await window.api.getStudentDashboard();
      this.bundle = data;
      this.recsById = {};
      (data.top_recommendations || []).forEach((rec) => {
        if (rec.company) this.recsById[rec.company.id] = rec;
      });
      this.appliedIds = new Set(data.applied_company_ids || []);
      this.renderBanner(data.student);
      this.renderKPIs(data.student, data.analytics);
      this.renderMatches(data.top_recommendations || []);
      this.renderPaths(data.recommended_paths || []);
      this.renderApplicationsPanel(data.analytics, data.applications || []);
    } catch (err) {
      if (err.status === 401) {
        this.showLoginPrompt();
      } else {
        window.SkillZenUI.toast(err.message || 'Could not load dashboard', 'error');
      }
    }
  }

  renderBanner(student) {
    const banner = document.getElementById('sd-banner');
    if (!banner) return;
    const { escapeHtml } = window.SkillZenUI;
    const subtitleParts = [
      student.usn ? `USN: ${student.usn}` : null,
      student.branch || null,
      student.semester ? `Semester ${student.semester}` : null,
      student.college || null,
    ].filter(Boolean);

    banner.innerHTML = `
      <div>
        <h1>Welcome back, ${escapeHtml(student.full_name || 'Student')}</h1>
        <p>${escapeHtml(subtitleParts.join(' • ') || 'Ready to explore VTU internship matches')}</p>
      </div>
      <div style="display: flex; gap: 0.75rem; flex-wrap: wrap;">
        <a href="/student" class="btn btn-glass btn-sm" style="background: rgba(255,255,255,0.18); color: #fff;">
          <i class="fas fa-search"></i> Run Matcher
        </a>
        <a href="/profile" class="btn btn-glass btn-sm" style="background: rgba(255,255,255,0.18); color: #fff;">
          <i class="fas fa-user-edit"></i> Edit Profile
        </a>
      </div>
    `;
  }

  renderKPIs(student, stats) {
    const container = document.getElementById('sd-kpis');
    if (!container) return;
    const kpis = [
      {
        icon: 'fas fa-graduation-cap',
        val: Number(student.cgpa || 0),
        decimals: 2,
        suffix: '',
        label: 'Current CGPA',
        badge: `SGPA ${Number(student.sgpa || student.cgpa || 0).toFixed(2)}`,
      },
      {
        icon: 'fas fa-user-check',
        val: Number(student.profile_completeness || 0),
        decimals: 0,
        suffix: '%',
        label: 'Profile Completeness',
        badge: `${(student.technical_skills || []).length} tech skills`,
      },
      {
        icon: 'fas fa-paper-plane',
        val: Number(stats.applications_sent || 0),
        decimals: 0,
        suffix: '',
        label: 'Applications Tracked',
        badge: `${stats.applications_accepted || 0} accepted`,
      },
      {
        icon: 'fas fa-bullseye',
        val: Number(stats.avg_match_score || 0),
        decimals: 1,
        suffix: '%',
        label: 'Avg Match Score',
        badge: `${stats.conversion_rate || 0}% offer rate`,
      },
    ];

    container.innerHTML = kpis
      .map(
        (k, i) => `
      <div class="kpi-card dashboard-animate">
        <div class="kpi-header">
          <div class="kpi-icon"><i class="${k.icon}"></i></div>
          <span class="kpi-change positive">${window.SkillZenUI.escapeHtml(k.badge)}</span>
        </div>
        <div class="kpi-value" id="sd-kpi-${i}">0</div>
        <div class="kpi-label">${k.label}</div>
      </div>
    `
      )
      .join('');

    kpis.forEach((k, i) => {
      window.SkillZenUI.animateValue(
        document.getElementById(`sd-kpi-${i}`),
        k.val,
        k.suffix,
        k.decimals
      );
    });
  }

  renderMatches(recs) {
    const container = document.getElementById('sd-matches-list');
    if (!container) return;
    const { escapeHtml, safeUrl } = window.SkillZenUI;

    if (!recs.length) {
      container.innerHTML = '<p style="color: var(--text-muted);">No companies listed yet. Try adding skills on your profile.</p>';
      return;
    }

    container.innerHTML = recs
      .map((rec) => {
        const c = rec.company;
        const score = Number(rec.scores.total_score || 0);
        const applied = this.appliedIds.has(c.id);
        const vtuHref = safeUrl(
          c.apply_url || c.internyet_url || (c.vtu_approved ? 'https://vtu.internyet.in/companies' : c.website)
        );
        const missing = [
          ...(rec.scores.tech_skills_missing || []),
          ...(rec.scores.lang_missing || []),
        ].slice(0, 3);

        return `
      <div class="sd-match-card">
        <div style="display: flex; justify-content: space-between; align-items: start; gap: 0.75rem; flex-wrap: wrap;">
          <div>
            <div style="display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap;">
              <strong style="font-size: 1.05rem;">${escapeHtml(c.name)}</strong>
              <span class="skill-badge ${rec.eligible ? 'matched' : 'missing'}">${rec.eligible ? 'VTU Eligible' : `Min CGPA ${c.min_cgpa}`}</span>
            </div>
            <div style="font-size: 0.84rem; color: var(--text-secondary); margin-top: 0.25rem;">
              ${escapeHtml(c.location || 'Location flexible')}${c.stipend_range ? ` • ₹${escapeHtml(c.stipend_range)}/mo` : ''}
            </div>
          </div>
          <div style="font-size: 1.4rem; font-weight: 800; color: var(--accent-color);">${score.toFixed(1)}%</div>
        </div>

        ${
          missing.length
            ? `<div style="margin-top: 0.65rem; display: flex; flex-wrap: wrap; gap: 0.35rem;">
                ${missing.map((s) => `<a href="/learning-paths?skill=${encodeURIComponent(s)}" class="skill-badge missing">Learn ${escapeHtml(s)}</a>`).join('')}
              </div>`
            : `<div style="margin-top: 0.55rem; font-size: 0.84rem; color: #047857;">All required technical skills matched!</div>`
        }

        <div style="margin-top: 0.85rem; display: flex; gap: 0.6rem; flex-wrap: wrap;">
          <button type="button" class="btn ${applied ? 'btn-glass' : 'btn-primary'} btn-sm" id="sd-apply-${c.id}" ${applied ? 'disabled' : ''}
            onclick="studentDashboard.quickApply(${c.id})">
            <i class="fas ${applied ? 'fa-check' : 'fa-paper-plane'}"></i> ${applied ? 'Tracked' : 'Apply & Track'}
          </button>
          ${c.vtu_approved ? `<a href="${vtuHref}" target="_blank" rel="noopener noreferrer" class="btn btn-glass btn-sm">
            <i class="fas fa-graduation-cap"></i> Apply on VTU Internyet
          </a>` : ''}
        </div>
      </div>
    `;
      })
      .join('');
  }

  renderPaths(paths) {
    const container = document.getElementById('sd-paths-list');
    if (!container) return;
    const { escapeHtml } = window.SkillZenUI;

    if (!paths.length) {
      container.innerHTML = '<p style="color: var(--text-muted);">No learning paths available yet.</p>';
      return;
    }

    container.innerHTML = paths
      .map(
        (p) => `
      <a href="/learning-paths?skill=${encodeURIComponent(p.skill_name)}" class="sd-match-card" style="display: block; text-decoration: none; color: inherit;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.45rem;">
          <strong>${escapeHtml(p.skill_name)}</strong>
          <span style="font-size: 0.82rem; color: var(--accent-color); font-weight: 600;">${p.progress?.percent || 0}% done</span>
        </div>
        <div style="height: 6px; border-radius: 999px; background: rgba(79,70,229,0.14); overflow: hidden; margin-bottom: 0.4rem;">
          <div style="width: ${p.progress?.percent || 0}%; height: 100%; background: var(--gradient-primary);"></div>
        </div>
        <div style="font-size: 0.8rem; color: var(--text-muted); text-transform: capitalize;">
          ${escapeHtml(p.difficulty)} • ${escapeHtml(p.estimated_time || '')}
        </div>
      </a>
    `
      )
      .join('');
  }

  renderApplicationsPanel(stats, apps) {
    const wrap = document.getElementById('sd-chart-wrap');
    const breakdown = stats.status_breakdown || {};
    const labels = ['Applied', 'Viewed', 'Shortlisted', 'Interview', 'Accepted', 'Rejected'];
    const values = [
      breakdown.applied || 0,
      breakdown.viewed || 0,
      breakdown.shortlisted || 0,
      breakdown.interview || 0,
      breakdown.accepted || 0,
      breakdown.rejected || 0,
    ];

    const total = values.reduce((acc, v) => acc + v, 0);
    if (total === 0) {
      wrap.innerHTML =
        '<div style="height:100%; display:grid; place-items:center; color:var(--text-muted); text-align:center;">No applications tracked yet.<br>Click "Apply & Track" on any match!</div>';
    } else if (window.chartManager) {
      if (!document.getElementById('sd-status-chart')) {
        wrap.innerHTML = '<canvas id="sd-status-chart"></canvas>';
      }
      window.chartManager.createDoughnutChart('sd-status-chart', {
        labels,
        datasets: [
          {
            data: values,
            backgroundColor: ['#4facfe', '#fbbf24', '#a78bfa', '#f59e0b', '#34d399', '#f87171'],
            borderWidth: 0,
          },
        ],
      });
    }

    const listEl = document.getElementById('sd-apps-list');
    const { escapeHtml } = window.SkillZenUI;
    if (!apps.length) {
      listEl.innerHTML = '';
      return;
    }

    listEl.innerHTML = apps
      .slice(0, 4)
      .map(
        (a) => `
      <div style="display:flex; justify-content:space-between; align-items:center; padding:0.75rem 0; border-top:1px solid var(--glass-border);">
        <div>
          <div style="font-weight:600;">${escapeHtml(a.company?.name || 'Company')}</div>
          <div style="font-size:0.8rem; color:var(--text-muted);">Match: ${a.match_score != null ? Number(a.match_score).toFixed(1) + '%' : 'N/A'}</div>
        </div>
        <span class="skill-badge matched" style="text-transform:uppercase;">${escapeHtml(a.status)}</span>
      </div>
    `
      )
      .join('');
  }

  async quickApply(companyId) {
    const rec = this.recsById[companyId];
    const matchScore = rec?.scores?.total_score ?? null;
    const companyName = rec?.company?.name || 'Company';
    try {
      await window.api.createApplication({ company_id: companyId, match_score: matchScore });
      this.appliedIds.add(companyId);
      window.SkillZenUI.toast(`Tracked application to ${companyName}!`, 'success');
      await this.init();
    } catch (err) {
      window.SkillZenUI.toast(err.message || 'Could not track application', 'error');
    }
  }

  showLoginPrompt() {
    const root = document.getElementById('student-dashboard-root');
    if (!root) return;
    root.innerHTML = `
      <div class="glass-card text-center" style="max-width: 580px; margin: 3rem auto; padding: 3rem;">
        <div style="width: 74px; height: 74px; border-radius: 20px; background: var(--gradient-primary); display: flex; align-items: center; justify-content: center; margin: 0 auto 1.5rem; font-size: 1.9rem; color: #fff;">
          <i class="fas fa-user-graduate"></i>
        </div>
        <h2>Student Dashboard</h2>
        <p style="margin: 0.75rem 0 2rem;">Sign in to see your personalized VTU internship matches, application pipeline, and skill roadmap progress.</p>
        <div style="display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap;">
          <a href="/login?next=/student-dashboard" class="btn btn-primary">
            <i class="fas fa-sign-in-alt"></i> Login / Create Account
          </a>
          <button type="button" class="btn btn-glass" id="sd-demo-btn">
            <i class="fas fa-bolt"></i> Try Demo Student
          </button>
        </div>
      </div>
    `;
    document.getElementById('sd-demo-btn')?.addEventListener('click', async () => {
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
  if (document.getElementById('student-dashboard-root')) {
    window.studentDashboard = new StudentDashboardController();
  }
});
