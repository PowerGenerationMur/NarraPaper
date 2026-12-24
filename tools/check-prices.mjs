// Shows what the strip of prices would say now. Fails when the dollar or gold can't be read, because then Shafaq News has changed its wording.
import { createRequire } from 'node:module';
const P = createRequire(import.meta.url)('../app/src/main/assets/prices.js');
const get = async u => { const r = await fetch(u, { headers: { 'user-agent': 'Mozilla/5.0 (Android) NarraPaper/1.0' }, signal: AbortSignal.timeout(20000) }); if (!r.ok) throw Error(`HTTP ${r.status}`); return r.text() };
const s = {};
try { P.read(await get(P.FEED), s) } catch (e) { console.log(`::warning::Shafaq News did not answer: ${e.message}`); process.exit(0) }
try { P.money(await get(P.MONEY), s) } catch (e) { console.log(`::warning::No other currencies: ${e.message}`) }
const list = P.list(s, 'en'); for (const x of list) console.log(x.label, x.value, ['down', 'same', 'up'][x.move + 1], x.by, new Date(x.at).toISOString());
if (!list.some(x => x.k === 'usd') || !list.some(x => x.k === 'gram')) process.exit(1);
