import { latest, top, line, pager, course, signup, strip, more, inpost, pagesView, byline, share, term, means } from '../parts.mjs';
const N = course.notes.flatMap((m) => m.items);
export default { file: 'blog.html', title: 'The average hides your slowest users', og: 'og-blog.png', desc: 'One chart, three numbers, and which one to trust when you ask if your app is fast.', style: `.chart{display:block;width:100%;height:auto;margin-top:var(--s-4);touch-action:pan-y}.chart text{font-family:var(--font-sans);fill:var(--text-hi)}.chart .hit:focus{outline:none}.chart .b{transition:fill var(--quick)}.chart g.on .b{fill:var(--text-hi)}
.read{min-height:52px;margin-top:var(--s-1)}.read b{font-family:var(--font-display);font-weight:var(--w-speak);font-size:var(--t-row)}.wide-fig .pick{margin-top:var(--s-5)}.data{margin-top:var(--s-3)}.data summary{cursor:pointer;font-weight:var(--w-name);min-height:var(--ctl-s);display:flex;align-items:center}`, body: `
<div class="field has-line head" data-theme="loam">${line('graph', .26)}${top('notes.html', false)}<div class="wrap in"><h1>The average hides your <span class="wavy">slowest users</span></h1><p class="lead">Your dashboard says 201 milliseconds. One request in a hundred takes almost three times that.</p>${byline('24 December 2026', '6 minutes')}</div></div>
<main id="main"><article class="post prose">
  <p>Say you put a small model behind a web page. Your dashboard shows a good average, so you call it done. Then someone writes to say it is broken.</p>
  <p>You can both be right. You are looking at one number. They are one of the people that number leaves out.</p>
  <h2>Look at every request</h2>
  <p>Here are a thousand requests. Each bar counts how many took that long. Press a number to see where it lands.</p>
  <figure class="wide-fig"><h3 id="ct" class="h3">Most requests are quick. A few are very slow.</h3><p class="mid">Requests by response time, in milliseconds</p>
    <div class="tabs" role="group" aria-label="Mark a number on the chart"></div><svg class="chart" role="group" aria-labelledby="ct"></svg><p class="read" aria-live="polite"></p>
    <figcaption>Simulated: 1,000 requests drawn from a long-tailed distribution. The shape is typical of a queue in front of one model.</figcaption><details class="data"><summary>See the numbers as a table</summary><div class="scroll"><table><thead><tr><th>Response time</th><th class="n">Requests</th></tr></thead><tbody></tbody></table></div></details></figure>
  <h2>Three numbers, three questions</h2>
  <p>The <strong>median</strong>, or p50, is the person in the middle. Half your users wait less than this. It tells you how the app feels on an ordinary day.</p>
  <p>The <strong>average</strong> adds up every wait and shares it out. A handful of slow requests pull it to the right, so it describes nobody in particular.</p>
  <p>The <strong>${term('p99', means('p99'))}</strong> is the wait that only one request in a hundred goes past. It sounds rare. A page that makes twenty requests will hit it for about one visitor in five.</p>
  <h2>What to do about it</h2>
  <p>Stop asking whether the app is fast. Ask who it is slow for. With one model behind a page, the slow requests are often the ones that arrived while it was busy with a long answer. They were waiting in line.</p>
  <p>Put p50 and p99 next to each other on the dashboard and take the average off. When the gap between them grows, look at the queue first.</p>
  <p>If you want to see where that wait comes from, the lesson <a href="lesson.html">Where the wait goes</a> follows one request from click to first word.</p>
  ${inpost('wait-video')}
  <h2 id="short">The short version</h2>
  <p>The same idea in five pages. Go through it here, or open it on LinkedIn.</p>
  ${pagesView('average-pages', ['The average hides your slowest users', 'The same thousand requests: median 171 ms, average 201 ms, p99 587 ms', '18% of pages hit a slow call when 1% of calls are slow and a page makes twenty', 'Change the dashboard: put p50 and p99 side by side, take the average off, look at the queue when the gap grows', 'Ask who it is slow for'])}
  <div class="end">${share()}</div>
  ${pager({ href: 'blog.html', title: N[1].title }, null)}
  <div style="margin-top:var(--s-8)">${signup('post-email')}</div>
</article>
<div class="quiet">${strip('Newest, wherever it was posted', latest(8), more)}</div></main>`, script: `
{ // seeded, so the chart and the words always agree
  let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647, gauss = () => Math.sqrt(-2 * Math.log(rnd())) * Math.cos(2 * Math.PI * rnd());
  const T = Array.from({ length: 1000 }, () => 95 + Math.exp(4.32 + .83 * gauss())).sort((a, b) => a - b), avg = T.reduce((a, b) => a + b) / 1000, p = (q) => T[Math.ceil(q * 1000) - 1];
  const M = [['Median', p(.5), (v) => \`Half the requests finish in \${v} ms or less.\`], ['Average', avg, (v) => \`\${T.filter((t) => t < avg).length} of the 1,000 requests are quicker than the average of \${v} ms.\`], ['p99', p(.99), (v) => \`Ten requests in a thousand take longer than \${v} ms.\`]];
  window.__stats = M.map((m) => [m[0], m[1], T.at(-1)]);
  const svg = document.querySelector('.chart'), read = document.querySelector('.read'), tog = document.querySelector('.wide-fig .tabs'), NS = 'http://www.w3.org/2000/svg', el = (n, a, par = svg) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); par.appendChild(e); return e; };
  const step = 40, x0 = 80, x1 = 1000, bins = []; for (let a = x0; a < x1; a += step) bins.push([a, a + step, T.filter((t) => t >= a && (t < a + step || a + step >= x1)).length]);
  const max = Math.max(...bins.map((b) => b[2])); let cur = 1;
  document.querySelector('.data tbody').innerHTML = bins.map(([a, b, n], i) => \`<tr><td>\${a} to \${i === bins.length - 1 ? 'over 1,000' : b} ms</td><td class="n">\${n}</td></tr>\`).join('');
  const draw = () => { const W = svg.clientWidth || 900, phone = W < 560, H = phone ? 300 : 360, top = 56, base = H - 34, X = (v) => (v - x0) / (x1 - x0) * W, Y = (n) => base - n / max * (base - top); svg.setAttribute('viewBox', \`0 0 \${W} \${H}\`); svg.textContent = '';
    const [name, v] = M[cur];
    bins.forEach(([a, b, n], i) => { const g = el('g', {}), w = X(b) - X(a) - 2, h = Math.max(n ? 3 : 0, base - Y(n)), r = Math.min(4, h, w / 2), x = X(a) + 1, past = a >= v - step / 2; if (h) el('path', { class: 'b', fill: past ? 'var(--hue-terracotta)' : 'var(--hue-ink)', d: \`M\${x} \${base}V\${base - h + r}Q\${x} \${base - h} \${x + r} \${base - h}H\${x + w - r}Q\${x + w} \${base - h} \${x + w} \${base - h + r}V\${base}Z\` }, g);
      const hit = el('rect', { class: 'hit', x: X(a), y: top, width: w + 2, height: base - top, fill: 'transparent', tabindex: 0, role: 'img', 'aria-label': \`\${n} requests took \${a} to \${b} ms\` }, g); const on = () => { svg.querySelectorAll('g.on').forEach((q) => q.classList.remove('on')); g.classList.add('on'); say(\`\${n} requests\`, \`took \${a} to \${i === bins.length - 1 ? 'over 1,000' : b} ms\`); }, off = () => { g.classList.remove('on'); rest(); }; hit.onpointerenter = on; hit.onfocus = on; hit.onpointerleave = off; hit.onblur = off; });
    el('path', { d: \`M0 \${base}H\${W}\`, stroke: 'var(--text-hi)', 'stroke-width': 2 }); (phone ? [200, 500] : [100, 200, 400, 600, 800]).forEach((t) => { const e = el('text', { x: X(t), y: H - 8, 'font-size': 16, 'text-anchor': X(t) < 24 ? 'start' : 'middle', style: 'fill:var(--text-lo)' }); e.textContent = t; }); const u = el('text', { x: W, y: H - 8, 'font-size': 16, 'text-anchor': 'end', style: 'fill:var(--text-lo)' }); u.textContent = '1,000 ms';
    const x = X(v), end = x > W * .7; el('path', { d: \`M\${x} \${base}V34\`, stroke: 'var(--text-hi)', 'stroke-width': 3, 'pointer-events': 'none' }); el('circle', { cx: x, cy: 32, r: 8, fill: 'var(--text-hi)', 'pointer-events': 'none' }); const t = el('text', { x: x + (end ? -18 : 18), y: 39, 'font-size': 18, 'font-weight': 650, 'text-anchor': end ? 'end' : 'start' }); t.textContent = \`\${name}, \${Math.round(v)} ms\`; };
  const say = (b, t) => { read.textContent = ''; const s = document.createElement('b'); s.textContent = b + ' '; read.append(s, t); }, rest = () => { read.textContent = M[cur][2](Math.round(M[cur][1])); };
  M.forEach(([n], i) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = n; b.onclick = () => { cur = i; [...tog.children].forEach((c, k) => c.setAttribute('aria-pressed', k === i)); draw(); rest(); }; b.setAttribute('aria-pressed', i === cur); tog.append(b); });
  new ResizeObserver(draw).observe(svg); draw(); rest(); }
` };
