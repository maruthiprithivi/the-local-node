import { top, crumbs, depth, player, chapters, code, pager, lesson, term, means } from '../parts.mjs';
const V = { id: 'the-wait', title: 'Where does the wait go?', file: 'lesson', poster: 'poster-wait.png', total: 47, chapters: [[0, 'You press enter'], [6.7, 'The queue'], [14.7, 'The batch'], [21, 'Reading your question'], [27.8, 'The first word'], [32, 'The whole trip']] };
export default { file: 'lesson.html', title: 'Where the wait goes', og: 'og-lesson.png', desc: 'Follow one question from enter to the first word, and see which part of the wait is the queue.', body: `
${top('learning-path.html')}
<main id="main" class="wrap lesson-top">
  ${crumbs(['My Learning Path', 'learning-path.html'], ['Your first working model', 'learning-path.html#day-1'], ['Day 1'])}
  <h1 class="h2">Where the wait goes</h1>
  <div class="meta">${depth(1)}<span>1 minute video, 6 with the exercise</span></div>
  <div class="lesson">${player(V)}<aside><h2>In this video</h2>${chapters(V)}<p><a href="media/lesson.vtt" download>Download the captions</a></p></aside></div>
  <div class="lesson-body prose">
    <h2 id="idea">The idea in one line</h2>
    <p>Before a model says anything, your question waits in line, shares a trip through the graphics card, and gets read from start to end, which is called ${term('prefill', means('prefill'))}. In the video that takes 310 milliseconds, and 180 of them are the line.</p>
    <h2 id="yours">See it on your own machine</h2>
    <p>On your laptop you are the only one in line, so there is no queue. Add <code>--verbose</code> to see the other parts of the wait.</p>
    ${code('Terminal', '<span class="p">$ </span>ollama run llama3.2:3b --verbose "Why is the sky blue?"')}
    <div class="scroll"><table class="stack"><thead><tr><th>What it prints</th><th>What it means</th></tr></thead><tbody><tr><td><code>load duration</code></td><td>Getting the file into memory. Large the first time, close to nothing after that.</td></tr><tr><td><code>prompt eval duration</code></td><td>Reading your question. This is prefill.</td></tr><tr><td><code>eval rate</code></td><td>How many tokens it writes each second once it has started.</td></tr></tbody></table></div>
    <div class="tip"><b>Ask twice</b>The second answer starts sooner, because the file is already in memory.</div>
    <h2 id="check">Check yourself</h2>
    <form class="quiz"><fieldset><legend>Forty people share one model and the first word takes nine seconds. Where do you look first?</legend>
      <label><input type="radio" name="q" data-why="A bigger model does take longer to answer, but it takes longer for everyone, busy or not. Nine seconds with forty people points at the line in front of it.">The size of the model</label>
      <label><input type="radio" name="q" data-right data-why="Forty people and one model means most of them are standing in line. Measure how long a question waits before it is picked up.">The queue in front of it</label>
      <label><input type="radio" name="q" data-why="A network adds milliseconds, not seconds. Look at what happens after the question arrives.">The wifi</label></fieldset><p class="why" aria-live="polite"></p></form>
    <p><label class="done"><input type="checkbox" data-done="the-wait">I have got this one</label></p>
    <details class="more" style="margin-top:var(--s-6)"><summary>Go deeper: why batching helps everyone and slows each one</summary><div><p>A graphics card reads four questions in nearly the time it takes to read one, so sharing a trip moves the whole line faster. The cost is that the first question of the four waits for the other three. Servers put a limit on that wait.</p></div></details>
    <details class="more"><summary>Read the transcript</summary><div><p>You press enter, and nothing happens. So where does the wait go? First, your question stands in a queue, behind everyone who asked before you. Then it joins a batch. Four questions share one trip through the GPU. The GPU reads your whole question in one go. That part is called prefill. Only now does the first word come back. Look at the whole trip. More than half of it was the queue. So when a model feels slow, look at the queue first.</p></div></details>
  </div>
  <div class="lesson-body">${pager(lesson('prompt-to-token'), lesson('kv-cache'))}</div>
</main>` };
