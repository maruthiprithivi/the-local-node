/**
 * Context Engine series hub. Live URLs come only from the published-content inventory
 * or this repository. Upcoming slots have no invented links.
 */

export type SeriesPiece = {
  format: 'youtube' | 'linkedin' | 'x' | 'reddit' | 'medium' | 'repro-kit';
  label: string;
  url: string;
};

export type SeriesEpisode = {
  id: string;
  kicker: string;
  title: string;
  status: 'live' | 'kit' | 'upcoming';
  summary: string;
  measurements: { label: string; value: string; source: string }[];
  pieces: SeriesPiece[];
  learningId?: string;
};

export const contextEngineSeries = {
  id: 'context-engine',
  title: 'Context Engine',
  dek: 'One harness, the same join / move / leave workload, and a read-back after every change. Each backend is scored on whether memory still tells the truth after people, agents, MCP servers, and skills change.',
  kitUrl: 'https://github.com/maruthiprithivi/the-local-node/tree/main/episodes/context-layer',
  episodes: [
    {
      id: 'ep1-pgvector',
      kicker: 'Episode 1',
      title: 'pgvector as agent memory',
      status: 'live',
      summary:
        'The first live episode runs the synthetic join, move, leave workload against pgvector and scores four trap axes after every read-back. The delete can succeed and still leave the wrong answer if nothing reads memory back.',
      measurements: [
        {
          label: 'Read-backs after delete',
          value: '115/115 pass, 0 leaked facts',
          source: 'episodes/context-layer/evidence/pgvector/README.md',
        },
        {
          label: 'meaning_flip',
          value: '0/20 for every kind',
          source: 'episodes/context-layer/evidence/pgvector/README.md',
        },
      ],
      pieces: [
        {
          format: 'youtube',
          label: 'Walkthrough (4m33s)',
          url: 'https://youtu.be/f6hS27Waxr4',
        },
        {
          format: 'youtube',
          label: 'Short',
          url: 'https://youtube.com/shorts/1fY39VL_9Pg',
        },
        {
          format: 'youtube',
          label: 'Short 001: The delete worked',
          url: 'https://www.youtube.com/shorts/PRUpwEa03rA',
        },
        {
          format: 'linkedin',
          label: 'LinkedIn video post',
          url: 'https://www.linkedin.com/feed/update/urn:li:activity:7541849755337998336/',
        },
        {
          format: 'x',
          label: 'X post',
          url: 'https://x.com/maruthiprithivi/status/2136093419109830806',
        },
        {
          format: 'reddit',
          label: 'r/LocalLLM',
          url: 'https://old.reddit.com/r/LocalLLM/comments/1ysf9tf/i_tested_pgvector_as_agent_memory_on_a_synthetic/',
        },
        {
          format: 'repro-kit',
          label: 'pgvector repro kit',
          url: 'https://github.com/maruthiprithivi/the-local-node/tree/main/episodes/context-layer',
        },
      ],
      learningId: 'context-engine-ep1-pgvector',
    },
    {
      id: 'ep2-loom',
      kicker: 'Episode 2',
      title: 'Loom: when the code changes, does the memory notice?',
      status: 'live',
      summary:
        'The second episode asks whether a code index flags stale memory after a rename, signature change, delete, or body edit. The recorded 11 Dec 2026 rerun measured link states only.',
      measurements: [
        {
          label: 'Strict stale flag',
          value: '19/20',
          source: 'episodes/context-layer/evidence/loom-code-rerun/WRITEUP.md',
        },
        {
          label: 'Control false flag',
          value: '0/20',
          source: 'episodes/context-layer/evidence/loom-code-rerun/WRITEUP.md',
        },
      ],
      pieces: [
        {
          format: 'medium',
          label: 'Medium write-up',
          url: 'https://blog.graphers.io/when-the-code-changes-does-the-memory-notice-6c41b95d3209',
        },
        {
          format: 'linkedin',
          label: 'LinkedIn companion post',
          url: 'https://www.linkedin.com/feed/update/urn:li:activity:7541754734635053056/',
        },
        {
          format: 'repro-kit',
          label: 'Loom backend kit',
          url: 'https://github.com/maruthiprithivi/the-local-node/tree/main/episodes/context-layer/backends/loom',
        },
      ],
      learningId: 'context-engine-ep2-loom',
    },
    {
      id: 'block-3-redis',
      kicker: 'Block 3 kit',
      title: 'Redis 8 OSS semantic cache',
      status: 'kit',
      summary:
        'The Redis kit is in the same context-layer harness folder. It measures how many reworded questions skip the local model, and how often the cache returns the wrong intent. No live episode URLs are published for this block.',
      measurements: [
        {
          label: 'ft.search-hnsw at 0.80',
          value: 'hit rate 22.5% (54/240), false hits 6.5% (17/260)',
          source: 'episodes/context-layer/evidence/redis-cache/README.md',
        },
      ],
      pieces: [
        {
          format: 'repro-kit',
          label: 'Redis cache repro kit',
          url: 'https://github.com/maruthiprithivi/the-local-node/tree/main/episodes/context-layer/evidence/redis-cache',
        },
      ],
      learningId: 'redis-semantic-cache',
    },
    {
      id: 'upcoming-relate',
      kicker: 'Upcoming',
      title: 'Relate (Neo4j) episode',
      status: 'upcoming',
      summary:
        'The relate adapter and scripts are already in episodes/context-layer so the workload can be run. The Relate results, crash durability check, and media ship with their own episode. No live URL is listed here.',
      measurements: [],
      pieces: [],
    },
    {
      id: 'upcoming-neo4j',
      kicker: 'Upcoming',
      title: 'Neo4j Community self-install comparison',
      status: 'upcoming',
      summary:
        'A Neo4j Community self-install path is documented in the context-layer kit. No neo4j results ship in this kit yet, and no live URL is listed here.',
      measurements: [],
      pieces: [],
    },
  ] satisfies SeriesEpisode[],
};
