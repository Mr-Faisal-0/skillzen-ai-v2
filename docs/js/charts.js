/**
 * SkillZen AI v2.0 - Charts & Visualizations
 * Chart.js wrapper synchronized with active CSS theme variables
 */

class ChartManager {
  constructor() {
    this.charts = {};
  }

  _tokens() {
    const styles = getComputedStyle(document.documentElement);
    return {
      textPrimary: styles.getPropertyValue('--text-primary').trim() || '#f9f7ff',
      textSecondary: styles.getPropertyValue('--text-secondary').trim() || 'rgba(255,255,255,0.75)',
      accent: styles.getPropertyValue('--accent-color').trim() || '#a78bfa',
      gridColor: 'rgba(148, 163, 184, 0.14)',
    };
  }

  _destroyIfExists(canvasId) {
    if (this.charts[canvasId]) {
      this.charts[canvasId].destroy();
      delete this.charts[canvasId];
    }
  }

  createLineChart(canvasId, data, options = {}) {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === 'undefined') return null;

    this._destroyIfExists(canvasId);
    const t = this._tokens();

    this.charts[canvasId] = new Chart(ctx, {
      type: 'line',
      data,
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            display: true,
            position: 'top',
            labels: { color: t.textPrimary, font: { size: 12, weight: '600' }, usePointStyle: true },
          },
          tooltip: {
            backgroundColor: 'rgba(12, 10, 26, 0.92)',
            padding: 12,
            borderColor: t.accent,
            borderWidth: 1,
          },
        },
        scales: {
          x: {
            grid: { color: t.gridColor, drawBorder: false },
            ticks: { color: t.textSecondary },
          },
          y: {
            grid: { color: t.gridColor, drawBorder: false },
            ticks: { color: t.textSecondary },
            beginAtZero: true,
          },
        },
        ...options,
      },
    });
    return this.charts[canvasId];
  }

  createBarChart(canvasId, data, options = {}) {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === 'undefined') return null;

    this._destroyIfExists(canvasId);
    const t = this._tokens();

    this.charts[canvasId] = new Chart(ctx, {
      type: 'bar',
      data,
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            display: data.datasets && data.datasets.length > 1,
            labels: { color: t.textPrimary, font: { size: 12, weight: '600' } },
          },
          tooltip: {
            backgroundColor: 'rgba(12, 10, 26, 0.92)',
            padding: 12,
            borderColor: t.accent,
            borderWidth: 1,
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: t.textSecondary },
          },
          y: {
            grid: { color: t.gridColor, drawBorder: false },
            ticks: { color: t.textSecondary },
            beginAtZero: true,
          },
        },
        ...options,
      },
    });
    return this.charts[canvasId];
  }

  createDoughnutChart(canvasId, data, options = {}) {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === 'undefined') return null;

    this._destroyIfExists(canvasId);
    const t = this._tokens();

    this.charts[canvasId] = new Chart(ctx, {
      type: 'doughnut',
      data,
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'right',
            labels: { color: t.textPrimary, padding: 14, font: { size: 12, weight: '600' } },
          },
          tooltip: {
            backgroundColor: 'rgba(12, 10, 26, 0.92)',
            padding: 12,
            borderColor: t.accent,
            borderWidth: 1,
          },
        },
        ...options,
      },
    });
    return this.charts[canvasId];
  }

  createRadarChart(canvasId, data, options = {}) {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === 'undefined') return null;

    this._destroyIfExists(canvasId);
    const t = this._tokens();

    this.charts[canvasId] = new Chart(ctx, {
      type: 'radar',
      data,
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          r: {
            min: 0,
            max: 100,
            ticks: {
              stepSize: 25,
              color: t.textSecondary,
              backdropColor: 'transparent',
            },
            grid: { color: t.gridColor },
            angleLines: { color: t.gridColor },
            pointLabels: {
              color: t.textPrimary,
              font: { size: 11, weight: '600' },
            },
          },
        },
        plugins: {
          legend: { display: false },
        },
        ...options,
      },
    });
    return this.charts[canvasId];
  }

  generateColorPalette(count) {
    const base = [
      '#667eea',
      '#e28fa0',
      '#4facfe',
      '#34d399',
      '#fbbf24',
      '#f87171',
      '#a78bfa',
      '#38bdf8',
    ];
    const palette = [];
    for (let i = 0; i < count; i++) {
      palette.push(base[i % base.length]);
    }
    return palette;
  }
}

window.chartManager = new ChartManager();
