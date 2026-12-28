import fs from 'node:fs';
import path from 'node:path';
import { top, days, dayart, esc } from '../parts.mjs';
const sum = (d) => d.steps.reduce((a, s) => a + s.min, 0);
// Track 2 comes straight from Build Lab's verified handoff manifest, so the page and the labs cannot drift apart.
const agents = JSON.parse(fs.readFileSync(path.join(import.meta.dirname, '../../../../tracks/agents-to-factories/manifest.json'), 'utf8'));
const CODE = 'learning-path-code/agents-to-factories/';
const MEDIA = 'media/learning-path/';
// A few manifest outputs stop mid-line; show the full last line the lab prints in --mock mode.
const FULL = {
  '1.2': "Structured answer: {'answer': 'Kopi and teh cost 3.00 SGD', 'total_sgd': 3.0, 'items': ['kopi', 'teh']}",
  '3.1': 'Final: Harness, in plain words: the car around the engine. It is the loop, tools and memory around a model.',
  '5.2': "Job complete. Log: [\"finished 'fetch sources'\", \"finished 'extract notes'\", \"finished 'draft brief'\", \"finished 'review brief'\"]",
  '5.4': 'Brief: A harness is the code around a model [harness.md]. Evals catch regressions [evals.md]. Agents use tools [tools.md].',
};
const labArgs = (l) => l.run_cmd.slice(l.run_cmd.indexOf(l.code_path) + l.code_path.length).trim();
const runIn = (l, backend) => env.run_cmd.replace('{backend}', backend).replace('{code_path}', l.code_path).replace('{args}', labArgs(l)).trim();
const brk = (t) => esc(t).replace(/([/_-])/g, '$1<wbr>');
const env = agents.environments;
const ENVNAME = { uv: 'uv', docker: 'Docker', cua: 'CUA with Lume' };
const ENVSUB = { uv: 'Isolated Python virtualenv', docker: 'Container, optional OSS stack', cua: 'Lightweight macOS VM' };
const stageCmd = (b, st) => b[st.id + '_cmd'];
const envPanel = (b, i) => '<div class="lp-envp" id="env-' + b.id + '" role="tabpanel" aria-labelledby="envtab-' + b.id + '" tabindex="0" data-env-panel="' + b.id + '">'
  + '<dl class="lp-envd"><div><dt>What it isolates</dt><dd>' + esc(b.isolation) + '</dd></div><div><dt>What your machine needs</dt><dd>' + esc(b.needs) + '</dd></div><div><dt>Runs on</dt><dd>' + esc(b.platforms.join(', ')) + '</dd></div></dl>'
  + (b.fallback ? '<p class="lp-envnote">' + esc(b.fallback) + '</p>' : '')
  + '<ol class="lp-life" aria-label="Lifecycle for ' + esc(ENVNAME[b.id]) + '">' + env.stages.map((st, k) => '<li class="lp-stage"><p class="lp-sn" aria-hidden="true">' + (k + 1) + '</p><div><h4>' + esc(st.name) + '</h4><p>' + esc(st.does) + '</p><pre tabindex="0"><code>' + brk(stageCmd(b, st)) + '</code></pre>' + (st.id === 'setup' && b.setup_oss_cmd ? '<p class="lp-opt">Optional, with Redis OSS and Neo4j Community:</p><pre tabindex="0"><code>' + brk(b.setup_oss_cmd) + '</code></pre>' : '') + (st.id === 'teardown' ? '<p class="lp-clean">' + esc(b.removes) + '</p>' : '') + '</div></li>').join('') + '</ol>'
  + '</div>';
