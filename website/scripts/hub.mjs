import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const repo = path.resolve(root, '..');
const output = path.join(root, 'dist');
const library = JSON.parse(fs.readFileSync(path.join(root, 'src/data/library.json'), 'utf8'));
const channels = JSON.parse(fs.readFileSync(path.join(root, 'src/data/channels.json'), 'utf8'));

const SITE = library.site.url;
const PLATFORMS = ['Medium', 'YouTube', 'LinkedIn', 'X', 'Reddit', 'GitHub'];
const FORBIDDEN = [/controlzero/i, /agent defenders/i, /agentdefenders/i];

const esc = (value) => String(value)
  .replaceAll('&', '&amp;')
  .replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;')
  .replaceAll('"', '&quot;');

const rfc822 = (isoDate) => new Date(`${isoDate}T12:00:00+08:00`).toUTCString();
const prettyDate = (isoDate) => {
  const [y, m, d] = isoDate.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC',
  });
};

function assertCatalog() {
  const errors = [];
  const ids = new Set();
  for (const item of library.items) {
    if (ids.has(item.id)) errors.push(`duplicate id ${item.id}`);
    ids.add(item.id);
    for (const key of ['id', 'title', 'platform', 'date', 'url', 'takeaway', 'tags']) {
      if (item[key] == null || item[key] === '') errors.push(`${item.id} missing ${key}`);
    }
    if (!PLATFORMS.includes(item.platform)) errors.push(`${item.id} bad platform ${item.platform}`);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(item.date)) errors.push(`${item.id} bad date`);
    if (!/^https:\/\//.test(item.url)) errors.push(`${item.id} url must be https`);
    if (item.repro && !/^https:\/\/github\.com\/maruthiprithivi\/the-local-node\//.test(item.repro)) {
      errors.push(`${item.id} repro is not a the-local-node GitHub URL`);
    }
    if (!Array.isArray(item.tags) || item.tags.length === 0) errors.push(`${item.id} needs tags`);
    const blob = JSON.stringify(item);
    for (const rule of FORBIDDEN) {
      if (rule.test(blob)) errors.push(`${item.id} contains a forbidden brand string`);
    }
  }
  for (const channel of channels.channels) {
    const blob = JSON.stringify(channel);
    for (const rule of FORBIDDEN) {
      if (rule.test(blob)) errors.push(`channel ${channel.id} contains a forbidden brand string`);
    }
  }
  if (errors.length) throw new Error(`Library catalog failed:\n${errors.join('\n')}`);
}

function sortedItems() {
  return [...library.items].sort((a, b) => b.date.localeCompare(a.date) || a.title.localeCompare(b.title));
}

function seo({ title, description, path: pagePath, type = 'website' }) {
  const url = `${SITE}${pagePath}`;
  const image = `${SITE}/hub/og.jpg`;
  return `
<title>${esc(title)}</title>
<meta name="description" content="${esc(description)}">
<link rel="canonical" href="${esc(url)}">
<link rel="alternate" type="application/rss+xml" title="The Local Node" href="${SITE}/rss.xml">
<meta property="og:site_name" content="The Local Node">
<meta property="og:type" content="${esc(type)}">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(description)}">
<meta property="og:url" content="${esc(url)}">
<meta property="og:image" content="${esc(image)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="${esc(title)}">
<meta name="twitter:description" content="${esc(description)}">
<meta name="twitter:image" content="${esc(image)}">
<meta name="twitter:creator" content="@maruthiprithivi">
`.trim();
}

function layout({ title, description, path: pagePath, current, body, extraHead = '' }) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
${seo({ title, description, path: pagePath })}
<link rel="icon" href="/hub/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<link rel="stylesheet" href="/hub/hub.css">
${extraHead}
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="/"><img src="/hub/favicon.svg" alt=""> The Local Node</a>
    <nav class="nav" aria-label="Site">
      <a href="/library"${current === 'library' ? ' aria-current="page"' : ''}>Library</a>
      <a href="/channels"${current === 'channels' ? ' aria-current="page"' : ''}>Channels</a>
      <a href="/about"${current === 'about' ? ' aria-current="page"' : ''}>About</a>
      <a href="/ai-field-engineer/">Learn</a>
      <a href="/rss.xml">RSS</a>
    </nav>
  </div>
