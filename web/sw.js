/* Keeps the last copy of the page, so that it opens without a connection. The network always goes first.
   Also shows breaking news as a notification, on the lock screen too, when the page itself is closed. */
const KEEP = 'narrapaper', TOLD = 'narrapaper-alerts', PICS = 'narrapaper-pics';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin || e.request.headers.has('range') || e.request.url.includes('.mp3')) return;
  // A small picture never changes, so one that is here is not asked for again. The last three hundred stay.
  if (/\/pics\/.+\.webp$/.test(e.request.url)) return e.respondWith((async () => {
    const box = await caches.open(PICS), had = await box.match(e.request); if (had) return had;
    const r = await fetch(e.request); if (r.ok) { await box.put(e.request, r.clone()); const all = await box.keys(); for (const k of all.slice(0, Math.max(0, all.length - 300))) await box.delete(k) } return r;
  })());
  e.respondWith((async () => {
    const box = await caches.open(KEEP);
    try { const r = await fetch(e.request); if (r.ok) await box.put(e.request, r.clone()); return r }
    catch (x) { const r = await box.match(e.request, { ignoreSearch: true }); if (r) return r; throw x }
  })());
});

function ago(time, ar) {
  const m = Math.max(0, Math.round((Date.now() - time) / 6e4)), h = Math.round(m / 60);
  if (!ar) return m < 2 ? 'just now' : m < 60 ? `${m} minutes ago` : h === 1 ? 'an hour ago' : `${h} hours ago`;
  return m < 2 ? 'الآن' : m < 60 ? (m === 2 ? 'قبل دقيقتين' : `قبل ${m} ${m < 11 ? 'دقائق' : 'دقيقة'}`) : h === 1 ? 'قبل ساعة' : h === 2 ? 'قبل ساعتين' : `قبل ${h} ${h < 11 ? 'ساعات' : 'ساعة'}`;
}
/* A browser takes the permission away when a push shows nothing, so whatever can't be read brings the last real alert again, silently. */
self.addEventListener('push', e => e.waitUntil((async () => {
  const box = await caches.open(TOLD); let a = null;
  try { a = e.data.json(); await box.put('joined', new Response('1')); if (a.welcome) return self.registration.showNotification('NarraPaper', { body: a.lang === 'ar' ? 'إشعارات الأخبار العاجلة تعمل على هذا الهاتف.' : 'Breaking news notifications work on this phone.', tag: 'welcome', icon: 'icon-192.png', lang: a.lang, dir: a.lang === 'ar' ? 'rtl' : 'ltr' }); if (a.update) return self.registration.showNotification(a.title, { body: a.h, tag: a.id || 'update', icon: 'icon-192.png', lang: a.lang, dir: a.lang === 'ar' ? 'rtl' : 'ltr' }); if (Date.now() - a.time > 12 * 36e5) throw Error('too old'); await box.put('alert-' + a.id, new Response(JSON.stringify(a))); await box.put('last', new Response(JSON.stringify(a))) } catch (x) { console.log('NP_PUSH ' + x.message) }
  const old = !a?.h || Date.now() - a.time > 12 * 36e5; if (old) a = await box.match('last').then(r => r?.json());
  if (!a) return self.registration.showNotification('NarraPaper', { tag: 'none', silent: true, icon: 'icon-192.png' });
  const ar = a.lang === 'ar';
  await self.registration.showNotification(a.title || (ar ? 'خبر عاجل' : 'Breaking news'), { body: `${a.h}\n${ago(a.time, ar)}`, tag: a.id, silent: old, timestamp: a.time, icon: 'icon-192.png', lang: a.lang, dir: ar ? 'rtl' : 'ltr', data: { id: a.id } });
})()));
self.addEventListener('notificationclick', e => { e.notification.close(); const id = e.notification.data?.id; e.waitUntil((async () => {
  if (!id) { const w = (await clients.matchAll({ type: 'window', includeUncontrolled: true }))[0]; return w ? w.focus() : clients.openWindow('./') }
  const open = (await clients.matchAll({ type: 'window', includeUncontrolled: true }))[0];
  if (open) { open.postMessage({ alert: id }); return open.focus() }
  return clients.openWindow('./#alert=' + id);
})()) });
