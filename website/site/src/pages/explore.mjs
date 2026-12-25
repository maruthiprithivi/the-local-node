import { top, tiles, filters, works, videos } from '../parts.mjs';
export default { file: 'explore.html', title: 'Everything', og: 'media/og/explore.jpg', desc: 'Every test, video, article, kit and conversation from thelocalnode. Filter by format, subject or the time you have.', body: `
${top('explore.html')}
<main id="main"><div class="wrap plain"><h1><span class="wavy">Everything</span>, in one place</h1></div>
<div class="wrap" style="padding-bottom:var(--s-9)">${filters({ more: `<div class="hunt"><label class="inp"><b class="sr">Search in everything</b><input type="search" data-q placeholder="Search, for example memory" autocomplete="off"></label><div class="range"><label class="lbl" for="mins">Time you have: <output for="mins">any</output></label><input id="mins" type="range" min="2" max="15" value="15" data-mins></div></div>` })}
<p class="mid" data-count role="status" style="margin-bottom:var(--s-4)">${works.length + videos.length} subjects and videos</p>
${tiles(works, videos)}<div class="empty" data-none hidden><b>Nothing fits all of that</b><p>Try a longer time, another format or a shorter word.</p><button class="btn" type="button" data-reset>Show everything</button></div></div></main>` };