const envSection = '<section class="lp-env" id="lab-environment" aria-labelledby="lab-env-h"><h3 id="lab-env-h">Pick a lab <span class="wavy">environment</span></h3>'
  + '<p class="lp-sum">Every lab runs in one of three isolated environments: uv, Docker, or CUA with Lume. Choose one, then walk it through the same four stages: preflight, setup, verify, and teardown. Run the commands from <code>tracks/agents-to-factories</code>.</p>'
  + '<div class="lp-envtabs" role="tablist" aria-label="Lab environment">' + env.backends.map((b, i) => '<button type="button" role="tab" id="envtab-' + b.id + '" aria-controls="env-' + b.id + '" aria-selected="' + (!i) + '"' + (i ? ' tabindex="-1"' : '') + ' data-env="' + b.id + '"><b>' + esc(b.id) + '</b><span>' + esc(ENVSUB[b.id]) + '</span></button>').join('') + '</div>'
  + env.backends.map(envPanel).join('')
  + '<p class="lp-envfoot">Teardown always clears the lab runtime folders under <code>codebase/</code>: ' + env.runtime_dirs.map((d) => '<code>' + esc(d) + '</code>').join(', ') + '. Between setup and verify, run any single lab with <code>labenv.sh run</code>, as shown on each lab below. <a href="' + CODE + 'ENV_SPEC.md">Read the environment spec</a>.</p></section>';
