// Puts the recordings together in voice/: the ones kept from before, and the new ones in new/. Drops what the news has not needed for three days (voice-want.json, from voice-list.mjs), and what is beyond the size limit.
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
const DAYS = 3, MOST = 500e6, json = f => existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) : {};
mkdirSync('voice', { recursive: true });
let all = json('voice/index.json'); const before = Object.keys(all).length;
for (const d of existsSync('new') ? readdirSync('new') : []) for (const f of readdirSync('new/' + d)) {
  // What now.yml read and the site has read again since (voice-list.mjs) stays as it is.
  if (d === 'now') { if (f === 'now.json') for (const [k, x] of Object.entries(json('new/now/now.json'))) if (existsSync(`new/now/${k}.mp3`) && !(all[k]?.at > x.at || all[k]?.at === x.at && all[k].s && !x.s)) { all[k] = x; copyFileSync(`new/now/${k}.mp3`, `voice/${k}.mp3`) } continue }
  if (f.endsWith('.json')) Object.assign(all, json(`new/${d}/${f}`)); else copyFileSync(`new/${d}/${f}`, 'voice/' + f);
}
// Recordings by an earlier announcer go, so that a language never has two voices. voice-kept.json names the older Arabic ones that were found to be
// in the owner's voice in every line on 28 December 2026; they stay until the new readings take their place. It can go when they are older than the three days that recordings are kept.
for (const k of [json('tools/voice-kept.json')].flat()) if (all[k]) all[k].v = Math.max(all[k].v ?? 1, 8.5);
const since = json('tools/voice-version.json').sameAnnouncerSince; for (const k in all) if ((all[k].v ?? 1) < since[k.slice(0, 2)]) delete all[k];
const wanted = json('voice-want.json'); if (Array.isArray(wanted)) for (const k of wanted) if (all[k]) all[k].seen = Math.round(Date.now() / 1000);
let size = 0; const kept = {};
for (const [k, v] of Object.entries(all).sort((a, b) => (b[1].seen ?? b[1].at) - (a[1].seen ?? a[1].at))) {
  const f = `voice/${k}.mp3`; if (!existsSync(f) || Date.now() / 1000 - (v.seen ?? v.at) > DAYS * 86400) continue;
  size += statSync(f).size; if (size > MOST) break; kept[k] = v;
}
for (const f of readdirSync('voice')) if (f.endsWith('.mp3') && !kept[f.slice(0, -4)]) rmSync('voice/' + f);
writeFileSync('voice/index.json', JSON.stringify(kept));
console.log(`${Object.keys(kept).length} recordings (${before} before), ${Math.round(size / 1e6)} MB`);
