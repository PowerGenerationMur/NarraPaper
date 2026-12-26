import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright-core'), A = 'https://narrapaper.pages.dev';
console.log('LINK phones kept now', await fetch(A + '/phones').then(r => r.json()).then(x => x.length));
const b = await chromium.launch({ channel: 'chrome', args: ['--autoplay-policy=no-user-gesture-required'] }), p = await b.newPage({ locale: 'ar-IQ', viewport: { width: 390, height: 844 } });
await p.goto(A + '/'); await p.waitForTimeout(9000); await p.evaluate(() => { document.getElementById('want').hidden = true });
for (let i = 0; i < 4; i++) { await p.click('#kp'); const t = Date.now(); let s; do { await p.waitForTimeout(400); s = await p.evaluate(() => [document.getElementById('radio').classList.contains('live'), !!document.querySelector('#rl .now'), document.getElementById('rq').textContent, document.getElementById('toast').textContent]) } while (!(s[0] && s[1]) && Date.now() - t < 9000); console.log('LINK play', Date.now() - t, 'ms', JSON.stringify(s)); await p.click('#kp'); await p.waitForTimeout(500); await p.click('#kt'); await p.waitForTimeout(1500) }
await b.close();
