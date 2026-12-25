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
    for (const key of ['topic', 'series', 'format', 'platform', 'kit', 'kind']) {
      const val = params.get(key);
      if (!val) continue;
      const btn = $(`[data-filter-key="${key}"][data-filter-val="${CSS.escape(val)}"]`, box);
      if (btn) pressGroup(btn);
    }
    document.addEventListener('tln-filter', apply);
    apply();
  }

  $$('[data-carousel]').forEach((root) => {
    const track = $('.carousel-track', root);
    const prev = $('[data-carousel-prev]', root);
    const next = $('[data-carousel-next]', root);
    const dots = $('[data-carousel-dots]', root);
    if (!track) return;
    const slides = () => $$('.carousel-slide', track).filter((s) => !s.hidden);
    const index = () => {
      const list = slides();
      if (!list.length) return 0;
      const left = track.scrollLeft;
      let best = 0;
      let dist = Infinity;
      list.forEach((slide, i) => {
        const d = Math.abs(slide.offsetLeft - track.offsetLeft - left);
        if (d < dist) { dist = d; best = i; }
      });
      return best;
    };
    const go = (i) => {
      const list = slides();
      if (!list.length) return;
      const n = Math.max(0, Math.min(list.length - 1, i));
      list[n].scrollIntoView({ inline: 'start', block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    };
    const paint = () => {
      const list = slides();
      const i = index();
      if (prev) prev.disabled = i <= 0;
      if (next) next.disabled = i >= list.length - 1;
      if (!dots) return;
      dots.replaceChildren(...list.map((_, k) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.setAttribute('aria-label', `Slide ${k + 1} of ${list.length}`);
        if (k === i) b.setAttribute('aria-current', 'true');
        b.addEventListener('click', () => go(k));
        return b;
      }));
    };
    prev?.addEventListener('click', () => go(index() - 1));
    next?.addEventListener('click', () => go(index() + 1));
    const onKey = (e) => {
      if (e.key === 'ArrowRight') { e.preventDefault(); go(index() + 1); }
      if (e.key === 'ArrowLeft') { e.preventDefault(); go(index() - 1); }
      if (e.key === 'Home') { e.preventDefault(); go(0); }
      if (e.key === 'End') { e.preventDefault(); go(slides().length - 1); }
    };
    track.addEventListener('keydown', onKey);
    root.addEventListener('keydown', (e) => {
      if (e.target === track) return;
      if (e.target.closest('button, a, input')) return;
      onKey(e);
    });
    track.addEventListener('scroll', () => requestAnimationFrame(paint), { passive: true });
    new ResizeObserver(paint).observe(track);
    paint();
  });
}
