{
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const toast = (m) => window.tln?.toast?.(m);

  $$('[data-copy]').forEach((b) => {
    b.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(b.dataset.copy);
        toast('Link copied.');
      } catch {
        toast('This browser does not allow copying. Take it from the address bar.');
      }
    });
  });

  const saved = () => {
    try { return new Set(JSON.parse(localStorage.getItem('tln-saved') || '[]')); }
    catch { return new Set(); }
  };
  const writeSaved = (set) => {
    try { localStorage.setItem('tln-saved', JSON.stringify([...set])); return true; }
    catch { return false; }
  };
  $$('[data-save]').forEach((b) => {
    const id = b.dataset.save;
    const sync = () => {
      const on = saved().has(id);
      b.setAttribute('aria-pressed', on);
      b.textContent = on ? 'Saved' : 'Save';
    };
    sync();
    b.addEventListener('click', () => {
      const set = saved();
      set.has(id) ? set.delete(id) : set.add(id);
      if (!writeSaved(set)) toast('This browser does not keep data, so we cannot save that.');
      sync();
      document.dispatchEvent(new Event('tln-filter'));
    });
  });

  const box = $('[data-filter-root]');
  if (box) {
    const q = $('[data-filter-q]', box);
    const items = $$('[data-filter-item]', box);
    const empty = $('[data-filter-empty]', box);
    const count = $('[data-filter-count]', box);
    const params = new URLSearchParams(location.search);
    const apply = () => {
      const text = (q?.value || '').trim().toLowerCase();
      const pressed = $$('[data-filter-key][aria-pressed="true"]', box);
      const savedOnly = $('[data-filter-saved][aria-pressed="true"]', box);
      let n = 0;
      items.forEach((el) => {
        const hay = (el.dataset.search || '').toLowerCase();
        const okText = !text || hay.includes(text);
        const okKeys = pressed.every((btn) => {
          const key = btn.dataset.filterKey;
          const val = btn.dataset.filterVal;
          if (!val) return true;
          return (el.dataset[key] || '').split('|').includes(val);
        });
        const okSaved = !savedOnly || saved().has(el.dataset.id);
        const show = okText && okKeys && okSaved;
        el.hidden = !show;
        if (show) n += 1;
      });
      if (empty) empty.hidden = n > 0;
      if (count) count.textContent = n + (n === 1 ? ' item' : ' items');
    };
    const pressGroup = (btn) => {
      if (btn.hasAttribute('data-filter-saved')) {
        const on = btn.getAttribute('aria-pressed') !== 'true';
        btn.setAttribute('aria-pressed', String(on));
        return;
      }
      const key = btn.dataset.filterKey;
      $$(`[data-filter-key="${key}"]`, box).forEach((b) => {
        b.setAttribute('aria-pressed', String(b === btn));
      });
    };
    q?.addEventListener('input', apply);
    $$('[data-filter-key], [data-filter-saved]', box).forEach((btn) => {
      btn.addEventListener('click', () => {
        pressGroup(btn);
        apply();
      });
    });
    for (const key of ['topic', 'series', 'format', 'platform', 'kit']) {
      const val = params.get(key);
      if (!val) continue;
      const btn = $(`[data-filter-key="${key}"][data-filter-val="${CSS.escape(val)}"]`, box);
      if (btn) pressGroup(btn);
    }
    document.addEventListener('tln-filter', apply);
    apply();
  }
}
