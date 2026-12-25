// Checks the web version's notifications in a real browser: signed news is shown, anything else is not, and a tap opens the story.
// Usage: SIGNING_KEY=any node tools/build-web.mjs; SIGNING_KEY=the-same node tools/test-push.mjs [PICTURE]
import { createServer } from 'node:http'; import { createRequire } from 'node:module'; import { readFileSync, existsSync } from 'node:fs'; import { extname } from 'node:path';
import { keys, TOPICS } from './alert-keys.mjs';
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT || 'playwright'), key = keys(process.env.SIGNING_KEY), kinds = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
const PUSHED = []; let port;
const made = f => f === '/push.json' ? JSON.stringify({ key: Buffer.concat([Buffer.from([4]), Buffer.from(key.public.x, 'base64url'), Buffer.from(key.public.y, 'base64url')]).toString('base64url'), service: `http://localhost:${port}`, topics: TOPICS }) : null;
const server = createServer((q, r) => { const f = decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html');
  if (f === '/v1/webpush') { let b = ''; q.on('data', x => b += x).on('end', () => { PUSHED.push([q.method, JSON.parse(b)]); r.end('{}') }); return }
  const x = made(f) ?? (existsSync('dist' + f) ? readFileSync('dist' + f) : null); r.writeHead(x === null ? 404 : 200, { 'content-type': kinds[extname(f)] || 'text/plain' }); r.end(x ?? '') });
await new Promise(r => server.listen(0, r)); port = server.address().port;
let bad = 0; const ok = (x, what, more = '') => { console.log(x ? 'ok  ' : 'BAD ', what, x ? '' : more); if (!x) bad++ };
const browser = await chromium.launch(), ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, locale: 'ar-IQ' }), base = `http://localhost:${port}/`;
await ctx.grantPermissions(['notifications'], { origin: base.slice(0, -1) });
await ctx.addInitScript(() => { PushManager.prototype.subscribe = async () => ({ options: {}, toJSON: () => ({ endpoint: 'https://push.example/1', keys: { auth: 'a', p256dh: 'b' } }) }); window.SPOKEN = 0; const s = speechSynthesis.speak.bind(speechSynthesis); speechSynthesis.speak = u => { SPOKEN++; s(u) } });
const page = await ctx.newPage(), errors = []; page.on('pageerror', e => errors.push(e.message)); const cdp = await ctx.newCDPSession(page); let reg; cdp.on('ServiceWorker.workerRegistrationUpdated', e => reg = e.registrations[0]?.registrationId ?? reg); await cdp.send('ServiceWorker.enable');
await page.goto(base); await page.evaluate(() => navigator.serviceWorker.ready.then(() => 1)); await page.waitForTimeout(3000);
// A browser without a screen does not list its notifications, so they are written down as they are made.
const sw = ctx.serviceWorkers()[0]; await sw.evaluate(() => { self.MADE = []; self.registration.showNotification = async (title, o) => { MADE.push([title, o.body || '', o.tag, o.silent]) } });
const shown = () => sw.evaluate(() => MADE.splice(0));
const send = async (d, s, topic) => { const t = JSON.stringify(d); await cdp.send('ServiceWorker.deliverPushMessage', { origin: base.slice(0, -1), registrationId: reg, data: JSON.stringify({ event: 'message', message: { topic: topic || d.topic, message: JSON.stringify({ d: t, s: s || key.sign(t) }) } }) }); await page.waitForTimeout(700); return shown() };
const a = { id: 'arx1', h: 'انفجار في بغداد', source: 'شفق نيوز', url: 'https://shafaq.com/x', outlets: 2, lang: 'ar', topic: TOPICS + '-ar-all', time: Date.now() - 15 * 6e4 };
let n = await send({ ...a, h: 'خبر كاذب' }, Buffer.alloc(64, 1).toString('base64url')); ok(n.length === 1 && !n.some(x => x[1].includes('كاذب')), 'a false alert is not shown', JSON.stringify(n));
n = await send(a); ok(n.some(x => x[0] === 'خبر عاجل' && x[1].includes(a.h) && x[1].includes('قبل 15 دقيقة') && x[1].includes('شفق نيوز')), 'breaking news is shown with its age and source', JSON.stringify(n));
n = await send({ ...a, id: 'enx1', lang: 'en', h: 'Old', time: Date.now() - 20 * 36e5 }); ok(!n.some(x => x[1].includes('Old')), 'yesterday\'s news is not', JSON.stringify(n));
n = await send({ ...a, id: 'arx2', h: 'آخر' }, null, 'other'); ok(!n.some(x => x[1].includes('آخر')), 'an alert for others is not', JSON.stringify(n));
ok(await page.evaluate(() => NP_LIVE.canAlert), 'the page offers notifications');
const r = await page.evaluate(() => NP_LIVE.alerts('iraq', 'ar')); ok(r === 'on' && PUSHED.at(-1)?.[1].topics[0] === TOPICS + '-ar-iraq', 'the phone is signed up', r + JSON.stringify(PUSHED));
const s = await page.evaluate(async () => { const x = (NP_LIVE.cached()?.stories || []).find(s => s.ar); return x && { id: x.id, h: x.ar.h } });
if (s) { await send({ ...a, id: s.id, h: s.h }); const p = await ctx.newPage(); p.on('console', m => { if (/NP_OPENED/.test(m.text())) p.done = m.text() }); await p.goto(base + '#alert=' + s.id); await p.waitForTimeout(4000); ok(p.done?.includes(s.id), 'a tap opens the story', p.done);
  const said = await p.evaluate(async () => { document.getElementById('yes').click(); await new Promise(r => setTimeout(r, 1500)); return [SPOKEN, document.getElementById('msg').textContent] }); ok(!said[0], 'Arabic waits for its announcer', said.join()); console.log(said[1]); if (process.argv[2]) await p.screenshot({ path: process.argv[2] }) } else console.log('no Arabic story to open');
ok(!errors.length, 'no error on the page', errors.join()); await browser.close(); server.close(); process.exit(bad ? 1 : 0);
