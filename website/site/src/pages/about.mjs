import { top, line, signup } from '../parts.mjs';
export default { file: 'about.html', title: 'About', desc: 'Why thelocalnode exists, how the lessons are made, and what it will not do.', body: `
<div class="field has-line head" data-theme="signal">${line('chat', .24)}${top('about.html', false)}<div class="wrap in"><h1>Learn by <span class="wavy">building</span></h1><p class="lead">thelocalnode teaches data and AI on hardware you already own.</p></div></div>
<main id="main" class="post prose">
  <p class="lead">I am Maruthi, a data engineer. Most explanations of AI end at an API key. These end with something running on your desk, where you can take it apart.</p>
  <h2>What you can count on</h2>
  <ul><li><strong>It runs.</strong> Every lesson ends with a command or a file you can try the same day.</li><li><strong>It says how deep it goes.</strong> Glance, grasp, build or deep dive, so you can stop at the layer you need.</li><li><strong>Numbers have a source.</strong> If a figure is an example or a simulation, it says so next to it.</li><li><strong>Mistakes stay visible.</strong> A corrected lesson says what changed and when.</li></ul>
  <h2>How it is made</h2>
  <p>I write the scripts and check the commands. The pictures are drawn in code with Remotion and Blender, a few textures come from an image model, and the voice in the videos is made with ElevenLabs. Captions are always a separate file, so you can turn them off.</p>
  <h2>What this site does not do</h2>
  <p>It has no accounts, no ads and no tracking. Your progress is saved in your own browser. If you give your email for field notes, it is used for field notes.</p>
  <h2>Say hello</h2>
  <p>Questions and corrections are welcome on <a href="https://www.reddit.com/user/thelocalnode/" target="_blank" rel="noopener">Reddit</a> and <a href="https://github.com/maruthiprithivi/the-local-node" target="_blank" rel="noopener">GitHub</a>. For everything else, reply to any field note.</p>
  <div style="margin-top:var(--s-7)">${signup('about-email')}</div>
</main>` };
