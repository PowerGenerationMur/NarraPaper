/* The web version, for an iPhone without a computer or an Apple signature. A browser may not read another site's feeds,
   so a job on GitHub (tools/build-web.mjs) puts copies of them beside the page several times an hour. This hands them to native.js. */
{
  const file = (name, how) => fetch(name, { cache: 'no-cache' }).then(r => { if (!r.ok) throw Error('HTTP ' + r.status); return r[how]() });
  let map = null, at = 0, pics = null;
  const index = () => { if (!map || Date.now() - at > 6e4) { at = Date.now(); map = file('feeds/index.json', 'json'); map.catch(() => { map = null }) } return map };
  /* The agency that agreed is read as it is this minute, where the site can fetch it (site/_worker.js). */
  const live = async url => { const l = /^https:\/\/shafaq\.com\/rss\/(ar|en)$/.exec(url); if (!l) throw 0; const x = await file('live/' + l[1], 'text'); if (!/<item/.test(x)) throw 0; return x };
  const answer = (id, p) => p.then(x => NP_LIVE.got(id, true, x), e => NP_LIVE.got(id, false, e.message));
  const iphone = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  window.NP_WEB = {
    /* Prices come straight from their sources, which allow it. */
    get: (id, url) => answer(id, /^https:\/\/(api\.gold-api\.com|raw\.githubusercontent\.com|cdn\.jsdelivr\.net)\//.test(url) ? fetch(url).then(r => { if (!r.ok) throw Error('HTTP ' + r.status); return r.text() }) : live(url).catch(() => index().then(m => { if (!m[url]) throw Error('this feed did not answer'); return file(m[url], 'text') }))),
    head: (id, url) => answer(id, (pics ??= file('feeds/pictures.json', 'json')).then(m => { if (!m[url]) throw Error('no picture'); return `<meta property="og:image" content="${m[url].replace(/&/g, '&amp;').replace(/"/g, '&quot;')}">` })),
    /* True in an iPhone's browser, false once the page is opened from the Home Screen. */
    browser: () => iphone && !navigator.standalone && !matchMedia('(display-mode: standalone)').matches
  };
  /* An outlet's own page opens inside the app, under a wooden bar like the Android app's (MainActivity.read). Outlets that refuse this open in a page of their own. */
  let frames = []; const learn = () => file('feeds/frames.json', 'json').then(x => { frames = x }, () => { }); learn(); setInterval(learn, 36e5);
  let site = null, leaving = false; const shut = () => { site?.remove(); site = null; document.getElementById('radio')?.removeAttribute('inert') };
  /* Whatever the reader opened in there, one tap on the bar comes back to the news. */
  const leave = () => { shut(); if (history.state?.site) { leaving = true; history.back() } };
  const read = url => {
    shut(); const ar = document.documentElement.lang === 'ar'; site = document.createElement('div'); site.id = 'site'; site.setAttribute('role', 'dialog'); site.setAttribute('aria-label', url.host);
    site.style.cssText = 'position:fixed;inset:0;z-index:99999;display:flex;flex-direction:column;background:#2c1408';
    const bar = document.createElement('div'), back = document.createElement('button'), where = document.createElement('span'), page = document.createElement('iframe');
    bar.dir = 'ltr'; bar.style.cssText = 'display:flex;align-items:center;justify-content:space-between;gap:12px;padding:env(safe-area-inset-top) max(16px,env(safe-area-inset-right)) 0 max(8px,env(safe-area-inset-left));background:linear-gradient(#8a5230,#61331a);color:#fff0d0;font:15px system-ui,sans-serif';
    back.type = 'button'; back.textContent = '‹  NarraPaper'; back.setAttribute('aria-label', ar ? 'العودة إلى NarraPaper' : 'Back to NarraPaper'); back.style.cssText = 'all:unset;cursor:pointer;font:700 18px system-ui,sans-serif;padding:13px 10px;white-space:pre'; back.onclick = leave;
    where.textContent = url.host.replace(/^www\./, ''); where.style.cssText = 'overflow:hidden;text-overflow:ellipsis;white-space:nowrap;opacity:.85';
    /* It may not move the app itself to another address. */
    page.setAttribute('sandbox', 'allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox'); page.setAttribute('allow', 'fullscreen; autoplay'); page.referrerPolicy = 'strict-origin-when-cross-origin'; page.title = url.host; page.src = url.href; page.style.cssText = 'flex:1;width:100%;border:0;background:#fff';
    bar.append(back, where); site.append(bar, page); document.body.append(site); document.getElementById('radio')?.setAttribute('inert', ''); history.pushState({ ...history.state, site: 1 }, ''); back.focus({ preventScroll: true }); console.log('NP_SITE ' + url.host);
  };
  addEventListener('popstate', e => { if (leaving) { leaving = false; e.stopImmediatePropagation() } else if (site) { e.stopImmediatePropagation(); shut() } }, true);
  document.addEventListener('keydown', e => { if (site && e.key === 'Escape') { e.stopImmediatePropagation(); leave() } }, true);
  document.addEventListener('click', e => { const a = e.target.closest?.('a[target=_blank]'); if (!a || e.ctrlKey || e.metaKey) return; const u = new URL(a.href); if (!frames.includes(u.host)) return; e.preventDefault(); read(u) }, true);
  /* A new version of the page takes the place of an open one, as soon as nothing is being read aloud. */
  const newer = async () => {
    const mine = document.querySelector('meta[name=np-build]')?.content, { id } = await file('build.json', 'json'), tried = JSON.parse(sessionStorage.getItem('np-tried') || '[]');
    if (!mine || id === mine || document.getElementById('radio')?.classList.contains('live') || site || (tried[0] === id && Date.now() - tried[1] < 3e5)) return;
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
      /* The phone tells the site its address again every day, in case the site lost it. */
      const stale = () => Date.now() - (+localStorage.getItem(KEPT + '-at') || 0) > 864e5;
      const join = async (mode, lang) => {
        const r = await ready, had = await r.pushManager.getSubscription();
        if (mode === 'off') { if (had) await file('push.json', 'json').then(p => p.join && keep('DELETE', had.endpoint)).catch(() => { }); await had?.unsubscribe(); localStorage.removeItem(KEPT); await (await box()).delete('joined'); return 'off' }
        const p = await file('push.json', 'json'), key = raw(p.push), hk = had?.options?.applicationServerKey, same = hk && String(new Uint8Array(hk)) === String(key);
        if (had && !same) await had.unsubscribe();
        const s = same ? had : await r.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: key }), now = JSON.stringify([s.endpoint, mode, lang]);
        if (localStorage.getItem(KEPT) === now && await (await box()).match('joined') && !(p.join && stale())) return 'on';
        if (localStorage.getItem(KEPT) !== now) await (await box()).delete('joined');
        const code = await seal(p, s, mode, lang); if (p.join) { await keep('POST', s.endpoint, code); localStorage.setItem(KEPT + '-at', Date.now()) }
        localStorage.setItem(KEPT, now); return p.join ? 'new' : letter(p, code, lang);
      };
      NP_WEB.alerts = (id, mode, lang) => {
        const may = mode === 'off' ? Promise.resolve('granted') : Notification.requestPermission();
        answer(id, may.then(x => x === 'granted' ? join(mode, lang).catch(e => { console.log('NP_PUSH ' + e.message); return 'fail ' + e.message }) : 'denied'));
      };
      /* Whether a phone that asked for notifications gets them: the first one has arrived, and the address is still the same. */
      NP_WEB.joined = async () => { const k = JSON.parse(localStorage.getItem(KEPT) || 'null'), s = await (await ready).pushManager.getSubscription(); return !!k && s?.endpoint === k[0] && !stale() && !!await (await box()).match('joined') };
    }
    /* A tap on a notification: its story was kept by sw.js. */
    const show = async id => { const a = await caches.open('narrapaper-alerts').then(b => b.match('alert-' + id)).then(r => r?.json()); if (a) window.NP_OPEN?.(a) };
    navigator.serviceWorker.addEventListener('message', e => { if (e.data?.alert) show(e.data.alert) });
    addEventListener('load', () => { const id = location.hash.match(/^#alert=(\w+)$/)?.[1]; if (id) { history.replaceState(null, '', location.pathname); show(id) } });
  }
}
