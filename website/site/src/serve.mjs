// node site/src/serve.mjs [port]    serves the kit so that captions load and video can be scrubbed. Opening the files from disk works too, without captions.
import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'), port = +process.argv[2] || 4321;
const T = { html: 'text/html', css: 'text/css', js: 'text/javascript', svg: 'image/svg+xml', png: 'image/png', jpg: 'image/jpeg', mp4: 'video/mp4', webm: 'video/webm', vtt: 'text/vtt', woff2: 'font/woff2', json: 'application/json', gif: 'image/gif', webp: 'image/webp', ico: 'image/x-icon', webmanifest: 'application/manifest+json', txt: 'text/plain' };
http.createServer((q, r) => {
  let u = decodeURIComponent(new URL(q.url, 'http://x').pathname); if (u === '/') { r.writeHead(302, { location: '/site/index.html' }); return r.end(); } if (u.endsWith('/')) u += 'index.html';
  let f = path.join(root, path.normalize(u)), code = 200; if (!f.startsWith(root + path.sep) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { f = path.join(root, 'site/404.html'); code = 404; }
  const n = fs.statSync(f).size, h = { 'content-type': (T[path.extname(f).slice(1)] || 'application/octet-stream') + (/\.(html|css|js|vtt|json|svg)$/.test(f) ? '; charset=utf-8' : ''), 'accept-ranges': 'bytes' }, m = /bytes=(\d*)-(\d*)/.exec(q.headers.range || '');
  if (m && code === 200) { const a = m[1] ? +m[1] : Math.max(0, n - +m[2]), b = m[1] && m[2] ? Math.min(+m[2], n - 1) : n - 1; if (a > b) { r.writeHead(416, { 'content-range': `bytes */${n}` }); return r.end(); } r.writeHead(206, { ...h, 'content-range': `bytes ${a}-${b}/${n}`, 'content-length': b - a + 1 }); return fs.createReadStream(f, { start: a, end: b }).pipe(r); }
  r.writeHead(code, { ...h, 'content-length': n }); fs.createReadStream(f).pipe(r);
}).listen(port, '127.0.0.1', () => console.log(`http://localhost:${port}`));
