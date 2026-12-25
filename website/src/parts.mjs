// Brand Kit v2.1 parts for thelocalnode.dev. Layout and chrome only; real content lives in data/.
export const SITE = {
  name: 'The Local Node',
  author: 'Maruthi Prithivirajan',
  url: 'https://thelocalnode.dev',
  tagline: 'Practical local AI, measured on real hardware, with runnable code for every claim.',
  github: 'https://github.com/maruthiprithivi/the-local-node',
};

export const CHANNELS = [
  { id: 'youtube', label: 'YouTube', handle: '@the_local_node', href: 'https://www.youtube.com/@the_local_node' },
  { id: 'medium', label: 'Medium', handle: 'blog.graphers.io', href: 'https://blog.graphers.io' },
  { id: 'linkedin', label: 'LinkedIn', handle: 'Maruthi Prithivirajan', href: 'https://sg.linkedin.com/in/maruthi-prithivirajan-lokananthan' },
  { id: 'x', label: 'X', handle: '@maruthiprithivi', href: 'https://x.com/maruthiprithivi' },
  { id: 'reddit', label: 'Reddit', handle: 'u/thelocalnode', href: 'https://www.reddit.com/user/thelocalnode/' },
  { id: 'github', label: 'GitHub', handle: 'maruthiprithivi/the-local-node', href: 'https://github.com/maruthiprithivi/the-local-node' },
];

const NAV = [
  ['/learnings/', 'Learnings'],
  ['/benchmarks/', 'Benchmarks'],
  ['/series/context-engine/', 'Series'],
  ['/library/', 'Library'],
];

export const esc = (s) => String(s)
  .replaceAll('&', '&amp;')
  .replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;')
  .replaceAll('"', '&quot;');

const I = {
  search: '<circle cx="10" cy="10" r="6.5"/><path d="M15 15l6 6"/>',
  sun: '<circle cx="12" cy="12" r="4.5"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  menu: '<path d="M3 7h18M3 17h18"/>',
  close: '<path d="M5 5l14 14M19 5L5 19"/>',
};
export const icon = (n) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${I[n]}</svg>`;
export const name = '<a class="name" href="/" aria-label="The Local Node, home">thelocaln<i></i>de</a>';
export const line = (draw, size) => `<svg class="ln" data-draw="${draw}"${size ? ` data-size="${size}"` : ''} aria-hidden="true"></svg>`;

export const top = (nav, page = true) => `<header class="top${page ? ' page' : ''}"><div class="wrap">${name}<nav id="nav" aria-label="Main">${NAV.map(([h, t]) => `<a href="${h}"${nav === h ? ' aria-current="page"' : ''}>${t}</a>`).join('')}</nav><div class="tools"><button class="tool" type="button" data-find aria-label="Search">${icon('search')}</button><button class="tool" type="button" data-theme-switch aria-label="Use dark mode">${icon('sun')}</button><button class="tool burger" type="button" aria-expanded="false" aria-controls="nav" aria-label="Menu">${icon('menu')}${icon('close')}</button></div></div></header>`;

export const foot = `<footer class="foot"><div class="wrap"><div>${name}<p>Learn by building. Practical local AI, measured on real hardware.</p></div><div><h2>Explore</h2><ul><li><a href="/learnings/">Learnings</a></li><li><a href="/benchmarks/">Benchmarks</a></li><li><a href="/series/context-engine/">Context Engine</a></li><li><a href="/videos/">Videos</a></li><li><a href="/library/">Library</a></li></ul></div><div><h2>Follow</h2><ul>${CHANNELS.map((c) => `<li><a href="${c.href}">${c.label}</a></li>`).join('')}</ul></div><div><h2>Site</h2><ul><li><a href="/about/">About</a></li><li><a href="/channels/">Channels</a></li><li><a href="/privacy/">Privacy</a></li><li><a href="/rss.xml">RSS</a></li></ul></div></div></footer>`;

const PRE = `<script>{let t;try{t=localStorage.getItem('tln-theme')}catch{}if(new URLSearchParams(location.search).has('dark'))t='signal';document.documentElement.dataset.theme=t||(matchMedia('(prefers-color-scheme: dark)').matches?'signal':'atlas')}</script>`;

export function page(p) {
  const title = p.title === 'home' ? 'The Local Node' : `${p.title} | The Local Node`;
  const url = `${SITE.url}${p.path || '/'}`;
  return `<!doctype html>
<html lang="en" data-theme="atlas">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(p.desc)}">
${p.robots ? `<meta name="robots" content="${esc(p.robots)}">\n` : ''}<link rel="canonical" href="${esc(url)}">
<link rel="alternate" type="application/rss+xml" title="The Local Node" href="${SITE.url}/rss.xml">
<meta property="og:site_name" content="The Local Node">
<meta property="og:type" content="website">
<meta property="og:title" content="${esc(p.title === 'home' ? 'The Local Node' : p.title)}">
<meta property="og:description" content="${esc(p.desc)}">
<meta property="og:url" content="${esc(url)}">
<meta property="og:image" content="${SITE.url}/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="${esc(p.title === 'home' ? 'The Local Node' : p.title)}">
<meta name="twitter:description" content="${esc(p.desc)}">
<meta name="twitter:image" content="${SITE.url}/og.png">
<meta name="twitter:creator" content="@maruthiprithivi">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<meta name="theme-color" content="#62D68F">
<link rel="stylesheet" href="/brand/tokens.css">
<link rel="stylesheet" href="/brand/components/bundle.css">
<link rel="stylesheet" href="/site.css">
<link rel="stylesheet" href="/hub.css">
${PRE}
</head>
<body${p.cls ? ` class="${p.cls}"` : ''}>
<a class="skip" href="#main">Skip to content</a>
${p.body.trim()}
${p.foot === false ? '' : foot}
<script src="/search.js"></script>
<script src="/line.js"></script>
<script src="/charts.js"></script>
<script src="/site.js"></script>
<script src="/hub.js"></script>
${p.script ? `<script>\n${p.script.trim()}\n</script>` : ''}
</body>
</html>
`;
}

export function prettyDate(iso) {
  const [y, m, d] = iso.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC',
  });
}
