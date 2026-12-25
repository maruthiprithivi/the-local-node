import fs from 'node:fs';
import path from 'node:path';
import { CHANNELS, SITE, esc, line, page, prettyDate, top } from '../src/parts.mjs';

const root = path.resolve(import.meta.dirname, '..');
const output = path.join(root, 'dist');

const readJson = (file) => JSON.parse(fs.readFileSync(path.join(root, file), 'utf8'));
const library = readJson('src/data/library.json');
const channels = readJson('src/data/channels.json');
const { learnings, SERIES, TOPICS, FORMATS, FORMAT_LABELS } = readJson('src/data/learnings.json');
const { benchmarks } = readJson('src/data/benchmarks.json');
const { contextEngineSeries } = readJson('src/data/series.json');
const catalog = await import('../src/data/catalog.mjs');

const FORBIDDEN = [/controlzero/i, /agent defenders/i, /agentdefenders/i, /\bMira\b/, /\bTheo\b/, /\bBolt\b/];

const TONE = {
  'KV Cache': 'mint',
  'Context Engine': 'sky',
  'Local Inference': 'sun',
  Sandboxes: 'coral',
  'Multi-Agent': 'paper',
  Medium: 'sun',
  YouTube: 'coral',
  LinkedIn: 'sky',
  X: 'ink',
  Reddit: 'coral',
  GitHub: 'mint',
  live: 'mint',
  kit: 'sun',
  upcoming: 'paper',
};

// Compact hero callouts copied from measurements already stored in learnings.json / benchmarks.json.
const HERO = {
  'kv-cache-formula-vs-gpu': { value: '2.475 GB', caption: 'GPU growth, qwen3.8 shortest to longest rung' },
  'prefix-reuse-3way': { value: '9.78x', caption: 'SGLang 4096-token prefix, repeated request' },
  'prefix-reuse-stock-followup': { value: '34.5 s', caption: 'Ollama first request after a 330-second idle gap' },
  'prefix-reuse-nvfp4': { value: '11.26×', caption: 'SGLang NVFP4 cold/repeated TTFT at 4096 tokens' },
  'prompt-trim-qwen-code': { value: '10/10', caption: 'Strict pass rate at p100, p60, and p30' },
  'lfm3-tool-loop': { value: '11.5', caption: 'Median chained tool calls before first deviation' },
  'super-agent-vs-single-session': { value: '15/15', caption: 'Hidden-test pass rate, both modes' },
  'sandcastle-local-run': { value: '5/5', caption: 'Series C npm test after the local 27B run' },
  'session-logs-hidden-retry': { value: '17.7%', caption: 'Hidden substantive retry among done claims' },
  'context-engine-ep1-pgvector': { value: '115/115', caption: 'Read-backs after delete, 0 leaked facts' },
  'context-engine-ep2-loom': { value: '19/20', caption: 'Strict stale flag after a code change' },
  'redis-semantic-cache': { value: '22.5%', caption: 'Hit rate at cosine 0.80, 54/240' },
};

const CHARTS = {
  'kv-cache-formula-vs-gpu': [
    { label: 'Formula', n: 2.114, display: '2.114 GB' },
    { label: 'GPU', n: 2.475, display: '2.475 GB', tone: 'alt' },
    { label: 'Ollama', n: 0.268, display: '0.268 GB', tone: 'warn' },
  ],
  'prefix-reuse-3way': [
    { label: 'Cold', n: 0.6245, display: '0.6245 s' },
    { label: 'Repeat', n: 0.0639, display: '0.0639 s', tone: 'alt' },
  ],
  'prefix-reuse-stock-followup': [
    { label: 'Idle 1', n: 34.5, display: '34.5 s', tone: 'warn' },
    { label: 'Idle 2', n: 34.6, display: '34.6 s', tone: 'warn' },
    { label: 'Idle 3', n: 33.3, display: '33.3 s', tone: 'warn' },
  ],
  'prefix-reuse-nvfp4': [
    { label: 'Cold', n: 1.6746, display: '1.6746 s' },
    { label: 'Repeat', n: 0.1488, display: '0.1488 s', tone: 'alt' },
  ],
  'prompt-trim-qwen-code': [
    { label: 'p100', n: 10, display: '10/10', tone: 'alt' },
    { label: 'p60', n: 10, display: '10/10', tone: 'alt' },
    { label: 'p30', n: 10, display: '10/10', tone: 'alt' },
    { label: 'pmin', n: 9, display: '9/10' },
  ],
  'lfm3-tool-loop': [
    { label: 'Q4_K_M', n: 179.8, display: '179.8', tone: 'alt' },
    { label: 'Q8_0', n: 122.9, display: '122.9' },
    { label: 'BF16', n: 70.6, display: '70.6' },
  ],
  'super-agent-vs-single-session': [
    { label: 'Mode a', n: 347, display: '347 s' },
    { label: 'Mode b', n: 181, display: '181 s', tone: 'alt' },
  ],
  'session-logs-hidden-retry': [
    { label: 'Retry', n: 161, display: '161/909', tone: 'warn' },
    { label: 'Error', n: 0, display: '0/909', tone: 'alt' },
    { label: 'Unrun', n: 5, display: '5/724' },
  ],
  'context-engine-ep1-pgvector': [
    { label: 'Read-back', n: 115, display: '115/115', tone: 'alt' },
    { label: 'Fresh', n: 35, display: '35/35', tone: 'alt' },
    { label: 'Identity', n: 15, display: '15/35' },
    { label: 'Flip', n: 0, display: '0/20', tone: 'warn' },
  ],
  'context-engine-ep2-loom': [
    { label: 'Stale', n: 19, display: '19/20', tone: 'alt' },
    { label: 'Rename', n: 9, display: '9/10' },
    { label: 'Body', n: 10, display: '10/10', tone: 'alt' },
    { label: 'Control', n: 0, display: '0/20' },
  ],
  'redis-semantic-cache': [
    { label: 'Hits', n: 54, display: '54/240' },
    { label: 'False', n: 17, display: '17/260', tone: 'warn' },
    { label: 'Intent', n: 150, display: '150/240', tone: 'alt' },
  ],
};

