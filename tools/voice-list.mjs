// Lists the stories the announcers should read, the most important first. It runs the app's own reader of the feeds on dist,
// so the text of a story, and the name of its recording, are the same here and on the phone.
import { appendFileSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const { JSDOM } = createRequire(import.meta.url)('jsdom');
const read = f => readFileSync('dist/' + f, 'utf8'), map = JSON.parse(read('feeds/index.json'));
const { window: w } = new JSDOM('', { url: 'https://narrapaper.invalid/', runScripts: 'outside-only' });
w.console.log = () => { };
w.fetch = async f => ({ json: async () => JSON.parse(read(f)) });
w.NP_WEB = { get: (id, url) => queueMicrotask(() => map[url] ? w.NP_LIVE.got(id, true, read(map[url])) : w.NP_LIVE.got(id, false, 'missing')), head() { } };
w.eval(read('breaking.js') + ';window.NPBreaking=NPBreaking'); w.eval(read('native.js'));
const { stories } = await w.NP_LIVE.refresh(() => { }), now = Date.now(), DAY = 864e5, out = [];
for (const lang of ['ar', 'en']) for (const region of ['iraq', 'world']) {
  stories.filter(s => s[lang] && (region === 'iraq') === (s.region === 'iraq') && now - Date.parse(s.time) < 3 * DAY)
    .forEach((s, i) => { const lines = [s[lang].h, ...s[lang].body]; out.push({ key: w.NP_LIVE.clip(lang, lines), lang, lines, turn: s.breaking ? i - 1000 : i }) });
}
out.sort((a, b) => a.turn - b.turn);
const want = [...new Map(out.map(x => [x.key, x])).values()];
const have = existsSync('voice/index.json') ? JSON.parse(readFileSync('voice/index.json', 'utf8')) : {}, version = JSON.parse(readFileSync('tools/voice-version.json', 'utf8')), todo = want.filter(x => (have[x.key]?.v ?? 1) < version[x.lang] || !have[x.key]);
writeFileSync('voice-todo.json', JSON.stringify(todo));
if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, `todo=${todo.length}\n`);
console.log(`${todo.length} of ${want.length} still need a recording`);
for (const l of ['ar', 'en']) { const a = want.filter(x => x.lang === l), n = a.reduce((t, x) => t + x.lines.join(' ').length, 0); console.log(`${l}: ${a.length} stories, ${n} letters, about ${Math.round(n / (l === 'ar' ? 10 : 13) / 60)} minutes`) }
