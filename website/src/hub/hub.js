(() => {
  const toast = document.getElementById('toast');
  const showToast = (text) => {
    if (!toast) return;
    toast.textContent = text;
    toast.classList.add('show');
    clearTimeout(showToast.t);
    showToast.t = setTimeout(() => toast.classList.remove('show'), 1600);
  };

  const copy = async (value, ok) => {
    try {
      await navigator.clipboard.writeText(value);
      showToast(ok);
    } catch {
      showToast('Copy failed');
    }
  };

  document.addEventListener('click', (event) => {
    const btn = event.target.closest('[data-copy]');
    if (!btn) return;
    copy(btn.getAttribute('data-copy'), btn.getAttribute('data-copied') || 'Copied');
  });

  const catalog = document.getElementById('catalog');
  if (!catalog) return;

  const cards = [...catalog.querySelectorAll('[data-learning]')];
  const search = document.getElementById('q');
  const count = document.getElementById('count');
  const empty = document.getElementById('empty');
  const state = { q: '', topic: 'all', series: 'all', format: 'all' };

  const pressed = (group, value) => {
    document.querySelectorAll(`[data-filter="${group}"]`).forEach((el) => {
      el.setAttribute('aria-pressed', el.getAttribute('data-value') === value ? 'true' : 'false');
    });
  };

  const apply = () => {
    const q = state.q.trim().toLowerCase();
    let shown = 0;
    for (const card of cards) {
      const hay = card.getAttribute('data-search') || '';
      const topics = (card.getAttribute('data-topics') || '').split('|');
      const series = card.getAttribute('data-series') || '';
      const formats = (card.getAttribute('data-formats') || '').split('|');
      const ok =
        (!q || hay.includes(q)) &&
        (state.topic === 'all' || topics.includes(state.topic)) &&
        (state.series === 'all' || series === state.series) &&
        (state.format === 'all' || formats.includes(state.format));
      card.hidden = !ok;
      if (ok) shown += 1;
    }
    if (count) count.textContent = `${shown} of ${cards.length} learnings`;
    if (empty) empty.hidden = shown !== 0;
  };

  search?.addEventListener('input', () => {
    state.q = search.value;
    apply();
  });

  document.querySelectorAll('[data-filter]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const group = btn.getAttribute('data-filter');
      const value = btn.getAttribute('data-value');
      state[group] = value;
      pressed(group, value);
      apply();
    });
  });

  const params = new URLSearchParams(location.search);
  for (const key of ['topic', 'series', 'format', 'q']) {
    const value = params.get(key);
    if (!value) continue;
    if (key === 'q' && search) {
      search.value = value;
      state.q = value;
    } else if (key !== 'q') {
      state[key] = value;
      pressed(key, value);
    }
  }
  apply();
})();
