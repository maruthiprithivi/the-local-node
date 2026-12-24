import fs from 'node:fs';
import path from 'node:path';
import { CHANNELS, SITE, esc, line, page, prettyDate, top } from '../src/parts.mjs';

const root = path.resolve(import.meta.dirname, '..');
const repo = path.resolve(root, '..');
const output = path.join(root, 'dist');

const readJson = (file) => JSON.parse(fs.readFileSync(path.join(root, file), 'utf8'));
const library = readJson('src/data/library.json');
const channels = readJson('src/data/channels.json');
const { learnings, SERIES, TOPICS, FORMATS, FORMAT_LABELS } = readJson('src/data/learnings.json');
const { benchmarks } = readJson('src/data/benchmarks.json');
const { contextEngineSeries } = readJson('src/data/series.json');
const catalog = await import('../src/data/catalog.mjs');

const FORBIDDEN = [/controlzero/i, /agent defenders/i, /agentdefenders/i, /\bMira\b/, /\bTheo\b/, /\bBolt\b/];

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

function courseSteps() {
  const yaml = fs.readFileSync(path.join(root, 'ai-field-engineer/course/course.yaml'), 'utf8');
  const steps = [];
  let day = 0;
  let part = 1;
  for (const raw of yaml.split('\n')) {
    const dayMatch = raw.match(/^\s+- n: (\d+)/);
    if (dayMatch) day = Number(dayMatch[1]);
    const partMatch = raw.match(/^\s+part: (\d+)/);
    if (partMatch) part = Number(partMatch[1]);
    const lesson = raw.match(/lesson: ([0-9a-z-]+).*title: "([^"]+)".*minutes: (\d+)/);
    const generated = raw.match(/slug: ([0-9a-z-]+).*title: "([^"]+)".*minutes: (\d+)/);
    if (lesson) {
      steps.push({
        day, part,
        title: lesson[2],
        minutes: Number(lesson[3]),
        href: `/ai-field-engineer/lessons/${lesson[1]}/`,
        id: lesson[1],
      });
    } else if (generated) {
      steps.push({
        day, part,
        title: generated[2],
        minutes: Number(generated[3]),
        href: `/ai-field-engineer/course/day-${day}/${generated[1]}/`,
        id: generated[1],
      });
    }
  }
  return steps;
}

