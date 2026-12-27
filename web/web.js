/* The web version, for an iPhone without a computer or an Apple signature. A browser may not read another site's feeds,
   so a job on GitHub (tools/build-web.mjs) puts copies of them beside the page several times an hour. This hands them to native.js. */
{
  const file = (name, how) => fetch(name, { cache: 'no-cache' }).then(r => { if (!r.ok) throw Error('HTTP ' + r.status); return r[how]() });
  let map = null, at = 0, pics = null; const photos = new Map();
  const index = () => { if (!map || Date.now() - at > 6e4) { at = Date.now(); map = file('feeds/index.json', 'json'); map.catch(() => { map = null }) } return map };
  const answer = (id, p) => p.then(x => NP_LIVE.got(id, true, x), e => NP_LIVE.got(id, false, e.message));
  const iphone = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  window.NP_WEB = {
    /* Prices come straight from their sources, which allow it. */
    get: (id, url) => answer(id, /^https:\/\/(api\.gold-api\.com|raw\.githubusercontent\.com|cdn\.jsdelivr\.net)\//.test(url) ? fetch(url).then(r => { if (!r.ok) throw Error('HTTP ' + r.status); return r.text() }) : index().then(m => { if (!m[url]) throw Error('this feed did not answer'); return file(m[url], 'text') })),
    head: (id, url) => answer(id, (pics ??= file('feeds/pictures.json', 'json')).then(m => { if (!m[url]) throw Error('no picture'); return `<meta property="og:image" content="${m[url].replace(/&/g, '&amp;').replace(/"/g, '&quot;')}">` })),
    /* A story as a photo. On an iPhone the share sheet holds "Save Image"; it opens only soon after a tap, so when the picture took too long the page offers a button (answer "ready"). Elsewhere it is a download. */
    savePhoto: (id, base64, name) => { const f = new File([Uint8Array.from(atob(base64), c => c.charCodeAt(0))], name + '.jpg', { type: 'image/jpeg' }); photos.set(name, f); answer(id, NP_WEB.share(name)) },
    share: async name => {
      const f = photos.get(name);
      if (navigator.canShare?.({ files: [f] })) try { await navigator.share({ files: [f] }); return 'done' } catch (e) { return e.name === 'AbortError' ? 'done' : 'ready' }
      const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(f), download: f.name }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 6e4); return 'down';
    },
    /* True in an iPhone's browser, false once the page is opened from the Home Screen. */
    browser: () => iphone && !navigator.standalone && !matchMedia('(display-mode: standalone)').matches
  };
  /* A new version of the page takes the place of an open one, as soon as nothing is being read aloud. */
  const newer = async () => {
    const mine = document.querySelector('meta[name=np-build]')?.content, { id } = await file('build.json', 'json'), tried = JSON.parse(sessionStorage.getItem('np-tried') || '[]');
    if (!mine || id === mine || document.getElementById('radio')?.classList.contains('live') || (tried[0] === id && Date.now() - tried[1] < 3e5)) return;
    sessionStorage.setItem('np-tried', JSON.stringify([id, Date.now()]));
    await Promise.all(['./', ...[...document.scripts].map(s => s.src).filter(Boolean)].map(u => fetch(u, { cache: 'reload' }))); console.log('NP_NEWER ' + id); location.reload();
  };
  const look = () => { if (!document.hidden) newer().catch(() => { }) };
  document.addEventListener('visibilitychange', look); addEventListener('load', () => setTimeout(look, 4000)); setInterval(look, 6e5);
  if ('serviceWorker' in navigator) {
    const ready = navigator.serviceWorker.register('sw.js').then(() => navigator.serviceWorker.ready); ready.catch(() => { });
    /* Notifications. An iPhone allows them (iOS 16.4 or later) once the page is on the Home Screen, and asks only after a tap. */
    if ('PushManager' in window && 'Notification' in window) {
      const raw = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0)), text = a => btoa(String.fromCharCode(...a)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''), KEPT = 'np-phone', box = () => caches.open('narrapaper-alerts');
      /* The phone's address, encrypted so that only the watch on the news (tools/watch.mjs) can read it. */
      const seal = async (p, s, mode, lang) => {
        const j = s.toJSON(), P = { name: 'ECDH', namedCurve: 'P-256' }, me = await crypto.subtle.generateKey(P, false, ['deriveBits']), mine = new Uint8Array(await crypto.subtle.exportKey('raw', me.publicKey)), iv = crypto.getRandomValues(new Uint8Array(12));
        const z = await crypto.subtle.deriveBits({ name: 'ECDH', public: await crypto.subtle.importKey('raw', raw(p.phones), P, false, []) }, me.privateKey, 256);
        const k = await crypto.subtle.deriveKey({ name: 'HKDF', hash: 'SHA-256', salt: mine, info: new TextEncoder().encode('NarraPaper phone') }, await crypto.subtle.importKey('raw', z, 'HKDF', false, ['deriveKey']), { name: 'AES-GCM', length: 256 }, false, ['encrypt']);
        const c = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, k, new TextEncoder().encode(JSON.stringify({ endpoint: j.endpoint, auth: j.keys.auth, p256dh: j.keys.p256dh, mode, lang }))));
        return 'NP1.' + text(new Uint8Array([...mine, ...iv, ...c]));
      };
      /* The site's own address keeps it (site/_worker.js), under a name that only this phone can work out. */
      const keep = async (method, endpoint, code) => {
        const id = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(endpoint)))].map(b => b.toString(16).padStart(2, '0')).join('');
        const r = await fetch('phones', { method, headers: { 'content-type': 'application/json' }, body: JSON.stringify({ id, code }) }); if (!r.ok) throw Error('HTTP ' + r.status);
      };
      /* A copy of the site that can keep nothing sends it as an issue in the repository instead. */
      const letter = (p, code, lang) => {
        const ar = lang === 'ar';
        return `https://github.com/${p.repo}/issues/new?` + new URLSearchParams({ title: ar ? 'تفعيل إشعارات NarraPaper' : 'Turn on NarraPaper notifications', body: (ar ? 'أرسل هذه الصفحة كما هي (الزر الأخضر)، ثم ارجع إلى التطبيق. الرمز مشفّر.' : 'Send this page as it is (the green button), then go back to the app. The code is encrypted.') + '\n\n' + code }).toString().replace(/\+/g, '%20');
      };
      /* Whether the watch knows this very address, choice and language. The site's box may have lost it, so it is sent again after a week. */
      const matches = (s, mode, lang) => { const k = JSON.parse(localStorage.getItem(KEPT) || 'null'); return !!k && s?.endpoint === k[0] && k[1] === mode && k[2] === lang && !(k[4] && Date.now() - k[3] > 7 * 864e5) };
      const join = async (mode, lang) => {
        const r = await ready, had = await r.pushManager.getSubscription();
        if (mode === 'off') { if (had) await file('push.json', 'json').then(p => p.join && keep('DELETE', had.endpoint)).catch(() => { }); await had?.unsubscribe(); localStorage.removeItem(KEPT); await (await box()).delete('joined'); return 'off' }
        const p = await file('push.json', 'json'), key = raw(p.push), hk = had?.options?.applicationServerKey, same = hk && String(new Uint8Array(hk)) === String(key);
        if (had && !same) await had.unsubscribe();
        const s = same ? had : await r.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: key });
        if (matches(s, mode, lang) && await (await box()).match('joined')) return 'on';
        await (await box()).delete('joined');
        const code = await seal(p, s, mode, lang); if (p.join) { await keep('POST', s.endpoint, code); await (await box()).put('joined', new Response('1')) }
        localStorage.setItem(KEPT, JSON.stringify([s.endpoint, mode, lang, Date.now(), !!p.join])); return p.join ? 'new' : letter(p, code, lang);
      };
      NP_WEB.alerts = (id, mode, lang) => {
        const may = mode === 'off' ? Promise.resolve('granted') : Notification.requestPermission();
        answer(id, may.then(x => x === 'granted' ? join(mode, lang).catch(e => { console.log('NP_PUSH ' + e.message); return 'fail ' + e.message }) : 'denied'));
      };
      /* Whether a phone that asked for notifications gets them: the site has kept its address, or the first notification has arrived. */
      NP_WEB.joined = async (mode, lang) => matches(await (await ready).pushManager.getSubscription(), mode, lang) && !!await (await box()).match('joined');
    }
    /* A tap on a notification: its story was kept by sw.js. */
    const show = async id => { const a = await caches.open('narrapaper-alerts').then(b => b.match('alert-' + id)).then(r => r?.json()); if (a) window.NP_OPEN?.(a) };
    /* An iPhone often drops the message to a sleeping page, and the address of a new one. So sw.js also writes the tap down, and whoever comes first takes it. */
    const tapped = async () => { const b = await caches.open('narrapaper-alerts'), x = await b.match('open').then(r => r?.json()); if (x && await b.delete('open') && Date.now() - x.at < 6e5) show(x.id) };
    navigator.serviceWorker.addEventListener('message', e => { if (e.data?.alert) tapped() });
    document.addEventListener('visibilitychange', () => { if (!document.hidden) tapped() }); addEventListener('focus', tapped);
    addEventListener('load', async () => { const id = location.hash.match(/^#alert=(\w+)$/)?.[1]; if (id) { history.replaceState(null, '', location.pathname); await (await caches.open('narrapaper-alerts')).delete('open'); show(id) } else tapped() });
  }
}
