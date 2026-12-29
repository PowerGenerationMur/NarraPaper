// The two title cards of the fifth look. node tvc/assets5.mjs (from the root)
import { createRequire } from 'module'; import { mkdirSync } from 'fs'; import { pathToFileURL } from 'url';
const { chromium } = createRequire('/')('playwright'); const A = pathToFileURL(process.cwd() + '/app/src/main/assets/').href, b = await chromium.launch(), o = 'tvc/work/a/e'; mkdirSync(o, { recursive: true });
const p = await (await b.newContext({ deviceScaleFactor: 1 })).newPage(); await p.goto(A + 'fonts/OFL.txt'); await p.setViewportSize({ width: 1080, height: 1920 });
for (const [k, t, c] of [['card1', 'الجيل الحالي', '#f4f6f8'], ['card2', 'الجيل السابق', '#f3d9a4']]) {
  await p.setContent(`<link rel=stylesheet href="${A}fonts.css"><style>*{margin:0}html,body{background:transparent;font-family:'IBM Plex Sans Arabic'}</style><div dir=rtl style="width:1080px;height:1920px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:168px;line-height:1.3;color:${c}">${t}</div>`, { waitUntil: 'load' });
  await p.evaluate(() => document.fonts.load('700 20px "IBM Plex Sans Arabic"', 'الجيل')); await p.evaluate(() => document.fonts.ready); await p.screenshot({ path: `${o}/${k}.png`, omitBackground: true });
}
await b.close(); console.log('ok');