function videos() {
  const dir = path.join(repo, 'tracks/ai-field-engineer/01-videos');
  const chapters = fs.readFileSync(path.join(root, 'ai-field-engineer/chapters.txt'), 'utf8');
  const durations = Object.fromEntries(
    [...chapters.matchAll(/(\d{2}-[a-z0-9-]+) /g)].map((m) => [m[1], null]),
  );
  const durationBlock = chapters.match(/Durations \(ffprobe, s\):([\s\S]*?)(?:\n\n|$)/);
  if (durationBlock) {
    const blob = durationBlock[1].replace(/^#\s?/gm, ' ');
    for (const part of blob.split(',')) {
      const m = part.trim().match(/^(\d{2})\s+([0-9]+(?:\.[0-9]+)?)/);
      if (!m) continue;
      const stem = fs.readdirSync(dir).find((f) => f.startsWith(m[1]) && f.endsWith('.mp4'));
      if (stem) durations[stem.replace(/\.mp4$/, '')] = Number(m[2]);
    }
  }
  return fs.readdirSync(dir).filter((f) => f.endsWith('.mp4')).sort().map((file) => {
    const stem = file.replace(/\.mp4$/, '');
    const n = stem.slice(0, 2);
    const title = stem.slice(3).replaceAll('-', ' ');
    const seconds = durations[stem];
    const len = seconds ? `${Math.floor(seconds / 60)}:${String(Math.round(seconds % 60)).padStart(2, '0')}` : '';
    return {
      stem, n, title, len,
      href: `/ai-field-engineer/videos/${stem}/`,
      poster: `/ai-field-engineer/media/posters/${stem}.jpg`,
      src: `/ai-field-engineer/media/videos/${file}`,
    };
  });
}

function rowLink(href, title, sub, end) {
  return `<li><a class="row" href="${esc(href)}"><span><b>${esc(title)}</b><span class="s">${esc(sub)}</span></span>${end ? `<span class="e">${esc(end)}</span>` : ''}</a></li>`;
}

function homePage() {
  const latest = [...library.items].sort((a, b) => b.date.localeCompare(a.date)).slice(0, 6);
  const tracks = catalog.TRACKS.map((track) => {
    const episodes = track.episodeIds.map(catalog.episodeById).filter(Boolean);
    return `<section class="band${track.id === 'context' ? ' quiet' : ''}" id="track-${esc(track.id)}"><div class="wrap two"><div><h2>${esc(track.title)}</h2><p class="lead">${esc(track.lede)}</p><p style="margin-top:var(--s-4)"><a class="txt" href="/learnings/">See the matching learnings</a></p></div><ul class="rows">${episodes.map((e) => rowLink(e.href, e.title, e.summary, 'GitHub kit')).join('')}${track.course.map((c) => rowLink(c.href, c.title, 'Course lesson', 'Course')).join('')}</ul></div></section>`;
  }).join('\n');

  return page({
    title: 'home',
    path: '/',
    desc: SITE.tagline,
    body: `
<div class="field has-line hero" data-theme="atlas">
  ${line('laptop')}
  ${top('/', false)}
  <div class="wrap in" id="main">
    <h1 class="display">Learn by <span class="wavy">building</span></h1>
    <p class="lead">Practical local AI, measured on real hardware. Every claim on this site points at runnable code.</p>
    <div class="go"><a class="btn" href="/ai-field-engineer/">Open the course</a><a class="txt" href="#start-here">See the three tracks</a></div>
  </div>
</div>
<main>
<section class="band" id="start-here"><div class="wrap two"><div><h2>Start here</h2><p class="lead">Three tracks. Each one opens a kit in the repository and a lesson in the 12-day course.</p></div>
  <ol class="path">
    <li><a href="#track-inference">Local inference and KV cache</a><p>Weights stay one size. The KV cache grows with every token.</p></li>
    <li><a href="#track-context">Agent context and memory</a><p>The Context Engine series reads memory back after every change.</p></li>
    <li><a href="#track-harness">Sandboxed local harnesses</a><p>Coding-agent harnesses, tool loops, and session logs, with the evidence kept in the repo.</p></li>
  </ol>
</div></section>
${tracks}
<section class="band night" data-theme="signal"><div class="wrap two"><div><h2>The 12-day course</h2><p class="lead">AI Field Engineer: serving, measurement, evaluation, and a project you can show. Course URLs stay under /ai-field-engineer/.</p><div class="go" style="margin-top:var(--s-5)"><a class="btn" href="/ai-field-engineer/">Open the course</a><a class="txt" href="/videos/">Watch the lesson videos</a></div></div>
  <ul class="rows">${courseSteps().slice(0, 4).map((s) => rowLink(s.href, s.title, `Day ${s.day}`, `${s.minutes} min`)).join('')}</ul>
</div></section>
<section class="field band" data-theme="loam"><div class="wrap two"><div><h2>Latest published work</h2><p class="lead">Notes, videos, and lab posts from the verified inventory. Each kit link is a folder in this repository.</p><p style="margin-top:var(--s-4)"><a class="txt" href="/library/">Open the library</a></p></div>
  <ul class="rows">${latest.map((item) => rowLink(item.url, item.title, item.takeaway, `${item.platform}, ${prettyDate(item.date)}`)).join('')}</ul>
</div></section>
<section class="band"><div class="wrap two"><div><h2>Follow-along kits</h2><p class="lead">Open a folder and run it from a clean checkout. Results come from specific setups and may not transfer to yours.</p></div>
  <ul class="rows">${catalog.EPISODES.slice(0, 6).map((e) => rowLink(e.href, e.title, e.summary, 'GitHub')).join('')}</ul>
</div></section>
</main>`,
  });
}

function learningsPage() {
  const items = [...learnings];
  const filters = `
<div class="hub-filters">
  <label class="inp"><b>Search learnings</b><input data-filter-q type="search" placeholder="KV cache, pgvector, Sandcastle"></label>
  <div class="tabs" role="group" aria-label="Topic">${['', ...TOPICS].map((t, i) => `<button type="button" data-filter-key="topic" data-filter-val="${esc(t)}" aria-pressed="${i === 0}">${t || 'All topics'}</button>`).join('')}</div>
  <div class="tabs" role="group" aria-label="Series">${['', ...SERIES.map((s) => s.id)].map((id, i) => `<button type="button" data-filter-key="series" data-filter-val="${esc(id)}" aria-pressed="${i === 0}">${id ? SERIES.find((s) => s.id === id).label : 'All series'}</button>`).join('')}</div>
  <div class="tabs" role="group" aria-label="Format">${['', ...FORMATS].map((f, i) => `<button type="button" data-filter-key="format" data-filter-val="${esc(f)}" aria-pressed="${i === 0}">${f ? FORMAT_LABELS[f] : 'All formats'}</button>`).join('')}</div>
  <p class="mid" data-filter-count>${items.length} items</p>
</div>`;
  const list = items.map((item) => {
    const search = [item.title, item.takeaway, item.topics.join(' '), item.seriesLabel, item.formats.join(' ')].join(' ');
    return `<article class="learn" id="${esc(item.id)}" data-filter-item data-id="${esc(item.id)}" data-topic="${esc(item.topics.join('|'))}" data-series="${esc(item.series)}" data-format="${esc(item.formats.join('|'))}" data-search="${esc(search)}">
      <p class="meta"><span>${esc(item.seriesLabel)}</span><span>${esc(item.topics.join(', '))}</span></p>
      <h2>${esc(item.title)}</h2>
      <p>${esc(item.takeaway)}</p>
      <ul class="measure">${item.measurements.map((m) => `<li><b>${esc(m.label)}</b>${esc(m.value)}<br><span class="fine">Source: ${esc(m.source)}</span></li>`).join('')}</ul>
      <p class="fine" style="margin-top:var(--s-3)">${esc(item.reproduceNote)}</p>
      <div class="actions">
        <a class="btn small" href="${esc(item.reproUrl)}">Open the repro kit</a>
        <button class="btn second small" type="button" data-copy="${esc(item.reproUrl)}">Copy kit link</button>
        ${item.links.map((l) => `<a class="txt" href="${esc(l.url)}">${esc(l.label)}</a>`).join('')}
      </div>
    </article>`;
  }).join('\n');
  return page({
    title: 'Learnings',
    path: '/learnings/',
    desc: 'Verified lab notes, measurements, and repro kits from The Local Node.',
    body: `
<div class="field has-line head" data-theme="loam">${line('mug', .24)}${top('/learnings/', false)}<div class="wrap in" id="main"><h1>What the runs <span class="wavy">actually showed</span></h1><p class="lead">Twelve verified learnings. Every number names its source file in this repository.</p></div></div>
<main class="wrap band" data-filter-root>${filters}${list}<p class="empty-state" data-filter-empty hidden>Nothing matches that filter. Clear search or pick All.</p>
<p style="margin-top:var(--s-7)"><a class="txt" href="/series/context-engine/">Open the Context Engine series</a> · <a class="txt" href="/benchmarks/">See the benchmark table</a></p></main>`,
  });
}

function seriesPage() {
  const s = contextEngineSeries;
  const blocks = s.episodes.map((ep) => `<article class="learn" id="${esc(ep.id)}">
    <p class="meta"><span>${esc(ep.kicker)}</span><span>${esc(ep.status)}</span></p>
    <h2>${esc(ep.title)}</h2>
    <p>${esc(ep.summary)}</p>
    ${ep.measurements.length ? `<ul class="measure">${ep.measurements.map((m) => `<li><b>${esc(m.label)}</b>${esc(m.value)}<br><span class="fine">Source: ${esc(m.source)}</span></li>`).join('')}</ul>` : ''}
    <div class="actions">${ep.pieces.map((p) => `<a class="txt" href="${esc(p.url)}">${esc(p.label)}</a>`).join('')}${ep.learningId ? `<a class="txt" href="/learnings/#${esc(ep.learningId)}">Open the learning</a>` : ''}</div>
  </article>`).join('\n');
  return page({
    title: 'Context Engine',
    path: '/series/context-engine/',
    desc: s.dek,
    body: `
<div class="field has-line head" data-theme="harbor">${line('stack', .24)}${top('/learnings/', false)}<div class="wrap in" id="main"><h1>Context <span class="wavy">Engine</span></h1><p class="lead">${esc(s.dek)}</p></div></div>
<main class="wrap band"><p><a class="btn" href="${esc(s.kitUrl)}">Open the context-layer kit</a></p>${blocks}</main>`,
  });
}

function benchmarksPage() {
  const kits = [...new Set(benchmarks.map((b) => b.kit))];
  const rows = benchmarks.map((b) => `<tr data-filter-item data-kit="${esc(b.kit)}" data-search="${esc([b.kit, b.measurement, b.setup, b.result, b.source].join(' '))}">
    <td>${esc(b.kit)}</td>
    <td><b>${esc(b.measurement)}</b><br>${esc(b.setup)}</td>
    <td>${esc(b.result)}</td>
    <td>${esc(b.source)}<br><a href="${esc(b.reproUrl)}">Reproduce</a><br><span class="fine">${esc(b.reproduce)}</span></td>
  </tr>`).join('\n');
  return page({
    title: 'Benchmarks',
    path: '/benchmarks/',
    desc: 'Hardware and inference measurements copied from episode results in this repository.',
    body: `
<div class="field has-line head" data-theme="sheet">${line('graph', .24)}${top('/benchmarks/', false)}<div class="wrap in" id="main"><h1>Numbers with a <span class="wavy">source</span></h1><p class="lead">Twenty-one rows copied from episode RESULTS, README, WRITEUP, and CSV files. Absolute times will differ on other hardware.</p></div></div>
<main class="wrap band" data-filter-root>
  <div class="hub-filters">
    <label class="inp"><b>Search measurements</b><input data-filter-q type="search" placeholder="SGLang, pgvector, decode"></label>
    <div class="tabs" role="group" aria-label="Kit">${['', ...kits].map((k, i) => `<button type="button" data-filter-key="kit" data-filter-val="${esc(k)}" aria-pressed="${i === 0}">${k || 'All kits'}</button>`).join('')}</div>
    <p class="mid" data-filter-count>${benchmarks.length} items</p>
  </div>
  <table class="hub-table"><thead><tr><th>Kit</th><th>Measurement</th><th>Result</th><th>Source and reproduce</th></tr></thead><tbody>${rows}</tbody></table>
  <p class="empty-state" data-filter-empty hidden>Nothing matches that filter. Clear search or pick All kits.</p>
</main>`,
  });
}

function libraryPage() {
  const items = [...library.items].sort((a, b) => b.date.localeCompare(a.date) || a.title.localeCompare(b.title));
  const platforms = ['Medium', 'YouTube', 'LinkedIn', 'X', 'Reddit', 'GitHub'];
  const list = items.map((item) => `<article class="lib-item" data-filter-item data-id="${esc(item.id)}" data-platform="${esc(item.platform)}" data-search="${esc([item.title, item.takeaway, item.platform, item.tags.join(' ')].join(' '))}">
    <p class="meta"><time datetime="${esc(item.date)}">${esc(prettyDate(item.date))}</time><span>${esc(item.platform)}</span></p>
    <h2><a href="${esc(item.url)}">${esc(item.title)}</a></h2>
    <p>${esc(item.takeaway)}</p>
    <ul class="tags">${item.tags.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>
    <div class="actions">
      <a class="btn small" href="${esc(item.url)}">Open on ${esc(item.platform)}</a>
      <button class="btn second small" type="button" data-copy="${esc(item.url)}">Copy link</button>
      <button class="btn second small" type="button" data-save="${esc(item.id)}" aria-pressed="false">Save</button>
      ${item.repro ? `<a class="txt" href="${esc(item.repro)}">Repro kit</a>` : ''}
    </div>
  </article>`).join('\n');
  return page({
    title: 'Library',
    path: '/library/',
    desc: 'Published Medium, YouTube, LinkedIn, X, Reddit, and GitHub work, with filters and RSS.',
    body: `
<div class="field has-line head" data-theme="loam">${line('out', .24)}${top('/library/', false)}<div class="wrap in" id="main"><h1>Posted <span class="wavy">elsewhere</span></h1><p class="lead">Every published run in one list. Save stays on this device. New items also land in RSS.</p></div></div>
<main class="wrap band" data-filter-root>
  <div class="hub-filters">
    <label class="inp"><b>Search the library</b><input data-filter-q type="search" placeholder="kv cache, loom, shorts"></label>
    <div class="tabs" role="group" aria-label="Platform">${['', ...platforms].map((p, i) => `<button type="button" data-filter-key="platform" data-filter-val="${esc(p)}" aria-pressed="${i === 0}">${p || 'All'}</button>`).join('')}<button type="button" data-filter-saved aria-pressed="false">Saved</button></div>
    <p class="mid" data-filter-count>${items.length} items</p>
  </div>
  ${list}
  <p class="empty-state" data-filter-empty hidden>Nothing matches that filter. Clear search or pick All.</p>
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
<main class="wrap band"><div class="channel-list">${channels.channels.map((c) => `<article><h2>${esc(c.name)}</h2><p class="meta">${esc(c.handle)}</p><p>${esc(c.publishes)}</p><p style="margin-top:var(--s-4)"><a class="btn" href="${esc(c.url)}">Open ${esc(c.name)}</a></p></article>`).join('')}</div>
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
  <p>The 12-day AI Field Engineer course lives at <a href="/ai-field-engineer/">/ai-field-engineer/</a>. Episode kits live in the <a href="${SITE.github}">the-local-node</a> repository. Published notes, videos, and lab posts are listed under <a href="/learnings/">Learnings</a> and <a href="/library/">Library</a>.</p>
  <h2>How to read a claim</h2>
  <p>If a number appears here, it comes from a kit in the repository or from a published piece linked on this site. Results come from specific setups and may not transfer to yours. Run the kits only on your own hardware, at your own risk.</p>
  <h2>Official channels</h2>
  <ul>${CHANNELS.map((c) => `<li><a href="${c.href}">${esc(c.label)}</a>, ${esc(c.handle)}</li>`).join('')}</ul>
</main>`,
  });
}

function videosPage() {
  const list = videos();
  return page({
    title: 'Videos',
    path: '/videos/',
    desc: 'The 18 lesson videos from the AI Field Engineer course.',
    body: `
<div class="field has-line head" data-theme="signal">${line('play', .24)}${top('', false)}<div class="wrap in" id="main"><h1>Watch the lesson, <span class="wavy">then run it</span></h1><p class="lead">Eighteen course videos. Each one opens on its course page, with the matching lab in the repository.</p></div></div>
<main class="wrap band"><ul class="rows">${list.map((v) => `<li><a class="row vrow" href="${esc(v.href)}"><img src="${esc(v.poster)}" alt="" width="960" height="540" loading="lazy"><span><b>${esc(v.n)} ${esc(v.title)}</b><span class="s">Course video</span></span><span class="e">${esc(v.len)}</span></a></li>`).join('')}</ul></main>`,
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
<div class="field has-line hero" data-theme="signal">${line('ask', .3)}${top('', false)}<main class="wrap in" id="main"><h1 class="display">This line goes <span class="wavy">nowhere</span></h1><p class="lead">The page moved, or the link has a typo. Search the site, or go back to the course.</p><div class="go"><button class="btn" type="button" data-find>Search the site</button><a class="txt" href="/ai-field-engineer/">Go to the course</a></div></main></div>`,
  });
}

function searchIndex() {
  const rows = [
    ['Home', 'Site', '/', 'Practical local AI hub'],
    ['Course', 'Course', '/ai-field-engineer/', '12-day AI Field Engineer course'],
    ['Learnings', 'Learnings', '/learnings/', 'Verified lab notes and measurements'],
    ['Library', 'Library', '/library/', 'Published posts and kits'],
    ['Benchmarks', 'Benchmarks', '/benchmarks/', 'Hardware and inference measurements'],
    ['Videos', 'Videos', '/videos/', 'Course videos'],
    ['Context Engine', 'Series', '/series/context-engine/', contextEngineSeries.dek],
    ['About', 'Site', '/about/', SITE.tagline],
    ['Channels', 'Site', '/channels/', 'YouTube Medium LinkedIn X Reddit GitHub'],
    ...courseSteps().map((s) => [s.title, `Course, day ${s.day}`, s.href, `Day ${s.day}`]),
    ...videos().map((v) => [v.title, `Video, ${v.len}`, v.href, v.stem]),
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
  const pages = ['/', '/ai-field-engineer/', '/learnings/', '/library/', '/benchmarks/', '/series/context-engine/', '/videos/', '/channels/', '/about/', '/privacy/', '/rss.xml'];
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
<div class="field has-line hero" data-theme="signal">${line('graph', .3)}${top('', false)}<main class="wrap in" id="main"><h1 class="display">That one is <span class="wavy">on us</span></h1><p class="lead">The page did not load. Your ticks and saved library items stay in your browser.</p><div class="go"><a class="btn" href="/">Go home</a><a class="txt" href="/ai-field-engineer/">Go to the course</a></div></main></div>`,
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
