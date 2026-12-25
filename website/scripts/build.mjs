import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const root = path.resolve(import.meta.dirname, '..');
const repo = path.resolve(root, '..');
const track = path.join(repo, 'tracks/ai-field-engineer');
const web = path.join(root, 'ai-field-engineer');
const output = path.join(root, 'dist');
const dest = path.join(output, 'ai-field-engineer');
const prefix = '/ai-field-engineer';
const site = path.join(root, 'site');
const SKIP_HTML = new Set(['components.html', 'lesson.html', 'docs.html', 'blog.html']);
const SKIP_SITE = new Set(['src', 'README.md', ...SKIP_HTML]);
const run = (cmd, args, cwd) => execFileSync(cmd, args, {
  cwd, stdio: 'inherit', env: { ...process.env, ASTRO_TELEMETRY_DISABLED: '1', STRICT: '1' },
});

if (!fs.existsSync(path.join(web, 'node_modules'))) run('npm', ['ci', '--no-audit', '--no-fund'], web);
run('node', ['scripts/sync.mjs'], web);
run(path.join(web, 'node_modules/.bin/astro'), ['build'], web);
run('node', ['scripts/search-index.mjs'], web);

fs.rmSync(output, { recursive: true, force: true });
fs.mkdirSync(output, { recursive: true });
fs.cpSync(path.join(web, 'dist'), dest, { recursive: true });
fs.mkdirSync(path.join(dest, 'media/videos'), { recursive: true });
fs.mkdirSync(path.join(dest, 'media/posters'), { recursive: true });
for (const file of fs.readdirSync(path.join(track, '01-videos')).filter(f => f.endsWith('.mp4'))) {
  const source = path.join(track, '01-videos', file);
  if (fs.statSync(source).size > 25 * 1024 * 1024) throw new Error(`${file} exceeds Cloudflare's 25 MiB asset limit`);
  fs.copyFileSync(source, path.join(dest, 'media/videos', file));
  const poster = path.join(track, 'assets/posters', file.replace(/\.mp4$/, '.jpg'));
  if (!fs.existsSync(poster)) throw new Error(`Missing poster ${poster}; run npm run posters`);
  fs.copyFileSync(poster, path.join(dest, 'media/posters', path.basename(poster)));
}

// Astro prefixes its own links. Course-authored links and the progress spine are root-relative in the
// original standalone kit, so scope those to this track when assembling the multi-track site.
const rootUrl = /\b(href|src|poster|action)=(['"])\/(?!\/|ai-field-engineer(?:\/|\2))/g;
const fromUrl = /([?&]from=)\/(?!ai-field-engineer\/)/g;
const walk = (dir) => {
  for (const item of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, item.name);
    if (item.isDirectory()) walk(file);
    else if (item.name.endsWith('.html')) {
      const html = fs.readFileSync(file, 'utf8')
        .replace(rootUrl, (_, attr, quote) => `${attr}=${quote}${prefix}/`)
        .replace(fromUrl, (_, start) => `${start}${prefix}/`);
      fs.writeFileSync(file, html);
    }
  }
};
walk(dest);

const spineFile = path.join(dest, 'kit-spine.js');
const spineSource = fs.readFileSync(spineFile, 'utf8');
const match = spineSource.match(/window\.KIT_SPINE\s*=\s*(\[[\s\S]*\]);/);
if (!match) throw new Error('Could not find the course spine');
const spine = JSON.parse(match[1]);
for (const page of spine) page.r = prefix + page.r;
fs.writeFileSync(spineFile, spineSource.replace(match[1], JSON.stringify(spine)));

const hubBar = `<nav class="tln-hubbar" aria-label="thelocalnode"><strong>thelocalnode</strong><a href="/">Home</a><a href="/explore.html">Everything</a><a href="/videos.html">Videos</a><a href="/notes.html">Articles</a><a href="/course.html">Course</a><a href="/about.html">About</a></nav>`;
const themeSync = `<script>(()=>{try{const t=localStorage.getItem('tln-theme');if(t==='signal')localStorage.setItem('starlight-theme','dark');if(t==='atlas')localStorage.setItem('starlight-theme','light');}catch{}})();</script>`;
const addHub = (dir) => {
  for (const item of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, item.name);
    if (item.isDirectory()) addHub(file);
    else if (item.name.endsWith('.html')) {
      let html = fs.readFileSync(file, 'utf8');
      if (!html.includes('tln-theme-sync')) html = html.replace('<head>', `<head>${themeSync.replace('<script>', '<script id="tln-theme-sync">')}`);
      if (!html.includes('tln-hubbar')) {
        html = html.includes('</header>')
          ? html.replace('</header>', `</header>${hubBar}`)
          : html.replace(/<body([^>]*)>/, `<body$1>${hubBar}`);
      }
      fs.writeFileSync(file, html);
    }
  }
};
addHub(dest);

