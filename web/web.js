/* The web version, for an iPhone without a computer or an Apple signature. A browser may not read another site's feeds,
   so a job on GitHub (tools/build-web.mjs) puts copies of them beside the page every half hour. This hands them to native.js. */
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
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => { });
}
