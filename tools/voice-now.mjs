// For now.yml: the stories that have just come in, as the app words them, so that their recordings have the right names.
// Usage: voice-now.mjs list ID,ID (without an id the newest story, for a test); voice-now.mjs pack, after voice.py join: up/ gets each recording and what the app must know about it.
import { appendFileSync, copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const [, , what, ids = ''] = process.argv, A = 'app/src/main/assets/', json = f => JSON.parse(readFileSync(f, 'utf8'));
if (what === 'list') {
  const { JSDOM } = createRequire(import.meta.url)('jsdom'), { window: w } = new JSDOM('', { url: 'https://narrapaper.invalid/', runScripts: 'outside-only' }), feeds = json(A + 'feeds.json').filter(f => f.alert && f.agreed);
  w.console.log = () => { }; w.fetch = async f => ({ ok: f === 'feeds.json', json: async () => feeds });
  w.NP_WEB = { get: async (id, url) => { try { const r = await fetch(url, { headers: { 'user-agent': 'Mozilla/5.0 (Android) NarraPaper/1.0' }, signal: AbortSignal.timeout(20000) }); if (!r.ok) throw Error('HTTP ' + r.status); w.NP_LIVE.got(id, true, await r.text()) } catch (e) { w.NP_LIVE.got(id, false, e.message) } }, head() { } };
  w.eval(readFileSync(A + 'breaking.js', 'utf8') + ';window.NPBreaking=NPBreaking'); w.eval(readFileSync(A + 'native.js', 'utf8'));
  const { stories } = await w.NP_LIVE.refresh(() => { }), want = ids.split(',').filter(Boolean), mine = want.length ? stories.filter(s => want.includes(s.id)) : stories.filter(s => s.ar).slice(0, 1);
  const todo = mine.map(s => { const lang = s.ar ? 'ar' : 'en', lines = [s[lang].h, ...s[lang].body]; return { id: s.id, key: w.NP_LIVE.clip(lang, lines), lang, lines, region: s.region === 'iraq' ? 'iraq' : 'world', time: Date.parse(s.time), pic: s.photo?.url || null } });
  writeFileSync('voice-todo.json', JSON.stringify(todo));
  const ar = todo.filter(x => x.lang === 'ar'), letters = ar.reduce((n, x) => n + x.lines.join('').length, 0), parts = Math.min(12, Math.ceil(letters / 110)), jobs = [...Array(parts)].map((_, part) => ({ lang: 'ar', part, parts })); if (ar.length < todo.length) jobs.push({ lang: 'en', part: 0, parts: 1 });
  console.log(`${todo.length} of ${want.length || 1} stories, ${letters} Arabic letters, ${jobs.length} machines`); if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, `jobs=${JSON.stringify(jobs)}\nany=${jobs.length > 0}\n`);
} else {
  const made = {}; mkdirSync('up', { recursive: true });
  for (const d of readdirSync('new')) for (const f of readdirSync('new/' + d)) if (f === 'ar.json' || /^en-\d+\.json$/.test(f)) for (const [k, v] of Object.entries(json(`new/${d}/${f}`))) if (existsSync(`new/${d}/${k}.mp3`)) { copyFileSync(`new/${d}/${k}.mp3`, `up/${k}.mp3`); made[k] = v }
  for (const x of json('voice-todo.json')) if (made[x.key]) writeFileSync(`up/${x.key}.json`, JSON.stringify({ ...made[x.key], id: x.id, h: x.lines[0], region: x.region, time: x.time, pic: x.pic }));
  console.log(Object.keys(made).length + ' recordings are ready');
}