const mins = (p) => p.labs.reduce((a, l) => a + l.minutes, 0);
const diagram = (file, alt, cls = '') => '<div class="lp-figwrap"><figure class="lp-fig ' + cls + '" tabindex="0" role="group" aria-label="' + esc(alt) + '"><img src="' + MEDIA + file + '" alt="' + esc(alt) + '" width="1280" height="720" decoding="async"></figure><p class="lp-swipe">Swipe sideways to see the full diagram</p></div>';
const lab = (l) => '<li class="lp-lab"><p class="lp-k">Lab ' + esc(l.id) + '<span class="lp-sep" aria-hidden="true"></span><span>' + l.minutes + ' min</span></p><h4>' + esc(l.title) + '</h4><p class="lp-sum">' + esc(l.summary) + '</p><p class="lp-lbl">Run it<span data-env-name> with ' + esc(env.backends[0].id) + '</span></p><pre tabindex="0"><code data-lab-run data-args="' + esc(labArgs(l)) + '" data-path="' + esc(l.code_path) + '">' + brk(runIn(l, env.backends[0].id)) + '</code></pre><p class="lp-plain">Or straight from the codebase folder: <code>' + brk(l.run_cmd) + '</code></p>' + '<p class="lp-lbl">You should see</p><pre tabindex="0" class="lp-out"><code>' + esc(FULL[l.id] || l.expected_output) + '</code></pre><a class="lp-code" href="' + CODE + esc(l.code_path) + '">Follow-along code<span class="sr"> for lab ' + esc(l.id) + '</span></a></li>';
const phase = (p) => '<section class="lp-phase" id="phase-' + p.n + '" aria-labelledby="phase-' + p.n + '-h"><div class="lp-ph"><p class="lp-k">Phase ' + p.n + '<span class="lp-sep" aria-hidden="true"></span><span>' + p.labs.length + ' labs, ' + mins(p) + ' min</span></p><h3 id="phase-' + p.n + '-h">' + esc(p.title) + '</h3><p class="lp-sum">' + esc(p.summary) + '</p></div>' + diagram(path.posix.basename(p.diagram), 'Diagram of phase ' + p.n + ': ' + p.title) + '<ol class="lp-labs" aria-label="Labs in phase ' + p.n + '">' + p.labs.map(lab).join('') + '</ol></section>';
const style = [
'.lp-tracks{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:var(--s-5);margin-top:var(--s-6)}',
'.lp-tracks a{display:flex;flex-direction:column;gap:var(--s-2);color:inherit;text-decoration:none}',

'.lp-tracks b{font:var(--w-speak) var(--t-lead)/1.2 var(--font-display)}',
'.lp-tracks span{font-size:var(--t-small)}',
'.lp-head{padding-top:var(--s-8)}',
'.lp-head h2,.lp-agents h2{font:var(--w-speak) var(--t-section)/1.1 var(--font-display);margin:0 0 var(--s-3)}',
'.lp-k{display:flex;flex-wrap:wrap;gap:var(--s-2) var(--s-3);align-items:center;font-size:var(--t-small);font-weight:var(--w-name)}',
'.lp-k{font-family:var(--font-mono,ui-monospace,monospace);letter-spacing:.06em;text-transform:uppercase}',
'.lp-sep{display:inline-block;width:1.5rem;height:1px;background:currentColor;opacity:.45;margin:0 .1rem .25rem}',
'.lp-tracks a{border-top:2px solid var(--track-signal);padding:var(--s-4) 0 0}',
'.lp-tracks a:hover b,.lp-tracks a:focus-visible b{text-decoration:underline;text-decoration-color:var(--track-signal);text-decoration-thickness:3px;text-underline-offset:5px}',
'.lp-tracks .lp-k{color:var(--track-signal)}',
'.lp-agents{padding-block:var(--s-8) var(--s-9);margin-top:var(--s-9);background:color-mix(in srgb,var(--track-signal) 14%,transparent)}',
'.lp-agents .lead{max-width:48ch}',
'.lp-agents .lead{color:var(--night)}',
'.lp-steps{display:flex;flex-wrap:wrap;gap:var(--s-2) var(--s-4);align-items:center;list-style:none;margin:var(--s-5) 0 0;padding:0;font-size:var(--t-small)}',
'.lp-steps code{padding:0 var(--s-2);border-radius:var(--r-1);font-size:var(--t-small)}',
'.lp-fig{margin:var(--s-6) 0 0;border-radius:var(--r-3);overflow:hidden;border:2px solid var(--night);background:#F0F6F2}',
'.lp-fig img{display:block;width:100%;height:auto}',
'.lp-swipe{display:none;margin:var(--s-2) 0 0;font-size:var(--t-small);font-weight:var(--w-name)}',
'.lp-jump{list-style:none;margin:var(--s-6) 0 0;padding:0;max-width:44rem;border-top:1px solid color-mix(in srgb,var(--night) 22%,transparent)}',
'.lp-jump li{border-bottom:1px solid color-mix(in srgb,var(--night) 22%,transparent)}',
'.lp-jump a{display:grid;grid-template-columns:6.5rem minmax(0,1fr) auto;gap:var(--s-3);align-items:baseline;padding:var(--s-3) 0;color:inherit;text-decoration:none}',
'.lp-jump a:hover b,.lp-jump a:focus-visible b{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:4px}',
'.lp-jump .lp-jn{font-family:var(--font-mono,ui-monospace,monospace);font-size:var(--t-small);letter-spacing:.06em;text-transform:uppercase}',
'.lp-jump b{font:var(--w-speak) var(--t-row)/1.3 var(--font-display)}',
'.lp-jump .lp-jm{font-size:var(--t-small);white-space:nowrap}',
'@media(max-width:560px){.lp-jump a{grid-template-columns:5.5rem minmax(0,1fr)}.lp-jump .lp-jm{grid-column:2}}',
'.lp-phase{margin-top:var(--s-9);padding-top:var(--s-6);border-top:2px solid var(--night);scroll-margin-top:var(--s-7)}',
'.lp-ph h3{font:var(--w-speak) var(--t-head)/1.2 var(--font-display);margin:var(--s-2) 0}',
'.lp-sum{margin:0;max-width:70ch}',
'.lp-labs{list-style:none;margin:var(--s-6) 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,19rem),1fr));gap:var(--s-6)}',
'.lp-lab{display:flex;flex-direction:column;gap:var(--s-2);min-width:0;padding:var(--s-4) 0 0;border-top:1px solid color-mix(in srgb,var(--night) 30%,transparent)}',
'.lp-lab h4{font:var(--w-speak) var(--t-row)/1.25 var(--font-display);margin:0}',
'.lp-lbl{margin:var(--s-2) 0 0;font-size:var(--t-small);font-weight:var(--w-name)}',
'.lp-lab pre{margin:0;padding:var(--s-3);border-radius:var(--r-1);background:var(--night);color:#F0F6F2;font-size:var(--t-small);line-height:1.5;white-space:pre-wrap;overflow-wrap:break-word;max-width:100%}',
'.lp-lab pre code{border:0;padding:0;background:none;color:inherit;font-size:inherit}',
'.lp-lab .lp-out{background:#fff;color:var(--night);border:1px solid color-mix(in srgb,var(--night) 25%,transparent)}',
'.lp-code{margin-top:auto;padding-top:var(--s-3);align-self:flex-start;font-weight:var(--w-speak);color:inherit;text-decoration:underline;text-decoration-color:var(--track-signal);text-decoration-thickness:3px;text-underline-offset:4px}',
'@media(max-width:820px){.lp-tracks{grid-template-columns:minmax(0,1fr)}.lp-fig{overflow-x:auto}.lp-fig img{width:auto;min-width:760px;max-width:none}.lp-swipe{display:block}}',

'.lp-env{margin-top:var(--s-7);padding-top:var(--s-6);border-top:2px solid var(--night);scroll-margin-top:var(--s-7)}',
'.lp-env h3{font:var(--w-speak) var(--t-head)/1.2 var(--font-display);margin:0 0 var(--s-3)}',
'.lp-env :not(pre)>code,.lp-plain code{font-family:var(--font-mono,ui-monospace,monospace);font-size:.95em;background:none;border:0;padding:0;color:inherit}',
'.lp-envtabs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--s-3);margin:var(--s-5) 0 0}',
'.lp-envtabs button{display:flex;flex-direction:column;align-items:flex-start;gap:2px;min-height:var(--ctl);padding:var(--s-3) var(--s-4);border:2px solid var(--night);border-radius:var(--r-2);background:transparent;color:var(--night);font:inherit;text-align:left;cursor:pointer}',
'.lp-envtabs button b{font:var(--w-speak) var(--t-row)/1.2 var(--font-display)}',
'.lp-envtabs button span{font-size:var(--t-small)}',
'.lp-envtabs button[aria-selected="true"]{background:var(--night);color:#F0F6F2}',
'.lp-envtabs button:focus-visible{outline:var(--focus) solid var(--night);outline-offset:3px}',
'.lp-envp{margin-top:var(--s-5)}',
'.lp-env-js .lp-envp[hidden]{display:none}',
'.lp-env:not(.lp-env-js) .lp-envtabs{display:none}',
'.lp-env:not(.lp-env-js) .lp-envp{padding-top:var(--s-4);border-top:1px solid color-mix(in srgb,var(--night) 30%,transparent)}',
'.lp-env:not(.lp-env-js) .lp-envp::before{content:attr(data-env-panel);display:block;font:var(--w-speak) var(--t-row)/1.2 var(--font-display);margin-bottom:var(--s-3)}',
'.lp-envp:focus-visible{outline:var(--focus) solid var(--night);outline-offset:4px}',
'.lp-envd{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--s-4) var(--s-5);margin:0}',
'.lp-envd div{border-top:1px solid color-mix(in srgb,var(--night) 30%,transparent);padding-top:var(--s-3)}',
'.lp-envd dt{font-weight:var(--w-name);font-size:var(--t-small)}',
'.lp-envd dd{margin:var(--s-1) 0 0}',
'.lp-envnote{margin:var(--s-4) 0 0;max-width:70ch}',
'.lp-life{list-style:none;margin:var(--s-5) 0 0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:var(--s-5)}',
'.lp-stage{display:flex;flex-direction:column;gap:var(--s-2);min-width:0;position:relative}',
'.lp-stage>div{display:flex;flex-direction:column;gap:var(--s-2);min-width:0;height:100%}',
'.lp-sn{margin:0;width:2.5rem;height:2.5rem;display:grid;place-items:center;border-radius:50%;background:var(--track-signal);color:var(--night);font:var(--w-speak) var(--t-row)/1 var(--font-display)}',
'.lp-stage h4{font:var(--w-speak) var(--t-row)/1.25 var(--font-display);margin:0}',
'.lp-stage p{margin:0;font-size:var(--t-small)}',
'.lp-stage pre{margin:var(--s-1) 0 0;padding:var(--s-3);border-radius:var(--r-1);background:var(--night);color:#F0F6F2;font-size:var(--t-small);line-height:1.5;white-space:pre-wrap;overflow-wrap:anywhere;max-width:100%}',
'.lp-stage pre code{border:0;padding:0;background:none;color:inherit;font-size:inherit}',
'.lp-stage .lp-opt{margin-top:var(--s-2);font-weight:var(--w-name)}',
'.lp-stage .lp-clean{margin-top:var(--s-1)}',
'.lp-envfoot{margin:var(--s-5) 0 0;max-width:75ch;font-size:var(--t-small)}',
'.lp-envfoot a{color:inherit;font-weight:var(--w-speak);text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:4px}',
'.lp-plain{margin:0;font-size:var(--t-small);opacity:.85;overflow-wrap:anywhere}',
'@media(max-width:980px){.lp-life{grid-template-columns:repeat(2,minmax(0,1fr))}}',
'@media(max-width:700px){.lp-envd{grid-template-columns:minmax(0,1fr)}.lp-envtabs{grid-template-columns:minmax(0,1fr)}.lp-life{grid-template-columns:minmax(0,1fr)}}',
'.lp-how{margin:var(--s-5) 0 0;max-width:62ch}',
'.lp-how code{background:none;border:0;padding:0;font-size:.95em;color:inherit}',
'.lp-how a{color:inherit;font-weight:var(--w-speak);text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:4px}',
'.lp-days{padding-block:var(--s-4) var(--s-8)}',
'.lp-day{display:grid;grid-template-columns:minmax(0,22rem) minmax(0,1fr);gap:var(--s-6);align-items:start;padding:var(--s-6) 0;border-top:1px solid color-mix(in srgb,var(--night) 22%,transparent);scroll-margin-top:var(--s-7)}',
'.lp-day-art .pic,.lp-day-art img{display:block;width:100%;height:auto;border-radius:var(--r-2)}',
'.lp-day-plan h3{font:var(--w-speak) var(--t-head)/1.2 var(--font-display);margin:var(--s-2) 0 var(--s-3)}',
'.lp-day-plan ol{list-style:none;margin:0;padding:0;max-width:44rem}',
'.lp-day-plan li{display:flex;justify-content:space-between;gap:var(--s-4);padding:var(--s-2) 0;border-bottom:1px solid color-mix(in srgb,var(--night) 14%,transparent)}',
'.lp-day-plan li a{color:inherit;text-decoration:underline;text-decoration-color:color-mix(in srgb,var(--night) 35%,transparent);text-underline-offset:4px}',
'.lp-day-plan li a:hover{text-decoration-color:var(--night)}',
'.lp-day-plan li span{font-size:var(--t-small);white-space:nowrap;opacity:.8}',
'@media(max-width:820px){.lp-day{grid-template-columns:minmax(0,1fr);gap:var(--s-4)}}',
].join('\n');
const nLabs = agents.phases.reduce((a, p) => a + p.labs.length, 0);
const track2 = '<section class="lp-agents" id="track-agents" data-theme="signal" aria-labelledby="track-agents-h"><div class="wrap"><p class="lp-k">Track 2<span class="lp-sep" aria-hidden="true"></span><span>' + agents.phases.length + ' phases, ' + nLabs + ' labs, hands-on code</span></p><h2 id="track-agents-h">Agents to <span class="wavy">Factories</span></h2><p class="lead">' + esc(agents.lead) + '</p>'
+ diagram(path.posix.basename(agents.overview_diagram), 'Map of the five nested layers, from the basic agent loop up to deep and long-running factories', 'lp-hero')
+ '<p class="lp-how">Every lab runs offline from <code>tracks/agents-to-factories</code> with <code>--mock</code>. <a href="' + CODE + 'codebase/README.md">Read the codebase guide</a>.</p>'
+ envSection
+ '<nav aria-label="Phases in track 2"><ol class="lp-jump">' + agents.phases.map((p) => '<li><a href="#phase-' + p.n + '"><span class="lp-jn">Phase ' + p.n + '</span><b>' + esc(p.title) + '</b><span class="lp-jm">' + p.labs.length + ' labs, ' + mins(p) + ' min</span></a></li>').join('') + '</ol></nav>'
+ agents.phases.map(phase).join('\n') + '</div></section>';
const track1 = '<section id="track-inference" aria-labelledby="track-inference-h"><div class="night" data-theme="signal"><div class="wrap lp-head" style="padding-bottom:var(--s-6)"><p class="lp-k">Track 1<span class="lp-sep" aria-hidden="true"></span><span>12 days, 22 steps, 18 short videos</span></p><h2 id="track-inference-h">12 Days, One Line <span class="wavy">(Inference &amp; Local AI)</span></h2></div></div>'
+ '<div class="wrap lp-days">' + days.map((d) => '<section class="lp-day" id="day-' + d.n + '" aria-labelledby="day-' + d.n + '-h"><div class="lp-day-art" data-theme="' + d.track + '">' + dayart(d) + '</div><div class="lp-day-plan"><p class="lp-k">Day ' + d.n + '<span class="lp-sep" aria-hidden="true"></span><span>' + d.steps.length + ' ' + (d.steps.length === 1 ? 'step' : 'steps') + ', ' + sum(d) + ' min</span></p><h3 id="day-' + d.n + '-h">' + esc(d.title) + '</h3><ol>' + d.steps.map((s) => '<li><a href="' + esc(s.url) + '">' + esc(s.title) + '</a><span>' + s.min + ' min</span></li>').join('') + '</ol></div></section>').join('') + '</div>'
+ '</section>';
const envScript = `
(() => {
  const root = document.getElementById('lab-environment'); if (!root) return;
  const tabs = [...root.querySelectorAll('[role=tab]')];
  root.classList.add('lp-env-js');
  root.querySelectorAll('[data-env-panel]').forEach((p) => { p.hidden = p.dataset.envPanel !== tabs[0].dataset.env; });
  const pick = (id, focus) => {
    tabs.forEach((t) => { const on = t.dataset.env === id; t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1; if (on && focus) t.focus(); });
    root.querySelectorAll('[data-env-panel]').forEach((p) => { p.hidden = p.dataset.envPanel !== id; });
    document.querySelectorAll('[data-lab-run]').forEach((c) => {
      const text = 'bash codebase/scripts/labenv.sh run --backend ' + id + ' -- ' + c.dataset.path + (c.dataset.args ? ' ' + c.dataset.args : '');
      c.textContent = text;
    });
    document.querySelectorAll('[data-env-name]').forEach((n) => { n.textContent = ' with ' + id; });
  };
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => pick(t.dataset.env, false));
    t.addEventListener('keydown', (e) => {
      const d = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0;
      if (!d) return; e.preventDefault();
      pick(tabs[(i + d + tabs.length) % tabs.length].dataset.env, true);
    });
  });
})();
`;
export default { file: 'learning-path.html', title: 'My Learning Path', og: 'media/og/course.jpg', desc: 'My learning path: what I am learning, and how I am learning it. Two tracks: twelve days of inference and local AI, and Agents to Factories with 5 phases and 16 runnable labs.', style, body: '\n' + top('learning-path.html') + '\n'
+ '<main id="main"><div class="night open12" data-theme="signal"><div class="wrap"><h1>My <span class="wavy">learning path</span></h1><p class="lead">What I am learning, and how I am learning it, one step at a time. Two tracks: twelve days of inference and local AI, and a hands-on climb from a basic agent loop to software and knowledge factories.</p><nav class="lp-tracks" aria-label="Tracks"><a href="#track-inference"><span class="lp-k">Track 1</span><b>12 Days, One Line</b><span>Inference and local AI. 12 days, 22 steps, 18 short videos.</span></a><a href="#track-agents"><span class="lp-k">Track 2</span><b>Agents to Factories</b><span>5 phases, 16 labs, each with runnable follow-along code.</span></a></nav></div></div>\n'
+ track1 + '\n' + track2 + '</main>', script: envScript };