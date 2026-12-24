/**
 * charts.js
 * ──────────
 * Shared Chart.js helpers for SiteGuard.
 * Reads CSS variables to match the active theme automatically.
 * Call initCharts() after Chart.js is loaded.
 */

(function () {
  /**
   * Read a CSS custom property from :root (resolves to the active theme value).
   */
  function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  /**
   * Build a base Chart.js defaults object matching the SiteGuard design system.
   */
  function buildDefaults() {
    return {
      color: cssVar('--text-secondary'),
      borderColor: cssVar('--border-subtle'),
      plugins: {
        legend: {
          labels: {
            color: cssVar('--text-secondary'),
            font: { family: cssVar('--font-body'), size: 12 },
            boxWidth: 12,
            padding: 16,
          },
        },
        tooltip: {
          backgroundColor: cssVar('--bg-card'),
          titleColor: cssVar('--text-primary'),
          bodyColor: cssVar('--text-secondary'),
          borderColor: cssVar('--border-subtle'),
          borderWidth: 1,
          padding: 12,
          cornerRadius: 6,
          titleFont: { family: cssVar('--font-heading'), weight: '600', size: 13 },
          bodyFont:  { family: cssVar('--font-body'),    size: 12 },
        },
      },
      scales: {
        x: {
          grid:  { color: cssVar('--border-subtle') },
          ticks: { color: cssVar('--text-muted'), font: { family: cssVar('--font-body'), size: 11 } },
        },
        y: {
          grid:  { color: cssVar('--border-subtle') },
          ticks: { color: cssVar('--text-muted'), font: { family: cssVar('--font-mono'), size: 11 } },
        },
      },
    };
  }

  /**
   * Palette of themed colours for dataset lines/bars.
   */
  window.SG = window.SG || {};
  window.SG.palette = function () {
    return {
      primary:     cssVar('--color-primary'),
      ok:          cssVar('--color-ok'),
      watch:       cssVar('--color-watch'),
      investigate: cssVar('--color-investigate'),
      muted:       cssVar('--text-muted'),
    };
  };

  /**
   * Apply SiteGuard defaults to Chart.js global config.
   * Call once after Chart.js is loaded.
   */
  window.SG.initCharts = function () {
    if (typeof Chart === 'undefined') return;
    const d = buildDefaults();
    Chart.defaults.color = d.color;
    Chart.defaults.borderColor = d.borderColor;
    Chart.defaults.plugins.legend.labels.color = d.plugins.legend.labels.color;
    Chart.defaults.plugins.legend.labels.font  = d.plugins.legend.labels.font;

    // Re-apply when theme changes
    const observer = new MutationObserver(() => window.SG.initCharts());
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  };

  document.addEventListener('DOMContentLoaded', function () {
    window.SG.initCharts();
  });

  /**
   * Create a budget doughnut chart on the given canvas element.
   */
  window.SG.budgetDoughnut = function (canvasId, spent, budget) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;
    const p = window.SG.palette();
    const remaining = Math.max(budget - spent, 0);
    const color = spent > budget ? p.investigate : (spent > budget * 0.8 ? p.watch : p.primary);

    return new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: ['Spent', 'Remaining'],
        datasets: [{
          data: [spent, remaining],
          backgroundColor: [color, getComputedStyle(document.documentElement).getPropertyValue('--border-subtle').trim()],
          borderWidth: 0,
          hoverOffset: 4,
        }],
      },
      options: {
        cutout: '72%',
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => ' ' + ctx.label + ': ' + Number(ctx.raw).toLocaleString(),
            },
          },
        },
      },
    });
  };

  /**
   * Create a horizontal bar chart for variance data.
   */
  window.SG.varianceBar = function (canvasId, labels, values, flags) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;
    const p = window.SG.palette();
    const flagColor = { OK: p.ok, Watch: p.watch, Investigate: p.investigate };
    const bgColors = flags.map(f => flagColor[f] || p.muted);

    return new Chart(ctx, {
      type: 'bar',
      data: {
        labels,
        datasets: [{
          label: 'Unexplained Variance %',
          data: values,
          backgroundColor: bgColors,
          borderRadius: 4,
        }],
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { title: { display: true, text: 'Variance %', color: cssVar('--text-muted') } },
        },
      },
    });
  };
})();
