import { top, vtile, videos, classes, works, icon, esc, pic } from '../parts.mjs';
const V = works.flatMap((w) => w.formats.filter((f) => f.on === 'YouTube').map((f) => ({ ...f, w }))).sort((a, b) => b.date.localeCompare(a.date)), big = V.find((v) => v.kind === 'watch'), S = V.filter((v) => v.kind === 'short'), when = (d) => new Date(d + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
const out = (v) => `href="${esc(v.url)}" target="_blank" rel="noopener"`;
export default { file: 'videos.html', title: 'Videos', og: 'media/og/videos.jpg', desc: 'Videos, Shorts and the 18 learning path videos from thelocalnode.', body: `
${top('videos.html')}
<main id="main"><div class="wrap plain"><h1>Watch it <span class="wavy">work</span></h1></div>
<div class="wrap newest"><div class="field tile lead1" data-theme="${big.w.track}" data-video="${/[\w-]{11}$/.exec(big.url)[0]}">${pic(big.w.id)}<span class="pl" aria-hidden="true">${icon('play')}</span><div class="say"><h2 class="h3"><a ${out(big)}>${esc(big.title)}</a></h2><p class="f">${big.len} on YouTube, ${when(big.date)}</p></div></div>
<ul class="shorts">${S.map((v, i) => `<li class="field tile" data-theme="${v.w.track}" data-video="${/[\w-]{11}$/.exec(v.url)[0]}" data-tall><div class="num"><b>${esc((v.big || v.w.say.at(-1))[0]).replace(/ (?=\d+$)/, '&nbsp;')}</b><p>${esc((v.big || v.w.say.at(-1))[1])}</p></div><div class="say"><h3><a ${out(v)}>${esc(v.title)}</a></h3><p class="f">Short, ${when(v.date)}</p></div></li>`).join('')}</ul></div>
${classes.map((c) => `<section class="wrap shelf12"><h2 class="h3">${c.name}</h2><ul class="tiles">${videos.filter((v) => c.days.includes(v.day)).map(vtile).join('')}</ul></section>`).join('\n')}
</main>` };
