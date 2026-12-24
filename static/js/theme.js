/**
 * theme.js
 * ─────────
 * Manages light/dark theme:
 *  1. On first visit, respects prefers-color-scheme.
 *  2. User choice is saved to localStorage and applied immediately
 *     on subsequent visits (before paint, so no flash).
 *  3. The toggle button in the topbar calls toggleTheme().
 */

(function () {
  const KEY = 'sg-theme';

  function getPreferred() {
    const saved = localStorage.getItem(KEY);
    if (saved) return saved;
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem(KEY, theme);
    // Update toggle button icon if present
    const btn = document.getElementById('theme-toggle-btn');
    if (btn) {
      btn.setAttribute('aria-label', theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode');
      btn.querySelector('.icon-sun')?.classList.toggle('hidden', theme !== 'dark');
      btn.querySelector('.icon-moon')?.classList.toggle('hidden', theme === 'dark');
    }
  }

  // Apply immediately (before DOMContentLoaded) to avoid flash
  applyTheme(getPreferred());

  window.toggleTheme = function () {
    const current = document.documentElement.getAttribute('data-theme') || 'light';
    applyTheme(current === 'dark' ? 'light' : 'dark');
  };

  // Re-apply on DOM ready to sync button state
  document.addEventListener('DOMContentLoaded', function () {
    applyTheme(getPreferred());
  });
})();
