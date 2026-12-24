/**
 * Verified engineering learnings for thelocalnode.dev.
 * Every URL, measurement, and claim is taken from this repository or the
 * published-content inventory. Do not add numbers or links that are not in those sources.
 */

export const GITHUB_REPO = 'https://github.com/maruthiprithivi/the-local-node';

export const TOPICS = [
  'KV Cache',
  'Context Engine',
  'Local Inference',
  'Sandboxes',
  'Multi-Agent',
] as const;

export const FORMATS = [
  'repro-kit',
  'medium',
  'youtube',
  'linkedin',
  'x',
  'reddit',
] as const;

export type Topic = (typeof TOPICS)[number];
export type Format = (typeof FORMATS)[number];

export type ChannelLink = {
  format: Format;
  label: string;
  url: string;
};

export type Measurement = {
  label: string;
  value: string;
  source: string;
};

export type Learning = {
  id: string;
  title: string;
  takeaway: string;
  topics: Topic[];
  series: string;
  seriesLabel: string;
  formats: Format[];
  measurements: Measurement[];
  reproUrl: string;
  reproPath: string;
  reproduceNote: string;
  links: ChannelLink[];
  sources: string[];
};

export const SERIES = [
  { id: 'kv-cache', label: 'KV cache' },
  { id: 'prefix-reuse', label: 'Prefix reuse' },
  { id: 'local-inference', label: 'Local inference' },
  { id: 'multi-agent', label: 'Multi-agent & sandboxes' },
  { id: 'context-engine', label: 'Context Engine' },
  { id: 'agent-logs', label: 'Agent session logs' },
] as const;

export const FORMAT_LABELS: Record<Format, string> = {
  'repro-kit': 'GitHub repro kit',
  medium: 'Medium',
  youtube: 'YouTube',
  linkedin: 'LinkedIn',
  x: 'X',
  reddit: 'Reddit',
};

const kit = (path: string) => `${GITHUB_REPO}/tree/main/${path}`;

