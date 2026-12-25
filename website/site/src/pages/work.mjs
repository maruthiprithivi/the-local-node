// one page for each subject in works.json
import { top, works, videos, formats, icon, code, tile, esc, FORMAT, TOPIC } from '../parts.mjs';
const day = (d) => new Date(d + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
const WORDS = { watch: 'Watch it', short: 'Watch the Short', read: 'Read it', run: 'Run it yourself', talk: 'Talk about it' };
const way = (f) => `<li data-k="${f.kind}"><a href="${esc(f.url)}" target="_blank" rel="noopener"><span class="ic">${icon(f.kind)}</span><span><b>${WORDS[f.kind]}</b><span>${esc(f.title)}</span></span><span class="e">${[f.on, f.len].filter(Boolean).join(', ')}${icon('out')}</span><span class="sr">, opens in a new tab</span></a></li>`;
export default works.map((w, i) => { const like = works.filter((x) => x.id !== w.id && x.topic === w.topic).slice(0, 2), next = works[(i + 1) % works.length], more = [...like, ...(like.includes(next) ? works.filter((x) => x.topic !== w.topic).slice(0, 1) : [next])].slice(0, 3);
  return { file: w.id + '.html', title: w.title, og: `media/og/${w.id}.jpg`, desc: esc(w.line), body: `
<div class="field one" data-theme="${w.track}" data-one="${w.id}">${top('explore.html', false)}
<div class="wrap in" id="main"><div class="show"><div class="pic" data-now><img src="media/covers/${w.id}.webp" alt="" width="1280" height="800"></div><div class="ctl" data-ctl></div></div>
<div class="words"><h1>${esc(w.title)}</h1><p class="lead">${esc(w.line)}</p>${formats(w)}</div></div></div>
<main>${w.say.length ? `<section class="band"><div class="wrap"><h2 class="sr">What came out</h2><div class="found n${w.say.length}">${w.say.map(([n, s]) => `<div><b>${esc(n)}</b><p>${esc(s)}</p></div>`).join('')}</div><p class="fine">${esc(w.source)}</p></div></section>` : ''}
<section class="band${w.say.length ? ' quiet' : ''}" id="ways"><div class="wrap two"><div><h2>${w.formats.length > 1 ? 'Pick how you want it' : 'Where to go next'}</h2><p class="mid" style="margin-top:var(--s-3)">Last added on ${day(w.date)}</p></div><div><ul class="ways">${w.formats.map(way).join('')}</ul>${w.kit ? `<div style="margin-top:var(--s-5)">${code('Get the code', `<span class="p">$ </span>git clone https://github.com/maruthiprithivi/the-local-node\n<span class="p">$ </span>cd the-local-node/episodes/${w.kit}`)}</div>` : ''}</div></div></section>
<section class="band"><div class="wrap"><h2>More like this</h2><ul class="tiles" data-tiles style="margin-top:var(--s-6)">${more.map((x) => tile(x, 4)).join('')}</ul></div></section></main>` }; });