function write(file, contents) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, contents);
}

function assertClean(label, value) {
  const blob = typeof value === 'string' ? value : JSON.stringify(value);
  for (const rule of FORBIDDEN) {
    if (rule.test(blob)) throw new Error(`${label} contains a forbidden string`);
  }
}

function copyDir(from, to) {
  fs.mkdirSync(to, { recursive: true });
  for (const item of fs.readdirSync(from, { withFileTypes: true })) {
    const src = path.join(from, item.name);
    const dest = path.join(to, item.name);
    if (item.isDirectory()) copyDir(src, dest);
    else fs.copyFileSync(src, dest);
  }
}

function clip(text, n = 1) {
  const parts = String(text).split(/(?<=\.)\s+/).filter(Boolean);
  return parts.slice(0, n).join(' ');
}

const BENCH_HERO = {
  'kv-qwen-formula': { value: '2.475 GB', caption: 'GPU growth, qwen3.8 shortest to longest rung' },
  'kv-llama-linux': { value: '0.330 GB', caption: 'GPU growth, llama3.2:1b shortest to longest rung' },
  'kv-qwen-csv-ends': { value: '2147483648', caption: 'predicted_kv_bytes at num_ctx 32768' },
  'kv-llama-mac-rss': { value: '465240064', caption: 'process_rss_bytes at num_ctx 8192' },
  'prefix-3way-vllm-256': { value: '0.0000', caption: 'Hit fraction, vLLM 256-token prefix, reuse shown: no' },
  'prefix-3way-ollama-4096': { value: '0.5009', caption: 'Hit fraction, Ollama 4096-token prefix, cached 2055 of 4103' },
  'prompt-trim-tokens': { value: '8,324', caption: 'First-request prompt tokens at the minimal prompt' },
  'sandcastle-series': { value: '5/5', caption: 'Series C npm test after the local 27B run' },
  'prefix-3way-sglang-4096': { value: '9.78x', caption: 'SGLang 4096-token prefix, repeated request' },
  'prefix-followup-ollama-idle': { value: '34.5 s', caption: 'Ollama first request after a 330-second idle gap' },
  'prefix-nvfp4-sglang': { value: '11.26×', caption: 'SGLang NVFP4 cold/repeated TTFT at 4096 tokens' },
  'prompt-trim-pass': { value: '10/10', caption: 'Strict pass rate at p100, p60, and p30' },
  'lfm3-decode': { value: '179.8', caption: 'Q4_K_M decode tok/s, llama-bench tg128' },
  'lfm3-tool-loop': { value: '11.5', caption: 'Median chained tool calls before first deviation' },
  'super-agent-wall': { value: '15/15', caption: 'Hidden-test pass rate, both modes' },
  'session-logs-hidden-retry': { value: '17.7%', caption: 'Hidden substantive retry among done claims' },
  'pgvector-readbacks': { value: '115/115', caption: 'Read-backs after delete, 0 leaked facts' },
  'pgvector-hr-stock': { value: '657/657', caption: 'Read-backs, 0 leaked facts' },
  'loom-stale': { value: '19/20', caption: 'Strict stale flag after a code change' },
  'loom-retrieval': { value: '27/30', caption: 'Loom hybrid file@5, Set A' },
  'redis-cache-080': { value: '22.5%', caption: 'Hit rate at cosine 0.80, 54/240' },
};