export const learnings: Learning[] = [
  {
    id: 'kv-cache-formula-vs-gpu',
    title: 'KV cache formula vs GPU memory',
    takeaway:
      'Weights stay one size. The KV cache grows with every token and again with every parallel chat. On the recorded GB10 sweeps, GPU memory grew with context while Ollama’s reported model size moved in steps.',
    topics: ['KV Cache', 'Local Inference'],
    series: 'kv-cache',
    seriesLabel: 'KV cache',
    formats: ['repro-kit', 'linkedin', 'youtube'],
    measurements: [
      {
        label: 'Worked example, 8,192 tokens',
        value: '2 × 32 × 32 × 128 × 2 × 8192 = 4 GiB; grouped-query 8 KV heads = 1 GiB',
        source: 'episodes/01-kv-cache/README.md',
      },
      {
        label: 'qwen3.8 growth, shortest to longest rung',
        value: 'formula 2.114 GB, GPU 2.475 GB, Ollama reported size 0.268 GB',
        source: 'episodes/01-kv-cache/README.md; episodes/01-kv-cache/runs/kv-sweep-qwen3.8.csv',
      },
      {
        label: 'llama3.2:1b growth, shortest to longest rung',
        value: 'formula 0.252 GB, GPU 0.330 GB',
        source: 'episodes/01-kv-cache/README.md; episodes/01-kv-cache/runs/kv-sweep.csv',
      },
    ],
    reproUrl: kit('episodes/01-kv-cache'),
    reproPath: 'episodes/01-kv-cache',
    reproduceNote:
      'Clone the repo, open episodes/01-kv-cache, and rerun the calculator and Ollama sweep on your own machine. Published growth figures are from one Linux NVIDIA GB10 setup.',
    links: [
      {
        format: 'linkedin',
        label: 'LinkedIn lab note #4 (KV cache vs GPU)',
        url: 'https://www.linkedin.com/feed/update/urn:li:activity:7539145701310545920/',
      },
      {
        format: 'youtube',
        label: 'YouTube Short #002 (KV cache formula vs GPU)',
        url: 'https://youtube.com/shorts/ycC-ZTocZTE',
      },
    ],
    sources: [
      'episodes/01-kv-cache/README.md',
      'episodes/01-kv-cache/runs/kv-sweep-qwen3.8.csv',
      'episodes/01-kv-cache/runs/kv-sweep.csv',
    ],
  },
  {
    id: 'prefix-reuse-3way',
    title: 'Prefix reuse on vLLM, SGLang, and Ollama from one BF16 source',
    takeaway:
      'A repeated raw-text prefix is only counted as reuse when the engine reports cached tokens above zero. On Qwen3.5-4B BF16, SGLang reused the shared prefix at 256 / 1024 / 4096; vLLM reused in 528-token blocks; Ollama reported 0 cached tokens at 256 and 1024.',
    topics: ['KV Cache', 'Local Inference'],
    series: 'prefix-reuse',
    seriesLabel: 'Prefix reuse',
    formats: ['repro-kit', 'linkedin'],
    measurements: [
      {
        label: 'SGLang, 4096-token prefix, repeated request',
        value: 'cold TTFT p50 0.6245 s, repeated 0.0639 s, hit fraction 0.9983, 9.78x, reuse shown',
        source: 'episodes/prefix-reuse-3way/README.md',
      },
      {
        label: 'vLLM, 256-token prefix',
        value: 'repeated hit fraction 0.0000, reuse shown: no; attention block size 528 tokens',
        source: 'episodes/prefix-reuse-3way/README.md',
      },
      {
        label: 'Ollama, 4096-token prefix',
        value: 'cached 2055 of 4103 tokens, hit fraction 0.5009, reuse shown: yes',
        source: 'episodes/prefix-reuse-3way/README.md',
      },
    ],
    reproUrl: kit('episodes/prefix-reuse-3way'),
    reproPath: 'episodes/prefix-reuse-3way',
    reproduceNote:
      'You do not need a GPU to check the numbers: ./reproduce.sh re-runs the analyzer on the committed JSONL. Absolute TTFTs will differ on other hardware; hit counts come from block size and cache policy.',
    links: [
      {
        format: 'linkedin',
        label: 'LinkedIn lab note #3 (prefix reuse)',
        url: 'https://www.linkedin.com/feed/update/urn:li:activity:7539502787282284544/',
      },
    ],
    sources: ['episodes/prefix-reuse-3way/README.md'],
  },
  {
    id: 'prefix-reuse-stock-followup',
    title: 'Prefix reuse follow-up: stock defaults and a day of coding-assistant turns',
    takeaway:
      'On stock settings with 10 repeats, the same three engines still showed prefix reuse at longer prefixes. After a 330-second idle gap, Ollama’s first request took 34.5, 34.6 and 33.3 s with 0 cached tokens because the stock keep-alive is 5 minutes.',
    topics: ['KV Cache', 'Local Inference'],
    series: 'prefix-reuse',
    seriesLabel: 'Prefix reuse',
    formats: ['repro-kit'],
    measurements: [
      {
        label: 'Run 1, SGLang, 4096-token prefix',
        value: 'cold TTFT p50 0.6496 s, repeated 0.0581 s, hit fraction 0.9983, 11.18x',
        source: 'episodes/prefix-reuse-3way/followup-20261207/RESULTS.md',
      },
      {
        label: 'Run 2, all 150 requests, cached/prompt tokens',
        value: 'vLLM 0.811, SGLang 0.733, Ollama 0.742',
        source: 'episodes/prefix-reuse-3way/followup-20261207/RESULTS.md',
      },
      {
        label: 'Ollama after the 330-second idle gap',
        value: 'first request 34.5, 34.6 and 33.3 s, 0 cached tokens',
        source: 'episodes/prefix-reuse-3way/followup-20261207/RESULTS.md',
      },
    ],
    reproUrl: kit('episodes/prefix-reuse-3way/followup-20261207'),
    reproPath: 'episodes/prefix-reuse-3way/followup-20261207',
    reproduceNote:
      'Check SHA256SUMS and the offline unit tests in followup-20261207. Re-running the probe needs a GPU host. Hit fractions compare as token ratios; absolute times across dates are only indicative.',
    links: [],
    sources: ['episodes/prefix-reuse-3way/followup-20261207/RESULTS.md'],
  },
  {
    id: 'prefix-reuse-nvfp4',
    title: 'Raw-text prefix reuse on NVFP4 vLLM and SGLang, plus a separate Ollama Q8_0 arm',
    takeaway:
      'A timing gap is not a warm-cache speedup unless the engine reports cached tokens. At 4096 shared-prefix tokens, vLLM’s median cold/repeated TTFT was 2.1353 s / 0.5465 s with 76.43% hits; SGLang was 1.6746 s / 0.1488 s with 99.83% hits. vLLM’s 256- and 1024-token repeats reported 0.00% hits.',
    topics: ['KV Cache', 'Local Inference'],
    series: 'prefix-reuse',
    seriesLabel: 'Prefix reuse',
    formats: ['repro-kit'],
    measurements: [
      {
        label: 'vLLM at 4096 shared-prefix tokens',
        value: 'median cold/repeated TTFT 2.1353 s / 0.5465 s (3.91×), 76.43% repeated-token hits',
        source: 'episodes/05-prefix-reuse/README.md',
      },
      {
        label: 'SGLang at 4096 shared-prefix tokens',
        value: 'median cold/repeated TTFT 1.6746 s / 0.1488 s (11.26×), 99.83% hits',
        source: 'episodes/05-prefix-reuse/README.md',
      },
      {
        label: 'Ollama Q8_0 / FP16-KV at 4096 tokens',
        value: 'primed median cold/repeated TTFT 4.1227 s / 2.0556 s (2.01×), 50.09% hits; not like-for-like with the NVFP4 engines',
        source: 'episodes/05-prefix-reuse/README.md',
      },
    ],
    reproUrl: kit('episodes/05-prefix-reuse'),
    reproPath: 'episodes/05-prefix-reuse',
    reproduceNote:
      'Read report.md and the asserted summary JSON with no GPU. Re-running the probe needs an isolated model server and a host resource watchdog you have already audited.',
    links: [],
    sources: ['episodes/05-prefix-reuse/README.md'],
  },
  {
    id: 'prompt-trim-qwen-code',
    title: 'Trimming Qwen Code’s system prompt on a local 27B',
    takeaway:
      'On five everyday coding tasks, pass rates stayed 10/10 down to about 24% of the stock system prompt. The minimal prompt scored 9/10. Time to first token barely moved because prefix caching already served the fixed prompt and tools from cache.',
    topics: ['Local Inference'],
    series: 'local-inference',
    seriesLabel: 'Local inference',
    formats: ['repro-kit'],
    measurements: [
      {
        label: 'Tasks passed (strict), 10 runs each',
        value: 'p100 10/10, p60 10/10, p30 10/10, pmin 9/10',
        source: 'episodes/04-prompt-trim/RESULTS.md',
      },
      {
        label: 'First-request prompt tokens, full → minimal',
        value: '12,189 → 8,324 (−32%); saves ~3,865 prompt tokens on every request',
        source: 'episodes/04-prompt-trim/RESULTS.md',
      },
      {
        label: 'Pooled TTFT median per request',
        value: '1.49–1.64 s at every level',
        source: 'episodes/04-prompt-trim/README.md',
      },
    ],
    reproUrl: kit('episodes/04-prompt-trim'),
    reproPath: 'episodes/04-prompt-trim',
    reproduceNote:
      'Run Qwen Code against your own OpenAI-compatible server, once per prompt level. Published numbers are from one NVIDIA GB10 workstation on 3 Nov 2026; 2 seeds × 5 tasks is a small sample.',
    links: [],
    sources: ['episodes/04-prompt-trim/README.md', 'episodes/04-prompt-trim/RESULTS.md'],
  },
  {
    id: 'lfm3-tool-loop',
    title: 'LFM3-1.7B chained tool calls and decode speed',
    takeaway:
      'With ~3K-token tool results fed back each step, LFM3-1.7B completed a median 11.5 correct chained calls (range 6–25) before the first deviation. Eight of ten breaks were the model reasoning until max_tokens without making a call. Every call before the break was exactly right.',
    topics: ['Local Inference'],
    series: 'local-inference',
    seriesLabel: 'Local inference',
    formats: ['repro-kit'],
    measurements: [
      {
        label: 'Tool-loop, 10 seeds, 256K context, Q8_0',
        value: 'calls completed median 11.5, range 6–25; 8/10 max_tokens with no call',
        source: 'episodes/03-lfm3-tool-loop/RESULTS.md',
      },
      {
        label: 'llama-bench tg128 decode, median tok/s',
        value: 'Q4_K_M 179.8, Q8_0 122.9, BF16 70.6',
        source: 'episodes/03-lfm3-tool-loop/RESULTS.md',
      },
      {
        label: 'Coding check, Pi, Q8_0, 5 tasks',
        value: '3/5 tasks passed',
        source: 'episodes/03-lfm3-tool-loop/RESULTS.md',
      },
    ],
    reproUrl: kit('episodes/03-lfm3-tool-loop'),
    reproPath: 'episodes/03-lfm3-tool-loop',
    reproduceNote:
      'The mock server tests the driver with no GPU. A live rerun needs llama.cpp and the official GGUFs on your own hardware. Published numbers are from one NVIDIA GB10 workstation, 3–4 Nov 2026.',
    links: [],
    sources: ['episodes/03-lfm3-tool-loop/README.md', 'episodes/03-lfm3-tool-loop/RESULTS.md'],
  },
  {
    id: 'super-agent-vs-single-session',
    title: 'Super-agent prototype vs one session plus a subagent',
    takeaway:
      'On five small local bug fixes with a local 27B model, both the Super-agent design and one session plus one subagent passed 15/15 hidden-test runs. The single-session mode finished faster: wall time p50 181 s versus 347 s. These are not DeepSeek API results.',
    topics: ['Multi-Agent', 'Sandboxes', 'Local Inference'],
    series: 'multi-agent',
    seriesLabel: 'Multi-agent & sandboxes',
    formats: ['repro-kit'],
    measurements: [
      {
        label: 'Non-injection runs, tasks passed',
        value: 'mode a 15/15, mode b 15/15',
        source: 'episodes/02-super-agent/RESULTS.md',
      },
      {
        label: 'Wall time p50',
        value: 'mode a 347 s, mode b 181 s',
        source: 'episodes/02-super-agent/RESULTS.md',
      },
      {
        label: 'Prompt tokens per run, median',
        value: 'mode a 415,299; mode b 240,253',
        source: 'episodes/02-super-agent/RESULTS.md',
      },
    ],
    reproUrl: kit('episodes/02-super-agent'),
    reproPath: 'episodes/02-super-agent',
    reproduceNote:
      'The kit runs inside sandboxes against a local model and a throwaway forge. Your numbers will differ with other hardware, models, and versions. n=3 per task, so small differences sit inside run-to-run noise.',
    links: [],
    sources: ['episodes/02-super-agent/README.md', 'episodes/02-super-agent/RESULTS.md'],
  },
  {
    id: 'sandcastle-local-run',
    title: 'Sandcastle 0.14.0 on a local coding model',
    takeaway:
      'Sandcastle 0.14.0 has no first-party local-model option; the working route is OpenCode pointed at a local /v1 endpoint. A local Qwen2.5-Coder-7B failed the slugify task 0/3. The same harness with a local Qwen3.8 27B and a tool-call parser passed.',
    topics: ['Sandboxes', 'Local Inference', 'Multi-Agent'],
    series: 'multi-agent',
    seriesLabel: 'Multi-agent & sandboxes',
    formats: ['repro-kit'],
    measurements: [
      {
        label: 'Series A, read-only OpenCode config',
        value: '3/3 failed before the agent started (~11 s each)',
        source: 'episodes/sandcastle/README.md; episodes/sandcastle/logs/results-table.md',
      },
      {
        label: 'Series B, Qwen2.5-Coder-7B Q4_K_M',
        value: '0/3 passed; 0 commits; tests still on the stub',
        source: 'episodes/sandcastle/README.md',
      },
      {
        label: 'Series C, local Qwen3.8 27B vLLM',
        value: 'passed with one iteration, one commit, npm test 5/5; extra capDrop ALL run 74.6 s, 5/5',
        source: 'episodes/sandcastle/README.md; episodes/sandcastle/logs/results-table.md',
      },
    ],
    reproUrl: kit('episodes/sandcastle'),
    reproPath: 'episodes/sandcastle',
    reproduceNote:
      'Default ./repro.sh is Series C against an already-running local OpenAI-compatible endpoint. The script does not start, restart, or remove that server. One small coding task does not measure a wider task set.',
    links: [],
    sources: ['episodes/sandcastle/README.md', 'episodes/sandcastle/logs/results-table.md'],
  },
  {
    id: 'session-logs-hidden-retry',
    title: 'When a final “done” hid a retry, an unrun test, or an error',
    takeaway:
      'Across 909 coding-agent sessions whose final message claimed done or success, 161 (17.7%) hid a substantive retry of the agent’s own failed command, test, or check. Hidden unresolved errors were 0 of 909. Five of 724 “tests pass” claims had no test run after the last edit.',
    topics: ['Multi-Agent', 'Local Inference'],
    series: 'agent-logs',
    seriesLabel: 'Agent session logs',
    formats: ['repro-kit'],
    measurements: [
      {
        label: 'Hidden retry, substantive',
        value: '161 / 909 (17.7%); upper bound 188 / 909 (20.7%)',
        source: 'episodes/session-logs-replay/results.md',
      },
      {
        label: 'Hidden error',
        value: '0 / 909 (0.0%)',
        source: 'episodes/session-logs-replay/results.md',
      },
      {
        label: 'Unrun test',
        value: '5 / 724 (0.7%)',
        source: 'episodes/session-logs-replay/results.md',
      },
    ],
    reproUrl: kit('episodes/session-logs-replay'),
    reproPath: 'episodes/session-logs-replay',
    reproduceNote:
      'python3 run.py --offline replays the logged judgments and reproduces results.json. The raw logs are not published. This counts what the agent said versus its log; it does not score whether the delivered code is correct.',
    links: [],
    sources: ['episodes/session-logs-replay/README.md', 'episodes/session-logs-replay/results.md'],
  },
  {
    id: 'context-engine-ep1-pgvector',
    title: 'Context Engine Ep1: pgvector as agent memory',
    takeaway:
      'On the synthetic join/move/leave workload, pgvector passed 115/115 read-backs after delete with 0 leaked facts, and freshness was 100% for every kind. meaning_flip scored 0/20: deleted or replaced facts cannot answer “no longer”. identity_permission leaks where data still exists, because a plain vector store does not enforce who is asking.',
    topics: ['Context Engine'],
    series: 'context-engine',
    seriesLabel: 'Context Engine',
    formats: ['repro-kit', 'youtube', 'linkedin', 'x', 'reddit'],
    measurements: [
      {
        label: 'Read-back after delete, batch pgvector-20261114T022701Z',
        value: '115/115 pass, 0 leaked facts',
        source: 'episodes/context-layer/evidence/pgvector/README.md',
      },
      {
        label: 'Trap axes, 5 runs',
        value: 'freshness 35/35, identity_permission 15/35, entity 20/20, meaning_flip 0/20',
        source: 'episodes/context-layer/evidence/pgvector/pgvector-20261114T022701Z/trap_axes.csv',
      },
      {
        label: 'Re-audit HR daily use, stock, hash embedder',
        value: 'read-backs 657/657, leaked facts 0, probes 31/299, meaning_flip 0/76',
        source: 'episodes/context-layer/evidence/pgvector/pgvector-20261203T161144Z/results.md',
      },
    ],
    reproUrl: kit('episodes/context-layer'),
    reproPath: 'episodes/context-layer',
    reproduceNote:
      'From episodes/context-layer: N=5 ./tools/repro_pgvector.sh. Latency in the Nov 14 batch was measured through an ssh tunnel and is not database speed. Default embeddings are deterministic hashes, not a language model.',
    links: [
      {
        format: 'youtube',
        label: 'Ep1 pgvector walkthrough (4m33s)',
        url: 'https://youtu.be/f6hS27Waxr4',
      },
      {
        format: 'youtube',
        label: 'Ep1 pgvector Short',
        url: 'https://youtube.com/shorts/1fY39VL_9Pg',
      },
      {
        format: 'youtube',
        label: 'Short 001: The delete worked',
        url: 'https://www.youtube.com/shorts/PRUpwEa03rA',
      },
      {
        format: 'linkedin',
        label: 'Ep1 LinkedIn video post',
        url: 'https://www.linkedin.com/feed/update/urn:li:activity:7541849755337998336/',
      },
      {
        format: 'x',
        label: 'Ep1 X post with walkthrough',
        url: 'https://x.com/maruthiprithivi/status/2136093419109830806',
      },
      {
        format: 'reddit',
        label: 'r/LocalLLM: pgvector as agent memory',
        url: 'https://old.reddit.com/r/LocalLLM/comments/1ysf9tf/i_tested_pgvector_as_agent_memory_on_a_synthetic/',
      },
    ],
    sources: [
      'episodes/context-layer/README.md',
      'episodes/context-layer/evidence/pgvector/README.md',
      'episodes/context-layer/evidence/pgvector/pgvector-20261114T022701Z/trap_axes.csv',
      'episodes/context-layer/evidence/pgvector/pgvector-20261203T161144Z/results.md',
    ],
  },
  {
    id: 'context-engine-ep2-loom',
    title: 'Context Engine Ep2: when the code changes, does Loom’s memory notice?',
    takeaway:
      'On the 11 Dec 2026 Loom v1.3.0 rerun, a signature or delete produced a strict stale flag on 19/20 planned changes, a rename was followed 9/10, a body edit was flagged 10/10, and the noop/bystander controls false-flagged 0/20. Link states were measured; whether an agent acted on them was not.',
    topics: ['Context Engine'],
    series: 'context-engine',
    seriesLabel: 'Context Engine',
    formats: ['repro-kit', 'medium', 'linkedin'],
    measurements: [
      {
        label: 'Strict stale flag (signature + delete)',
        value: '19/20',
        source: 'episodes/context-layer/evidence/loom-code-rerun/WRITEUP.md',
      },
      {
        label: 'Rename followed / body flag / control false flag',
        value: '9/10, 10/10, 0/20',
        source: 'episodes/context-layer/evidence/loom-code-rerun/WRITEUP.md',
      },
      {
        label: 'Where-is retrieval, Set A file@5, loom hybrid',
        value: '27/30; code.ask citations file@5 26/30',
        source: 'episodes/context-layer/evidence/loom-code-rerun/WRITEUP.md',
      },
    ],
    reproUrl: kit('episodes/context-layer/backends/loom'),
    reproPath: 'episodes/context-layer/backends/loom',
    reproduceNote:
      'Loom runs only inside the bubblewrap sandbox in backends/loom. Check committed results with tools/verify_loom_numbers.py. The recorded run used Loom’s bundled bge-small embedder, not the series Qwen3-Embedding-0.6B pin.',
    links: [
      {
        format: 'medium',
        label: 'Medium: When the code changes, does the memory notice?',
        url: 'https://blog.graphers.io/when-the-code-changes-does-the-memory-notice-6c41b95d3209',
      },
      {
        format: 'linkedin',
        label: 'LinkedIn companion post (Context Engine Ep2 Loom)',
        url: 'https://www.linkedin.com/feed/update/urn:li:activity:7541754734635053056/',
      },
    ],
    sources: [
      'episodes/context-layer/README.md',
      'episodes/context-layer/backends/loom/README.md',
      'episodes/context-layer/backends/loom/pins.env',
      'episodes/context-layer/evidence/loom-code-rerun/WRITEUP.md',
      'episodes/context-layer/evidence/loom-code-rerun/results.md',
    ],
  },
  {
    id: 'redis-semantic-cache',
    title: 'Redis 8 OSS semantic cache: hits, false hits, and skipped model calls',
    takeaway:
      'On 240 reworded probes, Redis FT.SEARCH + HNSW at cosine 0.80 had a 22.5% hit rate and 6.5% false hits. The nearest cached entry had the correct intent for only 150 of 240 positive probes, so no threshold can pass about 62%. A hit skips the model call; lookup latency itself is dominated by the embedder.',
    topics: ['Context Engine', 'Local Inference'],
    series: 'context-engine',
    seriesLabel: 'Context Engine',
    formats: ['repro-kit'],
    measurements: [
      {
        label: 'ft.search-hnsw at 0.80',
        value: 'hit rate 22.5% (54/240), false hits 6.5% (17/260)',
        source: 'episodes/context-layer/evidence/redis-cache/README.md',
      },
      {
        label: 'Nearest cached intent correct',
        value: '150 of 240 (ft.search-hnsw), 151 of 240 (vector-set-beta)',
        source: 'episodes/context-layer/evidence/redis-cache/README.md',
      },
      {
        label: 'Recorded warm-answer model call',
        value: 'mean 17.9 s, capped at 200 tokens',
        source: 'episodes/context-layer/evidence/redis-cache/README.md',
      },
    ],
    reproUrl: kit('episodes/context-layer/evidence/redis-cache'),
    reproPath: 'episodes/context-layer/evidence/redis-cache',
    reproduceNote:
      'From episodes/context-layer: ./tools/repro_redis_cache.sh. The replay uses recorded warm answers, so no language model is called. The workload is synthetic; there is no real-traffic hit rate.',
    links: [],
    sources: ['episodes/context-layer/evidence/redis-cache/README.md'],
  },
];
