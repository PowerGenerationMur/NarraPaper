/* The web version, for an iPhone without a computer or an Apple signature. A browser may not read another site's feeds,
   so a job on GitHub (tools/build-web.mjs) puts copies of them beside the page several times an hour. This hands them to native.js. */
{
  const file = (name, how) => fetch(name, { cache: 'no-cache' }).then(r => { if (!r.ok) throw Error('HTTP ' + r.status); return r[how]() });
  let map = null, at = 0, pics = null;
  const index = () => { if (!map || Date.now() - at > 6e4) { at = Date.now(); map = file('feeds/index.json', 'json'); map.catch(() => { map = null }) } return map };
  const answer = (id, p) => p.then(x => NP_LIVE.got(id, true, x), e => NP_LIVE.got(id, false, e.message));
  const iphone = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  window.NP_WEB = {
    get: (id, url) => answer(id, index().then(m => { if (!m[url]) throw Error('this feed did not answer'); return file(m[url], 'text') })),
    head: (id, url) => answer(id, (pics ??= file('feeds/pictures.json', 'json')).then(m => { if (!m[url]) throw Error('no picture'); return `<meta property="og:image" content="${m[url].replace(/&/g, '&amp;').replace(/"/g, '&quot;')}">` })),
    /* True in an iPhone's browser, false once the page is opened from the Home Screen. */
    browser: () => iphone && !navigator.standalone && !matchMedia('(display-mode: standalone)').matches
  };
  if ('serviceWorker' in navigator) {
    const ready = navigator.serviceWorker.register('sw.js').then(() => navigator.serviceWorker.ready); ready.catch(() => { });
    /* Notifications. An iPhone allows them (iOS 16.4 or later) once the page is on the Home Screen, and asks only after a tap. */
    if ('PushManager' in window && 'Notification' in window) {
      const raw = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0)), KEPT = 'np-push';
      const tell = (how, service, body) => fetch(service + '/v1/webpush', { method: how, body: JSON.stringify(body) }).then(r => { if (!r.ok) throw Error('push HTTP ' + r.status) });
      const join = async (mode, lang) => {
        const r = await ready, had = await r.pushManager.getSubscription(), p = await file('push.json', 'json'), key = raw(p.key), hk = had?.options.applicationServerKey, same = hk && String(new Uint8Array(hk)) === String(key);
        const of = s => { const j = s.toJSON(); return { endpoint: j.endpoint, auth: j.keys.auth, p256dh: j.keys.p256dh } };
        if (had && (mode === 'off' || !same)) { await tell('DELETE', p.service, of(had)).catch(() => { }); await had.unsubscribe() }
        if (mode === 'off') { localStorage.removeItem(KEPT); return 'off' }
        const s = same ? had : await r.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: key });
        await tell('POST', p.service, { ...of(s), topics: [`${p.topics}-${lang}-${mode}`] });
        localStorage.setItem(KEPT, JSON.stringify([mode, lang])); console.log(`NP_PUSH on for ${lang} ${mode}`); return 'on';
      };
      NP_WEB.alerts = (id, mode, lang) => {
        const may = mode === 'off' ? Promise.resolve('granted') : Notification.requestPermission();
        answer(id, may.then(x => x === 'granted' ? join(mode, lang).catch(e => { console.log('NP_PUSH ' + e.message); return 'fail' }) : 'denied'));
      };
      /* The push service forgets a phone after sixty days, so every opening signs it up again. */
      const kept = JSON.parse(localStorage.getItem(KEPT) || 'null'); if (kept && Notification.permission === 'granted') join(...kept).catch(e => console.log('NP_PUSH ' + e.message));
    }
    /* A tap on a notification: its story was kept by sw.js. */
    const show = async id => { const a = await caches.open('narrapaper-alerts').then(b => b.match('alert-' + id)).then(r => r?.json()); if (a) window.NP_OPEN?.(a) };
    navigator.serviceWorker.addEventListener('message', e => { if (e.data?.alert) show(e.data.alert) });
    addEventListener('load', () => { const id = location.hash.match(/^#alert=(\w+)$/)?.[1]; if (id) { history.replaceState(null, '', location.pathname); show(id) } });
  }
}
