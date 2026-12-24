/**
 * counters.js
 * ────────────
 * Animates numeric stat-value elements once when they scroll into view.
 * Uses IntersectionObserver; elements need data-count="<target-number>".
 * Example: <span class="stat-value" data-count="142">0</span>
 */

(function () {
  function animateCounter(el) {
    const target = parseFloat(el.dataset.count || '0');
    const isInt = Number.isInteger(target);
    const duration = 800; // ms
    const start = performance.now();

    function step(now) {
      const elapsed = Math.min(now - start, duration);
      const progress = elapsed / duration;
      // Ease-out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      const value = target * eased;
      el.textContent = isInt
        ? Math.round(value).toLocaleString()
        : value.toLocaleString(undefined, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
      if (elapsed < duration) requestAnimationFrame(step);
    }

    requestAnimationFrame(step);
  }

  document.addEventListener('DOMContentLoaded', function () {
    const els = document.querySelectorAll('[data-count]');
    if (!els.length) return;

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            animateCounter(entry.target);
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.3 }
    );

    els.forEach((el) => observer.observe(el));
  });
})();
