/* Prices for the moving strip. Everything is read from Shafaq News's own market reports, except the other currencies.
   A state is {key: [[time, value], ...]}, newest last, so that the strip can say if a price went up or down. */
const NPPrices = (() => {
  const FEED = 'https://shafaq.com/rss/ar/%D8%A7%D9%82%D8%AA%D8%B5%D9%80%D8%A7%D8%AF', MONEY = 'https://api.frankfurter.dev/v1/latest?base=USD&symbols=EUR,GBP,TRY';
  const plain = x => x.replace(/<!\[CDATA\[|\]\]>/g, '').replace(/&#(\d+);/g, (m, n) => +n === 38 || +n === 60 ? m : String.fromCodePoint(Math.min(+n, 1114111))).replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/<[^>]*>/g, ' ').replace(/&nbsp;|&#160;/g, ' ').replace(/&quot;|&#34;/g, '"').replace(/&amp;/g, '&').replace(/[٠-٩]/g, d => d.charCodeAt(0) - 1632).replace(/(\d)[,٬](?=\d{3}(?!\d))/g, '$1').replace(/٫/g, '.').replace(/\s+/g, ' ');
  /* "863 ألف", "مليون و20 ألف" */
  const K = '(?:(مليون)\\S*\\s*(?:و\\s*)?)?(\\d{2,3})\\s*ألف', D = '(\\d+(?:\\.\\d+)?)\\s*دولار';
  const rules = {
    // Baghdad's two main exchanges, for 100 dollars.
    usd: [/دولار/, /بغداد/, /(\d{5,6})\s*دينار\S*\s*(?:عراقي\S*\s*)?مقابل\s*(?:كل\s*)?100\s*دولار/, 5e4, 5e5],
    // Wholesale on Al-Nahr Street, for a mithqal (five grams).
    gold: [/ذهب/, /شارع النهر/, RegExp('الخليجي[^.]{0,70}?' + K), 2e5, 5e6],
    iraqi: [/ذهب/, /شارع النهر/, RegExp('الذهب\\s*العراقي[^.]{0,60}?' + K), 2e5, 5e6],
    g18: [/ذهب/, /شارع النهر/, RegExp('عيار\\s*18[^.]{0,30}?' + K), 2e5, 5e6],
    ounce: [/ذهب/, /للأونصة|للأوقية/, RegExp('الذهب في المعاملات الفورية.{0,70}?(\\d{4,5}(?:\\.\\d+)?)\\s*دولار'), 1000, 20000],
    silver: [/ذهب|فضة/, /للأونصة|للأوقية/, RegExp('الفضة.{0,70}?(\\d{2,3}(?:\\.\\d+)?)\\s*دولار'), 10, 500],
    brent: [/نفط|برنت/, /للبرميل/, RegExp('برنت(?:(?!البصرة|تكساس).){0,110}?(\\d{2,3}(?:\\.\\d+)?)\\s*دولار'), 15, 300],
    basra: [/نفط/, /للبرميل/, RegExp('خام البصرة المتوسط.{0,40}?(\\d{2,3}(?:\\.\\d+)?)\\s*دولار'), 15, 300]
  };
  const day = t => Math.floor((t + 3 * 36e5) / 864e5), DAYS = 4 * 864e5;
  function add(state, k, at, v) { const a = state[k] ??= []; if (a.some(x => x[0] === at)) return; a.push([at, v]); a.sort((x, y) => x[0] - y[0]); if (a.length > 12) a.splice(0, a.length - 12) }
  function read(xml, state = {}) {
    for (const [item] of String(xml).matchAll(/<item[\s>][\s\S]*?<\/item>/g)) {
      const one = n => (item.match(RegExp('<' + n + '[^>]*>([\\s\\S]*?)</' + n + '>')) || [])[1] || '', at = Date.parse(one('pubDate')), h = plain(one('title')), b = plain(one('description'));
      if (isNaN(at)) continue;
      for (const k in rules) { const [title, body, find, low, high] = rules[k]; if (!title.test(h) || !body.test(b)) continue; const m = b.match(find); if (!m) continue; const v = m.length > 2 ? (m[1] ? 1e6 : 0) + m[2] * 1000 : +m[1]; if (v >= low && v <= high) add(state, k, at, v) }
    }
    return state;
  }
  /* The euro, pound and lira against the dollar, from the European Central Bank. */
  function money(json, state = {}) { const j = JSON.parse(json), at = Date.parse(j.date + 'T15:00:00Z'); for (const k of ['EUR', 'GBP', 'TRY']) if (j.rates?.[k] > 0) add(state, k, at, j.rates[k]); return state }
  /* The newest reading of k at or before a time, but none older than two weeks. */
  const at = (state, k, t) => { const a = (state[k] || []).filter(x => x[0] <= t && t - x[0] < 14 * 864e5); return a[a.length - 1] };
  const dinar = { EUR: 1, GBP: 1, TRY: 1 };
  function price(state, k, t) {
    const from = k === 'gram' || k === 'mithqal' ? 'gold' : k === 'iraqig' ? 'iraqi' : k === 'g18g' ? 'g18' : k === 'silverg' ? 'silver' : k, a = at(state, from, t); if (!a) return null;
    if (k === 'gram' || k === 'iraqig' || k === 'g18g') return [a[0], a[1] / 5];
    const usd = at(state, 'usd', t);
    if (k === 'silverg') return usd && [a[0], a[1] / 31.1035 * usd[1] / 100];
    if (dinar[k]) return usd && [a[0], usd[1] / 100 / a[1]];
    return a;
  }
  const show = [
    ['usd', '100 دولار', '100 US dollars', 0], ['gram', 'غرام الذهب عيار 21', 'Gold gram, 21 carat', 0], ['mithqal', 'مثقال الذهب عيار 21', 'Gold mithqal, 21 carat', 0], ['iraqig', 'غرام الذهب العراقي 21', 'Iraqi gold gram, 21 carat', 0], ['g18g', 'غرام الذهب عيار 18', 'Gold gram, 18 carat', 0],
    ['silverg', 'غرام الفضة', 'Silver gram', 0], ['EUR', 'اليورو', 'Euro', 0], ['GBP', 'الباوند', 'British pound', 0], ['TRY', 'الليرة التركية', 'Turkish lira', 0],
    ['basra', 'برميل نفط البصرة', 'Basra oil barrel', 1], ['brent', 'برميل نفط برنت', 'Brent oil barrel', 1], ['ounce', 'أونصة الذهب', 'Gold ounce', 1], ['silver', 'أونصة الفضة', 'Silver ounce', 1]];
  function list(state, lang, now = Date.now()) {
    return show.map(([k, ar, en, dollars]) => {
      const p = price(state, k, now); if (!p) return null;
      // The last reading of an earlier day.
      const o = price(state, k, (day(p[0])) * 864e5 - 3 * 36e5 - 1), step = dollars || p[1] < 100 ? 100 : p[1] < 5000 ? 1 : 1 / 50, r = x => Math.round(x * step) / step, v = r(p[1]), was = o && p[0] - o[0] < DAYS ? r(o[1]) : v;
      const n = x => x.toLocaleString('en-US', { minimumFractionDigits: step === 100 && x % 1 ? 2 : 0, maximumFractionDigits: 2 });
      return { k, label: lang === 'ar' ? ar : en, value: dollars ? '$' + n(v) : n(v) + (lang === 'ar' ? ' دينار' : ' IQD'), move: Math.sign(r(v - was)), by: n(Math.abs(v - was)), at: p[0] };
    }).filter(Boolean);
  }
  return { FEED, MONEY, read, money, list };
})();
if (typeof module !== 'undefined') module.exports = NPPrices;