const labDir = path.join(dest, 'lab-book');
if (fs.existsSync(labDir)) {
  for (const file of fs.readdirSync(labDir).filter((f) => f.endsWith('.html'))) {
    const p = path.join(labDir, file);
    let html = fs.readFileSync(p, 'utf8');
    html = html
      .replace(/<link rel="preconnect" href="https:\/\/fonts.googleapis.com">\s*/g, '')
      .replace(/<link rel="preconnect" href="https:\/\/fonts.gstatic.com" crossorigin>\s*/g, '')
      .replace(/<link rel="stylesheet" href="https:\/\/fonts.googleapis.com\/css2\?[^"]+">/g, '<link rel="stylesheet" href="/design-system/tokens.css"><style>body{font-family:"Atkinson Hyperlegible Next","Segoe UI",system-ui,sans-serif}h1,h2,h3{font-family:Gabarito,"Trebuchet MS",system-ui,sans-serif;font-weight:800}code,pre{font-family:"Atkinson Hyperlegible Mono",ui-monospace,Menlo,monospace}</style>')
      .replaceAll('Bricolage Grotesque', 'Gabarito')
      .replaceAll('IBM Plex Sans', 'Atkinson Hyperlegible Next')
      .replaceAll('IBM Plex Mono', 'Atkinson Hyperlegible Mono');
    if (!html.includes('tln-hubbar')) html = html.replace(/<body([^>]*)>/, `<body$1>${hubBar}`);
    fs.writeFileSync(p, html);
  }
}

// Never publish private foundations material, even if a local folder is present.
const dropPrivate = (dir) => {
  if (!fs.existsSync(dir)) return;
  for (const item of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, item.name);
    if (item.isDirectory()) {
      if (item.name === 'foundations') fs.rmSync(file, { recursive: true, force: true });
      else dropPrivate(file);
    }
  }
};
dropPrivate(dest);

const siteUrl = process.env.SITE_URL || 'https://thelocalnode.dev';
run(process.execPath, [path.join(site, 'src/build.mjs')], root);

const copyPublic = (from, to, skip = new Set()) => {
  fs.mkdirSync(to, { recursive: true });
  for (const item of fs.readdirSync(from, { withFileTypes: true })) {
    if (skip.has(item.name)) continue;
    const src = path.join(from, item.name);
    const out = path.join(to, item.name);
    if (item.isDirectory()) copyPublic(src, out);
    else fs.copyFileSync(src, out);
  }
};

copyPublic(site, output, SKIP_SITE);
copyPublic(path.join(root, 'design-system/fonts'), path.join(output, 'design-system/fonts'));
copyPublic(path.join(root, 'design-system/assets'), path.join(output, 'design-system/assets'));
fs.mkdirSync(path.join(output, 'design-system/components'), { recursive: true });
fs.copyFileSync(path.join(root, 'design-system/tokens.css'), path.join(output, 'design-system/tokens.css'));
fs.copyFileSync(path.join(root, 'design-system/tokens.json'), path.join(output, 'design-system/tokens.json'));
fs.copyFileSync(path.join(root, 'design-system/components/bundle.css'), path.join(output, 'design-system/components/bundle.css'));

const rewriteRoot = (dir) => {
  for (const item of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, item.name);
    if (item.isDirectory()) {
      if (item.name !== 'ai-field-engineer') rewriteRoot(file);
    } else if (/\.(html|css|js|webmanifest)$/.test(item.name)) {
      const text = fs.readFileSync(file, 'utf8');
      const next = text.replaceAll('../design-system/', 'design-system/');
      if (next !== text) fs.writeFileSync(file, next);
    }
  }
};
rewriteRoot(output);

writeBenchmarks();

const redirects = [
  '/library /explore 301',
  '/library/ /explore 301',
  '/learnings /explore 301',
  '/learnings/ /explore 301',
  '/series/context-engine /explore?t=memory 301',
  '/series/context-engine/ /explore?t=memory 301',
  '/channels /#get-the-next-one 301',
  '/channels/ /#get-the-next-one 301',
  '/videos/ /videos 301',
  '/ai-field-engineer /course 301',
  '/ai-field-engineer/ /course 301',
  '/about/ /about 301',
  '/privacy/ /privacy 301',
  '/benchmarks /benchmarks/ 301',
].join('\n') + '\n';
fs.writeFileSync(path.join(output, '_redirects'), redirects);

