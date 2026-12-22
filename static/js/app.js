/* Shared BlogCMS frontend helpers (Alpine interactions & UI utilities) */
document.addEventListener('DOMContentLoaded', () => {
  // Auto-dismiss flash alerts tagged with data-auto-dismiss after 5s
  document.querySelectorAll('[data-auto-dismiss]').forEach((el) => {
    window.setTimeout(() => {
      el.style.transition = 'opacity 250ms ease, transform 250ms ease';
      el.style.opacity = '0';
      el.style.transform = 'translateY(-6px)';
      window.setTimeout(() => el.remove(), 260);
    }, 5000);
  });
});