const BENCH_CHARTS = {
  'kv-qwen-formula': [
    { label: 'Formula', n: 2.114, display: '2.114 GB' },
    { label: 'GPU', n: 2.475, display: '2.475 GB', tone: 'alt' },
    { label: 'Ollama', n: 0.268, display: '0.268 GB', tone: 'warn' },
  ],
  'kv-llama-linux': [
    { label: 'Formula', n: 0.252, display: '0.252 GB' },
    { label: 'GPU', n: 0.33, display: '0.330 GB', tone: 'alt' },
  ],
  'prefix-3way-sglang-4096': [
    { label: 'Cold', n: 0.6245, display: '0.6245 s' },
    { label: 'Repeat', n: 0.0639, display: '0.0639 s', tone: 'alt' },
  ],
  'prefix-3way-vllm-256': [
    { label: 'Cold', n: 0.0846, display: '0.0846 s' },
    { label: 'Repeat', n: 0.0789, display: '0.0789 s' },
  ],
  'prefix-3way-ollama-4096': [
    { label: 'Cold', n: 0.9649, display: '0.9649 s' },
    { label: 'Repeat', n: 0.4832, display: '0.4832 s', tone: 'alt' },
  ],
  'prefix-followup-ollama-idle': [
    { label: 'Idle 1', n: 34.5, display: '34.5 s', tone: 'warn' },
    { label: 'Idle 2', n: 34.6, display: '34.6 s', tone: 'warn' },
    { label: 'Idle 3', n: 33.3, display: '33.3 s', tone: 'warn' },
  ],
  'prefix-nvfp4-sglang': [
    { label: 'Cold', n: 1.6746, display: '1.6746 s' },
    { label: 'Repeat', n: 0.1488, display: '0.1488 s', tone: 'alt' },
  ],
  'prompt-trim-pass': [
    { label: 'p100', n: 10, display: '10/10', tone: 'alt' },
    { label: 'p60', n: 10, display: '10/10', tone: 'alt' },
    { label: 'p30', n: 10, display: '10/10', tone: 'alt' },
    { label: 'pmin', n: 9, display: '9/10' },
  ],
  'lfm3-decode': [
    { label: 'Q4_K_M', n: 179.8, display: '179.8', tone: 'alt' },
    { label: 'Q8_0', n: 122.9, display: '122.9' },
    { label: 'BF16', n: 70.6, display: '70.6' },
  ],
  'super-agent-wall': [
    { label: 'Mode a', n: 347, display: '347 s' },
    { label: 'Mode b', n: 181, display: '181 s', tone: 'alt' },
  ],
  'session-logs-hidden-retry': [
    { label: 'Retry', n: 161, display: '161/909', tone: 'warn' },
    { label: 'Error', n: 0, display: '0/909', tone: 'alt' },
    { label: 'Unrun', n: 5, display: '5/724' },
  ],
  'pgvector-readbacks': [
    { label: 'Read-back', n: 115, display: '115/115', tone: 'alt' },
    { label: 'Fresh', n: 35, display: '35/35', tone: 'alt' },
    { label: 'Identity', n: 15, display: '15/35' },
    { label: 'Flip', n: 0, display: '0/20', tone: 'warn' },
  ],
  'loom-stale': [
    { label: 'Stale', n: 19, display: '19/20', tone: 'alt' },
    { label: 'Rename', n: 9, display: '9/10' },
    { label: 'Body', n: 10, display: '10/10', tone: 'alt' },
    { label: 'Control', n: 0, display: '0/20' },
  ],
  'loom-retrieval': [
    { label: 'Hybrid', n: 27, display: '27/30', tone: 'alt' },
    { label: 'Vector', n: 28, display: '28/30', tone: 'alt' },
    { label: 'Lexical', n: 14, display: '14/30' },
    { label: 'Ripgrep', n: 26, display: '26/30' },
  ],
  'redis-cache-080': [
    { label: 'Hits', n: 54, display: '54/240' },
    { label: 'False', n: 17, display: '17/260', tone: 'warn' },
  ],
};

function tagList(labels) {
  return `<ul class="tags">${labels.map((t) => `<li class="tag tone-${TONE[t] || 'paper'}">${esc(t)}</li>`).join('')}</ul>`;
}

function miniBars(rows, aria) {
  if (!rows?.length) return '';
  const max = Math.max(...rows.map((r) => r.n), 0.0001);
  const h = 10 + rows.length * 26;
  const bars = rows.map((r, i) => {
    const y = 4 + i * 26;
    const w = Math.max(r.n ? 6 : 2, Math.round((r.n / max) * 150));
    return `<text x="0" y="${y + 13}">${esc(r.label)}</text><rect class="mini-bar${r.tone ? ` ${r.tone}` : ''}" x="78" y="${y}" width="${w}" height="16" rx="2"></rect><text class="mini-val" x="${84 + w}" y="${y + 13}">${esc(r.display)}</text>`;
  }).join('');
  return `<svg class="mini-chart" viewBox="0 0 340 ${h}" role="img" aria-label="${esc(aria)}">${bars}</svg>`;
}

function carousel(id, label, slides) {
  return `<div class="carousel" data-carousel>
    <div class="carousel-head">
      <p class="fine" id="${esc(id)}-label">${esc(label)}</p>
      <div class="carousel-ctrl">
        <button class="round" type="button" data-carousel-prev aria-controls="${esc(id)}-track" aria-label="Previous">‹</button>
        <button class="round" type="button" data-carousel-next aria-controls="${esc(id)}-track" aria-label="Next">›</button>
      </div>
    </div>
    <div class="carousel-track" id="${esc(id)}-track" tabindex="0" role="region" aria-labelledby="${esc(id)}-label">${slides}</div>
    <div class="carousel-dots" data-carousel-dots></div>
  </div>`;
}

function slide(html) {
  return `<div class="carousel-slide">${html}</div>`;
}

function learningCard(item, { filter = false } = {}) {
  const hero = HERO[item.id] || { value: item.measurements[0]?.value || '', caption: item.measurements[0]?.label || '' };
  const search = [item.title, item.takeaway, item.topics.join(' '), item.seriesLabel, item.formats.join(' ')].join(' ');
  const attrs = filter
    ? ` data-filter-item data-id="${esc(item.id)}" data-topic="${esc(item.topics.join('|'))}" data-series="${esc(item.series)}" data-format="${esc(item.formats.join('|'))}" data-search="${esc(search)}"`
    : '';
  return `<article class="vcard" id="${esc(item.id)}"${attrs}>
    <p class="kicker">${esc(item.seriesLabel)}</p>
    ${tagList(item.topics)}
    <h2>${esc(item.title)}</h2>
    <p class="hero-metric"><b>${esc(hero.value)}</b><span>${esc(hero.caption)}</span></p>
    ${miniBars(CHARTS[item.id], `${item.title} measurements`)}
    <p class="sum">${esc(clip(item.takeaway))}</p>
    <p class="fine">Source: ${esc(item.measurements[0]?.source || item.sources[0])}</p>
    <div class="actions">
      <a class="btn small" href="${esc(item.reproUrl)}">Open the repro kit</a>
      <button class="btn second small" type="button" data-copy="${esc(item.reproUrl)}">Copy kit link</button>
      ${item.links.slice(0, 2).map((l) => `<a class="txt" href="${esc(l.url)}">${esc(l.label)}</a>`).join('')}
    </div>
  </article>`;
}

