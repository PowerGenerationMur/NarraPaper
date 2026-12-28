// Checks the app's own address (site/_worker.js): it hands on the site and the app without a trace of GitHub, and a phone can sign up and leave there.
// Usage: SIGNING_KEY=any node tools/build-web.mjs; SIGNING_KEY=the-same node tools/test-site.mjs [PICTURE]. With PLAYWRIGHT set, also in a real browser.
import { createServer } from 'node:http'; import { createRequire } from 'node:module'; import { existsSync, readFileSync } from 'node:fs'; import { extname } from 'node:path'; import { createECDH, createHash } from 'node:crypto';
import worker from '../site/_worker.js'; import { keys } from './alert-keys.mjs';
let bad = 0; const ok = (x, what, more = '') => { console.log(x ? 'ok  ' : 'BAD ', what, x ? '' : more); if (!x) bad++ };
const kinds = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
const serve = f => new Promise(r => { const s = createServer(f); s.listen(0, () => r([s, `http://localhost:${s.address().port}/`])) });
const asked = [], [origin, FROM] = await serve((q, r) => { asked.push(q.url); const f = 'dist' + q.url.split('?')[0].replace(/^\/r\/.*apk$/, '/icon-192.png').replace(/^\/r\/.*version.json$/, '/feeds/index.json').replace(/\/$/, '/index.html'), x = existsSync(f) ? readFileSync(f) : null; r.writeHead(x ? 200 : 404, { 'content-type': kinds[extname(f)] || 'text/plain', server: 'GitHub.com', 'x-github-request-id': '1' }); r.end(x || '') });
const box = new Map(), env = { FROM, RELEASES: FROM + 'r/', ASSETS: { fetch: async () => new Response(readFileSync('site/get.html'), { headers: { 'content-type': 'text/html' } }) }, PHONES: { get: async k => box.has(k) ? box.get(k).text : null, put: async (k, v, o) => { box.set(k, { ...o, text: v }) }, delete: async k => { box.delete(k) }, list: async () => ({ keys: [...box].filter(([n]) => n.startsWith('phone ')).map(([name, o]) => ({ name, ...o })), list_complete: true }) } };
const [server, base] = await serve(async (q, r) => {
  const parts = []; for await (const c of q) parts.push(c);
  const a = await worker.fetch(new Request(base + q.url.slice(1), { method: q.method, headers: q.headers, ...(parts.length && { body: Buffer.concat(parts) }) }), env); r.writeHead(a.status, Object.fromEntries(a.headers)); r.end(Buffer.from(await a.arrayBuffer()));
});
process.env.SITE = base; const { open } = await import('./phones.mjs'), key = keys(process.env.SIGNING_KEY);
for (const p of ['', 'web.js', 'push.json', 'get', 'NarraPaper.apk', 'nothing-here']) { const r = await fetch(base + p), t = await r.text(); ok(r.status === (p === 'nothing-here' ? 404 : 200) && !/github|powergeneration/i.test(JSON.stringify([...r.headers]) + (/^get|^push/.test(p) ? t : '')), `/${p} says nothing of GitHub`, r.status + ' ' + (t.match(/.{60}(github|powergeneration).{60}/i)?.[0] || '')) }
const post = (method, body) => fetch(base + 'phones', { method, body: JSON.stringify(body) }).then(r => r.status);
{ // The car's list: the site's stories and the ones recorded in the last hours, none twice.
  const said = { [`${FROM}car/ar.json`]: { stories: [{ id: 'a', key: 'ar1', time: 1 }], breaks: {} }, [`${FROM}r/download/now/now.json`]: { ar2: { t: [0, 3], at: 2, id: 'b', h: 'b', time: 2 }, ar3: { t: [0, 4], at: 1, id: 'a', h: 'a', time: 3 }, en4: { t: [0], at: 1, id: 'c', h: 'c', time: 3 }, ar5: { t: [0], at: 1, id: 'd' } } }, real = globalThis.fetch;
  globalThis.fetch = async (u, o) => said[u] ? new Response(JSON.stringify(said[u])) : real(u, o); const got = await worker.fetch(new Request('https://x.test/car/ar.json'), env).then(r => r.json()), none = await worker.fetch(new Request('https://x.test/car/en.json'), { ...env, FROM: FROM + 'missing/' }); globalThis.fetch = real;
  ok(got.stories.map(x => x.key).join() === 'ar2,ar1' && got.stories[0].sec === 3 && none.status === 502, 'the car gets every recorded story once', JSON.stringify(got));
}
asked.length = 0; for (const p of ['NarraPaper.apk', 'NarraPaper.apk?v=61', 'NarraPaper.apk?v=../x', 'version.json']) await fetch(base + p).then(r => r.arrayBuffer());
ok(asked.join() === '/r/latest/download/NarraPaper.apk,/r/download/v1.61/NarraPaper.apk,/r/latest/download/NarraPaper.apk,/r/latest/download/version.json', 'the newest app, or the one that was asked for', asked.join());
ok(await post('POST', { id: 'x', code: 'NP1.' + 'a'.repeat(200) }) === 400 && await post('POST', { id: 'a'.repeat(64), code: 'hello' }) === 400 && !box.size, 'anything else than a phone is refused');
if (process.env.PLAYWRIGHT) {
  const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT), browser = await chromium.launch(), ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, locale: 'ar-IQ' }); await ctx.grantPermissions(['notifications'], { origin: base.slice(0, -1) });
  const phone = { endpoint: 'https://web.push.apple.com/Q' + 'test'.repeat(45), auth: Buffer.alloc(16, 7).toString('base64url'), p256dh: createECDH('prime256v1').generateKeys().toString('base64url') };
  await ctx.addInitScript(p => { let on = false; const sub = { endpoint: p.endpoint, options: {}, unsubscribe: async () => { on = false; return true }, toJSON: () => ({ endpoint: p.endpoint, keys: p }) }; PushManager.prototype.subscribe = async () => { on = true; return sub }; PushManager.prototype.getSubscription = async () => on ? sub : null }, phone);
  const page = await ctx.newPage(), errors = []; page.on('pageerror', e => errors.push(e.message)); await page.goto(base); await page.evaluate(() => navigator.serviceWorker.ready.then(() => 1)); await page.waitForTimeout(3000);
  await page.evaluate(() => { window.open = x => { window.OPENED = x }; document.getElementById('wy').click() }); await page.waitForTimeout(1500);
  const got = [...box.values()].map(x => open(x.metadata.code, key)), said = await page.evaluate(() => [document.getElementById('want').hidden, document.getElementById('toast').textContent, window.OPENED, localStorage.getItem('np-alerts')]);
  ok(got.length === 1 && got[0]?.endpoint === phone.endpoint && box.has('phone ' + createHash('sha256').update(phone.endpoint).digest('hex')), 'one tap signs the phone up, encrypted', JSON.stringify([said, box.size])); ok(said[0] && said[1].includes('تم التفعيل') && !said[2], 'it says so, and no other page opens', JSON.stringify(said)); console.log('a phone takes', JSON.stringify([...box.values()][0]?.metadata || '').length, 'of 1024 bytes');
  if (process.argv[2]) await page.screenshot({ path: process.argv[2] });
  await page.evaluate(() => NP_LIVE.alerts('off', 'ar')); await page.waitForTimeout(700); ok(!box.size, 'turning them off forgets the phone');
  if (process.argv[2]) for (const [n, d] of [['iphone', 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Safari'], ['android', 'Mozilla/5.0 (Linux; Android 15) Chrome']]) { const c = await browser.newContext({ viewport: { width: 390, height: 844 }, locale: 'ar-IQ', userAgent: d }), g = await c.newPage(); await g.goto(base + 'get'); await g.waitForTimeout(400); await g.screenshot({ path: process.argv[2].replace('.png', `-${n}.png`) }) }
  const links = await page.evaluate(() => [...document.querySelectorAll('a[href]')].map(a => a.href).filter(x => /github|powergeneration/i.test(x))); ok(!links.length, 'no link leads to GitHub', links.join()); ok(!errors.length, 'no error on the page', errors.join()); await browser.close();
}
box.set('phone x', { metadata: { code: 'NP1.' + 'a'.repeat(300) } }); process.env.GITHUB_REPOSITORY ??= 'PowerGenerationMur/NarraPaper';
ok((await fetch(base + 'phones').then(r => r.json())).length === 1, 'the watch can read the phones');
origin.close(); server.close(); process.exit(bad ? 1 : 0);
