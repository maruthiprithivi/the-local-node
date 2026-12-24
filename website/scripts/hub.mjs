import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const root = path.resolve(import.meta.dirname, '..');
const repo = path.resolve(root, '..');

const load = async (rel) => import(pathToFileURL(path.join(root, rel)).href);

const escape = (value) => String(value)
  .replaceAll('&', '&amp;')
  .replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;')
  .replaceAll('"', '&quot;');

const FORBIDDEN = [
  /controlzero/i,
  /agent defenders/i,
  /agentdefenders/i,
];

const ALLOWED_HOSTS = new Set([
  'thelocalnode.dev',
  'github.com',
  'www.youtube.com',
  'youtube.com',
  'youtu.be',
  'blog.graphers.io',
  'www.linkedin.com',
  'x.com',
  'old.reddit.com',
  'www.reddit.com',
  'fonts.googleapis.com',
  'fonts.gstatic.com',
]);

function assertSafe(html, file) {
  for (const pattern of FORBIDDEN) {
    if (pattern.test(html)) throw new Error(`${file} contains a forbidden brand string`);
  }
  for (const [, href] of html.matchAll(/\b(?:href|data-copy)="(https?:\/\/[^"]+)"/g)) {
    const host = new URL(href).hostname;
    if (!ALLOWED_HOSTS.has(host)) throw new Error(`${file} has unexpected host ${host} in ${href}`);
  }
}

function page({ title, description, current, body }) {
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>${escape(title)}</title>
  <meta name="description" content="${escape(description)}">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
  <link rel="icon" href="/hub/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="/hub/hub.css">
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <div class="wrap">
    <header class="top">
      <a class="brand" href="/">The Local Node</a>
      <nav class="nav" aria-label="Hub">
        <a href="/learnings/"${current === 'learnings' ? ' aria-current="page"' : ''}>Learnings</a>
        <a href="/series/context-engine/"${current === 'series' ? ' aria-current="page"' : ''}>Context Engine</a>
        <a href="/benchmarks/"${current === 'benchmarks' ? ' aria-current="page"' : ''}>Benchmarks</a>
        <a href="/ai-field-engineer/">AI Field Engineer</a>
        <a href="https://github.com/maruthiprithivi/the-local-node">GitHub</a>
      </nav>
    </header>
    <main id="main">${body}</main>
    <footer>
      Maruthi Prithivirajan · The Local Node. Measurements come from the public repro kits.
      Run them on your own hardware; published numbers may not transfer.
    </footer>
  </div>
  <div id="toast" class="toast" role="status" aria-live="polite"></div>
  <script src="/hub/hub.js" defer></script>
</body>
</html>`;
}

function chips(group, items, allLabel) {
  const all = `<button type="button" class="chip" data-filter="${group}" data-value="all" aria-pressed="true">${escape(allLabel)}</button>`;
  return all + items.map((item) => {
    const value = typeof item === 'string' ? item : item.id;
    const label = typeof item === 'string' ? item : item.label;
    return `<button type="button" class="chip" data-filter="${group}" data-value="${escape(value)}" aria-pressed="false">${escape(label)}</button>`;
  }).join('');
}

function learningCard(item, formatLabels) {
  const search = [
    item.title, item.takeaway, item.seriesLabel, item.topics.join(' '),
    item.measurements.map((m) => `${m.label} ${m.value}`).join(' '),
    item.links.map((l) => l.label).join(' '),
  ].join(' ').toLowerCase();
  const measures = item.measurements.map((m) => `<li>
      <strong>${escape(m.label)}</strong>
      <span>${escape(m.value)}</span>
      <span class="src">${escape(m.source)}</span>
    </li>`).join('');
  const links = item.links.map((link) => `<a class="piece" href="${escape(link.url)}">${escape(link.label)}</a>`).join('');
  const anchor = `/learnings/#${item.id}`;
  return `<article class="card" id="${escape(item.id)}" data-learning
      data-topics="${escape(item.topics.join('|'))}"
      data-series="${escape(item.series)}"
      data-formats="${escape(item.formats.join('|'))}"
      data-search="${escape(search)}">
      <p class="kicker">${escape(item.seriesLabel)}</p>
      <h2><a href="#${escape(item.id)}">${escape(item.title)}</a></h2>
      <p class="takeaway">${escape(item.takeaway)}</p>
      <div class="tags">${item.topics.map((t) => `<span class="tag">${escape(t)}</span>`).join('')}${item.formats.map((f) => `<span class="tag">${escape(formatLabels[f])}</span>`).join('')}</div>
      <ul class="measures">${measures}</ul>
      <div class="links">${links}</div>
      <p class="note">${escape(item.reproduceNote)}</p>
      <div class="actions">
        <a class="btn" href="${escape(item.reproUrl)}">Open GitHub repro kit</a>
        <button type="button" class="btn" data-copy="${escape(item.reproUrl)}" data-copied="Copied GitHub repro link">Copy GitHub repro link</button>
        <button type="button" class="btn" data-copy="https://thelocalnode.dev${escape(anchor)}" data-copied="Copied bookmark link">Copy section link</button>
      </div>
    </article>`;
}