function libraryCard(item, { filter = false } = {}) {
  const search = [item.title, item.takeaway, item.platform, item.tags.join(' ')].join(' ');
  const attrs = filter
    ? ` data-filter-item data-id="${esc(item.id)}" data-platform="${esc(item.platform)}" data-search="${esc(search)}"`
    : '';
  return `<article class="vcard"${attrs}>
    <p class="kicker"><time datetime="${esc(item.date)}">${esc(prettyDate(item.date))}</time></p>
    ${tagList([item.platform, ...item.tags.slice(0, 2)])}
    <h2><a href="${esc(item.url)}">${esc(item.title)}</a></h2>
    <p class="sum">${esc(clip(item.takeaway))}</p>
    <div class="actions">
      <a class="btn small" href="${esc(item.url)}">Open on ${esc(item.platform)}</a>
      <button class="btn second small" type="button" data-copy="${esc(item.url)}">Copy link</button>
      ${filter ? `<button class="btn second small" type="button" data-save="${esc(item.id)}" aria-pressed="false">Save</button>` : ''}
      ${item.repro ? `<a class="txt" href="${esc(item.repro)}">Repro kit</a>` : ''}
    </div>
  </article>`;
}

function benchmarkKind(kit) {
  if (kit.startsWith('01-kv') || kit.includes('prefix')) return 'inference';
  if (kit.startsWith('context-layer')) return 'context';
  return 'harness';
}

function benchmarkCard(b) {
  const kind = benchmarkKind(b.kit);
  const hero = BENCH_HERO[b.id] || { value: b.result.split(/[,;]/)[0].trim(), caption: b.measurement };
  return `<article class="vcard" data-filter-item data-kit="${esc(b.kit)}" data-kind="${esc(kind)}" data-search="${esc([b.kit, b.measurement, b.setup, b.result, b.source].join(' '))}">
    <p class="kicker">${esc(b.kit)}</p>
    ${tagList([kind === 'inference' ? 'Local Inference' : kind === 'context' ? 'Context Engine' : 'Sandboxes'])}
    <h2>${esc(b.measurement)}</h2>
    <p class="hero-metric${String(hero.value).length > 12 ? ' long' : ''}"><b>${esc(hero.value)}</b><span>${esc(hero.caption)}</span></p>
    ${miniBars(BENCH_CHARTS[b.id], `${b.measurement} measurements`)}
    <p class="sum">${esc(clip(b.result, 1))}</p>
    <p class="fine">Source: ${esc(b.source)}</p>
    <div class="actions">
      <a class="btn small" href="${esc(b.reproUrl)}">Reproduce</a>
    </div>
  </article>`;
}

function seriesCard(ep) {
  const hero = ep.measurements[0];
  return `<article class="vcard" id="${esc(ep.id)}">
    <p class="kicker">${esc(ep.kicker)}</p>
    ${tagList([ep.status])}
    <h2>${esc(ep.title)}</h2>
    ${hero ? `<p class="hero-metric"><b>${esc(hero.value.split(',')[0])}</b><span>${esc(hero.label)}</span></p>` : ''}
    <p class="sum">${esc(clip(ep.summary))}</p>
    ${hero ? `<p class="fine">Source: ${esc(hero.source)}</p>` : ''}
    <div class="actions">${ep.pieces.slice(0, 3).map((p) => `<a class="txt" href="${esc(p.url)}">${esc(p.label)}</a>`).join('')}${ep.learningId ? `<a class="txt" href="/learnings/#${esc(ep.learningId)}">Open the learning</a>` : ''}</div>
  </article>`;
}

