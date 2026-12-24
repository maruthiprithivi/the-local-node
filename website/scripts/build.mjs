import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { EPISODES } from '../hub/catalog.mjs';
import { courseChrome } from '../hub/html.mjs';
import { aboutPage, homePage, learningsPage, libraryPage, notFoundPage } from '../hub/pages.mjs';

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

for (const episode of EPISODES) {
  const kit = path.join(repo, episode.path);
  if (!fs.existsSync(kit)) throw new Error(`Catalog episode path missing: ${episode.path}`);
}

const hubPublic = path.join(root, 'hub/public');
for (const file of fs.readdirSync(hubPublic)) {
  fs.copyFileSync(path.join(hubPublic, file), path.join(output, file));
}

const writePage = (rel, html) => {
  const file = path.join(output, rel);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, html);
};
writePage('index.html', homePage());
writePage('about/index.html', aboutPage());
writePage('learnings/index.html', learningsPage());
writePage('library/index.html', libraryPage());
writePage('404.html', notFoundPage());

const chrome = courseChrome();
const injectCourseChrome = (dir) => {
  for (const item of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, item.name);
    if (item.isDirectory()) injectCourseChrome(file);
    else if (item.name.endsWith('.html')) {
      let html = fs.readFileSync(file, 'utf8');
      if (html.includes('tln-hub-bar')) continue;
      html = html.replace(/<\/head>/i, `${chrome.head}</head>`);
      html = html.replace(/<body([^>]*)>/i, `<body$1>${chrome.bar}`);
      html = html.replace(/<\/body>/i, `${chrome.foot}</body>`);
      fs.writeFileSync(file, html);
    }
  }
};
injectCourseChrome(dest);

const errors = [];
walkLinks(output, errors);
if (errors.length) throw new Error(`Broken local links (${errors.length}):\n${errors.slice(0, 20).join('\n')}`);
console.log(`Built The Local Node: ${spine.length} course stops, ${fs.readdirSync(path.join(dest, 'media/videos')).length} videos`);

function walkLinks(dir, errors) {
  for (const item of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, item.name);
    if (item.isDirectory()) walkLinks(file, errors);
    else if (item.name.endsWith('.html')) {
      const html = fs.readFileSync(file, 'utf8');
      for (const [, href] of html.matchAll(/\bhref="(\/[^"]*)"/g)) {
        const url = href.split(/[?#]/)[0];
        const target = path.join(output, decodeURIComponent(url));
        if (!fs.existsSync(target) && !fs.existsSync(target + '.html') && !fs.existsSync(path.join(target, 'index.html'))) {
          errors.push(`${path.relative(output, file)} → ${href}`);
        }
      }
    }
  }
}
