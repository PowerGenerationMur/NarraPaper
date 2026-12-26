// The strip of prices, against files in the form its sources use.
import { createRequire } from 'node:module';
const P = createRequire(import.meta.url)('../app/src/main/assets/prices.js');
let bad = 0; const ok = (n, c, x = '') => { console.log(c ? 'ok  ' : 'FAIL', n, c ? '' : JSON.stringify(x)); if (!c) bad++ };
const now = Date.parse('2026-12-24T17:00:00Z'), csv = 'date,baghdad_open,baghdad_close,basra_open,basra_close\n2026-12-22,1682.25,1681.25,1,1\n2026-12-23,1682.5,1680,1,1\n2026-12-24,1683,1685,,\n';
const metal = (s, p, t) => JSON.stringify({ symbol: s, price: p, updatedAt: t }), s = P.dollar(csv, {}, now);
ok('yesterday is asked for once', P.early(s, now) === 'https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@2026-12-23/v1/currencies/usd.min.json', P.early(s, now));
P.yesterday(JSON.stringify({ usd: { xau: 1 / 3600, xag: 1 / 43 } }), s, now); ok('and not again', P.early(s, now) === '');
P.metal('xau', metal('XAU', 3650, '2026-12-24T16:00:00Z'), s); P.metal('xau', metal('XAU', 3640, '2026-12-24T16:59:00Z'), s); P.metal('xag', metal('XAG', 42.5, '2026-12-24T16:59:00Z'), s);
const L = Object.fromEntries(P.list(s, 'en', now).map(x => [x.k, x]));
ok('dollar', L.usd.value === '168,500 IQD' && L.usd.move === 1 && L.usd.by === '500', L.usd);
ok('gold by the gram and mithqal', L.gram.value === '172,550 IQD' && L.gram.move === 1 && L.mithqal.value === '862,700 IQD', [L.gram, L.mithqal]);
ok('18 carat', L.g18.value === '147,900 IQD', L.g18);
ok('silver went down', L.silver.value === '2,302 IQD' && L.silver.move === -1, L.silver);
ok('only what was asked for', Object.keys(L).join() === 'usd,gram,mithqal,g18,silver', Object.keys(L));
ok('Arabic', P.list(s, 'ar', now)[0].value === '168,500 دينار');
ok('the opening price while the market is open', P.list(P.dollar(csv.replace('1683,1685', '1683,'), {}, now), 'en', now)[0].value === '168,300 IQD');
for (let i = 0; i < 40; i++) P.metal('xau', metal('XAU', 3640 + i, new Date(now + i * 6e4).toISOString()), s); ok('a day keeps one reading', s.xau.length === 2, s.xau);
ok('old prices are not shown', !P.list(s, 'en', now + 20 * 864e5).length);
for (const f of [() => P.dollar('<html>', {}), () => P.metal('xau', '{}'), () => P.metal('xau', metal('XAU', 3, '2026-12-24T16:00:00Z'))]) { let t = false; try { f() } catch { t = true } ok('a broken answer is refused', t) }
process.exit(bad ? 1 : 0);