function learningsPage(data) {
  const { learnings, TOPICS, FORMATS, FORMAT_LABELS, SERIES } = data;
  const body = `
    <section class="hero">
      <p class="kicker">Learnings</p>
      <h1>Bookmark the measurement, not the thread.</h1>
      <p class="dek">Verified lab notes, hardware numbers, and runnable GitHub kits. Filter by topic, series, or format. Every figure is taken from the public episode files.</p>
    </section>
    <form class="toolbar" role="search" onsubmit="return false">
      <label class="skip" for="q">Search learnings</label>
      <input class="search" id="q" type="search" placeholder="Search takeaways, numbers, kits…" autocomplete="off">
      <div class="filter-row"><span>Topic</span>${chips('topic', TOPICS, 'All topics')}</div>
      <div class="filter-row"><span>Series</span>${chips('series', SERIES, 'All series')}</div>
      <div class="filter-row"><span>Format</span>${chips('format', FORMATS.map((id) => ({ id, label: FORMAT_LABELS[id] })), 'All formats')}</div>
      <p class="meta-line" id="count">${learnings.length} of ${learnings.length} learnings</p>
    </form>
    <div class="grid" id="catalog">
      ${learnings.map((item) => learningCard(item, FORMAT_LABELS)).join('\n')}
    </div>
    <p class="empty" id="empty" hidden>No learnings match those filters.</p>`;
  return page({
    title: 'Learnings · The Local Node',
    description: 'Searchable engineering learnings, verified measurements, and runnable GitHub repro kits from The Local Node.',
    current: 'learnings',
    body,
  });
}

function seriesPage(series) {
  const episodes = series.episodes.map((ep) => {
    const measures = ep.measurements.map((m) => `<li>
        <strong>${escape(m.label)}</strong>
        <span>${escape(m.value)}</span>
        <span class="src">${escape(m.source)}</span>
      </li>`).join('');
    const pieces = ep.pieces.map((p) => `<a class="piece" href="${escape(p.url)}">${escape(p.label)}</a>`).join('');
    const learning = ep.learningId ? `<a class="btn" href="/learnings/#${escape(ep.learningId)}">Open learning card</a>` : '';
    return `<article class="card episode" id="${escape(ep.id)}">
      <p class="kicker">${escape(ep.kicker)} · <span class="status ${escape(ep.status)}">${escape(ep.status)}</span></p>
      <h2><a href="#${escape(ep.id)}">${escape(ep.title)}</a></h2>
      <p class="takeaway">${escape(ep.summary)}</p>
      ${measures ? `<ul class="measures">${measures}</ul>` : ''}
      ${pieces ? `<div class="links">${pieces}</div>` : '<p class="note">Roadmap slot. No live URL yet.</p>'}
      <div class="actions">
        ${learning}
        <button type="button" class="btn" data-copy="https://thelocalnode.dev/series/context-engine/#${escape(ep.id)}" data-copied="Copied section link">Copy section link</button>
      </div>
    </article>`;
  }).join('\n');

  const body = `
    <section class="hero">
      <p class="kicker">Series</p>
      <h1>${escape(series.title)}</h1>
      <p class="dek">${escape(series.dek)}</p>
      <div class="actions" style="margin-top:1rem">
        <a class="btn" href="${escape(series.kitUrl)}">Open the context-layer kit</a>
        <button type="button" class="btn" data-copy="${escape(series.kitUrl)}" data-copied="Copied GitHub repro link">Copy GitHub repro link</button>
        <a class="btn" href="/learnings/?series=context-engine">Filter learnings</a>
      </div>
    </section>
    ${episodes}`;
  return page({
    title: 'Context Engine series · The Local Node',
    description: 'Context Engine series hub: pgvector, Loom, and upcoming episodes, with verified measurements and repro kits.',
    current: 'series',
    body,
  });
}

