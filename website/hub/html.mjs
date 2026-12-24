import { CHANNELS, NAV, SITE } from './catalog.mjs';

export function esc(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

const FONTS = 'https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&display=swap';

function navLinks(current) {
  return NAV.map((item) => {
    const active = item.match !== 'start' && current.startsWith(item.match);
    return `<a href="${esc(item.href)}"${active ? ' aria-current="page"' : ''}>${esc(item.label)}</a>`;
  }).join('');
}

export function headerHtml(current = '/') {
  return `<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap header-row">
    <a class="brand" href="/">
      <span class="brand-mark" aria-hidden="true">LN</span>
      <span class="brand-text"><strong>${esc(SITE.name)}</strong><small>${esc(SITE.author)}</small></span>
    </a>
    <nav class="nav-desk" aria-label="Primary">${navLinks(current)}</nav>
    <div class="header-tools">
      <button type="button" class="icon-btn" data-copy-hub data-copy-label="Copy hub link">Copy link</button>
      <button type="button" class="icon-btn" data-theme-toggle aria-label="Switch color theme">Theme</button>
      <details class="nav-mobile">
        <summary>Menu</summary>
        <nav aria-label="Primary">${navLinks(current)}</nav>
      </details>
    </div>
  </div>
</header>`;
}

export function footerHtml() {
  const channels = CHANNELS.map((c) =>
    `<a href="${esc(c.href)}" rel="noopener noreferrer">${esc(c.label)}<span>${esc(c.handle)}</span></a>`
  ).join('');
  return `<footer class="site-footer">
  <div class="wrap footer-grid">
    <div>
      <p class="eyebrow">The Local Node</p>
      <p class="footer-tag">${esc(SITE.tagline)}.</p>
      <p class="footer-by">${esc(SITE.author)}</p>
    </div>
    <nav aria-label="Site">${NAV.map((i) => `<a href="${esc(i.href)}">${esc(i.label)}</a>`).join('')}</nav>
    <nav class="footer-channels" aria-label="Official channels">${channels}</nav>
  </div>
  <div class="wrap footer-base">
    <p>Open kits live on <a href="${esc(SITE.github)}">GitHub</a>. Run published work only on your own hardware, at your own risk.</p>
    <button type="button" class="text-btn" data-copy-hub>Bookmark this hub · copy link</button>
  </div>
</footer>`;
}

export function layout({ title, description, path = '/', body, current = path }) {
  const fullTitle = title === SITE.name ? `${SITE.name} — ${SITE.author}` : `${title} · ${SITE.name}`;
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>${esc(fullTitle)}</title>
  <meta name="description" content="${esc(description)}">
  <link rel="canonical" href="${esc(SITE.url + (path === '/' ? '/' : path))}">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="${FONTS}">
  <link rel="stylesheet" href="/hub.css">
  <script>
    (()=>{try{const t=localStorage.getItem('tln-theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t;else if(matchMedia('(prefers-color-scheme: light)').matches)document.documentElement.dataset.theme='light';}catch(e){}})();
  </script>
</head>
<body>
${headerHtml(current)}
<main id="main">
${body}
</main>
${footerHtml()}
<script src="/hub.js" defer></script>
</body>
</html>`;
}

export function courseChrome() {
  return {
    head: `<link rel="stylesheet" href="/hub-course.css"><script>(()=>{try{const t=localStorage.getItem('tln-theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t;}catch(e){}})();</script>`,
    bar: `<div class="tln-hub-bar" role="navigation" aria-label="The Local Node">
  <a class="tln-hub-brand" href="/">The Local Node</a>
  <nav>${NAV.map((i) => `<a href="${esc(i.href)}">${esc(i.label)}</a>`).join('')}</nav>
  <a class="tln-hub-copy" href="/" data-copy-hub>Copy hub link</a>
</div>`,
    foot: `<footer class="tln-hub-foot">
  <p>${esc(SITE.tagline)}.</p>
  <nav>${CHANNELS.map((c) => `<a href="${esc(c.href)}" rel="noopener noreferrer">${esc(c.label)}</a>`).join('')}</nav>
</footer>
<script src="/hub.js" defer></script>`,
  };
}
