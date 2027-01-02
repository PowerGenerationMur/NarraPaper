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
const { stories } = await w.NP_LIVE.refresh(() => { }), now = Date.now(), out = [];
// The Iraqi outlets write a hundred stories a day, so only their last three days are read; of the others everything the app keeps.
const busy = new Set(JSON.parse(read('feeds.json')).filter(f => f.alert).map(f => f.name));
for (const lang of ['ar', 'en']) for (const region of ['iraq', 'world']) {
  stories.filter(s => s[lang] && (region === 'iraq') === (s.region === 'iraq') && !(busy.has(s.sources[0].name) && now - Date.parse(s.time) > 3 * 864e5))
    .forEach((s, i) => { const lines = [s[lang].h, ...s[lang].body]; out.push({ key: w.NP_LIVE.clip(lang, lines), lang, lines, now: busy.has(s.sources[0].name), time: Date.parse(s.time), id: s.id, region: region, pic: s.photo ? w.NPBreaking.hash(s.photo.url) : null, turn: s.breaking ? i - 1000 : i }) });
}
out.sort((a, b) => a.turn - b.turn);
const want = [...new Map(out.map(x => [x.key, x])).values()];
const have = existsSync('voice/index.json') ? JSON.parse(readFileSync('voice/index.json', 'utf8')) : {}, version = JSON.parse(readFileSync('tools/voice-version.json', 'utf8'));
writeFileSync('voice-car.json', JSON.stringify([...new Map(out.map(x => [x.lang + x.id, x])).values()].map(({ id, key, lang, region, time, pic, lines }) => ({ id, key, lang, region, time, pic, h: lines[0] }))));
/* After the announcer has learnt to read something better, the newest stories are read again (again in voice-version.json, seconds and milliseconds); the old recording serves until then. */
/* What has just come in is being read already (now.yml). */
const soon = process.env.GITHUB_EVENT_NAME === 'pull_request' ? Infinity : Date.now() - 30 * 6e4, again = version.again, todo = want.filter(x => ((have[x.key]?.v ?? 1) < version[x.lang] || !have[x.key] || (again && x.lang === 'ar' && x.time > again.since && have[x.key].at < again.at)) && !(x.now && x.time > soon));
writeFileSync('voice-todo.json', JSON.stringify(todo)); writeFileSync('voice-want.json', JSON.stringify(want.map(x => x.key)));
// As many machines as there is work for: Arabic is shared out by the line, English by the story. A pull request only tries one of each.
const test = process.env.GITHUB_EVENT_NAME === 'pull_request', of = l => todo.filter(x => x.lang === l), jobs = [];
for (const [lang, work, each, most] of [['ar', of('ar').reduce((n, x) => n + x.lines.length, 0), 3, 10], ['en', of('en').length, 4, 4]]) {
  const parts = Math.min(test ? 1 : most, Math.ceil(work / each)); for (let part = 0; part < parts; part++) jobs.push({ lang, part, parts });
}
if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, `todo=${todo.length}\njobs=${JSON.stringify(jobs)}\n`);
console.log(`${todo.length} of ${want.length} still need a recording`);
for (const l of ['ar', 'en']) { const a = want.filter(x => x.lang === l), n = a.reduce((t, x) => t + x.lines.join(' ').length, 0); console.log(`${l}: ${a.length} stories, ${n} letters, about ${Math.round(n / (l === 'ar' ? 10 : 13) / 60)} minutes`) }