</header>
<main id="content" class="wrap">
${body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <span>Maruthi Prithivirajan · The Local Node</span>
    <span><a href="/rss.xml">RSS</a> · <a href="https://github.com/maruthiprithivi/the-local-node">GitHub</a></span>
  </div>
</footer>
<div id="toast" class="toast" hidden></div>
<script src="/hub/hub.js" defer></script>
</body>
</html>
`;
}

function itemHtml(item) {
  const search = [item.title, item.takeaway, item.platform, item.tags.join(' '), item.date].join(' ').toLowerCase();
  const repro = item.repro
    ? `<a class="ghost" href="${esc(item.repro)}">Repro kit</a>`
    : '';
  return `<article class="item" data-id="${esc(item.id)}" data-platform="${esc(item.platform)}" data-search="${esc(search)}">
  <time datetime="${esc(item.date)}">${esc(prettyDate(item.date))}</time>
  <div>
    <span class="badge">${esc(item.platform)}</span>
    <h2><a href="${esc(item.url)}">${esc(item.title)}</a></h2>
    <p class="takeaway">${esc(item.takeaway)}</p>
    <ul class="tags">${item.tags.map((tag) => `<li>${esc(tag)}</li>`).join('')}</ul>
    <div class="actions">
      <a class="solid" href="${esc(item.url)}">Open</a>
      <button class="ghost" type="button" data-copy="${esc(item.url)}">Copy link</button>
      <button class="ghost" type="button" data-save="${esc(item.id)}" aria-pressed="false">Save</button>
      ${repro}
    </div>
  </div>
</article>`;
}

function libraryPage() {
  const items = sortedItems();
  const pills = ['All', ...PLATFORMS].map((name) =>
    `<button type="button" data-platform="${name}" aria-pressed="${name === 'All' ? 'true' : 'false'}">${name}</button>`
  ).join('');
  const body = `
<h1>Every published run, in one list.</h1>
<p class="lede">Medium essays, YouTube Shorts and walkthroughs, LinkedIn lab notes, X posts, Reddit threads, and the GitHub kits that let you rerun the numbers.</p>
<div id="library">
  <div class="toolbar">
    <label class="vh" for="q">Search the library</label>
    <input class="search" id="q" type="search" placeholder="Search titles, takeaways, tags…" autocomplete="off">
    <div class="pills" role="group" aria-label="Filter by platform">
      ${pills}
      <button type="button" data-platform="Saved" aria-pressed="false">Saved</button>
    </div>
    <div class="meta-row"><span id="count">${items.length} items</span><span>Save stays on this device.</span></div>
  </div>
  <div class="list">${items.map(itemHtml).join('\n')}</div>
  <p class="empty" id="empty" hidden>Nothing matches that filter. Clear search or pick All.</p>
</div>`;
  return layout({
    title: 'Content library · The Local Node',
    description: 'Filter and bookmark Maruthi Prithivirajan’s published Medium, YouTube, LinkedIn, X, Reddit, and GitHub work.',
    path: '/library',
    current: 'library',
    body,
  });
}

function channelsPage() {
  const rows = channels.channels.map((channel) => `<article class="channel">
  <div>
    <h2>${esc(channel.name)}</h2>
    <div class="handle">${esc(channel.handle)}</div>
  </div>
  <p>${esc(channel.publishes)}</p>
  <a class="solid" href="${esc(channel.url)}">Open ${esc(channel.name)}</a>
</article>`).join('\n');
  const body = `
<h1>Pick the feed you actually read.</h1>
<p class="lede">Same work, different shapes. Follow one channel, or use the library when you want the whole archive.</p>
<div class="channel-list">${rows}</div>
<p class="lede" style="margin-top:2rem">The combined archive lives in the <a href="/library">library</a>. New items also land in <a href="/rss.xml">RSS</a>.</p>`;
  return layout({
    title: 'Channels · The Local Node',
    description: 'Where to follow Maruthi Prithivirajan: YouTube, Medium, LinkedIn, X, Reddit, and GitHub.',
    path: '/channels',
    current: 'channels',
    body,
  });
}

function aboutPage() {
  const body = `
<div class="about-grid">
  <div>
    <h1>Make it your own.</h1>
    <p class="lede">The Local Node is Maruthi Prithivirajan’s notebook for practical local AI. Run the thing. Measure it on real hardware. Publish the code that produced the number.</p>
    <p>I write down what I tried, what the machine actually did, and where the result stops. If a claim cannot be rerun from a clean checkout, it does not belong here.</p>
    <p>You do not need my setup. Take the kit, change the model or the box, and keep the measurement honest.</p>
    <p><a class="solid" href="/library">Browse the library</a></p>
  </div>
  <aside class="note">
    <h2>How a piece gets published</h2>
    <ul class="stack">
      <li><strong>A question</strong> small enough to run on a local machine.</li>
      <li><strong>A kit</strong> with pins, commands, and raw output.</li>
      <li><strong>A write-up</strong> on the channel that fits: essay, lab note, Short, or thread.</li>
    </ul>
  </aside>
</div>`;
  return layout({
    title: 'About · The Local Node',
    description: 'Make it your own. Practical local AI, measured on real hardware, with reproducible code for every claim.',
    path: '/about',
    current: 'about',
    body,
  });
}

function rss() {
  const items = sortedItems().map((item) => `    <item>
      <title>${esc(item.title)}</title>
      <link>${esc(item.url)}</link>
      <guid isPermaLink="true">${esc(item.url)}</guid>
      <pubDate>${rfc822(item.date)}</pubDate>
      <category>${esc(item.platform)}</category>
      <description>${esc(item.takeaway)}</description>
    </item>`).join('\n');
  return `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>The Local Node</title>
    <link>${SITE}/library</link>
    <description>${esc(library.site.description)}</description>
    <language>en</language>
    <atom:link href="${SITE}/rss.xml" rel="self" type="application/rss+xml"/>
${items}
  </channel>
</rss>
`;
}

function sitemap() {
  const pages = [
    ['/', '1.0'],
    ['/library', '0.9'],
    ['/channels', '0.8'],
    ['/about', '0.7'],
    ['/ai-field-engineer/', '0.8'],
    ['/rss.xml', '0.5'],
  ];
  const latest = sortedItems()[0]?.date || '2026-12-24';
  const urls = pages.map(([loc, priority]) => `  <url>
    <loc>${SITE}${loc}</loc>
    <lastmod>${latest}</lastmod>
    <priority>${priority}</priority>
  </url>`).join('\n');
  return `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls}
