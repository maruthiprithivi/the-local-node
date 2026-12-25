# thelocalnode website

This directory publishes [thelocalnode.dev](https://thelocalnode.dev). The public pages come from the finished design in `site/` and `design-system/`. The 12-day course stays under `/ai-field-engineer/`.

## Run locally

Node 20 or newer. From `website/`:

```sh
npm ci
npm run build
npm run check
node site/src/serve.mjs
```

`npm run build` writes the public files to `website/dist/`. Cloudflare serves that folder. `npm run check` must print `Everything is on the scale.`

## Layout

```text
website/
├── ai-field-engineer/   Astro course, lesson content, search
├── design-system/       tokens, bundle, fonts, logos
├── site/                pages, pictures, generator
├── site/src/            works.json, pull.mjs, page sources
├── build/               scale check and browser tests
├── src/data/            verified benchmark rows
├── scripts/             course build plus public copy
└── wrangler.jsonc       Cloudflare Worker the-local-node
```

Public routes are `/`, `/explore.html`, `/videos.html`, `/notes.html`, `/course.html`, subject pages, `/about.html`, `/privacy.html`, `/rss.xml`, and the course lessons. Old addresses redirect in `worker.js`, including `/benchmarks/` to `/explore`.

## Add new posts

Look first, change nothing:

```sh
node site/src/pull.mjs --dry
```

Bring in YouTube, Medium, Reddit, GitHub, and the site feed:

```sh
node site/src/pull.mjs && SITE_URL=https://thelocalnode.dev npm run build && npm run check
```

Add one LinkedIn, X, or other link to a subject:

```sh
node site/src/pull.mjs 'https://…' --subject kv-cache --title "…" && SITE_URL=https://thelocalnode.dev npm run build && npm run check
```

GitHub Actions also runs that pull on a schedule and from **Sync content**. See `.github/workflows/sync-content.yml`.

## Publish

`npm run deploy` builds and publishes with Wrangler. Keep credentials in the environment. Do not commit `dist/` or secrets.
