/* Keeps the last copy of the page, so that it opens without a connection. The network always goes first. */
const KEEP = 'narrapaper';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin || e.request.headers.has('range') || e.request.url.includes('.mp3')) return;
  e.respondWith((async () => {
    const box = await caches.open(KEEP);
    try { const r = await fetch(e.request); if (r.ok) await box.put(e.request, r.clone()); return r }
    catch (x) { const r = await box.match(e.request, { ignoreSearch: true }); if (r) return r; throw x }
  })());
});
