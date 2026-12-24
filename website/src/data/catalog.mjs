// Verified public catalog for thelocalnode.dev.
// Sources: the published-content inventory (25 Dec 2026), EPISODES.md, episode READMEs,
// and live titles of the URLs listed in that inventory. Sibling pages (/learnings, /library)
// should import from here rather than duplicating URLs.

export const SITE = {
  name: 'The Local Node',
  author: 'Maruthi Prithivirajan',
  url: 'https://thelocalnode.dev',
  tagline: 'Practical local AI & engineering, measured on real hardware—every claim backed by runnable code',
  github: 'https://github.com/maruthiprithivi/the-local-node',
};

export const CHANNELS = [
  { id: 'youtube', label: 'YouTube', handle: '@the_local_node', href: 'https://www.youtube.com/@the_local_node' },
  { id: 'medium', label: 'Medium', handle: 'blog.graphers.io', href: 'https://blog.graphers.io' },
  { id: 'linkedin', label: 'LinkedIn', handle: 'Maruthi Prithivirajan', href: 'https://sg.linkedin.com/in/maruthi-prithivirajan-lokananthan' },
  { id: 'x', label: 'X', handle: '@maruthiprithivi', href: 'https://x.com/maruthiprithivi' },
  { id: 'reddit', label: 'Reddit', handle: 'u/thelocalnode', href: 'https://www.reddit.com/user/thelocalnode/' },
  { id: 'github', label: 'GitHub', handle: 'maruthiprithivi/the-local-node', href: 'https://github.com/maruthiprithivi/the-local-node' },
];

export const NAV = [
  { href: '/#start-here', label: 'Start Here', match: 'start' },
  { href: '/learnings/', label: 'Learnings', match: '/learnings' },
  { href: '/library/', label: 'Library', match: '/library' },
  { href: '/ai-field-engineer/', label: 'Course', match: '/ai-field-engineer' },
  { href: '/about/', label: 'About', match: '/about' },
];

const GH = SITE.github;

export const EPISODES = [
  {
    id: '01-kv-cache',
    path: 'episodes/01-kv-cache',
    href: `${GH}/tree/main/episodes/01-kv-cache`,
    title: 'Episode 1: why your 8B model runs out of memory',
    summary: 'Sizes a model\'s KV cache, measures that cache on Ollama, and renders the chart.',
    track: 'inference',
  },
  {
    id: '02-super-agent',
    path: 'episodes/02-super-agent',
    href: `${GH}/tree/main/episodes/02-super-agent`,
    title: 'Super-agent vs one session',
    summary: 'Compares DeepSeek\'s Super-agent prototype with a single agent session on the same five bug fixes.',
    track: 'harness',
  },
  {
    id: '03-lfm3-tool-loop',
    path: 'episodes/03-lfm3-tool-loop',
    href: `${GH}/tree/main/episodes/03-lfm3-tool-loop`,
    title: 'LFM3-1.7B tool-loop check',
    summary: 'Tests how many chained tool calls LiquidAI LFM3-1.7B gets right with ~3K-token tool results, plus decode-speed numbers.',
    track: 'harness',
  },
  {
    id: '04-prompt-trim',
    path: 'episodes/04-prompt-trim',
    href: `${GH}/tree/main/episodes/04-prompt-trim`,
    title: 'Qwen Code system-prompt trimming',
    summary: 'Trims Qwen Code\'s system prompt on a local Qwen3.8-27B: prompt levels, settings, analysis scripts and results.',
    track: 'harness',
  },
  {
    id: '05-prefix-reuse',
    path: 'episodes/05-prefix-reuse',
    href: `${GH}/tree/main/episodes/05-prefix-reuse`,
    title: 'Prefix-reuse microbenchmark',
    summary: 'Raw-text prefix-reuse timing and cache microbenchmark on vLLM, SGLang and Ollama.',
    track: 'inference',
  },
  {
    id: 'prefix-reuse-3way',
    path: 'episodes/prefix-reuse-3way',
    href: `${GH}/tree/main/episodes/prefix-reuse-3way`,
    title: 'Prefix reuse, three ways',
    summary: 'Prefix reuse on vLLM, SGLang and Ollama from one BF16 source (Qwen3.5-4B), with a no-GPU check that re-derives every number.',
    track: 'inference',
  },
  {
    id: 'sandcastle',
    path: 'episodes/sandcastle',
    href: `${GH}/tree/main/episodes/sandcastle`,
    title: 'Sandcastle 0.14.0, run locally',
    summary: 'Evidence kit for a local run of Sandcastle 0.14.0: the same slugify coding-agent task across series A, B and C.',
    track: 'harness',
  },
  {
    id: 'session-logs-replay',
    path: 'episodes/session-logs-replay',
    href: `${GH}/tree/main/episodes/session-logs-replay`,
    title: 'Session-log replay kit',
    summary: 'Replays coding-agent session logs and counts how often a final "done" message hid an error, a retry, or a test that never ran.',
    track: 'harness',
  },
  {
    id: 'context-layer',
    path: 'episodes/context-layer',
    href: `${GH}/tree/main/episodes/context-layer`,
    title: 'The race for the context layer',
    summary: 'Test harness and pgvector reproduction kit: one synthetic join, move, leave workload, a read back after every change, four trap axes.',
    track: 'context',
  },
  {
    id: 'loom',
    path: 'episodes/context-layer/backends/loom',
    href: `${GH}/tree/main/episodes/context-layer/backends/loom`,
    title: 'Context Engine Ep2: ClickHouse Loom',
    summary: 'Loom v1.3.0 code-index and stale-memory kit, run inside a bubblewrap sandbox, with raw rerun evidence.',
    track: 'context',
  },
];

