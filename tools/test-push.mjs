// Checks the web version's notifications in a real browser: a phone can sign up so that only the repository reads its address, news is shown, and a tap opens the story.
// Usage: SIGNING_KEY=any node tools/build-web.mjs; SIGNING_KEY=the-same node tools/test-push.mjs [PICTURE]
import { createServer } from 'node:http'; import { createRequire } from 'node:module'; import { readFileSync, existsSync } from 'node:fs'; import { extname } from 'node:path';
import { keys } from './alert-keys.mjs'; import { open } from './phones.mjs'; import { createECDH } from 'node:crypto';
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT || 'playwright'), key = keys(process.env.SIGNING_KEY), kinds = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
let port;
const server = createServer((q, r) => { const f = decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html');
  const x = existsSync('dist' + f) ? readFileSync('dist' + f) : null; r.writeHead(x === null ? 404 : 200, { 'content-type': kinds[extname(f)] || 'text/plain' }); r.end(x ?? '') });
await new Promise(r => server.listen(0, r)); port = server.address().port;
let bad = 0; const ok = (x, what, more = '') => { console.log(x ? 'ok  ' : 'BAD ', what, x ? '' : more); if (!x) bad++ };
const browser = await chromium.launch(), ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, locale: 'ar-IQ' }), base = `http://localhost:${port}/`;
await ctx.grantPermissions(['notifications'], { origin: base.slice(0, -1) });
const phone = { endpoint: 'https://web.push.apple.com/Qtest', auth: Buffer.alloc(16, 7).toString('base64url'), p256dh: createECDH('prime256v1').generateKeys().toString('base64url') };
await ctx.addInitScript(p => { const sub = { endpoint: p.endpoint, options: {}, unsubscribe: async () => true, toJSON: () => ({ endpoint: p.endpoint, keys: p }) }; PushManager.prototype.subscribe = async () => sub; window.SPOKEN = 0; const s = speechSynthesis.speak.bind(speechSynthesis); speechSynthesis.speak = u => { SPOKEN++; s(u) } }, phone);
const page = await ctx.newPage(), errors = []; page.on('pageerror', e => errors.push(e.message)); const cdp = await ctx.newCDPSession(page); let reg; cdp.on('ServiceWorker.workerRegistrationUpdated', e => reg = e.registrations[0]?.registrationId ?? reg); await cdp.send('ServiceWorker.enable');
await page.goto(base); await page.evaluate(() => navigator.serviceWorker.ready.then(() => 1)); await page.waitForTimeout(3000);
// A browser without a screen does not list its notifications, so they are written down as they are made.
const sw = ctx.serviceWorkers()[0]; await sw.evaluate(() => { self.MADE = []; self.registration.showNotification = async (title, o) => { MADE.push([title, o.body || '', o.tag, o.silent]) } });
const shown = () => sw.evaluate(() => MADE.splice(0));
const send = async d => { await cdp.send('ServiceWorker.deliverPushMessage', { origin: base.slice(0, -1), registrationId: reg, data: JSON.stringify(d) }); await page.waitForTimeout(700); return shown() };
const a = { id: 'arx1', h: 'انفجار في بغداد', source: 'شفق نيوز', url: 'https://shafaq.com/x', outlets: 2, lang: 'ar', time: Date.now() - 15 * 6e4 };
ok(await page.evaluate(() => NP_LIVE.canAlert), 'the page offers notifications');
await page.evaluate(() => document.getElementById('wy').click()); await page.waitForTimeout(1200);
const card = await page.evaluate(() => [document.getElementById('want').hidden, document.getElementById('want').dataset.k]); if (process.argv[2]) await page.screenshot({ path: process.argv[2].replace('.png', '-card.png') });
card.push(await page.evaluate(() => { let u = ''; window.open = x => { u = x }; document.getElementById('wy').click(); return u }));
const got = open(new URL(card[2] || 'https://x').searchParams.get('body') || '', key); console.log('address of ' + card[2].length + ' characters');
ok(!card[0] && card[1] === 'gh' && got?.endpoint === phone.endpoint && got.p256dh === phone.p256dh && got.mode === 'all', 'the phone signs up, and only the repository reads its address', JSON.stringify([card, got]));
ok(!card[2].includes('apple'), 'the address is not readable in the issue');
ok(open(new URL(card[2]).searchParams.get('body'), keys('another')) === null, 'another key does not open it');
ok(!await page.evaluate(() => caches.open('narrapaper-alerts').then(c => c.match('joined')).then(Boolean)), 'not joined before the first notification');
let n = await send({ welcome: true, lang: 'ar' }); ok(n.length === 1 && n[0][1].includes('تعمل'), 'the first notification says that it works', JSON.stringify(n));
ok(await page.evaluate(() => caches.open('narrapaper-alerts').then(c => c.match('joined')).then(Boolean)), 'joined after it');
n = await send(a); ok(n.some(x => x[0] === 'خبر عاجل' && x[1].includes(a.h) && x[1].includes('قبل 15 دقيقة') && x[1].includes('شفق نيوز')), 'breaking news is shown with its age and source', JSON.stringify(n));
n = await send({ ...a, id: 'enx1', lang: 'en', h: 'Old', time: Date.now() - 20 * 36e5 }); ok(n.length === 1 && !n[0][1].includes('Old') && n[0][3], 'yesterday\'s news is not', JSON.stringify(n));
const s = await page.evaluate(async () => { const x = (NP_LIVE.cached()?.stories || []).find(s => s.ar); return x && { id: x.id, h: x.ar.h } });
if (s) { await send({ ...a, id: s.id, h: s.h }); const p = await ctx.newPage(); p.on('console', m => { if (/NP_OPENED/.test(m.text())) p.done = m.text() }); await p.goto(base + '#alert=' + s.id); await p.waitForTimeout(4000); ok(p.done?.includes(s.id), 'a tap opens the story', p.done);
  const said = await p.evaluate(async () => { document.getElementById('yes').click(); await new Promise(r => setTimeout(r, 1500)); return [SPOKEN, document.getElementById('msg').textContent] }); ok(!said[0], 'Arabic waits for its announcer', said.join()); console.log(said[1]); if (process.argv[2]) await p.screenshot({ path: process.argv[2] }) } else console.log('no Arabic story to open');