function homePage() {
  const latest = [...library.items].sort((a, b) => b.date.localeCompare(a.date)).slice(0, 8);
  const videos = library.items.filter((i) => i.platform === 'YouTube').sort((a, b) => b.date.localeCompare(a.date));
  const featured = learnings.filter((l) => HERO[l.id]).slice(0, 8);
  const takeaways = [
    benchmarks.find((b) => b.id === 'kv-qwen-formula'),
    benchmarks.find((b) => b.id === 'prefix-3way-sglang-4096'),
    benchmarks.find((b) => b.id === 'pgvector-readbacks'),
    benchmarks.find((b) => b.id === 'loom-stale'),
    benchmarks.find((b) => b.id === 'session-logs-hidden-retry'),
    benchmarks.find((b) => b.id === 'redis-cache-080'),
  ].filter(Boolean);

  return page({
    title: 'home',
    path: '/',
    desc: SITE.tagline,
    body: `
<div class="field has-line hero" data-theme="atlas">
  ${line('graph')}
  ${top('/', false)}
  <div class="wrap in" id="main">
    <h1 class="display">Learn by <span class="wavy">building</span></h1>
    <p class="lead">Practical local AI, measured on real hardware. Every claim on this site points at runnable code.</p>
    <div class="go"><a class="btn" href="/learnings/">Open the learnings</a><a class="txt" href="/benchmarks/">See the measured numbers</a></div>
    <div class="metric-row">
      <div class="metric-tile"><b>2.475 GB</b><span>GPU growth on the qwen3.8 KV sweep</span></div>
      <div class="metric-tile"><b>9.78x</b><span>SGLang repeated 4096-token prefix</span></div>
      <div class="metric-tile"><b>115/115</b><span>pgvector read-backs after delete</span></div>
      <div class="metric-tile"><b>19/20</b><span>Loom strict stale flags</span></div>
    </div>
  </div>
</div>
<main>
<section class="band" id="start-here"><div class="wrap">
  <div class="section-head"><div><h2>Featured episodes</h2><p class="lead">Measured kits from the repository. Each card keeps the source number and a short takeaway.</p></div><a class="txt" href="/learnings/">All learnings</a></div>
  ${carousel('episodes', 'Featured episodes', featured.map((item) => slide(learningCard(item))).join(''))}
</div></section>
<section class="band night" data-theme="signal"><div class="wrap">
  <div class="section-head"><div><h2>Benchmark takeaways</h2><p class="lead">Twenty-one rows copied from episode RESULTS, README, WRITEUP, and CSV files.</p></div><a class="txt" href="/benchmarks/">Open the benchmarks</a></div>
  ${carousel('takeaways', 'Benchmark takeaways', takeaways.map((b) => slide(benchmarkCard(b))).join(''))}
</div></section>
<section class="band paper"><div class="wrap">
  <div class="section-head"><div><h2>Three tracks</h2><p class="lead">Inference, context, and local harnesses. Each track opens a kit in the repository.</p></div></div>
  <div class="card-grid">${catalog.TRACKS.map((track) => {
    const episodes = track.episodeIds.map(catalog.episodeById).filter(Boolean);
    return `<article class="vcard"><p class="kicker">${esc(track.n)}</p><h2>${esc(track.title)}</h2><p class="sum">${esc(clip(track.lede, 2))}</p><ul class="tags">${episodes.slice(0, 3).map((e) => `<li class="tag tone-paper">${esc(e.title)}</li>`).join('')}</ul><div class="actions"><a class="btn small" href="${esc(episodes[0]?.href || '/learnings/')}">Open a kit</a><a class="txt" href="/learnings/">Matching learnings</a></div></article>`;
  }).join('')}</div>
</div></section>
<section class="band"><div class="wrap">
  <div class="section-head"><div><h2>Watch the published runs</h2><p class="lead">Shorts and walkthroughs that point back to the kit that produced the numbers.</p></div><a class="txt" href="/videos/">All videos</a></div>
  ${carousel('videos', 'Published videos', videos.map((item) => slide(libraryCard(item))).join(''))}
</div></section>
<section class="band night" data-theme="signal"><div class="wrap">
  <div class="section-head"><div><h2>Context Engine</h2><p class="lead">${esc(clip(contextEngineSeries.dek, 2))}</p></div><a class="txt" href="/series/context-engine/">Open the series</a></div>
  <div class="flow-mini" aria-hidden="true"><span>Join / move / leave</span><i></i><span>Write memory</span><i></i><span>Read back</span><i></i><span>Score trap axes</span></div>
  <div class="card-grid" style="margin-top:var(--s-6)">${contextEngineSeries.episodes.slice(0, 3).map(seriesCard).join('')}</div>
</div></section>
<section class="band paper"><div class="wrap">
  <div class="section-head"><div><h2>Latest published work</h2><p class="lead">Notes, videos, and lab posts from the verified inventory.</p></div><a class="txt" href="/library/">Open the library</a></div>
  <div class="card-grid">${latest.map((item) => libraryCard(item)).join('')}</div>
</div></section>
</main>`,
  });
}

function learningsPage() {
  const items = [...learnings];
  const filters = `
<div class="hub-filters">
  <label class="inp"><b>Search learnings</b><input data-filter-q type="search" placeholder="KV cache, pgvector, Sandcastle"></label>
  <div class="pills" role="group" aria-label="Topic">${['', ...TOPICS].map((t, i) => `<button type="button" data-filter-key="topic" data-filter-val="${esc(t)}" aria-pressed="${i === 0}">${t || 'All topics'}</button>`).join('')}</div>
  <div class="pills" role="group" aria-label="Series">${['', ...SERIES.map((s) => s.id)].map((id, i) => `<button type="button" data-filter-key="series" data-filter-val="${esc(id)}" aria-pressed="${i === 0}">${id ? SERIES.find((s) => s.id === id).label : 'All series'}</button>`).join('')}</div>
  <div class="pills" role="group" aria-label="Format">${['', ...FORMATS].map((f, i) => `<button type="button" data-filter-key="format" data-filter-val="${esc(f)}" aria-pressed="${i === 0}">${f ? FORMAT_LABELS[f] : 'All formats'}</button>`).join('')}</div>
  <p class="mid" data-filter-count>${items.length} items</p>
</div>`;
  return page({
    title: 'Learnings',
    path: '/learnings/',
    desc: 'Verified lab notes, measurements, and repro kits from The Local Node.',
    body: `
<div class="field has-line head" data-theme="loam">${line('chip', .24)}${top('/learnings/', false)}<div class="wrap in" id="main"><h1>What the runs <span class="wavy">actually showed</span></h1><p class="lead">Twelve verified learnings. Every number names its source file in this repository.</p></div></div>
<main>
<section class="band"><div class="wrap">
  <div class="section-head"><div><h2>Takeaway cards</h2><p class="lead">Swipe or use the arrows. Each card keeps one measured callout.</p></div></div>
  ${carousel('learn-featured', 'Learning takeaways', items.map((item) => slide(learningCard(item))).join(''))}
</div></section>
<section class="band paper"><div class="wrap" data-filter-root>
  ${filters}
  <div class="card-grid">${items.map((item) => learningCard(item, { filter: true })).join('\n')}</div>
  <p class="empty-state" data-filter-empty hidden>Nothing matches that filter. Clear search or pick All.</p>
  <p style="margin-top:var(--s-7)"><a class="txt" href="/series/context-engine/">Open the Context Engine series</a> · <a class="txt" href="/benchmarks/">See the benchmark cards</a></p>
</div></section>
</main>`,
  });
}