export const COURSE = {
  href: '/ai-field-engineer/',
  title: 'AI Field Engineer',
  summary: 'Twelve guided days: model serving, measurement, evaluation, and real customer problems.',
  lessons: {
    kvCache: { href: '/ai-field-engineer/lessons/05-kv-cache/', title: 'KV cache and context length' },
    prefix: { href: '/ai-field-engineer/lessons/06-prefix-caching/', title: 'Prefix caching' },
    localServers: { href: '/ai-field-engineer/lessons/02-three-local-servers/', title: 'Serve one model three ways' },
    setup: { href: '/ai-field-engineer/lessons/00-setup/', title: 'Set up your Mac and the spend cap' },
    getCode: { href: '/ai-field-engineer/course/day-1/get-the-code/', title: 'Get the code, run it offline' },
  },
};

// Published originals from the verified inventory. Titles are the live titles of those URLs.
export const LEARNINGS = [
  {
    id: 'medium-37-bots',
    date: '2026-12-15',
    channel: 'medium',
    kind: 'Essay',
    title: 'From 37 Bots to 5: The Coordination Tax Nobody Put on the Org Chart',
    href: 'https://blog.graphers.io/from-37-bots-to-5-the-coordination-tax-nobody-put-on-the-org-chart-b6a11c21f66c',
    repro: null,
    track: null,
  },
  {
    id: 'linkedin-kv-cache',
    date: '2026-12-17',
    channel: 'linkedin',
    kind: 'Lab note',
    title: 'Lab note #4: KV cache vs GPU',
    href: 'https://www.linkedin.com/feed/update/urn:li:activity:7539145701310545920/',
    repro: `${GH}/tree/main/episodes/01-kv-cache`,
    track: 'inference',
  },
  {
    id: 'linkedin-prefix',
    date: '2026-12-18',
    channel: 'linkedin',
    kind: 'Lab note',
    title: 'Lab note #3: prefix reuse',
    href: 'https://www.linkedin.com/feed/update/urn:li:activity:7539502787282284544/',
    repro: `${GH}/tree/main/episodes/prefix-reuse-3way`,
    track: 'inference',
  },
  {
    id: 'yt-short-001',
    date: '2026-12-19',
    channel: 'youtube',
    kind: 'Short',
    title: 'does pgvector remember what someone could access before they left?',
    href: 'https://www.youtube.com/shorts/PRUpwEa03rA',
    repro: `${GH}/tree/main/episodes/context-layer`,
    track: 'context',
  },
  {
    id: 'medium-loom-ep2',
    date: '2026-12-24',
    channel: 'medium',
    kind: 'Essay',
    title: 'When the Code Changes, Does the Memory Notice?',
    href: 'https://blog.graphers.io/when-the-code-changes-does-the-memory-notice-6c41b95d3209',
    repro: `${GH}/tree/main/episodes/context-layer/backends/loom`,
    track: 'context',
  },
  {
    id: 'linkedin-loom-ep2',
    date: '2026-12-24',
    channel: 'linkedin',
    kind: 'Companion post',
    title: 'Context Engine Ep2: Loom',
    href: 'https://www.linkedin.com/feed/update/urn:li:activity:7541754734635053056/',
    repro: `${GH}/tree/main/episodes/context-layer/backends/loom`,
    track: 'context',
  },
  {
    id: 'yt-short-002',
    date: '2026-12-24',
    channel: 'youtube',
    kind: 'Short',
    title: 'does the kv cache formula match gpu memory use on a local model?',
    href: 'https://youtube.com/shorts/ycC-ZTocZTE',
    repro: `${GH}/tree/main/episodes/01-kv-cache`,
    track: 'inference',
  },
  {
    id: 'reddit-pgvector',
    date: '2026-12-24',
    channel: 'reddit',
    kind: 'Write-up',
    title: 'I tested pgvector as agent memory on a synthetic HR replay: deletes read back clean (657 of 657), questions did not (56 of 299)',
    href: 'https://old.reddit.com/r/LocalLLM/comments/1ysf9tf/i_tested_pgvector_as_agent_memory_on_a_synthetic/',
    repro: `${GH}/tree/main/episodes/context-layer`,
    track: 'context',
  },
  {
    id: 'yt-short-pgvector',
    date: '2026-12-24',
    channel: 'youtube',
    kind: 'Short',
    title: 'does pgvector remember what someone could access before they left?',
    href: 'https://youtube.com/shorts/1fY39VL_9Pg',
    repro: `${GH}/tree/main/episodes/context-layer`,
    track: 'context',
  },
  {
    id: 'yt-walkthrough-pgvector',
    date: '2026-12-24',
    channel: 'youtube',
    kind: 'Walkthrough',
    title: 'can pgvector answer what someone could access before they left?',
    href: 'https://youtu.be/f6hS27Waxr4',
    repro: `${GH}/tree/main/episodes/context-layer`,
    track: 'context',
  },
  {
    id: 'linkedin-pgvector-video',
    date: '2026-12-24',
    channel: 'linkedin',
    kind: 'Video post',
    title: 'Context Engine Ep1: pgvector',
    href: 'https://www.linkedin.com/feed/update/urn:li:activity:7541849755337998336/',
    repro: `${GH}/tree/main/episodes/context-layer`,
    track: 'context',
  },
  {
    id: 'x-pgvector',
    date: '2026-12-24',
    channel: 'x',
    kind: 'Post',
    title: 'Context Engine Ep1: pgvector walkthrough',
    href: 'https://x.com/maruthiprithivi/status/2136093419109830806',
    repro: `${GH}/tree/main/episodes/context-layer`,
    track: 'context',
  },
];

