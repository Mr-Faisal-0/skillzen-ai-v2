/**
 * SkillZen AI - Unified Theme Manager
 * Coordinates the multi-theme palette picker and the navbar light/dark toggle.
 */

class ThemeManager {
  constructor() {
    this.themes = {
      'purple-dream': {
        name: 'Purple Dream',
        colors: ['#667eea', '#9f7aea', '#e8ddff'],
      },
      'obsidian-rose': {
        name: 'Obsidian Rose',
        colors: ['#9d3b54', '#e28fa0', '#ffd9e2'],
      },
      'midnight-ocean': {
        name: 'Midnight Ocean',
        colors: ['#1b6ca8', '#4fc3f7', '#b3e5fc'],
      },
      'forest-green': {
        name: 'Forest Green',
        colors: ['#2e7d32', '#66bb6a', '#c8e6c9'],
      },
      'sunset-orange': {
        name: 'Sunset Orange',
        colors: ['#e65100', '#ff9100', '#ffe0b2'],
      },
      'arctic-blue': {
        name: 'Arctic Blue',
        colors: ['#00838f', '#26c6da', '#b2ebf2'],
      },
      light: {
        name: 'Daylight Glass',
        colors: ['#4f46e5', '#7c3aed', '#eef2ff'],
      },
    };

    this.currentTheme = this.loadTheme();
    this.lastDarkTheme = this.currentTheme === 'light' ? 'purple-dream' : this.currentTheme;
    this.init();
  }

  init() {
    this.applyTheme(this.currentTheme, false);
    this.createThemeSelector();
    this.setupEventListeners();
  }

  loadTheme() {
    const saved = localStorage.getItem('skillzen-theme');
    return saved && this.themes[saved] ? saved : 'purple-dream';
  }

  saveTheme(theme) {
    localStorage.setItem('skillzen-theme', theme);
  }

  applyTheme(theme, notify = false) {
    if (!this.themes[theme]) theme = 'purple-dream';
    document.documentElement.setAttribute('data-theme', theme);
    this.currentTheme = theme;
    if (theme !== 'light') {
      this.lastDarkTheme = theme;
    }
    this.saveTheme(theme);

    const metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) {
      metaTheme.setAttribute('content', this.themes[theme].colors[0]);
    }

    // Update quick navbar toggle icon if present
    const quickBtn = document.getElementById('theme-toggle');
    if (quickBtn) {
      quickBtn.innerHTML =
        theme === 'light'
          ? '<i class="fas fa-moon"></i>'
          : '<i class="fas fa-sun"></i>';
    }

    // Update active state in picker
    document.querySelectorAll('.theme-option').forEach((opt) => {
      opt.classList.toggle('active', opt.dataset.theme === theme);
    });

    if (notify && window.SkillZenUI) {
      window.SkillZenUI.toast(`Theme: ${this.themes[theme].name}`, 'info', 2000);
    }

    window.dispatchEvent(new CustomEvent('skillzen:themechange', { detail: { theme } }));
  }

  createThemeSelector() {
    if (document.querySelector('.theme-selector')) return;

    const selector = document.createElement('div');
    selector.className = 'theme-selector';
    selector.innerHTML = `
      <button class="theme-toggle-btn" aria-label="Change Theme" title="Choose Color Theme">
        <i class="fas fa-palette"></i>
      </button>
      <div class="theme-options" role="menu">
        ${Object.entries(this.themes)
          .map(
            ([key, theme]) => `
          <div class="theme-option ${key === this.currentTheme ? 'active' : ''}" data-theme="${key}" role="menuitem">
            <div class="theme-preview" style="background: linear-gradient(135deg, ${theme.colors[0]} 0%, ${theme.colors[1]} 60%, ${theme.colors[2]} 100%);"></div>
            <span class="theme-name">${theme.name}</span>
          </div>
        `
          )
          .join('')}
      </div>
    `;
    document.body.appendChild(selector);
  }

  setupEventListeners() {
    const toggleBtn = document.querySelector('.theme-selector .theme-toggle-btn');
    const options = document.querySelector('.theme-options');

    if (toggleBtn && options) {
      toggleBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        options.classList.toggle('active');
      });

      document.querySelectorAll('.theme-option').forEach((option) => {
        option.addEventListener('click', (e) => {
          const theme = e.currentTarget.dataset.theme;
          this.applyTheme(theme, true);
          options.classList.remove('active');
        });
      });

      document.addEventListener('click', (e) => {
        if (!e.target.closest('.theme-selector')) {
          options.classList.remove('active');
        }
      });
    }

    const quickBtn = document.getElementById('theme-toggle');
    if (quickBtn) {
      quickBtn.addEventListener('click', () => {
        const nextTheme = this.currentTheme === 'light' ? this.lastDarkTheme : 'light';
        this.applyTheme(nextTheme, true);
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
