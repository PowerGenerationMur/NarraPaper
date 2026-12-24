// Puts the recordings together in voice/: the ones kept from before, and the new ones in new/. Drops what is older than three days or beyond the size limit.
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
const DAYS = 3, MOST = 500e6, json = f => existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) : {};
mkdirSync('voice', { recursive: true });
let all = json('voice/index.json'); const before = Object.keys(all).length;
for (const d of existsSync('new') ? readdirSync('new') : []) for (const f of readdirSync('new/' + d)) {
  if (f.endsWith('.json')) Object.assign(all, json(`new/${d}/${f}`)); else copyFileSync(`new/${d}/${f}`, 'voice/' + f);
}
let size = 0; const kept = {};
for (const [k, v] of Object.entries(all).sort((a, b) => b[1].at - a[1].at)) {
  const f = `voice/${k}.mp3`; if (!existsSync(f) || Date.now() / 1000 - v.at > DAYS * 86400) continue;
  size += statSync(f).size; if (size > MOST) break; kept[k] = v;
}
for (const f of readdirSync('voice')) if (f.endsWith('.mp3') && !kept[f.slice(0, -4)]) rmSync('voice/' + f);
writeFileSync('voice/index.json', JSON.stringify(kept));
console.log(`${Object.keys(kept).length} recordings (${before} before), ${Math.round(size / 1e6)} MB`);
