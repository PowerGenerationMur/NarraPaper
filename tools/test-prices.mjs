// The price rules against sentences in the form Shafaq News uses.
import { createRequire } from 'node:module';
const P = createRequire(import.meta.url)('../app/src/main/assets/prices.js');
let bad = 0; const ok = (n, c, x = '') => { console.log(c ? 'ok  ' : 'FAIL', n, c ? '' : JSON.stringify(x)); if (!c) bad++ };
const code = s => s.replace(/[^\x00-\x7f]/g, c => `&#${c.charCodeAt(0)};`);
const item = (h, b, at, f = x => x) => `<item><title>${h}</title><description><![CDATA[<p>${f(b)}</p>]]></description><pubDate>${at}</pubDate></item>`;
const usd = n => `سجلت أسعار الدولار في بورصتي الكفاح والحارثية ببغداد ${n} دينار مقابل 100 دولار، فيما سجلت صباح أمس 111,111 دينار مقابل 100 دولار.`;
const gold = (a, b, c) => `في أسواق الجملة بشارع النهر في بغداد سعر بيع للمثقال الواحد عيار 21 من الذهب الخليجي والتركي والأوروبي<span>${a}</span> دينار، وسعر شراء بلغ 859 ألف دينار. وأضاف أن سعر بيع المثقال الواحد عيار 21 من الذهب العراقي بلغ ${b} دينار. وفي أربيل عيار 22 نحو 926 ألف دينار، فيما سجل عيار 18 نحو ${c} دينار.`;
const d = 'Thu, 24 Dec 2026 ', y = 'Wed, 23 Dec 2026 ', now = Date.parse(d + '12:00:00 +0000');
const s = P.read([
  item('تراجع أسعار الدولار', usd('168,300'), y + '07:30:00 +0000'), item('ارتفاع أسعار الدولار', usd('168500'), d + '07:30:00 +0000', code),
  item('رفع سقف البطاقات إلى 10 آلاف دولار', 'قال البنك في بغداد إن السقف 10000 دولار', d + '09:00:00 +0000'),
  item('ارتفاع أسعار الذهب', gold('850 ألف', '820 ألف', '747 ألف'), y + '08:30:00 +0000'), item('ارتفاع أسعار الذهب', gold('مليون و20 ألف', '833 ألف', '758 ألف'), d + '08:30:00 +0000', code),
  item('الذهب العالمي يتراجع', 'تراجع الذهب في المعاملات الفورية بنسبة 0.2% إلى 3,615.88 دولار للأونصة. واستقرت الفضة عند 41.99 دولاراً للأونصة، والبلاتين عند 1351 دولاراً.', d + '04:49:00 +0000'),
  item('خسائر جديدة للنفط العراقي', 'تراجعت العقود الآجلة لخامي برنت وغرب تكساس. وسجل خام البصرة المتوسط 61.16 دولاراً للبرميل. ووصل خام برنت إلى 90.02 دولاراً للبرميل.', d + '05:54:00 +0000')
].join(''));
P.money('{"date":"2026-12-23","rates":{"EUR":0.85,"GBP":0.74,"TRY":44}}', s);
const L = Object.fromEntries(P.list(s, 'en', now).map(x => [x.k, x]));
ok('dollar', L.usd?.value === '168,500 IQD' && L.usd.move === 1 && L.usd.by === '200', L.usd);
ok('gold over a million, by the gram', L.gram?.value === '204,000 IQD' && L.mithqal.value === '1,020,000 IQD', [L.gram, L.mithqal]);
ok('Iraqi and 18 carat gold', L.iraqig?.value === '166,600 IQD' && L.g18g?.value === '151,600 IQD', [L.iraqig, L.g18g]);
ok('silver by the gram at the market dollar', L.silverg?.value === '2,275 IQD', L.silverg);
ok('ounces', L.ounce?.value === '$3,615.88' && L.silver?.value === '$41.99', [L.ounce, L.silver]);
ok('oil is not mixed up', L.basra?.value === '$61.16' && L.brent?.value === '$90.02', [L.basra, L.brent]);
ok('other currencies at the market dollar', L.EUR?.value === '1,982 IQD' && L.TRY?.value === '38.30 IQD', [L.EUR, L.TRY]);
ok('no change shown without an earlier day', L.brent.move === 0);
ok('Arabic', P.list(s, 'ar', now)[0].value === '168,500 دينار');
ok('old prices are not shown', !P.list(s, 'en', now + 20 * 864e5).length);
ok('reading the feed again changes nothing', JSON.stringify(P.read(item('ارتفاع أسعار الدولار', usd('168500'), d + '07:30:00 +0000'), structuredClone(s))) === JSON.stringify(s));
ok('a broken feed does no harm', !Object.keys(P.read('<html>')).length);
process.exit(bad ? 1 : 0);
