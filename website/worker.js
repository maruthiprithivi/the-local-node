// Legacy addresses. Workers Static Assets does not apply _redirects once this script runs,
// so every old path lives here and wrangler deploy cannot drop it.
const REDIRECTS = {
  '/library': '/explore',
  '/library/': '/explore',
  '/learnings': '/explore',
  '/learnings/': '/explore',
  '/series/context-engine': '/explore?t=memory',
  '/series/context-engine/': '/explore?t=memory',
  '/channels': '/#get-the-next-one',
  '/channels/': '/#get-the-next-one',
  '/videos/': '/videos',
  '/about/': '/about',
  '/privacy/': '/privacy',
  '/ai-field-engineer': '/learning-path',
  '/ai-field-engineer/': '/learning-path',
  '/course': '/learning-path',
  '/course/': '/learning-path',
  '/course.html': '/learning-path',
  '/benchmarks': '/explore',
  '/benchmarks/': '/explore',
};

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const dest = REDIRECTS[url.pathname];
    if (dest) return Response.redirect(new URL(dest, url), 301);
    return env.ASSETS.fetch(request);
  },
};
