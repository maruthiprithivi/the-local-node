import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { buildSite } from './site.mjs';

const root = path.resolve(import.meta.dirname, '..');
const repo = path.resolve(root, '..');
const track = path.join(repo, 'tracks/ai-field-engineer');
const web = path.join(root, 'ai-field-engineer');
const output = path.join(root, 'dist');
const dest = path.join(output, 'ai-field-engineer');
const prefix = '/ai-field-engineer';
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

const hubBar = `<nav class="tln-hubbar" aria-label="The Local Node"><strong>The Local Node</strong><a href="/">Home</a><a href="/learnings/">Learnings</a><a href="/benchmarks/">Benchmarks</a><a href="/series/context-engine/">Series</a><a href="/library/">Library</a><a href="/about/">About</a></nav>`;
const archiveNote = `<p class="archive-note">This course is archived. It may be revisited later.</p>`;
const archiveStyle = `<style>.archive-note{margin:0;padding:12px max(24px,4vw);background:#FFCB3D;color:#10261C;font:650 16px/1.45 "Atkinson Hyperlegible Next",system-ui,sans-serif;position:sticky;top:calc(var(--sl-nav-height, 3.5rem) + 4.25rem);z-index:7}.tln-hubbar{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;padding:12px max(24px,4vw);background:#0E3325;color:#fff;font:650 16px/1.3 "Atkinson Hyperlegible Next",system-ui,sans-serif}.tln-hubbar a{color:#62D68F;text-decoration:none;min-height:44px;display:inline-flex;align-items:center}</style>`;
const robots = `<meta name="robots" content="noindex, nofollow">`;
const themeSync = `<script>(()=>{try{const t=localStorage.getItem('tln-theme');if(t==='signal')localStorage.setItem('starlight-theme','dark');if(t==='atlas')localStorage.setItem('starlight-theme','light');}catch{}})();</script>`;
const addHub = (dir) => {
  for (const item of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, item.name);
    if (item.isDirectory()) addHub(file);
    else if (item.name.endsWith('.html')) {
      let html = fs.readFileSync(file, 'utf8');
      if (!html.includes('name="robots"')) html = html.replace('<head>', `<head>${robots}${archiveStyle}`);
      if (!html.includes('tln-theme-sync')) html = html.replace('<head>', `<head>${themeSync.replace('<script>', '<script id="tln-theme-sync">')}`);
      if (!html.includes('class="tln-hubbar"')) {
        html = html.includes('</header>')
          ? html.replace('</header>', `</header>${hubBar}`)
          : html.replace(/<body([^>]*)>/, `<body$1>${hubBar}`);
      }
      if (!html.includes('class="archive-note"')) {
        html = html.includes(hubBar)
          ? html.replace(hubBar, `${hubBar}${archiveNote}`)
          : html.replace(/<body([^>]*)>/, `<body$1>${archiveNote}`);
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
      .replace(/<link rel="stylesheet" href="https:\/\/fonts.googleapis.com\/css2\?[^"]+">/g, '<link rel="stylesheet" href="/brand/tokens.css"><style>body{font-family:"Atkinson Hyperlegible Next","Segoe UI",system-ui,sans-serif}h1,h2,h3{font-family:Gabarito,"Trebuchet MS",system-ui,sans-serif;font-weight:800}code,pre{font-family:"Atkinson Hyperlegible Mono",ui-monospace,Menlo,monospace}</style>')
      .replaceAll('Bricolage Grotesque', 'Gabarito')
      .replaceAll('IBM Plex Sans', 'Atkinson Hyperlegible Next')
      .replaceAll('IBM Plex Mono', 'Atkinson Hyperlegible Mono');
    if (!html.includes('name="robots"')) html = html.replace(/<head([^>]*)>/, `<head$1>${robots}${archiveStyle}`);
    if (!html.includes('class="tln-hubbar"')) html = html.replace(/<body([^>]*)>/, `<body$1>${hubBar}${archiveNote}`);
    else if (!html.includes('class="archive-note"')) html = html.replace(hubBar, `${hubBar}${archiveNote}`);
    fs.writeFileSync(p, html);
  }
}

buildSite();

const errors = [];
walkLinks(output, errors);
if (errors.length) throw new Error(`Broken local links (${errors.length}):\n${errors.slice(0, 40).join('\n')}`);
console.log(`Built The Local Node: ${spine.length} course stops, ${fs.readdirSync(path.join(dest, 'media/videos')).length} videos`);

function walkLinks(dir, errors) {
  for (const item of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, item.name);
    if (item.isDirectory()) walkLinks(file, errors);
    else if (item.name.endsWith('.html')) {
      const html = fs.readFileSync(file, 'utf8');
      for (const [, href] of html.matchAll(/\b(?:href|src)="(\/[^"]*)"/g)) {
        const url = href.split(/[?#]/)[0];
        if (url.startsWith('//')) continue;
        const target = path.join(output, decodeURIComponent(url));
        if (!fs.existsSync(target) && !fs.existsSync(target + '.html') && !fs.existsSync(path.join(target, 'index.html'))) {
          errors.push(`${path.relative(output, file)} → ${href}`);
        }
      }
    }
  }
}
