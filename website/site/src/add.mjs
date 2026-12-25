// node site/src/add.mjs <link> [options]    makes a card from a link: title, picture and words come from the platform where it gives them.
//   --title "…"   --words "…"   --picture file.png   --kind video|short|pages|picture|article|post|thread|code
//   --track signal|meadow|harbor|sheet|loam   --about speed,memory   --date 2026-12-24   --len "8 min"   --by "Name, if it is not yours"
// Then run build.mjs. Asks the platform once, saves everything here, and loads nothing from it on the page.
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const src = path.dirname(fileURLToPath(import.meta.url)), file = path.join(src, 'elsewhere.json'), dir = path.join(src, '../media/elsewhere');
const [link, ...rest] = process.argv.slice(2), opt = {}; for (let i = 0; i < rest.length; i += 2) opt[rest[i].replace(/^--/, '')] = rest[i + 1];
if (!link) { console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(0, 5).join('\n').replace(/^\/\/ ?/gm, '')); process.exit(1); }
const u = new URL(link); if (u.protocol !== 'https:') { console.error('Use an https link.'); process.exit(1); }
const h = u.hostname.replace(/^(www|m|old|mobile)\./, ''), at = (...n) => n.some((x) => h === x || h.endsWith('.' + x));
const P = at('youtube.com', 'youtu.be') ? { on: 'YouTube', kind: /\/shorts\//.test(u.pathname) ? 'short' : 'video', ask: 'https://www.youtube.com/oembed?format=json&url=' }
  : at('x.com', 'twitter.com') ? { on: 'X', kind: 'post', ask: 'https://publish.x.com/oembed?omit_script=1&dnt=1&url=' }
  : at('reddit.com') ? { on: 'Reddit', kind: 'thread', ask: 'https://www.reddit.com/oembed?url=' }
  : at('linkedin.com') ? { on: 'LinkedIn', kind: 'picture' } : at('medium.com') ? { on: 'Medium', kind: 'article' } : at('github.com') ? { on: 'GitHub', kind: 'code' }
  : at('news.ycombinator.com') ? { on: 'Hacker News', kind: 'thread' } : { on: h, kind: 'article' };
const TRACK = { video: 'meadow', short: 'harbor', pages: 'loam', picture: 'meadow', article: 'harbor', post: 'sheet', thread: 'loam', code: 'signal' };
const text = (s = '') => s.replace(/<br\s*\/?>/gi, '\n').replace(/<[^>]+>/g, '').replace(/&(#x?[0-9a-f]+|\w+);/gi, (m, c) => c[0] === '#' ? String.fromCodePoint(c[1].toLowerCase() === 'x' ? parseInt(c.slice(2), 16) : +c.slice(1)) : { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', mdash: '\u2014', ndash: '\u2013', hellip: '…' }[c] ?? m).trim();
const get = async (url) => { const r = await fetch(url, { headers: { 'user-agent': 'thelocalnode-site/1.0' }, signal: AbortSignal.timeout(15000) }); if (!r.ok) throw new Error(`${new URL(url).hostname} answered ${r.status}`); return r; };
const e = { id: '', on: P.on, kind: opt.kind || P.kind, title: '', date: opt.date || new Date().toISOString().slice(0, 10) }, note = [];
let shot = '';
try {
  if (P.ask) { const j = await (await get(P.ask + encodeURIComponent(u.href))).json(); e.title = text(j.title); shot = j.thumbnail_url || ''; if (P.on === 'X') { e.words = text((/<p[^>]*>([^]*?)<\/p>/.exec(j.html) || [])[1]).replace(/\s*(pic\.twitter\.com|https:\/\/t\.co)\/\S+/g, '').trim(); e.title = e.words.split(/(?<=[.!?])\s|\n/)[0].slice(0, 70); } }
  else { const t = await (await get(u.href)).text(), og = (n) => text((new RegExp(`<meta[^>]+(?:property|name)=["']${n}["'][^>]*content=["']([^"']*)["']`, 'i').exec(t) || new RegExp(`<meta[^>]+content=["']([^"']*)["'][^>]*(?:property|name)=["']${n}["']`, 'i').exec(t) || [])[1]); e.title = og('og:title') || text((/<title[^>]*>([^]*?)<\/title>/i.exec(t) || [])[1]); shot = og('og:image'); }
} catch (x) { if (!opt.title) note.push(`${P.on} gave no details (${x.message}).`); }
for (const k of ['title', 'words', 'len', 'by']) if (opt[k]) e[k] = opt[k].replace(/\\n/g, '\n');
if (!e.title) { console.error((note.join('\n') + '\nNo title yet. Run it again with --title "…"').trim()); process.exit(1); }
if (/post|thread|code/.test(e.kind) && !e.words) { if (e.kind === 'code') e.words = 'gh repo clone ' + u.pathname.split('/').slice(1, 3).join('/'); else e.words = e.title; }
if (e.words && e.kind !== 'code' && e.words.length > 240) e.words = e.words.slice(0, 240).replace(/\s+\S*$/, '') + '…'; // an excerpt, the rest is one click away
const list = JSON.parse(fs.readFileSync(file, 'utf8')); if (list.some((x) => x.url === u.href)) { console.error('That link is already in elsewhere.json.'); process.exit(1); }
const slug = e.title.toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40).replace(/-$/, '') || 'post'; e.id = slug; for (let n = 2; list.some((x) => x.id === e.id); n++) e.id = `${slug}-${n}`;
fs.mkdirSync(dir, { recursive: true });
if (e.kind === 'pages') { // --picture folder/name   means folder/name-1.webp, name-2.webp …
  const b = opt.picture && path.join(path.dirname(opt.picture), path.basename(opt.picture)); let n = 0; while (b && fs.existsSync(`${b}-${n + 1}.webp`)) { n++; fs.copyFileSync(`${b}-${n}.webp`, path.join(dir, `${e.id}-${n}.webp`)); } if (!n) { console.error('A carousel needs its pages: --picture folder/name, with name-1.webp, name-2.webp and so on.'); process.exit(1); } e.pages = n; e.picture = 'elsewhere/' + e.id;
} else if (!/post|thread|code/.test(e.kind)) {
  const EXT = { 'image/jpeg': '.jpg', 'image/png': '.png', 'image/webp': '.webp' };
  if (opt.picture) { const x = path.extname(opt.picture).toLowerCase(); if (!/^\.(jpe?g|png|webp)$/.test(x)) { console.error('Use a JPG, PNG or WebP picture.'); process.exit(1); } fs.copyFileSync(opt.picture, path.join(dir, e.id + x)); e.picture = `elsewhere/${e.id}${x}`; }
  else { const id = P.on === 'YouTube' && (u.searchParams.get('v') || u.pathname.split('/').filter(Boolean).pop()); // the large picture first, the small one if there is none
    for (const s of [id && `https://i.ytimg.com/vi/${id}/maxresdefault.jpg`, shot].filter((s) => s && /^https:/.test(s))) try { const r = await get(s), x = EXT[(r.headers.get('content-type') || '').split(';')[0]]; if (!x) continue; fs.writeFileSync(path.join(dir, e.id + x), Buffer.from(await r.arrayBuffer())); e.picture = `elsewhere/${e.id}${x}`; break; } catch {}
    if (e.picture) note.push('Look at the picture: the site shows no characters, so swap it with --picture if Mira, Theo or Bolt are on it.'); else { e.kind = 'post'; e.words ||= e.title; note.push('No picture found, so the card shows the title in large type. Add one with --picture.'); } }
}
e.track = opt.track || TRACK[e.kind]; e.about = (opt.about || '').split(',').map((s) => s.trim()).filter(Boolean); e.url = u.href;
fs.writeFileSync(file, '[\n' + [e, ...list].map((x) => '  ' + JSON.stringify(x)).join(',\n') + '\n]\n');
console.log(`Added "${e.title}" (${e.on}, ${e.kind}). ${note.join(' ')}\nNow run: node site/src/build.mjs`);