function seriesPage() {
  const s = contextEngineSeries;
  return page({
    title: 'Context Engine',
    path: '/series/context-engine/',
    desc: s.dek,
    body: `
<div class="field has-line head" data-theme="harbor">${line('stack', .24)}${top('/series/context-engine/', false)}<div class="wrap in" id="main"><h1>Context <span class="wavy">Engine</span></h1><p class="lead">${esc(s.dek)}</p></div></div>
<main>
<section class="band"><div class="wrap">
  <p><a class="btn" href="${esc(s.kitUrl)}">Open the context-layer kit</a></p>
  <div class="flow-mini" style="margin:var(--s-6) 0"><span>Join / move / leave</span><i></i><span>Write memory</span><i></i><span>Read back</span><i></i><span>Score trap axes</span></div>
  ${carousel('series', 'Context Engine episodes', s.episodes.map((ep) => slide(seriesCard(ep))).join(''))}
</div></section>
<section class="band paper"><div class="wrap">
  <div class="card-grid two">${s.episodes.map(seriesCard).join('\n')}</div>
</div></section>
</main>`,
  });
}

function benchmarksPage() {
  const kinds = [
    ['', 'All kits'],
    ['inference', 'Inference'],
    ['context', 'Context'],
    ['harness', 'Harnesses'],
  ];
  const featured = [
    'kv-qwen-formula',
    'prefix-3way-sglang-4096',
    'pgvector-hr-stock',
    'loom-stale',
    'lfm3-decode',
    'prompt-trim-pass',
  ].map((id) => benchmarks.find((b) => b.id === id)).filter(Boolean);
  return page({
    title: 'Benchmarks',
    path: '/benchmarks/',
    desc: 'Hardware and inference measurements copied from episode results in this repository.',
    body: `
<div class="field has-line head" data-theme="sheet">${line('graph', .24)}${top('/benchmarks/', false)}<div class="wrap in" id="main"><h1>Numbers with a <span class="wavy">source</span></h1><p class="lead">Twenty-one rows copied from episode RESULTS, README, WRITEUP, and CSV files. Absolute times will differ on other hardware.</p></div></div>
<main>
<section class="band night" data-theme="signal"><div class="wrap">
  <div class="section-head"><div><h2>Headline measurements</h2><p class="lead">The same verified rows, shown as cards with the recorded result up front.</p></div></div>
  ${carousel('bench', 'Headline measurements', featured.map((b) => slide(benchmarkCard(b))).join(''))}
</div></section>
<section class="band"><div class="wrap" data-filter-root>
  <div class="hub-filters">
    <label class="inp"><b>Search measurements</b><input data-filter-q type="search" placeholder="SGLang, pgvector, decode"></label>
    <div class="pills" role="group" aria-label="Category">${kinds.map(([k, label], i) => `<button type="button" data-filter-key="kind" data-filter-val="${esc(k)}" aria-pressed="${i === 0}">${label}</button>`).join('')}</div>
    <p class="mid" data-filter-count>${benchmarks.length} items</p>
  </div>
  <div class="card-grid">${benchmarks.map(benchmarkCard).join('\n')}</div>
  <p class="empty-state" data-filter-empty hidden>Nothing matches that filter. Clear search or pick All kits.</p>
</div></section>
</main>`,
  });
}

function libraryPage() {
  const items = [...library.items].sort((a, b) => b.date.localeCompare(a.date) || a.title.localeCompare(b.title));
  const platforms = ['Medium', 'YouTube', 'LinkedIn', 'X', 'Reddit', 'GitHub'];
  return page({
    title: 'Library',
    path: '/library/',
    desc: 'Published Medium, YouTube, LinkedIn, X, Reddit, and GitHub work, with filters and RSS.',
    body: `
<div class="field has-line head" data-theme="loam">${line('out', .24)}${top('/library/', false)}<div class="wrap in" id="main"><h1>Posted <span class="wavy">elsewhere</span></h1><p class="lead">Every published run in one library. Save stays on this device. New items also land in RSS.</p></div></div>
<main>
<section class="band"><div class="wrap">
  ${carousel('library-latest', 'Latest published work', items.slice(0, 8).map((item) => slide(libraryCard(item))).join(''))}
</div></section>
<section class="band paper"><div class="wrap" data-filter-root>
  <div class="hub-filters">
    <label class="inp"><b>Search the library</b><input data-filter-q type="search" placeholder="kv cache, loom, shorts"></label>
    <div class="pills" role="group" aria-label="Platform">${['', ...platforms].map((p, i) => `<button type="button" data-filter-key="platform" data-filter-val="${esc(p)}" aria-pressed="${i === 0}">${p || 'All'}</button>`).join('')}<button type="button" data-filter-saved aria-pressed="false">Saved</button></div>
    <p class="mid" data-filter-count>${items.length} items</p>
  </div>
  <div class="card-grid">${items.map((item) => libraryCard(item, { filter: true })).join('\n')}</div>
  <p class="empty-state" data-filter-empty hidden>Nothing matches that filter. Clear search or pick All.</p>
</div></section>
</main>`,
  });
}

