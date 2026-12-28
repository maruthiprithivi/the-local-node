import { top, course, depth, pager, lesson } from '../parts.mjs';
const here = 'first-model', links = course.parts.map((p) => `<h2>${p.name}</h2><ul>${p.lessons.map((l) => `<li><a href="${l.href || '#'}"${l.id === here ? ' aria-current="page"' : ''}>${l.title}</a></li>`).join('')}</ul>`).join('');
export default { file: 'docs.html', title: 'Run your first model', og: 'og-docs.png', desc: 'Install Ollama, run a 3 billion weight model on your laptop, and call it from Python.', body: `
${top('learning-path.html', true, true)}
<details class="lessons"><summary>All lessons</summary><nav aria-label="Lessons, small screens">${course.parts.flatMap((p) => p.lessons).map((l) => `<a href="${l.href || '#'}"${l.id === here ? ' aria-current="page"' : ''}>${l.title}</a>`).join('')}</nav></details>
<div class="shell">
<nav class="side" aria-label="Lessons">${links}<h2><a href="reference.html">Reference</a></h2></nav>
<main id="main" class="doc">
  <h1>Run your first model</h1>
  <div class="meta">${depth(2)}<span>12 minutes</span><span>For macOS and Linux</span></div>
  <p class="lead">You will install one program, download one file, and ask it a question with the wifi off.</p>
  <div class="prose">
    <h2 id="need">What you need</h2>
    <ul><li>A laptop with 8 GB of memory or more. A graphics card helps but is not required.</li><li>About 3 GB of free disk space.</li></ul>
    <h2 id="install">Install Ollama</h2>
    <p>Ollama downloads models, loads them into memory and gives you a prompt.</p>
    <div class="tabs" role="tablist" aria-label="Your system"><button role="tab" aria-selected="true" aria-controls="t1" id="b1">macOS</button><button role="tab" aria-selected="false" aria-controls="t2" id="b2" tabindex="-1">Linux</button></div>
    <div id="t1" role="tabpanel" aria-labelledby="b1"><div class="code"><header><span>Terminal</span><button type="button">Copy</button></header><pre tabindex="0"><code><span class="p">$ </span>brew install ollama
<span class="p">$ </span>brew services start ollama</code></pre></div></div>
    <div id="t2" role="tabpanel" aria-labelledby="b2" hidden><div class="code"><header><span>Terminal</span><button type="button">Copy</button></header><pre tabindex="0"><code><span class="p">$ </span>curl -fsSL https://ollama.com/install.sh | sh</code></pre></div></div>
    <h2 id="run">Run it</h2>
    <p>The first run downloads the file. After that it starts from your disk.</p>
    <div class="code"><header><span>Terminal</span><button type="button">Copy</button></header><pre tabindex="0"><code><span class="p">$ </span>ollama run llama3.2:3b
<span class="o">pulling manifest
success</span>
<span class="p">&gt;&gt;&gt; </span>Why is the sky blue?</code></pre></div>
    <div class="tip"><b>Now turn the wifi off and ask again</b>It still answers. Nothing you type leaves the machine.</div>
    <h2 id="python">Call it from Python</h2>
    <p>Ollama also listens on port <code>11434</code>, so your own code can use the same model.</p>
    <div class="code"><header><span>ask.py</span><button type="button">Copy</button></header><pre tabindex="0"><code>import json, urllib.request

url = "http://localhost:11434/api/generate"
body = {
    "model": "llama3.2:3b",
    "prompt": "Name three uses for a local model.",
    "stream": False,
}
data = json.dumps(body).encode()
with urllib.request.urlopen(url, data) as reply:
    print(json.load(reply)["response"])</code></pre></div>
    <h2 id="slow">If it feels slow</h2>
    <div class="scroll"><table class="stack"><thead><tr><th>What you see</th><th>Likely cause</th><th>Try</th></tr></thead><tbody><tr><td>First answer takes long, the rest are quick</td><td>The file is loading into memory</td><td>Keep the prompt open between questions</td></tr><tr><td>Every answer crawls</td><td>The model is larger than your free memory</td><td>A smaller model, such as <code>llama3.2:1b</code></td></tr><tr><td>Fan at full speed, one word a second</td><td>It is running on the processor only</td><td>Check with <code>ollama ps</code></td></tr></tbody></table></div>
    <div class="tip stop"><b>Out of memory</b>Close the model with <code>ollama stop llama3.2:3b</code> before you try a larger one.</div>
  </div>
  <p style="margin-top:var(--s-6)"><label class="done"><input type="checkbox" data-done="first-model">It runs on my machine</label></p>
  ${pager(lesson('kv-cache'), lesson('own-files'))}
</main>
<nav class="toc" aria-label="On this page"><b>On this page</b><a href="#need">What you need</a><a href="#install">Install Ollama</a><a href="#run">Run it</a><a href="#python">Call it from Python</a><a href="#slow">If it feels slow</a></nav>
</div>` };