export const TRACKS = [
  {
    id: 'inference',
    n: '01',
    title: 'Local Inference & KV Cache',
    lede: 'Weights stay one size. The KV cache grows with every token, and again with every parallel chat. Measure it on the machine in front of you.',
    episodeIds: ['01-kv-cache', '05-prefix-reuse', 'prefix-reuse-3way'],
    course: [COURSE.lessons.kvCache, COURSE.lessons.prefix],
    featuredLearningIds: ['yt-short-002', 'linkedin-kv-cache', 'linkedin-prefix'],
  },
  {
    id: 'context',
    n: '02',
    title: 'Agent Context & Memory Systems',
    lede: 'The Context Engine series: one synthetic join, move, leave workload, a read back after every change, and trap questions a delete cannot answer.',
    episodeIds: ['context-layer', 'loom'],
    course: [{ href: COURSE.href, title: COURSE.title }, COURSE.lessons.localServers],
    featuredLearningIds: ['medium-loom-ep2', 'yt-walkthrough-pgvector', 'reddit-pgvector'],
  },
  {
    id: 'harness',
    n: '03',
    title: 'Sandboxed Local Harnesses',
    lede: 'Coding-agent harnesses, tool loops, and session logs, run locally with the evidence kept in the repo.',
    episodeIds: ['sandcastle', 'session-logs-replay', '02-super-agent', '03-lfm3-tool-loop', '04-prompt-trim'],
    course: [COURSE.lessons.getCode, COURSE.lessons.setup],
    featuredLearningIds: [],
  },
];

export function episodeById(id) {
  return EPISODES.find((e) => e.id === id);
}

export function learningById(id) {
  return LEARNINGS.find((e) => e.id === id);
}

export function latestLearnings(limit = 6) {
  return [...LEARNINGS].sort((a, b) => b.date.localeCompare(a.date) || a.title.localeCompare(b.title)).slice(0, limit);
}

export function channelLabel(id) {
  return CHANNELS.find((c) => c.id === id)?.label ?? id;
}
