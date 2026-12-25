import { top } from '../parts.mjs';
export default { file: 'privacy.html', title: 'Privacy', desc: 'What this site stores, where, and how to remove it.', body: `
${top('')}
<main id="main" class="post prose">
  <h1>What we keep</h1>
  <p class="lead">Very little, and most of it never leaves your browser.</p>
  <table class="stack"><thead><tr><th style="width:30%">What</th><th style="width:34%">Where it lives</th><th>How to remove it</th></tr></thead><tbody>
  <tr><td>Lessons you ticked</td><td>Your browser</td><td>Press "Clear this page" in the study space</td></tr>
  <tr><td>Notes you wrote</td><td>Your browser</td><td>The same button</td></tr>
  <tr><td>Light or dark</td><td>Your browser</td><td>Clear the data of this site</td></tr>
  <tr><td>Page views</td><td>Cloudflare Web Analytics</td><td>Nothing to remove. It uses no cookies.</td></tr></tbody></table>
  <h2>Cloudflare Web Analytics</h2>
  <p>thelocalnode.dev uses Cloudflare Web Analytics: cookieless, privacy-first page view analytics. It does not use cookies and does not track you across other sites.</p>
  <h2>What we do not do</h2>
  <ul><li>No accounts, no ads, no cookies.</li><li>Posts from other places are plain links with a picture we keep ourselves. Those places learn nothing until you open one.</li><li>A YouTube video plays here after you press play, from its address without cookies. From then on YouTube knows that somebody at your connection is watching.</li></ul>
  <h2>Questions</h2>
  <p>Ask on <a href="https://www.reddit.com/user/thelocalnode/">Reddit</a>.</p>
</main>` };
