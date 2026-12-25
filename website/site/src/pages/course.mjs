import { top, days, classes, dayline, dayart, esc } from '../parts.mjs';
const sum = (d) => d.steps.reduce((a, s) => a + s.min, 0);
export default { file: 'course.html', title: 'Course', og: 'media/og/course.jpg', desc: 'Twelve days, 22 steps and 18 short videos on running, measuring and training models yourself.', body: `
${top('course.html')}
<main id="main"><div class="night open12" data-theme="signal"><div class="wrap"><h1>Twelve days, <span class="wavy">one line</span></h1><p class="lead">22 steps, 18 short videos. Ten of the days cost nothing or a few cents.</p>${dayline(1)}</div></div>
${classes.map((c) => `<section class="wrap shelf12"><h2>${c.name}</h2><ul class="tiles">${days.filter((d) => c.days.includes(d.n)).map((d) => `<li class="field tile vid" style="--span:3" data-theme="${d.track}">${dayart(d)}<div class="say"><h3><a href="#day-${d.n}" data-go="${d.n}"><span>Day ${d.n}</span>${esc(d.title)}</a></h3><p class="f">${d.steps.length} ${d.steps.length === 1 ? 'step' : 'steps'}, ${sum(d)} minutes</p></div></li>`).join('')}</ul></section>`).join('\n')}</main>` };