function benchmarksPage(rows) {
  const kits = [...new Set(rows.map((r) => r.kit))];
  const bodyRows = rows.map((row) => `<tr id="${escape(row.id)}" data-kit="${escape(row.kit)}" data-search="${escape(`${row.kit} ${row.measurement} ${row.setup} ${row.result} ${row.source}`.toLowerCase())}">
      <td>${escape(row.kit)}</td>
      <td>${escape(row.measurement)}</td>
      <td>${escape(row.setup)}</td>
      <td>${escape(row.result)}</td>
      <td><code>${escape(row.source)}</code></td>
      <td>
        <a href="${escape(row.reproUrl)}">Repro kit</a><br>
        <button type="button" class="btn" data-copy="${escape(row.reproUrl)}" data-copied="Copied GitHub repro link">Copy link</button>
        <p class="note">${escape(row.reproduce)}</p>
      </td>
    </tr>`).join('\n');

  const body = `
    <section class="hero">
      <p class="kicker">Benchmarks</p>
      <h1>Reproduce the number on your own hardware.</h1>
      <p class="dek">Hardware and inference measurements pulled from episode RESULTS.md, README.md, WRITEUP.md, and runs/*.csv. Absolute times will move on another machine. Token hit counts and pass/fail scores are the figures to check first.</p>
    </section>
    <form class="toolbar" role="search" onsubmit="return false">
      <label class="skip" for="bq">Search benchmarks</label>
      <input class="search" id="bq" type="search" placeholder="Search kits, setups, numbers…" autocomplete="off">
      <div class="filter-row"><span>Kit</span>
        <button type="button" class="chip" data-kit-filter="all" aria-pressed="true">All kits</button>
        ${kits.map((kit) => `<button type="button" class="chip" data-kit-filter="${escape(kit)}" aria-pressed="false">${escape(kit)}</button>`).join('')}
      </div>
      <p class="meta-line" id="bcount">${rows.length} of ${rows.length} measurements</p>
    </form>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Kit</th>
            <th>Measurement</th>
            <th>Setup</th>
            <th>Verified result</th>
            <th>Source</th>
            <th>Reproduce on your own hardware</th>
          </tr>
        </thead>
        <tbody id="bench">${bodyRows}</tbody>
      </table>
    </div>
    <p class="empty" id="bempty" hidden>No measurements match those filters.</p>
    <script>
      (() => {
        const rows = [...document.querySelectorAll('#bench tr')];
        const q = document.getElementById('bq');
        const count = document.getElementById('bcount');
        const empty = document.getElementById('bempty');
        let kit = 'all';
        const apply = () => {
          const needle = (q.value || '').trim().toLowerCase();
          let shown = 0;
          for (const row of rows) {
            const ok = (kit === 'all' || row.dataset.kit === kit) && (!needle || row.dataset.search.includes(needle));
            row.hidden = !ok;
            if (ok) shown += 1;
          }
          count.textContent = shown + ' of ' + rows.length + ' measurements';
          empty.hidden = shown !== 0;
        };
        q.addEventListener('input', apply);
        document.querySelectorAll('[data-kit-filter]').forEach((btn) => {
          btn.addEventListener('click', () => {
            kit = btn.getAttribute('data-kit-filter');
            document.querySelectorAll('[data-kit-filter]').forEach((el) => el.setAttribute('aria-pressed', el === btn ? 'true' : 'false'));
            apply();
          });
        });
      })();
    </script>`;
  return page({
    title: 'Benchmarks · The Local Node',
    description: 'Verified local inference and hardware measurements with exact GitHub reproduction links.',
    current: 'benchmarks',
    body,
  });
}

function assertSources(learnings, benchmarks, series) {
  const missing = [];
  const check = (rel) => {
    for (const part of rel.split(';').map((s) => s.trim()).filter(Boolean)) {
      if (!fs.existsSync(path.join(repo, part))) missing.push(part);
    }
  };
  for (const item of learnings) {
    for (const source of item.sources) check(source);
    for (const m of item.measurements) check(m.source);
  }
  for (const row of benchmarks) check(row.source);
  for (const ep of series.episodes) {
    for (const m of ep.measurements) check(m.source);
  }
  if (missing.length) throw new Error(`Missing source files:\n${missing.join('\n')}`);
}

export async function buildHub(output) {
  const learningsMod = await load('src/data/learnings.ts');
  const benchMod = await load('src/data/benchmarks.ts');
  const seriesMod = await load('src/data/series.ts');
  assertSources(learningsMod.learnings, benchMod.benchmarks, seriesMod.contextEngineSeries);

  const pages = {
    'learnings/index.html': learningsPage(learningsMod),
    'series/context-engine/index.html': seriesPage(seriesMod.contextEngineSeries),
    'benchmarks/index.html': benchmarksPage(benchMod.benchmarks),
  };

  fs.mkdirSync(path.join(output, 'hub'), { recursive: true });
  fs.copyFileSync(path.join(root, 'src/hub/hub.css'), path.join(output, 'hub/hub.css'));
  fs.copyFileSync(path.join(root, 'src/hub/hub.js'), path.join(output, 'hub/hub.js'));
  fs.copyFileSync(path.join(root, 'ai-field-engineer/public/favicon.svg'), path.join(output, 'hub/favicon.svg'));

  for (const [rel, html] of Object.entries(pages)) {
    assertSafe(html, rel);
    const dest = path.join(output, rel);
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.writeFileSync(dest, html);
  }
}
