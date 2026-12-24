import {
  CHANNELS, COURSE, EPISODES, LEARNINGS, SITE, TRACKS,
  channelLabel, episodeById, latestLearnings, learningById,
} from './catalog.mjs';
import { esc, layout } from './html.mjs';

function fmtDate(iso) {
  const [y, m, d] = iso.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC',
  });
}

function learningCard(item) {
  const repro = item.repro
    ? `<a class="chip" href="${esc(item.repro)}">Repro kit</a>`
    : '';
  return `<article class="learn-card">
    <p class="meta"><span>${esc(fmtDate(item.date))}</span><span>${esc(channelLabel(item.channel))}</span><span>${esc(item.kind)}</span></p>
    <h3><a href="${esc(item.href)}">${esc(item.title)}</a></h3>
    <p class="card-links"><a href="${esc(item.href)}">Open</a>${repro}</p>
  </article>`;
}

function episodeRow(ep) {
  return `<a class="ep-row" href="${esc(ep.href)}">
    <span class="ep-id">${esc(ep.path)}</span>
    <strong>${esc(ep.title)}</strong>
    <span>${esc(ep.summary)}</span>
  </a>`;
}

export function homePage() {
  const tracks = TRACKS.map((track) => {
    const episodes = track.episodeIds.map(episodeById).filter(Boolean);
    const learnings = track.featuredLearningIds.map(learningById).filter(Boolean);
    return `<article class="track" id="track-${esc(track.id)}">
      <p class="track-n">${esc(track.n)}</p>
      <h3>${esc(track.title)}</h3>
      <p>${esc(track.lede)}</p>
      <div class="track-cols">
        <div>
          <p class="mini">Repo kits</p>
          <ul>${episodes.map((e) => `<li><a href="${esc(e.href)}">${esc(e.title)}</a></li>`).join('')}</ul>
        </div>
        <div>
          <p class="mini">Course</p>
          <ul>${track.course.map((c) => `<li><a href="${esc(c.href)}">${esc(c.title)}</a></li>`).join('')}</ul>
        </div>
        ${learnings.length ? `<div>
          <p class="mini">Published</p>
          <ul>${learnings.map((l) => `<li><a href="${esc(l.href)}">${esc(l.title)}</a></li>`).join('')}</ul>
        </div>` : ''}
      </div>
    </article>`;
  }).join('');

  const featured = latestLearnings(6).map(learningCard).join('');
  const latestKits = EPISODES.filter((e) => ['01-kv-cache', 'prefix-reuse-3way', 'context-layer', 'loom', 'sandcastle'].includes(e.id))
    .map(episodeRow).join('');

  const channels = CHANNELS.map((c) => `<a class="channel" href="${esc(c.href)}" rel="noopener noreferrer">
      <span class="channel-label">${esc(c.label)}</span>
      <strong>${esc(c.handle)}</strong>
    </a>`).join('');

  const body = `
<section class="hero wrap">
  <div class="hero-copy">
    <p class="eyebrow">The Local Node · ${esc(SITE.author)}</p>
    <h1>Practical local AI<br>&amp; engineering.</h1>
    <p class="hero-lede">Measured on real hardware—every claim backed by runnable code.</p>
    <div class="hero-actions">
      <a class="btn primary" href="/#start-here">Start here</a>
      <a class="btn" href="${esc(COURSE.href)}">Open the 12-day course</a>
      <button type="button" class="btn ghost" data-copy-hub>Copy hub link</button>
    </div>
  </div>
  <figure class="lab-plate">
    <figcaption><span>Fig. 01</span> KV cache · episode 1 kit</figcaption>
    <pre>formula: 2 × layers × kv_heads × head_dim × bytes × tokens
worked example (from the kit, not a machine measurement):
  32 layers, 32 KV heads, head dim 128, 2 bytes, 8,192 tokens
  per token: 524,288 bytes (512 KiB)
  at 8,192 tokens: 4 GiB
  grouped-query (8 KV heads): 1 GiB</pre>
    <p>The published Short on 24 Dec 2026 swept <code>qwen3.8:latest</code> in Ollama from 512 to 32,768 tokens on one GB10 box: the formula predicted 2.11 GB of growth and GPU memory grew 2.47 GB.</p>
    <p class="plate-links"><a href="https://github.com/maruthiprithivi/the-local-node/tree/main/episodes/01-kv-cache">Open the kit</a><a href="https://youtube.com/shorts/ycC-ZTocZTE">Watch the Short</a></p>
  </figure>
</section>

<section class="section wrap" id="start-here">
  <header class="section-head">
    <p class="eyebrow">Start here</p>
    <h2>Three tracks. Pick the question you actually have.</h2>
    <p>Each track opens a real kit in the repo and a lesson in the 12-day AI Field Engineer course.</p>
  </header>
  <div class="tracks">${tracks}</div>
</section>

<section class="section wrap">
  <header class="section-head">
    <p class="eyebrow">Featured learnings</p>
    <h2>Latest published work</h2>
    <p>Dates and URLs come from the verified publishing ledger. Each kit link is the matching folder in this repository.</p>
  </header>
  <div class="learn-grid">${featured}</div>
  <p class="more"><a href="/learnings/">All learnings →</a></p>
</section>

<section class="section wrap">
  <header class="section-head">
    <p class="eyebrow">Latest releases</p>
    <h2>Follow-along kits</h2>
    <p>Open a folder and run it from a clean checkout. The playbook is the standard way to reproduce an episode demo.</p>
  </header>
  <div class="ep-list">${latestKits}</div>
  <p class="more"><a href="/library/">Open the library →</a> · <a href="${esc(SITE.github)}">Browse the source on GitHub</a></p>
</section>

<section class="section wrap" id="channels">
  <header class="section-head">
    <p class="eyebrow">Official channels</p>
    <h2>Find the same work everywhere it ships</h2>
  </header>
  <div class="channel-strip">${channels}</div>
  <div class="bookmark">
    <div>
      <p class="eyebrow">Keep this hub</p>
      <p>Bookmark <strong>thelocalnode.dev</strong> for the kits, the course, and the published notes in one place.</p>
    </div>
    <button type="button" class="btn primary" data-copy-hub>Copy link</button>
  </div>
</section>`;

  return layout({
    title: SITE.name,
    description: SITE.tagline,
    path: '/',
    current: '/',
    body,
  });
}

