# The Local Node website

This directory contains the publishing app for [thelocalnode.dev](https://thelocalnode.dev). Learning materials stay in [`../tracks/`](../tracks/); this app turns them into guided pages. The public site uses The Local Node Brand Kit v2.1.

## Run locally

Install Node.js 24 or later, then run these commands from `website/`:

```sh
npm ci
npm run dev
```

`npm run dev` builds the static site and serves it with Wrangler. `npm run build` writes the publishable files to `website/dist/`. The first build also installs the dependencies of `ai-field-engineer/`. To refresh video poster images, install ffmpeg and run `npm run posters`.

## Layout

```text
website/
├── ai-field-engineer/   Astro pages, lesson content, and search indexing
├── brand/               Brand Kit v2.1 tokens, fonts, logos, and drawings
├── site/                Brand Kit page CSS and JS
├── src/data/            verified catalogs for learnings, library, and benchmarks
├── scripts/             multi-track build, hub pages, and poster tools
├── package.json         build, local server, and deploy commands
└── wrangler.jsonc       Cloudflare domain and static asset settings
```

Hub routes are `/`, `/learnings/`, `/library/`, `/benchmarks/`, `/series/context-engine/`, `/videos/`, `/channels/`, `/about/`, `/privacy/`, and `/rss.xml`. The AI Field Engineer course stays available at `/ai-field-engineer/` as an archived path and is omitted from primary navigation.

## Publish

`npm run deploy` builds and publishes the site to Cloudflare from an authenticated Wrangler session. Keep service credentials in your own environment or secret manager. Do not commit them or generated `dist/` files.