function channelsPage() {
  return page({
    title: 'Channels',
    path: '/channels/',
    desc: 'Where to follow The Local Node: YouTube, Medium, LinkedIn, X, Reddit, and GitHub.',
    body: `
<div class="field has-line head" data-theme="signal">${line('chat', .24)}${top('', false)}<div class="wrap in" id="main"><h1>The same work, <span class="wavy">different feeds</span></h1><p class="lead">Follow one channel, or use the library when you want the whole archive.</p></div></div>
<main class="wrap band"><div class="channel-list">${channels.channels.map((c) => `<article class="vcard"><h2>${esc(c.name)}</h2><p class="meta">${esc(c.handle)}</p><p class="sum">${esc(c.publishes)}</p><p style="margin-top:var(--s-4)"><a class="btn" href="${esc(c.url)}">Open ${esc(c.name)}</a></p></article>`).join('')}</div>
<p style="margin-top:var(--s-7)"><a class="txt" href="/library/">Open the library</a> · <a class="txt" href="/rss.xml">RSS</a></p></main>`,
  });
}

function aboutPage() {
  return page({
    title: 'About',
    path: '/about/',
    desc: `${SITE.author}. Practical local AI, measured on real hardware, with reproducible code for every claim.`,
    body: `
<div class="field has-line head" data-theme="signal">${line('chat', .24)}${top('', false)}<div class="wrap in" id="main"><h1>Make it <span class="wavy">your own</span></h1><p class="lead">${esc(SITE.name)} is ${esc(SITE.author)}'s public hub for practical local AI.</p></div></div>
<main class="post prose">
  <p class="lead">Run the thing. Measure it on real hardware. Publish the code that produced the number.</p>
  <h2>What this site is</h2>
  <p>Episode kits live in the <a href="${SITE.github}">the-local-node</a> repository. Published notes, videos, and lab posts are listed under <a href="/learnings/">Learnings</a>, <a href="/benchmarks/">Benchmarks</a>, <a href="/series/context-engine/">Context Engine</a>, and <a href="/library/">Library</a>.</p>
  <h2>How to read a claim</h2>
  <p>If a number appears here, it comes from a kit in the repository or from a published piece linked on this site. Results come from specific setups and may not transfer to yours. Run the kits only on your own hardware, at your own risk.</p>
  <h2>Official channels</h2>
  <ul>${CHANNELS.map((c) => `<li><a href="${c.href}">${esc(c.label)}</a>, ${esc(c.handle)}</li>`).join('')}</ul>
</main>`,
  });
}

function videosPage() {
  const list = library.items.filter((i) => i.platform === 'YouTube').sort((a, b) => b.date.localeCompare(a.date));
  return page({
    title: 'Videos',
    path: '/videos/',
    desc: 'Published YouTube shorts and walkthroughs from The Local Node.',
    body: `
<div class="field has-line head" data-theme="signal">${line('play', .24)}${top('', false)}<div class="wrap in" id="main"><h1>Watch the run, <span class="wavy">then open the kit</span></h1><p class="lead">Published shorts and walkthroughs. Each video points back to the kit that produced the numbers.</p></div></div>
<main class="wrap band"><div class="card-grid">${list.map((item) => libraryCard(item)).join('')}</div></main>`,
  });
}

function privacyPage() {
  return page({
    title: 'Privacy',
    path: '/privacy/',
    desc: 'What this site stores, where, and how to remove it.',
    body: `
${top('')}
<main id="main" class="post prose">
  <h1>What we keep</h1>
  <p class="lead">Very little, and most of it never leaves your browser.</p>
  <table class="stack"><thead><tr><th>What</th><th>Where it lives</th><th>How to remove it</th></tr></thead><tbody>
  <tr><td>Course progress ticks</td><td>Your browser</td><td>Clear this site's data</td></tr>
  <tr><td>Library items you saved</td><td>Your browser</td><td>Press Save again, or clear this site's data</td></tr>
  <tr><td>Light or dark</td><td>Your browser</td><td>Clear this site's data</td></tr>
  </tbody></table>
  <h2>What we do not do</h2>
  <ul><li>No accounts, no ads, no tracking, no cookies for analytics.</li><li>Links to other platforms are ordinary links. Those places learn nothing until you open one.</li></ul>
  <h2>Questions</h2>
  <p>Ask on <a href="https://www.reddit.com/user/thelocalnode/">Reddit</a> or <a href="${SITE.github}">GitHub</a>.</p>
</main>`,
  });
}

function notFoundPage() {
  return page({
    title: 'Page not found',
    path: '/404.html',
    foot: false,
    cls: 'full',
    desc: 'This page is not here.',
    body: `
<div class="field has-line hero" data-theme="signal">${line('ask', .3)}${top('', false)}<main class="wrap in" id="main"><h1 class="display">This line goes <span class="wavy">nowhere</span></h1><p class="lead">The page moved, or the link has a typo. Search the site, or go back home.</p><div class="go"><button class="btn" type="button" data-find>Search the site</button><a class="txt" href="/">Go home</a></div></main></div>`,
  });
}