// ---- a tap reaches a page that slept through the message, and one tap opens a story once
await page.evaluate(() => { window.WENT = []; window.NP_OPEN = x => WENT.push(x.id) }); await send(a);
await page.evaluate(async () => { const b = await caches.open('narrapaper-alerts'); await b.put('open', new Response(JSON.stringify({ id: 'arx1', at: Date.now() }))); dispatchEvent(new Event('focus')); document.dispatchEvent(new Event('visibilitychange')); await new Promise(r => setTimeout(r, 600)) });
ok(await page.evaluate(() => WENT.join()) === 'arx1', 'a tap is not lost, and opens the story once', await page.evaluate(() => WENT.join()));
n = await send({ update: true, id: 'update', h: 'وصل تحديث', title: 'NarraPaper', source: 'NarraPaper', time: Date.now(), lang: 'ar' }); ok(n.length === 1 && n[0][1] === 'وصل تحديث' && n[0][2] === 'update', 'an update of the app is told', JSON.stringify(n));
// ---- the save button of the web version: the share sheet of an iPhone, a button when the tap was too long ago, else a download
{ const p = await ctx.newPage(); p.on('pageerror', e => errors.push(e.message)); await p.goto(base); await p.waitForTimeout(2500); if (await p.evaluate(() => (NP_LIVE.cached()?.stories || []).length)) {
  ok(await p.evaluate(() => !document.getElementById('shot1').hidden), 'the save button is there');
  const tap = async how => p.evaluate(async how => { window.SHARED = []; navigator.canShare = how === 'none' ? () => false : () => true; let n = 0; navigator.share = async x => { n++; SHARED.push([x.files[0].name, x.files[0].type, x.files[0].size]); if (how === 'late' && n === 1) throw new DOMException('', 'NotAllowedError'); if (how === 'closed') throw new DOMException('', 'AbortError') }; document.getElementById('shot1').click(); for (let i = 0; i < 60 && !(SHARED.length || (how === 'none' && /التنزيلات|downloads/.test(document.getElementById('toast').textContent))); i++) await new Promise(r => setTimeout(r, 100)); await new Promise(r => setTimeout(r, 300)); const b = document.querySelector('#toast button'); return { shared: SHARED.slice(), text: document.querySelector('#toast span').textContent, up: document.getElementById('toast').classList.contains('up'), button: !b.hidden } }, how);
  let x = await tap('ok'); ok(x.shared.length === 1 && x.shared[0][1] === 'image/jpeg' && x.shared[0][2] > 20000 && /^NarraPaper-\w+\.jpg$/.test(x.shared[0][0]) && !x.up, 'it opens the share sheet with the picture', JSON.stringify(x));
  await p.reload(); await p.waitForTimeout(2000); x = await tap('late'); ok(x.up && x.button, 'or offers a button', JSON.stringify(x)); await p.evaluate(() => document.querySelector('#toast button').click()); ok(await p.evaluate(() => SHARED.length) === 2, 'which opens it');
  await p.reload(); await p.waitForTimeout(2000); const down = p.waitForEvent('download', { timeout: 9000 }).then(d => d.suggestedFilename(), () => ''); x = await tap('none'); ok(/^NarraPaper-\w+\.jpg$/.test(await down), 'and is a download elsewhere', JSON.stringify(x));
} else console.log('no story to save') }
ok(!errors.length, 'no error on the page', errors.join()); await browser.close(); server.close(); process.exit(bad ? 1 : 0);