const errors = [];
walkLinks(output, errors);
for (const name of SKIP_HTML) {
  if (fs.existsSync(path.join(output, name))) errors.push(`sample page leaked into public build: ${name}`);
}
if (fs.existsSync(path.join(output, 'src')) || fs.existsSync(path.join(output, 'components.html'))) {
  errors.push('src/ or components.html leaked into public build');
}
if (errors.length) throw new Error(`Broken local links (${errors.length}):\n${errors.slice(0, 40).join('\n')}`);
console.log(`Built thelocalnode: ${spine.length} course stops, ${fs.readdirSync(path.join(dest, 'media/videos')).length} videos, SITE_URL=${siteUrl}`);

function writeBenchmarks() {
  const { benchmarks } = JSON.parse(fs.readFileSync(path.join(root, 'src/data/benchmarks.json'), 'utf8'));
  const kits = [...new Set(benchmarks.map((b) => b.kit))];
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
  const rows = benchmarks.map((b) => `<tr data-kit="${esc(b.kit)}"><td>${esc(b.kit)}</td><td><b>${esc(b.measurement)}</b><br>${esc(b.setup)}</td><td>${esc(b.result)}</td><td>${esc(b.source)}<br><a href="${esc(b.reproUrl)}">Reproduce</a><br><span class="fine">${esc(b.reproduce)}</span></td></tr>`).join('\n');
  const html = `<!doctype html>
<html lang="en" data-theme="atlas">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Benchmarks | The Local Node</title><meta name="description" content="Hardware and inference measurements copied from episode results in this repository."><link rel="canonical" href="${siteUrl}/benchmarks/"><link rel="stylesheet" href="../design-system/tokens.css"><link rel="stylesheet" href="../design-system/components/bundle.css"><link rel="stylesheet" href="../site.css"><script>{let t;try{t=localStorage.getItem('tln-theme')}catch{}document.documentElement.dataset.theme=t||(matchMedia('(prefers-color-scheme: dark)').matches?'signal':'atlas')}</script></head>
<body><a class="skip" href="#main">Skip to content</a>
<header class="top page"><div class="wrap"><a class="name" href="../index.html" aria-label="thelocalnode, home">thelocaln<i></i>de</a><nav id="nav" aria-label="Main"><a href="../explore.html">Everything</a><a href="../videos.html">Videos</a><a href="../notes.html">Articles</a><a href="../course.html">Course</a></nav></div></header>
<main id="main" class="wrap band">
<div class="plain"><h1>Numbers with a <span class="wavy">source</span></h1><p class="lead">Measurements copied from episode RESULTS, README, WRITEUP, and CSV files. Absolute times will differ on other hardware.</p></div>
<p class="mid">${benchmarks.length} rows from ${kits.length} kits</p>
<table class="stack"><thead><tr><th>Kit</th><th>Measurement</th><th>Result</th><th>Source and reproduce</th></tr></thead><tbody>
${rows}
</tbody></table>
</main>
<footer class="foot"><div class="wrap"><div><a class="name" href="../index.html" aria-label="thelocalnode, home">thelocaln<i></i>de</a><p>Learn by building. Data and AI you can run on your own machine.</p></div><div><h2>Site</h2><ul><li><a href="../about.html">About</a></li><li><a href="../privacy.html">Privacy</a></li><li><a href="../rss.xml">RSS</a></li></ul></div></div></footer>
<script src="../search.js"></script><script src="../site.js"></script>
</body></html>
`;
  fs.mkdirSync(path.join(output, 'benchmarks'), { recursive: true });
  fs.writeFileSync(path.join(output, 'benchmarks/index.html'), html);
}

function walkLinks(dir, errors) {
  for (const item of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, item.name);
    if (item.isDirectory()) walkLinks(file, errors);
    else if (item.name.endsWith('.html')) {
      const html = fs.readFileSync(file, 'utf8');
      for (const [, href] of html.matchAll(/\b(?:href|src)="([^"]*)"/g)) {
        if (!href || /^(https?:|data:|mailto:|#)/.test(href) || href.startsWith('//')) continue;
        const url = href.split(/[?#]/)[0];
        if (!url) continue;
        const target = url.startsWith('/')
          ? path.join(output, decodeURIComponent(url))
          : path.resolve(path.dirname(file), decodeURIComponent(url));
        if (!fs.existsSync(target) && !fs.existsSync(target + '.html') && !fs.existsSync(path.join(target, 'index.html'))) {
          errors.push(`${path.relative(output, file)} → ${href}`);
        }
      }
    }
  }
}