export function aboutPage() {
  const channels = CHANNELS.map((c) =>
    `<li><a href="${esc(c.href)}">${esc(c.label)}</a> · ${esc(c.handle)}</li>`
  ).join('');
  const body = `
<section class="page-hero wrap">
  <p class="eyebrow">About</p>
  <h1>${esc(SITE.author)}</h1>
  <p class="hero-lede">${esc(SITE.name)} is the public hub for practical local AI and engineering: measured on real hardware, with runnable code behind every published claim.</p>
</section>
<section class="section wrap prose">
  <h2>What this site is</h2>
  <p>The 12-day AI Field Engineer course lives at <a href="${esc(COURSE.href)}">${esc(COURSE.href)}</a>. Episode kits live in the <a href="${esc(SITE.github)}">the-local-node</a> repository. Published notes, videos, and lab posts are listed under <a href="/learnings/">Learnings</a>.</p>
  <h2>How to read a claim</h2>
  <p>If a number appears here, it comes from a kit in the repository or from a published piece linked on this site. Results come from specific setups and may not transfer to yours. Run the kits only on your own hardware, at your own risk.</p>
  <h2>Official channels</h2>
  <ul class="about-channels">${channels}</ul>
</section>`;
  return layout({
    title: 'About',
    description: `${SITE.author} — ${SITE.tagline}`,
    path: '/about/',
    current: '/about',
    body,
  });
}

export function learningsPage() {
  const items = [...LEARNINGS].sort((a, b) => b.date.localeCompare(a.date));
  const body = `
<section class="page-hero wrap">
  <p class="eyebrow">Learnings</p>
  <h1>Published notes, videos, and lab posts</h1>
  <p class="hero-lede">This index is generated from the verified catalog. A fuller series and benchmarks hub can replace this page without changing the URLs.</p>
</section>
<section class="section wrap">
  <div class="learn-grid">${items.map(learningCard).join('')}</div>
</section>`;
  return layout({
    title: 'Learnings',
    description: 'Published Local Node notes, videos, and lab posts, with links to the matching repro kits.',
    path: '/learnings/',
    current: '/learnings',
    body,
  });
}

export function libraryPage() {
  const body = `
<section class="page-hero wrap">
  <p class="eyebrow">Library</p>
  <h1>Episode kits and the course</h1>
  <p class="hero-lede">Follow-along kits from <code>EPISODES.md</code>, plus the 12-day AI Field Engineer course. A fuller library page can replace this index without changing the URLs.</p>
</section>
<section class="section wrap">
  <h2 class="lib-h">Course</h2>
  <a class="ep-row" href="${esc(COURSE.href)}"><span class="ep-id">/ai-field-engineer/</span><strong>${esc(COURSE.title)}</strong><span>${esc(COURSE.summary)}</span></a>
  <h2 class="lib-h">Episodes</h2>
  <div class="ep-list">${EPISODES.map(episodeRow).join('')}</div>
</section>`;
  return layout({
    title: 'Library',
    description: 'Runnable episode kits and the AI Field Engineer course from The Local Node.',
    path: '/library/',
    current: '/library',
    body,
  });
}

export function notFoundPage() {
  const body = `
<section class="page-hero wrap">
  <p class="eyebrow">404</p>
  <h1>Page not found</h1>
  <p class="hero-lede">That URL is not on this hub. Start from the home page, the course, or the library.</p>
  <div class="hero-actions">
    <a class="btn primary" href="/">Home</a>
    <a class="btn" href="/#start-here">Start here</a>
    <a class="btn" href="${esc(COURSE.href)}">Course</a>
  </div>
</section>`;
  return layout({
    title: 'Page not found',
    description: 'Page not found on The Local Node.',
    path: '/404.html',
    current: '',
    body,
  });
}
