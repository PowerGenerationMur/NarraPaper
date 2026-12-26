// Shows what the strip of prices would say now. Fails when the dollar or gold can't be read.
import { createRequire } from 'node:module';
const P = createRequire(import.meta.url)('../app/src/main/assets/prices.js'), s = {};
const get = async u => { const r = await fetch(u, { headers: { 'user-agent': 'Mozilla/5.0 (Android) NarraPaper/1.0' }, signal: AbortSignal.timeout(20000) }); if (!r.ok) throw Error(`HTTP ${r.status}`); return r.text() }, 
  // A source may have a bad moment: three tries.
  go = async f => { for (let i = 0; ; i++) try { return await f() } catch (e) { console.log('::warning::' + e.message); if (i === 2) return; await new Promise(r => setTimeout(r, 15e3)) } };
await go(async () => P.dollar(await get(P.DOLLAR), s)); for (const k in P.METALS) await go(async () => P.metal(k, await get(P.METALS[k]), s)); await go(async () => P.yesterday(await get(P.early({})), s));
const list = P.list(s, 'en'); for (const x of list) console.log(x.label, x.value, ['down', 'same', 'up'][x.move + 1], x.by, new Date(x.at).toISOString());
if (list.length < 5) process.exit(1);
