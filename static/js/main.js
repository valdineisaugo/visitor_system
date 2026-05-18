/* ── Alerts auto-dismiss ─────────────────────────────────────── */
document.querySelectorAll('.alert').forEach(alert => {
  const close = alert.querySelector('.alert-close');
  if (close) {
    close.addEventListener('click', () => alert.remove());
  }
  setTimeout(() => {
    alert.style.transition = 'opacity .4s';
    alert.style.opacity = '0';
    setTimeout(() => alert.remove(), 400);
  }, 5000);
});

/* ── Mobile sidebar ──────────────────────────────────────────── */
const hamburger = document.querySelector('.hamburger');
const sidebar = document.querySelector('.sidebar');
const overlay = document.querySelector('.overlay');

if (hamburger && sidebar) {
  hamburger.addEventListener('click', () => {
    sidebar.classList.toggle('open');
    overlay && overlay.classList.toggle('open');
  });
  overlay && overlay.addEventListener('click', () => {
    sidebar.classList.remove('open');
    overlay.classList.remove('open');
  });
}

/* ── Filter bar toggle ───────────────────────────────────────── */
document.querySelectorAll('.filter-bar-header').forEach(header => {
  const body = header.nextElementSibling;
  const arrow = header.querySelector('.filter-arrow');

  header.addEventListener('click', () => {
    const open = body.style.display !== 'none';
    body.style.display = open ? 'none' : '';
    header.classList.toggle('open', !open);
    if (arrow) arrow.style.transform = open ? '' : 'rotate(180deg)';
  });
});

/* ── Confirm dialogs ─────────────────────────────────────────── */
document.querySelectorAll('[data-confirm]').forEach(el => {
  el.addEventListener('click', e => {
    if (!confirm(el.dataset.confirm)) e.preventDefault();
  });
});

/* ── Form submit loading state ───────────────────────────────── */
document.querySelectorAll('form').forEach(form => {
  form.addEventListener('submit', () => {
    const btn = form.querySelector('[type="submit"]');
    if (btn) {
      btn.disabled = true;
      const original = btn.textContent;
      btn.textContent = 'Aguarde...';
      setTimeout(() => { btn.disabled = false; btn.textContent = original; }, 8000);
    }
  });
});
