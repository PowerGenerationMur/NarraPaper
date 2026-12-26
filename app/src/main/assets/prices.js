/* Prices for the moving strip: the dollar in Baghdad's market, and gold and silver at that dollar.
   Their sources allow this use (see Credits in README.md). World prices of gold and silver are live, the dollar is set by Baghdad's market on working days.
   A state is {key: [[time, value], ...]}, newest last, so that the strip can say if a price went up or down. */
const NPPrices = (() => {
  const DOLLAR = 'https://raw.githubusercontent.com/HusseinKh90/Iraq-parallel-exchange-rate/main/data/daily_fx.csv', METALS = { xau: 'https://api.gold-api.com/price/XAU', xag: 'https://api.gold-api.com/price/XAG' };
  const HOUR = 36e5, DAY = 24 * HOUR, OUNCE = 31.1035, day = t => Math.floor((t + 3 * HOUR) / DAY), from = d => d * DAY - 3 * HOUR;
  /* One reading for each day in Baghdad: a newer one takes the place of the last. */
  function add(state, k, at, v) { const a = (state[k] ??= []).filter(x => day(x[0]) !== day(at) || x[0] > at); a.push([at, v]); a.sort((x, y) => x[0] - y[0]); state[k] = a.filter((x, i) => !a[i + 1] || day(a[i + 1][0]) !== day(x[0])).slice(-8); return state }
  /* Dinars for a dollar, as the market opened (about 10:30 in Baghdad) and closed. */
  function dollar(csv, state = {}, now = Date.now()) {
    const [head, ...rows] = String(csv).trim().split(/\r?\n/).map(l => l.split(',')), c = n => head.indexOf(n), [d, o, z] = [c('date'), c('baghdad_open'), c('baghdad_close')];
    if (d < 0 || o < 0 || z < 0) throw Error('no dollar in this file');
    for (const r of rows.slice(-8)) { const t = Date.parse(r[d] + 'T00:00:00Z'), v = +r[z] || +r[o], at = t + (+r[z] ? 14 : 8) * HOUR; if (!isNaN(t) && v > 500 && v < 5000) add(state, 'usd', Math.min(at, now), v) }
    return state;
  }
  /* Dollars for an ounce, now. */
  function metal(k, json, state = {}) { const j = JSON.parse(json), at = Date.parse(j.updatedAt), [low, high] = k === 'xau' ? [500, 50000] : [5, 2000]; if (j.symbol?.toLowerCase() !== k || isNaN(at) || !(j.price > low && j.price < high)) throw Error('no price of ' + k); return add(state, k, at, j.price) }
  /* A phone that has no reading of an earlier day asks for yesterday's, to know what went up. */
  const early = (state, now = Date.now()) => (state.xau || []).some(x => day(x[0]) < day(now) && now - x[0] < 4 * DAY) ? '' : `https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@${new Date(from(day(now)) + 2 * HOUR).toISOString().slice(0, 10)}/v1/currencies/usd.min.json`;
  function yesterday(json, state = {}, now = Date.now()) { const u = JSON.parse(json).usd; for (const k of ['xau', 'xag']) if (u[k] > 0) add(state, k, from(day(now)) - HOUR, 1 / u[k]); return state }
  /* The newest reading of k at or before a time, but none older than two weeks. */
  const at = (state, k, t) => { const a = (state[k] || []).filter(x => x[0] <= t && t - x[0] < 14 * DAY); return a[a.length - 1] };
  const show = [
    ['usd', '100 دولار', '100 US dollars', 'usd', 100], ['gram', 'غرام الذهب عيار 21', 'Gold gram, 21 carat', 'xau', 21 / 24], ['mithqal', 'مثقال الذهب عيار 21', 'Gold mithqal, 21 carat', 'xau', 5 * 21 / 24],
    ['g18', 'غرام الذهب عيار 18', 'Gold gram, 18 carat', 'xau', 18 / 24], ['silver', 'غرام الفضة', 'Silver gram', 'xag', 1]];
  function price(state, k, times, t) { const usd = at(state, 'usd', t); if (!usd) return null; if (k === 'usd') return [usd[0], usd[1] * times]; const m = at(state, k, t); return m && [Math.max(m[0], usd[0]), m[1] / OUNCE * times * usd[1]] }
  function list(state, lang, now = Date.now()) {
    return show.map(([k, ar, en, src, times]) => {
      const p = price(state, src, times, now); if (!p) return null;
      // The last reading of an earlier day.
      const o = price(state, src, times, from(day(p[0])) - 1), step = p[1] < 5000 ? 1 : 50, r = x => Math.round(x / step) * step, v = r(p[1]), was = o && p[0] - o[0] < 5 * DAY ? r(o[1]) : v, n = x => x.toLocaleString('en-US');
      return { k, label: lang === 'ar' ? ar : en, value: n(v) + (lang === 'ar' ? ' دينار' : ' IQD'), move: Math.sign(v - was), by: n(Math.abs(v - was)), at: p[0] };
    }).filter(Boolean);
  }
  return { DOLLAR, METALS, dollar, metal, early, yesterday, list };
})();
if (typeof module !== 'undefined') module.exports = NPPrices;
