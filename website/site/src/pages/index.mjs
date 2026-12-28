import { stage, tiles, filters, strip, latest, dayline, places, works, videos } from '../parts.mjs';
// six on the line at the top, seven others on the wall under it. Change the lists, the page follows.
const line6 = ['kv-cache', '37-bots', 'pgvector', 'speed', 'said-done', 'loom'], wall7 = ['prefix', 'redis', 'sandcastle', 'rag', 'tool-loop', 'frontier', 'context'], get = (id) => works.find((w) => w.id === id), W = [...wall7.map(get), ...works.filter((w) => !wall7.includes(w.id))];
export default { file: 'index.html', title: 'home', og: 'media/og/home.jpg', desc: 'Every test, video, article and piece of code from thelocalnode, in one place.', body: `
${stage(line6, `<h1>What happens when you run AI <span class="wavy">at home</span></h1><p class="lead">Tests, videos, articles and code. Move the line, press the picture.</p>`, 'index.html')}
<main>
<section class="band" id="all"><div class="wrap"><h2>Pick a way in</h2>${filters()}${tiles(W, videos, 'wall').replace('data-tiles', 'data-tiles data-few="7,4"')}<p class="after"><a class="btn" href="explore.html" data-all>See everything</a></p></div></section>
<div class="quiet">${strip('New this week, wherever it was posted', latest(9), '<a class="txt" href="explore.html">See everything</a>')}</div>
<section class="band night course12" data-theme="signal"><div class="wrap"><div class="sh"><h2>Twelve days, one line</h2><a class="btn" href="learning-path.html">Open my learning path</a></div>${dayline(4)}</div></section>
<section class="band" id="fit"><div class="wrap"><h2>What fits on your laptop?</h2><p class="lead" style="margin:var(--s-3) 0 var(--s-6)">A model has to sit in memory while it runs. Pick how much you have.</p>
  <form><fieldset class="pick"><legend>Memory in your machine</legend>${[8, 16, 24, 32, 64].map((g) => `<label><input type="radio" name="gb" value="${g}"${g === 16 ? ' checked' : ''}><span>${g} GB</span></label>`).join('')}</fieldset></form>
  <div class="bars" aria-live="polite"></div><p class="fine" style="margin-top:var(--s-5)">Sizes are for 4 bit files, at about 0.61 GB per billion weights. We leave 4 GB for your system and the conversation. Actual files vary by model.</p></div></section>
<section class="field band" data-theme="loam" id="get-the-next-one"><div class="wrap two"><div><h2>Get the next one</h2><p class="lead" style="margin:var(--s-3) 0 var(--s-6)">Wherever you already are. New posts also land in the <a href="rss.xml">RSS feed</a>.</p></div>${places()}</div></section>
</main>`, script: `
{ const M = [['3B', 3, 'quick answers, drafts'], ['8B', 8, 'everyday questions'], ['14B', 14, 'code and longer tasks'], ['32B', 32, 'harder questions'], ['70B', 70, 'the hardest, and the slowest']], box = document.querySelector('.bars');
  box.innerHTML = M.map(([n, , s]) => \`<div><b>\${n} weights</b><div class="t"><i></i><u></u></div><div class="say"><span></span><small>\${s}</small></div></div>\`).join('');
  const show = () => { const gb = +document.querySelector('[name=gb]:checked').value, free = gb - 4; M.forEach(([, b], i) => { const size = b * .61, r = box.children[i], ok = size <= free, max = Math.max(gb, 44), pc = (v) => v / max * 100 + '%'; r.classList.toggle('no', !ok); r.querySelector('i').style.width = pc(Math.min(size, free)); const u = r.querySelector('u'); u.style.left = pc(free); u.style.width = pc(Math.max(0, size - free)); r.querySelector('span').textContent = (ok ? 'Fits, ' : 'Too big, ') + (size < 10 ? size.toFixed(1) : Math.round(size)) + ' GB'; }); };
  document.querySelector('#fit .pick').addEventListener('change', show); show(); }` };
