// The app tells a story shorter than it did until 28 December 2026. Recordings of the long version are cut at the same sentence, so that
// the news does not fall silent until everything has been read again. This can go once the three days that recordings are kept have passed.
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const { JSDOM } = createRequire(import.meta.url)('jsdom'), read = f => readFileSync('dist/' + f, 'utf8'), map = JSON.parse(read('feeds/index.json')), now = read('native.js');
const before = now.replace('const LONG = 650', 'const LONG = 1500').replace('f.open || f.agreed ? most(all0)', 'f.open ? all0 : f.agreed ? most(all0)'); if (before === now) throw Error('nothing to compare');
const look = async code => {
  const { window: w } = new JSDOM('', { url: 'https://narrapaper.invalid/', runScripts: 'outside-only' }); w.console.log = () => { };
  w.fetch = async f => ({ ok: true, json: async () => JSON.parse(read(f)) }); w.NP_WEB = { get: (id, url) => queueMicrotask(() => map[url] ? w.NP_LIVE.got(id, true, read(map[url])) : w.NP_LIVE.got(id, false, 'missing')), head() { } };
  w.eval(read('breaking.js') + ';window.NPBreaking=NPBreaking'); w.eval(code); const o = new Map();
  for (const s of (await w.NP_LIVE.refresh(() => { })).stories) for (const l of ['ar', 'en']) if (s[l]) { const a = [s[l].h, ...s[l].body]; o.set(l + s.id, [w.NP_LIVE.clip(l, a), a]) } return o;
};
const all = JSON.parse(readFileSync('voice/index.json', 'utf8')), long = await look(before), short = await look(now); let made = 0;
for (const [id, [key, a]] of short) {
  const [old, b] = long.get(id) || [], x = all[old]; if (all[key] || !x || a.length >= b.length || x.t.length !== b.length + 1 || a.some((l, i) => l !== b[i]) || !existsSync(`voice/${old}.mp3`)) continue;
  execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-i', `voice/${old}.mp3`, '-t', String(x.t[a.length]), '-c', 'copy', `voice/${key}.mp3`]); all[key] = { ...x, t: x.t.slice(0, a.length + 1) }; made++;
}
writeFileSync('voice/index.json', JSON.stringify(all)); console.log(`${made} recordings made shorter`);