function searchIndex() {
  const rows = [
    ['Home', 'Site', '/', 'Practical local AI hub'],
    ['Learnings', 'Learnings', '/learnings/', 'Verified lab notes and measurements'],
    ['Library', 'Library', '/library/', 'Published posts and kits'],
    ['Benchmarks', 'Benchmarks', '/benchmarks/', 'Hardware and inference measurements'],
    ['Videos', 'Videos', '/videos/', 'Published shorts and walkthroughs'],
    ['Context Engine', 'Series', '/series/context-engine/', contextEngineSeries.dek],
    ['About', 'Site', '/about/', SITE.tagline],
    ['Channels', 'Site', '/channels/', 'YouTube Medium LinkedIn X Reddit GitHub'],
    ...learnings.map((l) => [l.title, 'Learning', `/learnings/#${l.id}`, l.takeaway]),
    ...library.items.map((i) => [i.title, i.platform, i.url, i.takeaway]),
    ...benchmarks.map((b) => [b.measurement, `Benchmark, ${b.kit}`, '/benchmarks/', b.result]),
  ];
  return `window.TLN_SEARCH = ${JSON.stringify(rows)};\n`;
}

function rss() {
  const items = [...library.items].sort((a, b) => b.date.localeCompare(a.date)).map((item) => `    <item>
      <title>${esc(item.title)}</title>
      <link>${esc(item.url)}</link>
      <guid isPermaLink="true">${esc(item.url)}</guid>
      <pubDate>${new Date(`${item.date}T12:00:00+08:00`).toUTCString()}</pubDate>
      <category>${esc(item.platform)}</category>
      <description>${esc(item.takeaway)}</description>
    </item>`).join('\n');
  return `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>The Local Node</title>
    <link>${SITE.url}/library/</link>
    <description>${esc(library.site.description)}</description>
    <language>en</language>
    <atom:link href="${SITE.url}/rss.xml" rel="self" type="application/rss+xml"/>
${items}
  </channel>
</rss>
`;
}

function sitemap() {
  const pages = ['/', '/learnings/', '/library/', '/benchmarks/', '/series/context-engine/', '/videos/', '/channels/', '/about/', '/privacy/', '/rss.xml'];
  const latest = [...library.items].sort((a, b) => b.date.localeCompare(a.date))[0]?.date || '2026-12-24';
  return `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${pages.map((loc) => `  <url><loc>${SITE.url}${loc}</loc><lastmod>${latest}</lastmod></url>`).join('\n')}
</urlset>
`;
}

function makeOg() {
  const dest = path.join(output, 'og.png');
  const src = path.join(root, 'site/og.png');
  if (!fs.existsSync(src)) throw new Error('Missing website/site/og.png');
  fs.copyFileSync(src, dest);
}

export function buildSite() {
  assertClean('library', library);
  assertClean('channels', channels);
  assertClean('learnings', learnings);
  assertClean('benchmarks', benchmarks);
  assertClean('series', contextEngineSeries);
  assertClean('catalog', catalog.LEARNINGS);

  copyDir(path.join(root, 'brand'), path.join(output, 'brand'));
  copyDir(path.join(root, 'brand/fonts'), path.join(output, 'fonts'));
  for (const file of ['site.css', 'site.js', 'line.js', 'charts.js', 'hub.css', 'hub.js', 'favicon.svg', 'favicon.ico', 'apple-touch-icon.png', 'icon-192.png', 'icon-512.png']) {
    fs.copyFileSync(path.join(root, 'site', file), path.join(output, file));
  }
  const manifest = JSON.parse(fs.readFileSync(path.join(root, 'site/site.webmanifest'), 'utf8'));
  manifest.icons = manifest.icons.map((icon) => ({ ...icon, src: `/${icon.src.replace(/^\//, '')}` }));
  write(path.join(output, 'site.webmanifest'), JSON.stringify(manifest, null, 2));
  fs.copyFileSync(path.join(root, 'brand/assets/Logos/favicon-32.png'), path.join(output, 'favicon-32.png'));

  write(path.join(output, 'index.html'), homePage());
  write(path.join(output, 'learnings/index.html'), learningsPage());
  write(path.join(output, 'series/context-engine/index.html'), seriesPage());
  write(path.join(output, 'benchmarks/index.html'), benchmarksPage());
  write(path.join(output, 'library/index.html'), libraryPage());
  write(path.join(output, 'channels/index.html'), channelsPage());
  write(path.join(output, 'about/index.html'), aboutPage());
  write(path.join(output, 'videos/index.html'), videosPage());
  write(path.join(output, 'privacy/index.html'), privacyPage());
  write(path.join(output, '404.html'), notFoundPage());
  write(path.join(output, '500.html'), page({
    title: 'Something broke',
    path: '/500.html',
    foot: false,
    cls: 'full',
    desc: 'The page could not load.',
    body: `
<div class="field has-line hero" data-theme="signal">${line('graph', .3)}${top('', false)}<main class="wrap in" id="main"><h1 class="display">That one is <span class="wavy">on us</span></h1><p class="lead">The page did not load. Saved library items stay in your browser.</p><div class="go"><a class="btn" href="/">Go home</a><a class="txt" href="/learnings/">Open the learnings</a></div></main></div>`,
  }));
  write(path.join(output, 'search.js'), searchIndex());
  write(path.join(output, 'rss.xml'), rss());
  write(path.join(output, 'sitemap.xml'), sitemap());
  write(path.join(output, 'robots.txt'), `User-agent: *\nAllow: /\nSitemap: ${SITE.url}/sitemap.xml\n`);
  write(path.join(output, '_redirects'), `/library /library/ 301\n/about /about/ 301\n/learnings /learnings/ 301\n/benchmarks /benchmarks/ 301\n/channels /channels/ 301\n/videos /videos/ 301\n/privacy /privacy/ 301\n/series/context-engine /series/context-engine/ 301\n`);
  makeOg();
}

if (import.meta.filename === process.argv[1]) {
  fs.mkdirSync(output, { recursive: true });
  buildSite();
}
