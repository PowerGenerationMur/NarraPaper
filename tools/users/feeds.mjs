// The news for the test with many users. It hands on the outlets' real feeds, asking each outlet once in ten minutes however many users there are,
// and puts made-up breaking news on top, one for every kind of alert. Test builds only (patch.mjs). Usage: feeds.mjs [PORT]
import { createServer } from 'node:http'; import { pathToFileURL } from 'node:url';
const min = 6e4;
// who: the outlets (by address) that carry it. ar/en: the phones that must be told, by what they chose: Iraq (all) or Iraq and the world.
export const NEWS = [
  { id: 'two', want: ['all', 'world'], items: [['shafaq.com/rss/ar', 'مقتل سبعة أشخاص بهجوم بطائرة مسيرة على ميناء البصرة', 9], ['almadapaper', 'هجوم بطائرة مسيرة على ميناء البصرة يوقع سبعة قتلى', 7]] },
  { id: 'official', want: ['all', 'world'], items: [['baghdadtoday', 'خلية الإعلام الأمني تعلن مقتل أربعة إرهابيين بضربة جوية في كركوك', 12]] },
  { id: 'holiday', want: ['all', 'world'], items: [['almadapaper', 'مجلس الوزراء يعلن عطلة رسمية يوم الأحد المقبل', 14]] },
  { id: 'exams', want: ['all', 'world'], items: [['baghdadtoday', 'وزارة التربية تعلن موعد امتحانات السادس الإعدادي', 16]] },
  { id: 'salaries', want: ['all', 'world'], items: [['shafaq.com/rss/ar', 'وزارة المالية تعلن إطلاق رواتب المتقاعدين', 18]] },
  { id: 'abroad', want: ['world'], items: [['shafaq.com/rss/ar', 'السلطات التركية تعلن مقتل 40 شخصا بزلزال قوي ضرب جنوب تركيا', 11], ['baghdadtoday', 'مقتل 40 شخصا بزلزال قوي ضرب جنوب تركيا', 8]] },
  { id: 'rumour', want: [], items: [['shafaq.com/rss/ar', 'انفجار في النجف يقتل ثلاثة أشخاص', 6, 'أفاد مصدر أمني بوقوع انفجار.']] },
  { id: 'denied', want: [], items: [['baghdadtoday', 'وزارة الداخلية تنفي فرض حظر التجوال في الموصل', 6]] },
  { id: 'attack-en', lang: 'en', want: ['all', 'world'], items: [['shafaq.com/rss/en', 'Interior Ministry says seven killed in drone attack on Basra port', 9]] },
  { id: 'holiday-en', lang: 'en', want: ['all', 'world'], items: [['shafaq.com/rss/en', 'Iraqi Cabinet announces public holiday on Sunday', 14]] },
  { id: 'abroad-en', lang: 'en', want: ['world'], items: [['shafaq.com/rss/en', 'Turkish authorities confirm 40 killed as powerful earthquake strikes southern Turkey, state of emergency declared', 11]] },
  { id: 'rumour-en', lang: 'en', want: [], items: [['shafaq.com/rss/en', 'Explosion in Najaf kills three', 6, 'A security source told the outlet about a blast.']] }
];
/* Every headline of the made-up news, and whether a phone with this language and choice must show it. */
export const heads = lang => NEWS.filter(n => (n.lang || 'ar') === lang).map(n => ({ id: n.id, want: n.want, h: n.items.map(i => i[1]) }));
export const fake = (url, now) => NEWS.flatMap(n => n.items.filter(i => url.includes(i[0])).map(([, h, m, lead = ''], k) => `<item><title><![CDATA[${h}]]></title><description><![CDATA[<p>${lead || h + '.'}</p>]]></description><link>${new URL(url).origin}/np-test/${n.id}-${k}</link><pubDate>${new Date(now - m * min).toUTCString()}</pubDate></item>`)).join('');
export const add = (url, text, now) => { const x = fake(url, now); if (!x) return text; const i = text?.search(/<item[\s>]/) ?? -1; return i > 0 ? text.slice(0, i) + x + text.slice(i) : `<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>x</title>${x}</channel></rss>` };
const kept = new Map();
export async function feed(url) {
  let k = kept.get(url);
  if (!k || Date.now() - k.at > 10 * min) kept.set(url, k = { at: Date.now(), text: (async () => { for (let i = 0; ; i++) try { const r = await fetch(url, { headers: { 'user-agent': 'Mozilla/5.0 (Android) NarraPaper/1.0' }, signal: AbortSignal.timeout(12000) }); if (!r.ok) throw Error('HTTP ' + r.status); return await r.text() } catch (e) { if (i) { console.log('OUTLET FAILED ' + url + ' ' + (e.cause?.code || e.message)); kept.delete(url); return null } } })() });
  return add(url, await k.text, Date.now());
}
/* The test computer's own connection is slow at first, so every outlet is asked before the first user comes. */
const warm = async () => { const { readFileSync } = await import('node:fs'), all = JSON.parse(readFileSync('app/src/main/assets/feeds.json', 'utf8')).map(f => new URL(f.url).searchParams.get('u') || f.url); for (let i = 0; i < 5; i++) { await Promise.all(all.map(feed)); if (all.every(u => kept.has(u))) break; await new Promise(r => setTimeout(r, 5000)) } console.log(`${all.filter(u => kept.has(u)).length} of ${all.length} outlets answer`) };
if (import.meta.url === pathToFileURL(process.argv[1]).href) await warm(), createServer(async (q, r) => {
  const u = new URL(q.url, 'http://x'), send = (s, t, b) => { r.writeHead(s, { 'content-type': t }); r.end(b) };
  if (u.pathname === '/version.json') return send(200, 'application/json', '{"code":1}');
  if (u.pathname !== '/f') return send(404, 'text/plain', '');
  const t = await feed(u.searchParams.get('u')); t ? send(200, 'text/xml; charset=utf-8', t) : send(502, 'text/plain', '');
}).listen(+process.argv[2] || 8000, () => console.log('feeds ready'));
