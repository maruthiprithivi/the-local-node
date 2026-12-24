const STORAGE_KEY = 'tln-library-saved';

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

function readSaved() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeSaved(ids) {
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(ids)); } catch { /* private mode */ }
}

function toast(message) {
  const el = $('#toast');
  if (!el) return;
  el.hidden = false;
  el.textContent = message;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { el.hidden = true; }, 1800);
}

async function copyText(value) {
  try {
    await navigator.clipboard.writeText(value);
    return true;
  } catch {
    const area = document.createElement('textarea');
    area.value = value;
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand('copy');
    area.remove();
    return ok;
  }
}

function initLibrary() {
  const root = $('#library');
  if (!root) return;
  const items = $$('.item', root);
  const search = $('#q');
  const pills = $$('[data-platform]');
  const count = $('#count');
  const empty = $('#empty');
  let platform = 'All';
  let savedOnly = false;
  let saved = new Set(readSaved());

  const apply = () => {
    const q = (search.value || '').trim().toLowerCase();
    let shown = 0;
    for (const item of items) {
      const hay = item.dataset.search;
      const matchPlatform = platform === 'All' || item.dataset.platform === platform;
      const matchSaved = !savedOnly || saved.has(item.dataset.id);
      const matchQuery = !q || hay.includes(q);
      const on = matchPlatform && matchSaved && matchQuery;
      item.hidden = !on;
      if (on) shown += 1;
    }
    count.textContent = shown === 1 ? '1 item' : `${shown} items`;
    empty.hidden = shown !== 0;
  };

  pills.forEach((btn) => {
    btn.addEventListener('click', () => {
      if (btn.dataset.platform === 'Saved') {
        savedOnly = !savedOnly;
        btn.setAttribute('aria-pressed', savedOnly ? 'true' : 'false');
      } else {
        platform = btn.dataset.platform;
        pills.filter((p) => p.dataset.platform !== 'Saved').forEach((p) => {
          p.setAttribute('aria-pressed', p === btn ? 'true' : 'false');
        });
      }
      apply();
    });
  });

  search.addEventListener('input', apply);

  root.addEventListener('click', async (event) => {
    const copyBtn = event.target.closest('[data-copy]');
    if (copyBtn) {
      const ok = await copyText(copyBtn.dataset.copy);
      toast(ok ? 'Link copied' : 'Could not copy the link');
      return;
    }
    const saveBtn = event.target.closest('[data-save]');
    if (!saveBtn) return;
    const id = saveBtn.dataset.save;
    if (saved.has(id)) saved.delete(id);
    else saved.add(id);
    writeSaved([...saved]);
    saveBtn.setAttribute('aria-pressed', saved.has(id) ? 'true' : 'false');
    saveBtn.textContent = saved.has(id) ? 'Saved' : 'Save';
    apply();
  });

  $$('[data-save]', root).forEach((btn) => {
    const on = saved.has(btn.dataset.save);
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    btn.textContent = on ? 'Saved' : 'Save';
  });

  apply();
}

document.addEventListener('DOMContentLoaded', initLibrary);
