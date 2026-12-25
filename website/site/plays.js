// Pictures you can press. Each one shows a result from thelocalnode's own tests, and every number in it is in src/works.json with its source.
// TLN_PLAY.mount(element, id, { stage: true }) draws one. A picture is 640 by 400 units and scales to any box. Text in it is 28, 34, 56 or 112 units.
{
  const NS = 'http://www.w3.org/2000/svg', N = 28, L = 34, B = 56, BIG = 112;
  const mk = (p, t, a = {}, s = '') => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (s) e.textContent = s; p.append(e); return e; };
  const set = (e, a) => { for (const k in a) e.setAttribute(k, a[k]); return e; };
  const st = (e, a) => { Object.assign(e.style, a); return e; };
  const txt = (p, x, y, size, s, c = 't', a = {}) => mk(p, 'text', { x, y, class: c, 'font-size': size, ...a }, s);
  // a big number and the words that finish it, on one line
  const say = (p, x, y, big = BIG) => { const e = mk(p, 'text', { x, y, class: 't', 'font-size': big }), a = mk(e, 'tspan'), b = mk(e, 'tspan', { 'font-size': big > B ? B : L, dx: 12 }); return (n, w = '') => { a.textContent = n; b.textContent = w; }; };
  const rnd = (s) => () => (s = (s * 16807) % 2147483647) / 2147483647;
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const dots = (n, cols, x, y, w) => Array.from({ length: n }, (_, i) => [x + (i % cols + .5) * w / cols, y + ((i / cols | 0) + .5) * w / cols]);
  const P = {
    pgvector: { pick: ['Is it gone?', 'Who may see it?', 'What was true before?'], first: 0, draw(g) {
      const n = say(g, 36, 128), w = txt(g, 40, 186, L, ''), D = Array.from({ length: 115 }, () => mk(g, 'circle', { class: 'i mv' })), S = [[115, 115, 23, 'nothing left behind after a delete'], [15, 35, 12, 'right about who may see what'], [0, 20, 10, 'right about the past']];
      return (k) => { const [ok, all, cols, s] = S[k], q = dots(all, cols, 36, 222, 568), r = 568 / cols * .36; n(ok, 'of ' + all); w.textContent = s; D.forEach((d, i) => { const on = i < all, p = q[Math.min(i, all - 1)]; st(d, { cx: p[0], cy: p[1], r: on ? r - (i < ok ? 0 : 3) : 0 }); d.setAttribute('class', i < ok ? 'i mv' : 'o mv'); }); }; } },
    loom: { pick: ['Change the function', 'Rename it', 'Tidy a comment'], first: 0, draw(g) {
      const n = say(g, 36, 112), w = txt(g, 40, 160, L, ''), T = Array.from({ length: 20 }, () => ({ l: mk(g, 'path', { class: 's mv', 'stroke-width': 7 }), a: mk(g, 'circle', { class: 'i mv', r: 11 }), b: mk(g, 'rect', { class: 'i mv', width: 24, height: 24, rx: 6 }) }));
      txt(g, 40, 204, N, 'notes', 't lo'); txt(g, 40, 384, N, 'code', 't lo');
      return (k) => { const m = k === 1 ? 10 : 20, [a, s] = [['19', 'notes were flagged'], ['9', 'notes followed the new name'], ['0', 'notes were flagged by mistake']][k]; n(a, 'of ' + m); w.textContent = s;
        T.forEach((t, i) => { const on = i < m, x = 52 + (i + (m === 10 ? .5 : 0)) * (m === 10 ? 56.4 : 28.2), miss = k === 0 ? i === 13 : k === 1 ? i === 6 : false, dx = k === 1 ? 26 : 0, dy = k === 0 ? 14 : 0, flag = k === 0 && !miss;
          st(t.a, { cx: x, cy: 228, opacity: on ? 1 : 0 }); t.a.setAttribute('class', flag ? 'w mv' : 'i mv'); st(t.b, { transform: `translate(${x - 12 + dx}px,${306 + dy}px)`, opacity: on ? 1 : 0 }); t.b.setAttribute('class', k === 0 ? 'w mv' : 'i mv');
          t.l.setAttribute('d', flag ? `M${x} 246 V274` : miss && k === 1 ? `M${x} 228 V318` : `M${x} 228 L${x + dx} ${318 + dy}`); st(t.l, { opacity: on ? 1 : 0 }); }); }; } },
    'kv-cache': { range: ['512', '1,024', '2,048', '4,096', '8,192', '16,384', '32,768'], unit: 'tokens', label: 'Conversation', first: 6, draw(g) {
      const n = say(g, 36, 128), w = txt(g, 40, 180, L, 'more memory, by the formula'), u = txt(g, 40, 224, L, '', 't'), G = [0, 512, 1536, 3584, 7680, 15872, 32256].map((x) => x * 65536 / 1e9), h = (v) => Math.max(8, v / 2.475 * 330), base = 384;
      const top = mk(g, 'rect', { class: 'w mv', x: 524, width: 80, rx: 8 }), R = G.map((v, i) => mk(g, 'rect', { x: 36 + i * 81.4, width: i === 6 ? 80 : 66, y: base - h(v), height: h(v), rx: 8 }));
      return (k) => { const v = G[k]; n(v < .1 ? Math.round(v * 1000) : v.toFixed(2), v < .1 ? 'MB' : 'GB'); R.forEach((r, i) => r.setAttribute('class', i <= k ? 'i mv' : 'e mv')); const on = k === 6; st(top, { y: base - h(on ? 2.475 : 0), height: h(on ? 2.475 : 0), opacity: on ? 1 : 0 }); u.textContent = on ? 'The GPU took 2.47, in white' : ''; }; } },
    '37-bots': { pick: ['37 bots', '5 bots'], first: 0, draw(g) {
      const n = say(g, 36, 128), w = txt(g, 40, 180, L, 'bots'), web = mk(g, 'path', { class: 's' }), D = Array.from({ length: 37 }, () => mk(g, 'circle', { class: 'i mv' })), bar = mk(g, 'g', { class: 'fa' }), five = mk(g, 'g', { class: 'fa' });
      [[0, 308, 'i'], [308, 174, 'm'], [482, 78, 'w']].forEach(([x, q, c], i) => { mk(bar, 'rect', { x: 40 + x, y: 306, width: q - 4, height: 40, rx: 8, class: c }); txt(bar, 40 + x, 384, N, ['55% bot to bot', '31% lead bot', '14%'][i]); });
      const F = [[220, 280, 'Coordinator'], [420, 62, 'Builder'], [420, 146, 'Researcher'], [420, 230, 'Brand'], [420, 314, 'Experiments']]; F.forEach(([x, y, s], i) => txt(five, i ? x + 40 : x, i ? y + 10 : y + 70, N, s, 't', i ? {} : { 'text-anchor': 'middle' }));
      const ring = Array.from({ length: 37 }, (_, i) => { const a = -Math.PI / 2 + i / 37 * 2 * Math.PI; return [440 + 128 * Math.cos(a), 150 + 128 * Math.sin(a)].map(Math.round); });
      return (k) => { const m = k ? 5 : 37, q = k ? F : ring; n(m); let d = ''; if (k) d = F.slice(1).map(([x, y]) => `M220 280 C330 280 310 ${y} ${x} ${y}`).join(''); else for (let i = 0; i < m; i++) for (let j = i + 1; j < m; j++) d += `M${q[i]}L${q[j]}`; set(web, { d, 'stroke-width': k ? 14 : .8 });
        D.forEach((c, i) => { const p = q[i % m]; st(c, { cx: p[0], cy: p[1], r: i < m ? (k ? (i ? 22 : 34) : 9) : 0 }); }); st(bar, { opacity: k ? 0 : 1 }); st(five, { opacity: k ? 1 : 0 }); w.textContent = k ? 'stayed' : 'one busy week'; }; } },
    prefix: { pick: ['SGLang', 'Ollama'], first: 0, go: 'Send it again', draw(g) {
      const n = say(g, 36, 128), w = txt(g, 40, 180, L, 'sooner to the first word'), T = { 0: [.6245, .0639], 1: [.9649, .4832] }, Y = [262, 366], F = [0, 1].map((i) => txt(g, 40, Y[i] - 26, N, '')), tr = Y.map((y) => mk(g, 'rect', { x: 40, y: y - 8, width: 560, height: 16, rx: 8, class: 'e' })), R = Y.map((y, i) => mk(g, 'rect', { x: 40, y: y - 8, height: 16, rx: 8, class: 'i' })), C = Y.map((y, i) => mk(g, 'circle', { cy: y, r: 20, class: i ? 'w' : 'i' })); let z = 0;
      const put = (i, v) => { const x = 60 + v / .9649 * 520; R[i].setAttribute('width', x - 40); C[i].setAttribute('cx', x); };
      const show = (k) => { const [a, b] = T[k]; n((a / b).toFixed(1), 'times'); F[0].textContent = `First time ${a.toFixed(2)} s`; F[1].textContent = `Same prompt again ${b.toFixed(2)} s`; };
      const run = (k) => { const id = ++z, [a, b] = T[k], t0 = performance.now(); show(k); const f = (t) => { if (id !== z) return; const s = (t - t0) / 2500; put(0, Math.min(a, s)); put(1, Math.min(b, s)); if (s < a) requestAnimationFrame(f); }; requestAnimationFrame(f); };
      return Object.assign((k) => { z++; show(k); T[k].forEach((v, i) => put(i, v)); }, { run }); } },
    'said-done': { pick: ['What it said', 'What the log shows'], first: 1, draw(g) {
      const n = say(g, 36, 128), w = txt(g, 40, 180, L, ''), q = dots(909, 57, 36, 216, 568), r = rnd(77), pick = new Set(); while (pick.size < 161) pick.add(r() * 909 | 0); const d = (f) => q.filter((_, i) => f(i)).map((p) => `M${p[0].toFixed(1)} ${p[1].toFixed(1)}h0`).join('');
      mk(g, 'path', { d: d((i) => !pick.has(i)), class: 's', 'stroke-width': 6.5 }); const a = mk(g, 'path', { d: d((i) => pick.has(i)), class: 's fa', 'stroke-width': 6.5 }), b = mk(g, 'path', { d: d((i) => pick.has(i)), class: 'sw mv' });
      return (k) => { n(k ? 161 : 909, k ? 'of 909' : ''); w.textContent = k ? 'left out a failed try' : 'sessions ended with “done”'; st(b, { strokeWidth: k ? 9.5 : 0 }); st(a, { opacity: k ? 0 : 1 }); }; } },
    speed: { pick: ['4 bit file', '8 bit file', '16 bit file'], first: 0, go: 'Play it again', draw(g) {
      const n = say(g, 36, 128), w = txt(g, 40, 180, L, 'tokens a second'), r = rnd(9), T = []; for (let y = 216; y < 390; y += 25) for (let x = 40; x < 590;) { const q = 9 + r() * 24; if (x + q > 602) break; T.push(mk(g, 'rect', { x, y, width: q, height: 14, rx: 7, class: 'i' })); x += q + 6; } const V = [179.8, 122.9, 70.6]; let z = 0;
      const show = (m) => T.forEach((t, i) => t.setAttribute('class', i < m - 1 ? 'i' : i === m - 1 && m < T.length ? 'w' : i < m ? 'i' : 'e'));
      const run = (k) => { const id = ++z, t0 = performance.now(); n(Math.round(V[k])); const f = (t) => { if (id !== z) return; const m = (t - t0) / 1000 * V[k]; show(m); if (m < T.length) requestAnimationFrame(f); }; requestAnimationFrame(f); };
      return Object.assign((k) => { z++; n(Math.round(V[k])); show([T.length, T.length * .68, T.length * .39][k]); }, { run }); } },
    sandcastle: { pick: ['Broken setup', '7B model', '27B model'], first: 2, draw(g) {
      mk(g, 'rect', { x: 48, y: 58, width: 284, height: 284, rx: 40, class: 's', 'stroke-width': 16 }); const m = mk(g, 'circle', { class: 'i mv' }), gap = mk(g, 'path', { d: 'M150 240 L230 160 M150 160 L230 240', class: 's fa', 'stroke-width': 16 }), big = txt(g, 384, 180, BIG, ''), of = txt(g, 384, 236, B, ''), s = mk(g, 'g'), C = [0, 1, 2].map((i) => mk(s, 'circle', { cx: 408 + i * 74, cy: 312, r: 26, class: 'o' }));
      return (k) => { st(m, { cx: 190, cy: [330, 262, 200][k], r: [0, 34, 92][k] }); st(gap, { opacity: k ? 0 : 1 }); big.textContent = [0, 0, 3][k]; of.textContent = ['started', 'of 3 done', 'of 3 done'][k]; C.forEach((c) => c.setAttribute('class', k === 2 ? 'i mv' : 'o mv')); }; } },
    'super-agent': { go: 'Race them', pick: ['347 against 181 seconds'], hide: true, first: 0, draw(g) {
      const n = say(g, 36, 128), w = txt(g, 40, 180, L, 'right, for both of them'); n(15, 'of 15'); const Y = [262, 366], V = [347, 181], F = Y.map((y, i) => txt(g, 40, y - 26, N, '')); Y.forEach((y) => mk(g, 'rect', { x: 40, y: y - 8, width: 560, height: 16, rx: 8, class: 'e' })); const R = Y.map((y) => mk(g, 'rect', { x: 40, y: y - 8, height: 16, rx: 8, class: 'i' })), C = Y.map((y, i) => mk(g, 'circle', { cy: y, r: 20, class: i ? 'w' : 'i' })); let z = 0;
      const put = (i, v) => { const x = 60 + v / 347 * 520; R[i].setAttribute('width', x - 40); C[i].setAttribute('cx', x); F[i].textContent = `${['Super-agent', 'One session'][i]} ${Math.round(v)} s`; };
      const run = () => { const id = ++z, t0 = performance.now(), f = (t) => { if (id !== z) return; const s = (t - t0) / 1000 * 110; V.forEach((v, i) => put(i, Math.min(v, s))); if (s < 347) requestAnimationFrame(f); }; requestAnimationFrame(f); };
      return Object.assign(() => { z++; V.forEach((v, i) => put(i, v)); }, { run }); } },
    'tool-loop': { pick: ['Shortest run', 'Middle run', 'Longest run'], first: 1, draw(g) {
      const n = say(g, 36, 128), w = txt(g, 40, 180, L, 'right steps in a row'), Q = Array.from({ length: 27 }, (_, i) => { const r = i / 9 | 0, c = i % 9; return [56 + (r % 2 ? 8 - c : c) * 66, 232 + r * 66]; }), len = (k) => 66 * k, d = `M${Q[0]} H584 V298 H56 V364 H584`; mk(g, 'path', { d, class: 'se', 'stroke-width': 10 }); const l = mk(g, 'path', { d, class: 's', 'stroke-width': 10, 'stroke-dasharray': '0 2000' }), C = Q.map((p) => mk(g, 'circle', { cx: p[0], cy: p[1], r: 15, class: 'h' }));
      return (k) => { const v = [6, 11.5, 25][k]; n(v); l.style.transition = 'stroke-dasharray 900ms cubic-bezier(.65,0,.35,1)'; l.setAttribute('stroke-dasharray', `${len(v - .5)} 2000`); C.forEach((c, i) => { c.setAttribute('class', i < Math.floor(v) ? 'i' : i === Math.floor(v) ? 'w ri' : 'h'); }); }; } },
    'prompt-trim': { range: ['all of it', '60%', '30%', '235 characters'], label: 'System prompt kept', first: 3, draw(g) {
      const n = say(g, 330, 150), w = txt(g, 334, 204, L, 'tasks passed'), W = [240, 200, 226, 150, 240, 214, 180, 236, 120, 240, 208, 232, 170, 190], R = W.map((q, i) => mk(g, 'rect', { x: 40, y: 48 + i * 23.4, width: q, height: 13, rx: 6.5 })), C = Array.from({ length: 10 }, (_, i) => mk(g, 'circle', { cx: 352 + i % 5 * 56, cy: 270 + (i / 5 | 0) * 60, r: 20 }));
      return (k) => { const keep = [14, 8, 4, 1][k], ok = k === 3 ? 9 : 10; n(ok, 'of 10'); R.forEach((r, i) => r.setAttribute('class', i < keep ? 'i mv' : 'e mv')); st(R[0], { width: k === 3 ? '60px' : W[0] + 'px' }); C.forEach((c, i) => { c.setAttribute('class', i < ok ? 'i mv' : 'o mv'); st(c, { r: i < ok ? 20 : 17 }); }); }; } },
    redis: { pick: ['Found a saved answer', 'Got the wrong one'], first: 0, draw(g) {
      const n = say(g, 36, 112), w = txt(g, 40, 160, L, ''), a = mk(g, 'path', { class: 'i' }), b = mk(g, 'path', { class: 'w' });
      return (k) => { const all = [240, 260][k], v = [54, 17][k], s = .6, y = 212, h = v * s, cut = y + h, end = y + all * s, d = 26; n(v, 'of ' + all); w.textContent = ['reworded questions found an answer', 'questions got the wrong answer'][k];
        set(a, { d: `M-1200 ${cut} H190 C300 ${cut} 300 ${cut + d} 420 ${cut + d} H640 V${end + d} H420 C300 ${end + d} 300 ${end} 190 ${end} H-1200 Z` }); set(b, { d: `M-1200 ${y} H190 C300 ${y} 300 ${y - 14} 420 ${y - 14} H640 v${h} H420 C300 ${y - 14 + h} 300 ${cut} 190 ${cut} H-1200 Z` }); }; } },
    frontier: { pick: ['Strictest model', 'Least strict'], first: 0, draw(g) {
      const n = say(g, 36, 128), w = txt(g, 40, 180, L, 'of the same questions refused'), Y = Array.from({ length: 19 }, (_, i) => 218 + i * 9.4), R = Y.map((y) => mk(g, 'rect', { x: -1200, y: y - 2.6, height: 5.2, rx: 2.6, class: 'i mv' })); mk(g, 'rect', { x: 420, y: 208, width: 16, height: 182, rx: 8, class: 'w' });
      return (k) => { n(k ? '0.1%' : '94.6%'); R.forEach((r, i) => st(r, { width: (k || i === 12 ? 1804 : 1594 - (i * 37 % 60)) + 'px' })); }; } },
    context: { range: ['1', '2', '3', '4'], quietLabel: true, label: 'Move the window', first: 2, draw(g) {
      const r = rnd(31), T = []; for (let y = 70; y < 330; y += 46) for (let x = 40; x < 590;) { const q = 34 + r() * 84; if (x + q > 604) { break; } T.push([mk(g, 'rect', { x, y, width: q, height: 24, rx: 12 }), y]); x += q + 12; } const box = mk(g, 'rect', { x: 22, width: 596, height: 142, rx: 20, class: 'sw2 mv', 'stroke-width': 10 }); txt(g, 40, 384, L, 'A model reads what is in the window');
      return (k) => { const y = 57 + k * 46; st(box, { transform: `translateY(${y}px)` }); T.forEach(([t, ty]) => t.setAttribute('class', ty > y - 4 && ty + 24 < y + 142 ? 'i mv' : 'e mv')); }; } },
    rag: { pick: ['Closest match', 'Right answer'], first: 1, draw(g) {
      const r = rnd(5), Q = [250, 210], A = [340, 150], Z = [540, 300]; for (let i = 0; i < 34; i++) { const x = 40 + r() * 560, y = 40 + r() * 300; if (Math.hypot(x - Q[0], y - Q[1]) > 118 && Math.hypot(x - Z[0], y - Z[1]) > 54) mk(g, 'circle', { cx: x, cy: y, r: 9, class: 'e' }); } const l = mk(g, 'path', { class: 's', 'stroke-width': 14 }); const a = mk(g, 'circle', { cx: A[0], cy: A[1], r: 20 }), z = mk(g, 'circle', { cx: Z[0], cy: Z[1], r: 26 }); mk(g, 'circle', { cx: Q[0], cy: Q[1], r: 34, class: 'i' }); const w = txt(g, 40, 384, L, '');
      return (k) => { l.setAttribute('d', k ? `M${Q} C330 330 440 330 ${Z}` : `M${Q} L${A}`); a.setAttribute('class', k ? 'o mv' : 'w ri mv'); z.setAttribute('class', k ? 'w ri mv' : 'o mv'); w.textContent = k ? 'Further away, and right' : 'Close by, and off the subject'; }; } },
    connected: { pick: ['Rows', 'Connected'], first: 1, draw(g) {
      const G = [[90, 90], [250, 60], [420, 110], [560, 70], [130, 230], [300, 200], [470, 250], [580, 200], [80, 340], [240, 350], [400, 350], [550, 350]], E = [[0, 1], [1, 5], [0, 4], [4, 5], [5, 2], [2, 3], [2, 6], [6, 7], [3, 7], [5, 9], [4, 8], [8, 9], [9, 10], [6, 10], [10, 11], [7, 11]], L2 = E.map(() => mk(g, 'line', { class: 's fa', 'stroke-width': 10 })), C = G.map((_, i) => mk(g, 'circle', { class: i % 5 === 0 ? 'w ri mv' : 'i mv', r: i % 5 ? 20 : 28 }));
      return (k) => { const q = k ? G : G.map((_, i) => [110 + i % 4 * 140, 90 + (i / 4 | 0) * 115]); C.forEach((c, i) => st(c, { cx: q[i][0], cy: q[i][1] })); L2.forEach((l, i) => { const [a, b] = E[i]; set(l, { x1: G[a][0], y1: G[a][1], x2: G[b][0], y2: G[b][1] }); st(l, { opacity: k ? 1 : 0 }); }); }; } },
  };
  // the 18 course videos: one plain picture each
  const sq = (g, x, y, s, c, r = 10) => mk(g, 'rect', { x, y, width: s, height: s, rx: r, class: c }), li = (g, d, w = 16, c = 's') => mk(g, 'path', { d, class: c, 'stroke-width': w }), ci = (g, cx, cy, r, c = 'i') => mk(g, 'circle', { cx, cy, r, class: c }), ba = (g, x, y, w, c = 'i', h = 36) => mk(g, 'rect', { x, y, width: w, height: h, rx: 10, class: c });
  const M = {
    'inference-101': (g) => { for (let i = 0; i < 8; i++) sq(g, 40 + i * 48, 110, 38, 'i'); li(g, 'M440 129 H600'); for (let i = 0; i < 4; i++) sq(g, 40 + i * 48, 250, 38, i === 3 ? 'w' : 'i'); for (let i = 4; i < 8; i++) sq(g, 40 + i * 48, 250, 38, 'e'); ci(g, 590, 129, 30, 'w ri'); },
    'serving-stack': (g) => { li(g, 'M330 200 C450 200 440 90 560 90 M330 200 H560 M330 200 C450 200 440 310 560 310'); mk(g, 'rect', { x: 70, y: 90, width: 260, height: 220, rx: 36, class: 'i' }); [90, 200, 310].forEach((y, i) => ci(g, 566, y, 30, i === 1 ? 'w ri' : 'i')); ba(g, 110, 140, 180, 'f', 16); ba(g, 110, 192, 180, 'f', 16); ba(g, 110, 244, 110, 'f', 16); },
    benchmarking: (g) => { li(g, 'M50 340 H600', 8); li(g, 'M50 120 H600', 6, 's da'); li(g, 'M50 310 C260 300 360 290 430 190 C460 145 480 90 500 50'); ci(g, 469, 118, 30, 'w ri'); },
    batching: (g) => { [[[0, 150], [160, 190], [360, 200]], [[0, 260], [270, 120], [400, 160]], [[0, 110], [120, 210], [340, 220]], [[0, 210], [220, 160], [390, 170]]].forEach((r, i) => r.forEach(([x, w], k) => ba(g, 40 + x, 66 + i * 72, w - 0, k === 1 ? 'w' : 'i', 50))); },
    'gpu-bandwidth': (g) => { li(g, 'M100 140 H520', 120); li(g, 'M52 320 H560', 24); [0, 1, 2, 3, 4, 5].forEach((i) => ci(g, 110 + i * 80, i % 2 ? 160 : 118, 18, 'w')); ci(g, 566, 320, 30, 'i'); },
    quantization: (g) => { for (let i = 0; i < 16; i++) sq(g, 40 + i % 4 * 58, 90 + (i / 4 | 0) * 58, 48, 'i'); li(g, 'M310 200 H400'); ci(g, 400, 200, 24); for (let i = 0; i < 4; i++) sq(g, 470 + i % 2 * 58, 148 + (i / 2 | 0) * 58, 48, 'w'); },
    'kv-cache-video': (g) => { for (let c = 0; c < 7; c++) for (let r = 0; r < c; r++) sq(g, -24 + c * 88, 316 - r * 52, 42, r === c - 1 ? 'w' : 'i'); },
    'prefix-caching': (g) => { [90, 180, 270].forEach((y, k) => { ba(g, 40, y, 360, k ? 'e' : 'i', 56); ba(g, 412, y, [150, 100, 180][k], 'w', 56); }); },
    platform: (g) => { [300, 214, 128].forEach((y, i) => mk(g, 'path', { d: `M320 ${y - 60} L560 ${y} L320 ${y + 60} L80 ${y} Z`, class: ['i ri2', 'w ri2', 'i ri2'][i] })); },
    training: (g) => { li(g, 'M40 200 H180 M180 200 C280 200 260 80 380 80 H560 M180 200 C280 200 260 160 380 160 H560 M180 200 C280 200 260 240 380 240 H560 M180 200 C280 200 260 320 380 320 H560'); ci(g, 180, 200, 34); [80, 160, 240, 320].forEach((y, i) => ci(g, 570, y, 26, i === 1 ? 'w ri' : 'i')); },
    qlora: (g) => { mk(g, 'rect', { x: 60, y: 60, width: 280, height: 280, rx: 30, class: 'e' }); li(g, 'M340 200 H470'); mk(g, 'rect', { x: 460, y: 140, width: 60, height: 120, rx: 14, class: 'i' }); mk(g, 'rect', { x: 540, y: 140, width: 60, height: 120, rx: 14, class: 'w' }); },
    offloading: (g) => { mk(g, 'rect', { x: 48, y: 70, width: 250, height: 260, rx: 34, class: 's', 'stroke-width': 14 }); mk(g, 'rect', { x: 342, y: 70, width: 250, height: 260, rx: 34, class: 's', 'stroke-width': 14 }); mk(g, 'rect', { x: 100, y: 150, width: 440, height: 100, rx: 24, class: 'i' }); mk(g, 'rect', { x: 312, y: 150, width: 16, height: 100, class: 'w' }); },
    'scale-out': (g) => { li(g, 'M120 200 H540'); ci(g, 120, 200, 76); [270, 360, 450].forEach((x) => ci(g, x, 200, 28, 'w ri')); ci(g, 540, 200, 26, 'o'); },
    'full-finetuning': (g) => { for (let i = 0; i < 40; i++) ci(g, 76 + i % 8 * 70, 68 + (i / 8 | 0) * 66, 24, 'i'); },
    peft: (g) => { for (let i = 0; i < 40; i++) ci(g, 76 + i % 8 * 70, 68 + (i / 8 | 0) * 66, 24, i % 8 === 6 ? 'w' : 'e'); },
    sft: (g) => { [80, 170, 260].forEach((y, k) => { ba(g, 40, y, [230, 180, 250][k], 'i', 56); li(g, `M${312} ${y + 28} H342`, 12); ba(g, 370, y, [200, 230, 150][k], 'w', 56); }); },
    rlhf: (g) => { mk(g, 'path', { d: 'M60 110 a30 30 0 0 1 30 -30 h170 a30 30 0 0 1 30 30 v90 a30 30 0 0 1 -30 30 h-110 l-50 46 v-46 h-10 a30 30 0 0 1 -30 -30z', class: 'e' }); mk(g, 'path', { d: 'M350 110 a30 30 0 0 1 30 -30 h170 a30 30 0 0 1 30 30 v90 a30 30 0 0 1 -30 30 h-110 l-50 46 v-46 h-10 a30 30 0 0 1 -30 -30z', class: 'i' }); li(g, 'M420 156 l34 34 l62 -66', 18, 'sf'); },
    dpo: (g) => { li(g, 'M90 200 C260 200 300 320 560 320', 16, 'se'); li(g, 'M90 200 C260 200 300 80 560 80'); ci(g, 90, 200, 36); ci(g, 556, 80, 38, 'w ri'); ci(g, 556, 320, 26, 'o'); },
  };
  for (const id in M) P['v-' + id.replace('-video', '')] = { draw(g) { M[id](g); return () => {}; }, first: 0 };
  const api = window.TLN_PLAY = { has: (id) => id in P, ids: Object.keys(P),
    // draws the picture in el. Returns { set(k), run(), k }
    mount(el, id, o = {}) { const p = P[id], s = document.createElementNS(NS, 'svg'); set(s, { viewBox: '0 0 640 400', class: 'play', 'aria-hidden': 'true' }); const go = p.draw(s); let k = o.at ?? p.first; go(k); el.replaceChildren(s);
      const x = { el, p, get k() { return k; }, set(n) { k = n; go.run && !still && !p.quiet ? go.run(k) : go(k); }, run() { if (go.run && !still) go.run(k); else go(k); },
        // a short show: every state once, ending on the one that says the most
        show() { if (still) return; clearTimeout(x.t); const n = (p.pick || p.range || [1]).length; if (go.run) { go.run(k = p.first); return; } if (n < 2) return; const seq = p.range ? Array.from({ length: n }, (_, i) => i) : [...Array(n).keys()].filter((i) => i !== p.first).concat(p.first); let i = 0; const f = () => { go(k = seq[i++]); if (i < seq.length) x.t = setTimeout(f, p.range ? 260 : 1100); }; f(); }, stop() { clearTimeout(x.t); } };
      return x; } };
}
