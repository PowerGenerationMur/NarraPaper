import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright-core'), A = 'https://narrapaper.pages.dev', WAIT = +(process.env.WAIT || 0);
const c = await chromium.launchPersistentContext('/tmp/prof', { channel: 'chrome', headless: false, locale: 'ar-IQ', viewport: { width: 390, height: 844 }, ignoreDefaultArgs: ['--disable-background-networking', '--disable-component-update', '--disable-sync'] });
await c.grantPermissions(['notifications'], { origin: A });
const p = await c.newPage(), hosts = new Map(), count = () => fetch(A + '/phones').then(r => r.json()).then(x => x.length); let own = 0;
p.on('request', r => { const h = new URL(r.url()).host; hosts.set(h, (hosts.get(h) || 0) + 1); if (h === 'narrapaper.pages.dev') own++ });
const shot = async n => console.log('SHOT ' + n + ' ' + (await p.screenshot({ type: 'jpeg', quality: 55 })).toString('base64'));
await p.goto(A + '/get'); await p.waitForTimeout(1500); await shot('get');
await p.goto(A + '/'); await p.waitForTimeout(12000); await shot('app');
console.log('LINK hosts', JSON.stringify([...hosts]), 'own requests', own);
console.log('LINK links to GitHub:', await p.evaluate(() => [...document.querySelectorAll('a[href]')].filter(a => /github/i.test(a.href)).length));
const v = await p.evaluate(async () => { const i = await (await fetch('voice/index.json')).json(), k = Object.keys(i), r = await fetch(`voice/${k[0]}.mp3`, { headers: { range: 'bytes=0-99' } }); return [k.length, r.status, r.headers.get('content-type'), (await r.arrayBuffer()).byteLength] }); console.log('LINK voice', v.join(' '));
console.log('LINK sign-up', await p.evaluate(() => Promise.race([NP_LIVE.alerts('iraq', 'en'), new Promise(r => setTimeout(() => r('no answer'), 60000))])), 'phones kept', await count());
if (WAIT) { let ok = false; const t = Date.now(); while (!ok && Date.now() - t < WAIT * 6e4) { await p.waitForTimeout(5000); ok = await p.evaluate(() => NP_WEB.joined()) } console.log('LINK first notification', ok ? 'arrived after ' + Math.round((Date.now() - t) / 1000) + ' s' : 'DID NOT ARRIVE') }
await p.evaluate(() => NP_LIVE.alerts('off', 'en')); await p.waitForTimeout(3000); console.log('LINK after turning off, phones kept', await count());
await c.close(); process.exit(0);
