// Draws the picture that explains the app (guide-ar.webp, guide-en.webp) from the app itself. Run it after the radio's face has changed:
// node tools/build-web.mjs && node tools/guide.mjs   (needs Playwright and sharp)
import { createServer } from 'node:http'; import { createRequire } from 'node:module'; import { existsSync, readFileSync, writeFileSync } from 'node:fs'; import { extname } from 'node:path';
const need = createRequire(import.meta.url), { chromium } = need('playwright'), sharp = need('sharp'), kinds = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.woff2': 'font/woff2' };
const s = createServer((q, r) => { const f = 'dist' + decodeURI(q.url.split('?')[0]).replace(/\/$/, '/index.html'), x = existsSync(f) ? readFileSync(f) : null; r.writeHead(x ? 200 : 404, { 'content-type': kinds[extname(f)] || 'text/plain' }); r.end(x || '') }); await new Promise(r => s.listen(0, r));
const base = `http://localhost:${s.address().port}/`, b = await chromium.launch();
// Where each number stands: the element, and the point on it from 0 to 1.
const SPOTS = [['#clock', 0, 1], ['#name', .5, 1], ['#fresh', .5, 1], ['#look', .5, 1], ['#pic', .5, .5], ['#band', .5, 1, '.scale'], ['.ka', .5, 0], ['#kp', .5, 0], ['#kt', .5, 0], ['#kg', .5, 0], ['#spd', .5, 0], ['#cfg1', .5, 0]];
const SAY = {
  ar: ['أسعار اليوم وساعة بغداد. اضغط لكل الأسعار', 'اسم التطبيق: يفتح هذه الصفحة', 'تحديث الأخبار', 'البحث واختيار أخبار للاستماع', 'الخبر: اسحب للتالي، واضغط للنص', 'المواضيع: اختر محطتك', 'العراق، بقية العالم، واللغة', 'المقبض الأيسر: أدره للصوت واضغطه للاستماع', 'المقبض الأيمن: الخبر التالي أو السابق', 'استماع أو إيقاف', 'سرعة القراءة', 'الخيارات: القراءة والخط والإشعارات'],
  en: ['Prices today and the time in Baghdad. Tap for all', 'The app’s name opens this page', 'Refresh the news', 'Search, and choose stories to hear', 'The story: swipe for the next, tap for the text', 'Topics: pick your station', 'Iraq, the rest of the world, the language', 'Left knob: turn for volume, press to listen', 'Right knob: next or previous story', 'Listen or pause', 'Reading speed', 'Options: reading, text size, notifications']
};
const TEXT = { ar: ['عنوان الخبر يظهر هنا', 'وهنا نص الخبر باختصار، وتضيء كل كلمة عندما يقرؤها المذيع.'], en: ['The headline stands here', 'And the story in short. Each word lights up as the announcer reads it.'] };
for (const lang of ['ar', 'en']) {
  const p = await b.newPage({ viewport: { width: 400, height: 800 }, deviceScaleFactor: 2.4 }); await p.addInitScript(l => { localStorage.setItem('np-lang', l); sessionStorage.setItem('np-hi', 1) }, lang);
  await p.goto(base + '?season=none'); await p.waitForSelector('#pic .ph'); await p.waitForTimeout(1500);
  const at = await p.evaluate(({ spots, text }) => {
    const $ = x => document.querySelector(x); $('#want').hidden = true; $('#rh').textContent = text[0]; $('#rl').textContent = text[1]; $('#rq').textContent = ''; $('#pn').textContent = '1 / 60'; const n = $('#pic .ph'); n.innerHTML = '<div class="np" style="animation:none"><svg viewBox="0 0 24 24"><path d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3 4 6 4 9s-1 6-4 9M12 3c-3 3-4 6-4 9s1 6 4 9"/></svg></div>'; document.getAnimations().forEach(a => a.pause());
    return spots.map(([q, x, y, box]) => { const r = $(box || q).getBoundingClientRect(); return [r.left + r.width * x, r.top + r.height * y] });
  }, { spots: SPOTS, text: TEXT[lang] });
  await p.evaluate(() => dispatchEvent(new Event('resize'))); await p.waitForTimeout(600);
  const shot = (await p.screenshot()).toString('base64'), K = 760 / 400, rtl = lang === 'ar';
  const page = `<!doctype html><link rel="stylesheet" href="${base}fonts.css"><style>*{box-sizing:border-box;margin:0}body{width:1080px;font:600 31px/1.35 "IBM Plex Sans Arabic";background:linear-gradient(#ecd9ae,#dfc48c);color:#2a1508;padding:44px 40px 48px}.s{position:relative;width:${760}px;margin:0 auto 40px;border-radius:44px;box-shadow:0 0 0 12px #1a0d06,0 24px 50px #0006}.s img{display:block;width:100%;border-radius:36px}.n{display:grid;place-items:center;width:58px;height:58px;border-radius:50%;background:#b3150a;color:#fff;font:700 30px/1 Arial;border:4px solid #fff;flex:none}.s .n{position:absolute;translate:-50% -50%;box-shadow:0 4px 12px #0009}ol{list-style:none;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:18px 26px;grid-auto-flow:column;grid-template-rows:repeat(6,auto)}li{display:flex;gap:16px;align-items:center;min-height:88px}</style><body dir="${rtl ? 'rtl' : 'ltr'}"><div class="s" dir="ltr"><img src="data:image/png;base64,${shot}">${at.map(([x, y], i) => `<b class="n" style="left:${x * K}px;top:${y * K}px">${i + 1}</b>`).join('')}</div><ol>${SAY[lang].map((x, i) => `<li><b class="n">${i + 1}</b>${x}</li>`).join('')}</ol>`;
  await p.setViewportSize({ width: 1080, height: 2250 }); const g = await b.newPage({ viewport: { width: 1080, height: 2250 }, deviceScaleFactor: 1 }); await g.goto(base + 'fonts.css'); await g.setContent(page); await g.evaluate(() => document.fonts.ready); await g.waitForTimeout(500);
  const h = Math.ceil(await g.evaluate(() => document.body.getBoundingClientRect().height)); await g.setViewportSize({ width: 1080, height: h });
  const out = await sharp(await g.screenshot()).webp({ quality: 70 }).toBuffer(); writeFileSync(`app/src/main/assets/guide-${lang}.webp`, out); console.log(lang, h, out.length);
}
await b.close(); s.close();
