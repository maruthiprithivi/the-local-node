import { top, works, pic, esc, spans, signup } from '../parts.mjs';
const A = works.flatMap((w) => w.formats.filter((f) => f.kind === 'read').map((f) => ({ ...f, w }))).sort((a, b) => b.date.localeCompare(a.date)), s = spans(A.length), when = (d) => new Date(d + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
export default { file: 'notes.html', title: 'Articles', og: 'media/og/notes.jpg', desc: 'What worked, what broke, and the numbers behind it.', body: `
${top('notes.html')}
<main id="main"><div class="wrap plain"><h1>What worked, <span class="wavy">what broke</span></h1></div>
<div class="wrap" style="padding-bottom:var(--s-8)"><ul class="tiles" data-tiles>${A.map((a, i) => `<li class="field tile${s[i] >= 8 ? ' broad' : ''}" style="--span:${s[i]}" data-theme="${a.w.track}">${pic(a.w.id)}<div class="say"><h2 class="h4"><a href="${esc(a.url)}" target="_blank" rel="noopener">${esc(a.title)}<span class="sr">, on ${a.on}, opens in a new tab</span></a></h2>${s[i] >= 8 ? `<p>${esc(a.w.line)}</p>` : ''}<p class="f">${[a.len, when(a.date)].filter(Boolean).join(', ')}</p></div></li>`).join('')}</ul></div>
<section class="field band" data-theme="loam"><div class="wrap two"><h2>Get the next one by email</h2>${signup('notes-email')}</div></section></main>` };
