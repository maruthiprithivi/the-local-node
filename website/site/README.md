# Site

thelocalnode.dev as one place for everything that is published: 32 pages, plain HTML, CSS and JavaScript. No packages.

```
node site/src/serve.mjs      # http://localhost:4321
node site/src/build.mjs      # rebuild after a change in src/
node site/src/pull.mjs       # what is new on YouTube, Medium, Reddit, GitHub and your own feed
node build/covers.mjs        # draw the pictures and link cards again (needs Playwright)
```

| file | what it does |
|---|---|
| `src/works.json` | sixteen subjects with every format, eighteen videos, twelve days. The hub and the search come from here |
| `src/feed.json` | what `pull.mjs` found that has no subject yet. Written by the script |
| `src/places.json` | the addresses `pull.mjs` asks |
| `src/course.json` | the 22 steps for the study space, and the glossary |
| `src/parts.mjs` | one function for each part: header, footer, rows, player, form |
| `src/pages/*.mjs` | one file for each page |
| `src/elsewhere.json`, `src/add.mjs` | posts that stand inside an article, and the script that adds one |
| `plays.js` | the pictures you can press |
| `hub.js` | the line, the wall, the twelve days, the frames of a video |
| `../design-system/components/bundle.css` | the style of every part, shared with the design system |
| `site.css` | page layouts only |
| `charts.js` | the three kinds of chart |
| `site.webmanifest`, `favicon.*`, `icon-*.png`, `apple-touch-icon.png` | icons |
| `site.js` | search, menu, light and dark, form, player, quiz, progress |
| `line.js` | the line and its fifteen drawings |
| `search.js` | written by the build |
| `media/` | the site cut of two videos, with captions and pictures |
| `media/covers/`, `media/frames/`, `media/og/` | still pictures, real frames of the course videos, link cards |
| `media/feed/` | pictures `pull.mjs` copied from the platforms |
| `media/elsewhere/` | pictures of the sample posts |
| `og-*.png` | link cards of the pages without a subject |

The rules are in `../design-system/guide/6-web.md`.

## Before it goes live

- **Read the sixteen subjects.** Titles, dates, links and numbers were read from your live site, feed and articles on 25 December 2026. The questions and one line sentences on the tiles are new words: check that each one is true to the test.
- **Run `node site/src/pull.mjs --dry`, then without `--dry`,** on your own computer. It was tested with stand-in answers, not against the real platforms.
- **Sample text** is left on three pages that show a layout: `lesson.html`, `docs.html`, `blog.html`. Two steps of the course lead to them (Measure TTFT and ITL, Serve one model three ways); the other twenty lead to your live lessons.
- **Privacy** and **About** make promises (no accounts, no tracking, nothing loaded from other platforms). Read both before you publish them.
- **About** is a draft. Check every promise in it: no accounts, no ads, no tracking, corrections shown.
- **Course videos** play on your live lesson pages. To play them here, put the files on your host and add the player to the day.
- **The email form** shows every state but sends nothing. Connect `send()` in `site.js`.
