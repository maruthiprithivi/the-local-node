(() => {
  const root = document.documentElement;
  const stored = () => {
    try { return localStorage.getItem('tln-theme'); } catch { return null; }
  };
  const apply = (theme) => {
    if (theme === 'light' || theme === 'dark') root.dataset.theme = theme;
    else root.dataset.theme = matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  };
  apply(stored());

  document.querySelector('[data-theme-toggle]')?.addEventListener('click', () => {
    const next = root.dataset.theme === 'light' ? 'dark' : 'light';
    try { localStorage.setItem('tln-theme', next); } catch {}
    apply(next);
  });

  const copy = async (btn) => {
    const url = 'https://thelocalnode.dev/';
    try {
      await navigator.clipboard.writeText(url);
      const prev = btn.textContent;
      btn.textContent = 'Copied';
      setTimeout(() => { btn.textContent = prev; }, 1600);
    } catch {
      prompt('Copy this hub link', url);
    }
  };
  document.querySelectorAll('[data-copy-hub]').forEach((el) => {
    el.addEventListener('click', (e) => {
      if (el.tagName === 'A') e.preventDefault();
      copy(el);
    });
  });

  document.querySelectorAll('.nav-mobile a').forEach((link) => {
    link.addEventListener('click', () => {
      const menu = link.closest('details');
      if (menu) menu.open = false;
    });
  });
})();
