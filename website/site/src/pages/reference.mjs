import { top, line, course, lesson } from '../parts.mjs';
const id = (t) => t.replace(/ /g, '-');
export default { file: 'reference.html', title: 'Reference', og: 'og-reference.png', desc: 'The words we use, each in one sentence, and what to try when a local model misbehaves.', body: `
<div class="field has-line head" data-theme="harbor">${line('book', .24)}${top('reference.html', false)}<div class="wrap in"><h1>Words <span class="wavy">we use</span></h1><p class="lead">One sentence each, with the lesson that explains it properly. Or go to <a href="#fix">when it goes wrong</a>.</p></div></div>
<main id="main" class="wrap band">
  <label class="inp" style="max-width:560px"><b>Find a word</b><input type="search" data-words autocomplete="off"></label>
  <dl style="margin:var(--s-6) 0 0" data-list>${course.terms.map(([t, d, l]) => `<div class="gloss" id="${id(t)}"><dt>${t}</dt><dd>${d}</dd><dd><a href="${lesson(l).href}">${lesson(l).title}</a></dd></div>`).join('')}</dl>
  <div class="empty" data-empty hidden><b>We have not written that one yet</b><p>Search the whole site instead, or clear the box to see every word.</p><button class="btn small" type="button" data-find>Search the site</button></div>
  <section id="fix" style="margin-top:var(--s-9)"><h2>When it goes wrong</h2><p class="mid" style="margin:var(--s-3) 0 var(--s-5)">Local models fail in a few familiar ways. Find what you see on the left.</p>
  <table class="stack"><thead><tr><th style="width:30%">What you see</th><th style="width:32%">Likely cause</th><th>Try</th></tr></thead><tbody>
  <tr><td>The first answer takes long, the rest are quick</td><td>The file is loading into memory</td><td>Keep the prompt open between questions</td></tr>
  <tr><td>Every answer crawls</td><td>The model is larger than your free memory</td><td>A smaller model, such as <code>llama3.2:1b</code></td></tr>
  <tr><td>Fan at full speed, one word a second</td><td>It runs on the processor, not the graphics card</td><td>Check where it runs with <code>ollama ps</code></td></tr>
  <tr><td>It forgets what you said earlier</td><td>The chat no longer fits in the context window</td><td>Start a new chat with a short summary of the old one</td></tr>
  <tr><td><code>connection refused</code> on port 11434</td><td>Ollama is not running</td><td>Start it with <code>ollama serve</code></td></tr>
  </tbody></table></section>
</main>`, script: `
{ const q = document.querySelector('[data-words]'), L = [...document.querySelectorAll('.gloss')], e = document.querySelector('[data-empty]'); q.oninput = () => { const w = q.value.trim().toLowerCase(); let n = 0; L.forEach((g) => { const on = g.textContent.toLowerCase().includes(w); g.hidden = !on; n += on; }); e.hidden = !!n; }; }` };
