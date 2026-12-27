// The web version, which is what most iPhones use: ui = the steps of page.js in WebKit, Safari's engine; push = phones that sign up, get every alert through the real
// watch.mjs and the real encryption, and open the story from it. Apple's push service is played by this script. Usage: web.mjs ui|push USERS
import { createServer } from 'node:http'; import { createRequire } from 'node:module'; import { execFileSync, spawn } from 'node:child_process'; import { chmodSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'; import { extname } from 'node:path';
import { createDecipheriv, createECDH, createHash, hkdfSync, randomBytes } from 'node:crypto';
import worker from '../../site/_worker.js'; import { heads } from './feeds.mjs'; import { who } from './who.mjs';
const [kind, N] = [process.argv[2], +process.argv[3] || 100], pw = createRequire(import.meta.url)(process.env.PLAYWRIGHT || 'playwright'), LIVE = 'https://powergenerationmur.github.io/NarraPaper/', PAGE = readFileSync('tools/users/page.js', 'utf8'), sleep = ms => new Promise(r => setTimeout(r, ms));
mkdirSync('out', { recursive: true });
const kinds = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.mp3': 'audio/mpeg', '.css': 'text/css', '.woff2': 'font/woff2', '.webmanifest': 'application/manifest+json' }, far = new Map();
const serve = f => new Promise(r => { const s = createServer((a, b) => f(a, b).catch(e => { console.log('server ' + e.message); b.writeHead(500); b.end() })); s.listen(0, () => r(`http://localhost:${s.address().port}/`)) });
const file = async p => existsSync('dist' + p) ? readFileSync('dist' + p) : !p.startsWith('/voice/') ? null : far.has(p) ? far.get(p) : far.set(p, fetch(LIVE + p.slice(1)).then(async r => r.ok ? Buffer.from(await r.arrayBuffer()) : null, () => null)).get(p);
const FROM = await serve(async (q, r) => { const p = decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html'), x = await file(p), h = { 'content-type': kinds[extname(p)] || 'text/plain', 'accept-ranges': 'bytes' }; if (!x) { r.writeHead(404); return r.end() }
  const m = /^bytes=(\d+)-(\d*)$/.exec(q.headers.range || ''); if (!m) { r.writeHead(200, h); return r.end(x) } const a = +m[1], b = Math.min(+(m[2] || x.length - 1), x.length - 1); r.writeHead(206, { ...h, 'content-range': `bytes ${a}-${b}/${x.length}` }); r.end(x.subarray(a, b + 1)) });
const box = new Map(), env = { FROM, RELEASES: FROM, ASSETS: { fetch: async () => new Response('') }, PHONES: { put: async (k, v, o) => { if (JSON.stringify(o.metadata).length > 1024) throw Error('KV: metadata too long'); box.set(k, o) }, delete: async k => { box.delete(k) }, list: async () => ({ keys: [...box].map(([name, o]) => ({ name, ...o })), list_complete: true }) } };
const BASE = await serve(async (q, r) => { const c = []; for await (const x of q) c.push(x); const a = await worker.fetch(new Request(BASE + q.url.slice(1), { method: q.method, headers: q.headers, ...(c.length && { body: Buffer.concat(c) }) }), env), b = Buffer.from(await a.arrayBuffer()), h = Object.fromEntries(a.headers); h['content-length'] = b.length; r.writeHead(a.status, h); r.end(b) });
const out = [], mine = []; const pool = (n, a, f) => { a = [...a]; return Promise.all([...Array(n)].map(async () => { for (let x; x = a.shift();) await f(x) })) };
const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1', SIZES = [[390, 844], [375, 667], [430, 932], [402, 874], [320, 568]];
const browser = await (kind === 'ui' ? pw.webkit : pw.chromium).launch({ args: kind === 'ui' ? [] : ['--autoplay-policy=no-user-gesture-required'] });
const phone = async (u, more) => { const [width, height] = SIZES[u.i % 5], ctx = await browser.newContext({ viewport: { width, height }, userAgent: IPHONE, isMobile: true, hasTouch: true, locale: u.lang === 'ar' ? 'ar-IQ' : 'en-GB', colorScheme: u.i % 3 ? 'light' : 'dark' });
  await ctx.addInitScript(`window.NP_ME=${JSON.stringify({ ...u, web: true })};Object.defineProperty(navigator,'standalone',{value:!location.hash.includes('safari')});`); await more?.(ctx);
  const page = await ctx.newPage(), log = []; page.on('pageerror', e => log.push('Uncaught ' + e.message)); page.on('console', m => { if (/NP_(LOST|REFRESH|PUSH|OPENED|FAILED)/.test(m.text())) log.push(m.text()) }); return { ctx, page, log } };
const done = (u, steps, log) => { const bad = steps.filter(s => s.ok === false); steps.push({ n: 'noCrash', ok: !log.some(l => /Uncaught/.test(l)), ms: 0, more: log.filter(l => /Uncaught/.test(l)).join(' ').slice(0, 200) }); out.push({ ...u, platform: kind === 'ui' ? 'web' : 'push', steps }); console.log('DATA ' + JSON.stringify(out.at(-1))); console.log(`user ${u.i} ${u.lang} ${u.mode}: ${steps.filter(s => s.ok).length}/${steps.filter(s => s.ok !== null).length} ` + bad.map(s => `${s.n} (${s.more})`).join('; ')) };
const users = [...Array(N)].map((_, i) => who(i));

if (kind === 'ui') await pool(+process.env.AT_ONCE || 4, users, async u => {
  const { ctx, page, log } = await phone(u), steps = []; const go = async (n, ...a) => steps.push(await page.evaluate(([n, a]) => NP_U.run(n, ...a), [n, a]).catch(e => ({ n, ok: false, ms: 0, more: e.message.slice(0, 160) })));
  try {
    const t = Date.now(); await page.goto(BASE); await page.evaluate(PAGE); await go('news'); steps[0].ms = Date.now() - t; for (const n of ['language', 'noOverflow']) await go(n);
    for (const n of await page.evaluate(() => NP_U.CORE)) await go(n);
    if (u.i % 5 === 0) await page.screenshot({ path: `out/web-${u.i}.png` });
    const [w, h] = SIZES[u.i % 5]; await page.setViewportSize({ width: h, height: w }); await go('turned'); await page.setViewportSize({ width: w, height: h }); await sleep(300);
    await ctx.setOffline(true); await go('offline'); await ctx.setOffline(false);
  } catch (e) { steps.push({ n: 'session', ok: false, ms: 0, more: e.message.slice(0, 200) }) }
  done(u, steps, log); await ctx.close();
});
else {
  const phones = new Map(), ALERT = 'narrapaper-alerts';
  await pool(4, users, async u => {
    const e = createECDH('prime256v1'), sub = { endpoint: 'https://web.push.apple.com/Q' + randomBytes(120).toString('base64url'), p256dh: e.generateKeys().toString('base64url'), auth: randomBytes(16).toString('base64url') }, steps = [];
    const p = await phone(u, async ctx => { await ctx.grantPermissions(['notifications'], { origin: BASE.slice(0, -1) }); await ctx.addInitScript(p => { let on = localStorage.getItem('test-sub') === '1'; const s = { endpoint: p.endpoint, options: {}, unsubscribe: async () => { localStorage.removeItem('test-sub'); on = false; return true }, toJSON: () => ({ endpoint: p.endpoint, keys: p }) }; PushManager.prototype.subscribe = async () => { localStorage.setItem('test-sub', '1'); on = true; return s }; PushManager.prototype.getSubscription = async () => on ? s : null }, sub) });
    const go = async (n, ...a) => steps.push(await p.page.evaluate(([n, a]) => NP_U.run(n, ...a), [n, a]).catch(e => ({ n, ok: false, ms: 0, more: e.message.slice(0, 160) }))), ok = (n, x, more = '', ms = 0) => steps.push({ n, ok: !!x, ms, more: String(more).slice(0, 200) });
    const t = await p.ctx.newPage(); await t.goto(BASE + '#safari'); await t.waitForTimeout(1500); ok('homeScreenHint', await t.evaluate(() => !document.getElementById('want').hidden && document.getElementById('want').dataset.k === 'hs')); await t.close();
    await p.page.goto(BASE); await p.page.evaluate(PAGE); await p.page.evaluate(() => navigator.serviceWorker.ready.then(() => 1)); await go('news'); await go('alertsAsk'); await go('alertsOn'); await go('alertsMode');
    ok('signedUp', box.has('phone ' + createHash('sha256').update(sub.endpoint).digest('hex'))); phones.set(sub.endpoint, { u, e, sub, ...p, steps, ok, go, got: [] });
  });
  /* The real watch, with Apple's service and GitHub played here. It runs four times, as it does in six minutes. */
  writeFileSync('out/gh', '#!/bin/sh\ncase "$*" in *issues*) echo "[]";; *) echo \'{"workflow_runs":[{"status":"completed","updated_at":"2099-01-01T00:00:00Z"}]}\';; esac\n'); chmodSync('out/gh', 0o755);
  const hub = await serve(async (q, r) => { const c = []; for await (const x of q) c.push(x); const p = phones.get(q.headers['x-to']); if (!p) { r.writeHead(410); return r.end() } p.got.push({ body: Buffer.concat(c), auth: q.headers.authorization, at: Date.now() }); r.writeHead(201); r.end() });
  writeFileSync('out/hook.mjs', `const f = fetch; globalThis.fetch = (u, o = {}) => String(u).startsWith('https://web.push.apple.com/') ? f(${JSON.stringify(hub)}, { method: 'POST', body: o.body, headers: { 'x-to': String(u), authorization: o.headers.authorization } }) : f(u, o);`);
  const rounds = []; for (let i = 0; i < 4; i++) { const t = Date.now(); let log = ''; await new Promise(r => { const c = spawn('node', ['--import', './out/hook.mjs', 'tools/watch.mjs', '0'], { env: { PATH: process.cwd() + '/out:' + process.env.PATH, HOME: process.env.HOME, SITE: BASE, SIGNING_KEY: process.env.SIGNING_KEY, GITHUB_REPOSITORY: 'PowerGenerationMur/NarraPaper' } }); c.stdout.on('data', x => log += x); c.stderr.on('data', x => log += x); c.on('close', r) }); rounds.push({ ms: Date.now() - t, sent: [...log.matchAll(/sent to (\d+) of (\d+)/g)].map(m => m.slice(1).join('/')), warn: (log.match(/::warning::.*/g) || []).slice(0, 3) }); if (!i) console.log(log.slice(0, 3000)) }
  console.log('ROUNDS ' + JSON.stringify(rounds));
  const derive = (k, salt, info, n) => Buffer.from(hkdfSync('sha256', k, salt, info, n));
  const read = (p, b) => { const salt = b.subarray(0, 16), from = b.subarray(21, 86), end = b.length - 16, me = Buffer.from(p.sub.p256dh, 'base64url'), ikm = derive(p.e.computeSecret(from), Buffer.from(p.sub.auth, 'base64url'), Buffer.concat([Buffer.from('WebPush: info\0'), me, from]), 32), d = createDecipheriv('aes-128-gcm', derive(ikm, salt, 'Content-Encoding: aes128gcm\0', 16), derive(ikm, salt, 'Content-Encoding: nonce\0', 12)); d.setAuthTag(b.subarray(end)); const t = Buffer.concat([d.update(b.subarray(86, end)), d.final()]); return JSON.parse(t.subarray(0, t.lastIndexOf(2)).toString()) };
  await pool(4, [...phones.values()], async p => {
    const { u, page, ctx, ok } = p; let news = []; try { news = p.got.map(g => read(p, g.body)) } catch (e) { ok('decrypt', false, e.message) }
    ok('welcome', news.filter(n => n.welcome).length === 1, news.filter(n => n.welcome).length + ' welcomes');
    const H = heads(u.lang), count = n => news.filter(x => n.h.includes(x.h)).length, miss = H.filter(n => n.want.includes(u.mode) && !count(n)), extra = H.filter(n => !n.want.includes(u.mode) && count(n)), twice = H.filter(n => count(n) > 1);
    ok('alerts', !miss.length, miss.length ? 'missing ' + miss.map(n => n.id) : H.filter(count).map(n => n.id)); ok('noFalseAlerts', !extra.length, extra.map(n => n.id)); ok('noDoubleAlerts', !twice.length, twice.map(n => n.id));
    try {
      const cdp = await ctx.newCDPSession(page); let reg; cdp.on('ServiceWorker.workerRegistrationUpdated', e => reg = e.registrations[0]?.registrationId ?? reg); await cdp.send('ServiceWorker.enable'); await sleep(300);
      const sw = ctx.serviceWorkers()[0]; await sw.evaluate(() => { self.MADE = []; self.registration.showNotification = async (t, o) => { MADE.push([t, o.body || '', o.dir]) } });
      for (const n of news) { await cdp.send('ServiceWorker.deliverPushMessage', { origin: BASE.slice(0, -1), registrationId: reg, data: JSON.stringify(n) }); await sleep(150) }
      let made; for (let i = 0; i < 20 && (made = await sw.evaluate(() => MADE)).length < news.length; i++) await sleep(150);
      const real = news.filter(n => !n.welcome); ok('shown', made.length === news.length && real.every(n => made.some(m => m[0] === n.title && m[1].includes(n.h) && m[2] === (u.lang === 'ar' ? 'rtl' : 'ltr'))), `${made.length} of ${news.length} on the lock screen`);
      const a = real.find(n => H.some(x => x.h.includes(n.h))), t = await ctx.newPage(), t0 = Date.now(); await t.goto(BASE + '#alert=' + a.id); await t.waitForFunction(h => document.body.classList.contains('full') && document.getElementById('sh')?.textContent.replace(/\s/g, '') === h.replace(/\s/g, ''), a.h, { timeout: 15000 }).then(() => ok('alertOpens', true, '', Date.now() - t0), () => ok('alertOpens', false, 'the story did not open')); if (u.i % 25 === 0) await t.screenshot({ path: `out/push-${u.i}.png` }); await t.close();
      await p.go('alertsOff'); ok('forgotten', !box.has('phone ' + createHash('sha256').update(p.sub.endpoint).digest('hex')), 'the phone is still on the list');
    } catch (e) { ok('session', false, e.message) }
    done(u, p.steps, p.log); await ctx.close();
  });
  writeFileSync('out/rounds.json', JSON.stringify(rounds));
}
writeFileSync(`out/${kind}.json`, JSON.stringify(out)); await browser.close(); process.exit(0);
