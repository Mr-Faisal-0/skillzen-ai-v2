/**
 * SkillZen AI - Light Theme Manager
 * Consolidates color theme selection into the header settings icon without dark mode.
 */

class ThemeManager {
  constructor() {
    this.themes = {
      light: {
        name: 'Daylight Indigo',
        colors: ['#4f46e5', '#7c3aed', '#eef2ff'],
      },
      'light-ocean': {
        name: 'Sky Breeze',
        colors: ['#0284c7', '#06b6d4', '#e0f2fe'],
      },
      'light-emerald': {
        name: 'Mint Fresh',
        colors: ['#059669', '#0d9488', '#ecfdf5'],
      },
      'light-rose': {
        name: 'Rose Quartz',
        colors: ['#e11d48', '#db2777', '#fff1f2'],
      },
    };

    this.currentTheme = this.loadTheme();
    this.init();
  }

  init() {
    this.applyTheme(this.currentTheme, false);
    this.createHeaderThemeMenu();
    this.setupEventListeners();
  }

  loadTheme() {
    const saved = localStorage.getItem('skillzen-theme');
    return saved && this.themes[saved] ? saved : 'light';
  }

  saveTheme(theme) {
    localStorage.setItem('skillzen-theme', theme);
  }

  applyTheme(theme, notify = false) {
    if (!this.themes[theme]) theme = 'light';
    document.documentElement.setAttribute('data-theme', theme);
    this.currentTheme = theme;
    this.saveTheme(theme);

    const metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) {
      metaTheme.setAttribute('content', this.themes[theme].colors[0]);
    }

    document.querySelectorAll('.theme-option').forEach((opt) => {
      opt.classList.toggle('active', opt.dataset.theme === theme);
    });

    if (notify && window.SkillZenUI) {
      window.SkillZenUI.toast(`Theme: ${this.themes[theme].name}`, 'info', 2000);
    }

    window.dispatchEvent(new CustomEvent('skillzen:themechange', { detail: { theme } }));
  }

  createHeaderThemeMenu() {
    const wrap = document.getElementById('header-theme-wrap');
    if (!wrap || wrap.querySelector('.theme-options')) return;

    const menu = document.createElement('div');
    menu.className = 'theme-options';
    menu.setAttribute('role', 'menu');
    menu.innerHTML = Object.entries(this.themes)
      .map(
        ([key, theme]) => `
        <div class="theme-option ${key === this.currentTheme ? 'active' : ''}" data-theme="${key}" role="menuitem">
          <div class="theme-preview" style="background: linear-gradient(135deg, ${theme.colors[0]} 0%, ${theme.colors[1]} 65%, ${theme.colors[2]} 100%);"></div>
          <span class="theme-name">${theme.name}</span>
        </div>
      `
      )
      .join('');
    wrap.appendChild(menu);
  }

  setupEventListeners() {
    const quickBtn = document.getElementById('theme-toggle');
    const wrap = document.getElementById('header-theme-wrap');
    const options = wrap ? wrap.querySelector('.theme-options') : null;

    if (quickBtn && options) {
      quickBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        options.classList.toggle('active');
      });

      options.querySelectorAll('.theme-option').forEach((option) => {
        option.addEventListener('click', (e) => {
          const theme = e.currentTarget.dataset.theme;
          this.applyTheme(theme, true);
          options.classList.remove('active');
        });
      });

      document.addEventListener('click', (e) => {
        if (!e.target.closest('#header-theme-wrap')) {
          options.classList.remove('active');
        }
      });
    }
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => {
    window.themeManager = new ThemeManager();
  });
} else {
  window.themeManager = new ThemeManager();
}