</urlset>
`;
}

function robots() {
  return `User-agent: *
Allow: /
Sitemap: ${SITE}/sitemap.xml
`;
}

function write(file, contents) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, contents);
}

export function buildHub() {
  assertCatalog();
  const hubOut = path.join(output, 'hub');
  fs.mkdirSync(hubOut, { recursive: true });
  fs.copyFileSync(path.join(root, 'hub/hub.css'), path.join(hubOut, 'hub.css'));
  fs.copyFileSync(path.join(root, 'hub/hub.js'), path.join(hubOut, 'hub.js'));
  fs.copyFileSync(path.join(root, 'hub/favicon.svg'), path.join(hubOut, 'favicon.svg'));
  fs.copyFileSync(path.join(root, 'hub/favicon.svg'), path.join(output, 'favicon.svg'));
  fs.copyFileSync(path.join(root, 'hub/favicon.ico'), path.join(output, 'favicon.ico'));
  fs.copyFileSync(path.join(repo, 'assets/brand/concepts/relay-banner.jpg'), path.join(hubOut, 'og.jpg'));
  write(path.join(output, 'library/index.html'), libraryPage());
  write(path.join(output, 'channels/index.html'), channelsPage());
  write(path.join(output, 'about/index.html'), aboutPage());
  write(path.join(output, 'rss.xml'), rss());
  write(path.join(output, 'sitemap.xml'), sitemap());
  write(path.join(output, 'robots.txt'), robots());
}

if (import.meta.filename === process.argv[1]) {
  fs.mkdirSync(output, { recursive: true });
  buildHub();
}
