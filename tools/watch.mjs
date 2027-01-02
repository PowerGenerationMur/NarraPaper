// Looks for breaking news every minute and a half and sends it to phones that use the web version. Android's app looks by itself.
// Every new story of an agency that agreed is read aloud at once (now.yml). Only what is breaking goes to the phones, and once a day a reminder.
// The recordings of the last two days are in the release "now"; now.json there lists them, and only this writes it.
// It also starts the refresh of the site (web.yml), at once when something is breaking.
// Usage: watch.mjs MINUTES. With DRY=1 nothing is sent or started.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { keys } from './alert-keys.mjs';
import { id, list, send } from './phones.mjs';
const B = createRequire(import.meta.url)('../app/src/main/assets/breaking.js'), feeds = JSON.parse(readFileSync('app/src/main/assets/feeds.json', 'utf8')).filter(f => f.alert);
const EVERY = 9e4, DRY = !!process.env.DRY, key = keys(process.env.SIGNING_KEY), end = Date.now() + process.argv[2] * 6e4, sleep = ms => new Promise(r => setTimeout(r, ms));
const kept = new Map(), sent = existsSync('told.json') ? JSON.parse(readFileSync('told.json', 'utf8')) : {}, REPO = process.env.GITHUB_REPOSITORY;
const gh = (...a) => execFileSync('gh', a, { encoding: 'utf8', timeout: 30000, maxBuffer: 1 << 26 });
/* A feed that has not changed is not sent again, which spares the outlets. */
async function page(f) {
  const old = kept.get(f.url), h = { 'user-agent': 'Mozilla/5.0 (Android) NarraPaper/1.0', ...(old?.tag && { 'if-none-match': old.tag }), ...(old?.date && { 'if-modified-since': old.date }) };
  try {
    const r = await fetch(f.url, { headers: h, signal: AbortSignal.timeout(20000) }); if (r.status === 304) return { feed: f, text: old.text };
    if (!r.ok) throw Error('HTTP ' + r.status); const text = await r.text(); kept.set(f.url, { text, tag: r.headers.get('etag'), date: r.headers.get('last-modified') }); return { feed: f, text };
  } catch (e) { console.log('missed', f.name, f.lang, e.cause?.code || e.message); return null }
}
/* What was sent before is kept in told.json, which the workflow hands on to the next machine. */
const told = t => (sent[t] ??= []).filter(x => Date.now() - x.at < 864e5);
/* Recordings of the newest stories. */
const DOWN = `https://github.com/${REPO}/releases/download/now/`, json = async f => { const r = await fetch(DOWN + f + '?' + Date.now(), { signal: AbortSignal.timeout(20000) }); if (!r.ok) throw Error(f + ': HTTP ' + r.status); return r.json() };
const asked = sent.asked ??= {}; let now = null;
function order(pages) {
  const have = new Set(Object.values(now || {}).map(x => x.id));
  const wanted = pages.filter(p => p.feed.agreed).flatMap(p => { try { return B.parse(p.text, p.feed) } catch { return [] } }).filter(s => Date.now() - s.time < 55 * 6e4).filter(s => { const o = asked[s.id], x = B.hash(s.h + s.text); return !o || (o.n < 3 && (o.x !== x || (now && Date.now() - o.last > 18 * 6e4 && !have.has(s.id)))) });
  /* A story whose words were changed is read again, and one whose recording has not come after a quarter of an hour. */
  for (let i = 0; i < wanted.length; i += 3) {
    const a = wanted.slice(i, i + 3); console.log('READ', a.map(s => s.id).join()); if (!DRY && key) gh('workflow', 'run', 'now.yml', '-R', REPO, '-f', 'stories=' + a.map(s => s.id).join());
    for (const s of a) asked[s.id] = { at: asked[s.id]?.at ?? Date.now(), x: B.hash(s.h + s.text), n: (asked[s.id]?.n ?? 0) + 1, last: Date.now() };
  }
  if (wanted.length && !DRY) writeFileSync('told.json', JSON.stringify(sent));
  for (const k in asked) if (Date.now() - asked[k].last > 2 * 864e5) delete asked[k];
}
async function collect() {
  if (now && !Object.values(asked).some(x => Date.now() - x.last < 5e6)) return;
  let r; try { r = JSON.parse(gh('api', `repos/${REPO}/releases/tags/now`)) } catch (e) { if (/HTTP 404|Not Found/i.test(String(e.stderr) + e.message)) { now ??= {}; return } throw e }
  const have = new Set(r.assets.map(a => a.name)); now ??= have.has('now.json') ? await json('now.json') : {}; let changed = false;
  for (const a of r.assets) {
    const k = a.name.match(/^(\w+)\.json$/)?.[1]; if (!k || k === 'now') continue;
    // One that is newer than what the list says was read again: its times are others.
    if ((!now[k] || (now[k].up ? now[k].up !== a.updated_at : Date.parse(a.updated_at) / 1000 - now[k].at > 400)) && have.has(k + '.mp3')) { now[k] = { ...await json(a.name), up: a.updated_at }; changed = true; console.log('RECORDED', now[k].id, Math.round((Date.now() - (asked[now[k].id]?.at ?? Date.now())) / 6e4), 'minutes after it came') }
  }
  /* GitHub takes a thousand files in a release, two for each recording. */
  const old = Object.keys(now).sort((a, b) => now[b].at - now[a].at).filter((k, i) => i >= 420 || Date.now() / 1000 - now[k].at > 2 * 86400).slice(-10); for (const k of old) { delete now[k]; changed = true }
  if (changed) { writeFileSync('now.json', JSON.stringify(now)); gh('release', 'upload', 'now', 'now.json', '-R', REPO, '--clobber') }
  for (const k of old) for (const a of r.assets) if (a.name === k + '.mp3' || a.name === k + '.json') gh('api', '-X', 'DELETE', `repos/${REPO}/releases/assets/${a.id}`);
}
async function look() {
  const pages = (await Promise.all(feeds.map(page))).filter(Boolean); let news = 0, phones = null;
  try { order(pages) } catch (e) { console.log('::warning::now.yml: ' + String(e.message).slice(0, 200)) }
  if (!DRY && key) try { await collect() } catch (e) { console.log('::warning::recordings: ' + String(e.message).slice(0, 200)) }
  for (const lang of ['ar', 'en']) for (const mode of ['all', 'world']) {
    const t = `${lang}-${mode}`, { alerts, read: n } = B.check(pages, mode, lang, told(t), Date.now());
    if (mode === 'all') console.log(new Date().toISOString().slice(11, 16), lang, n, 'headlines');
    for (const alert of alerts) {
      const d = { ...alert, outlets: alert.outlets.length, lang };
      /* A push may weigh four thousand bytes. The page asks for the words that don't fit. */
      if (Buffer.byteLength(JSON.stringify(d)) > 3700) delete d.text; console.log('BREAKING', t, JSON.stringify({ ...d, text: undefined })); news++;
      sent[t] = [...told(t), { h: alert.h, at: Date.now() }];
      if (DRY || !key) continue;
      writeFileSync('told.json', JSON.stringify(sent));
      const to = (phones ??= await list(key)).filter(p => p.lang === lang && p.mode === mode), ok = await Promise.all(to.map(p => send(p, d, key).catch(e => { console.log('::warning::' + e.message); return false })));
      console.log(`sent to ${ok.filter(Boolean).length} of ${to.length} phones, ${to.filter((p, i) => ok[i] && p.endpoint.includes('apple')).length} of them Apple's`);
    }
  }
  return news;
}
/* A phone that signed up at the site gets a first notification, once. */
async function welcome() {
  const done = sent.phones ??= {};
  for (const p of await list(key)) if (p.site && done[id(p)] !== p.lang + p.mode) {
    const ok = await send(p, { welcome: true, lang: p.lang }, key).catch(() => false); console.log(`Phone ${id(p)}, ${p.lang} ${p.mode}: ${ok ? 'welcomed' : 'NOT REACHED'}`);
    if (ok) { done[id(p)] = p.lang + p.mode; writeFileSync('told.json', JSON.stringify(sent)) }
  }
}
/* When the page itself has changed, the phones hear of a new version, at most once an hour. It starts by itself as soon as the app is opened (web/web.js). */
const SITE = JSON.parse(readFileSync('tools/site.json', 'utf8')).address;
async function version() {
  const r = await fetch(SITE + 'build.json', { signal: AbortSignal.timeout(20000) }); if (!r.ok) throw Error('HTTP ' + r.status);
  const { id: build } = await r.json(), last = sent.build; if (!build || last?.id === build || (last && Date.now() - last.at < 36e5)) return;
  sent.build = { id: build, at: Date.now() }; writeFileSync('told.json', JSON.stringify(sent)); if (!last) return;
  const say = { ar: ['تحديث جديد', 'نزلت نسخة جديدة من NarraPaper. افتح التطبيق وتشتغل وحدها.'], en: ['New version', 'A new version of NarraPaper is out. Open the app and it starts by itself.'] }, to = await list(key);
  const ok = await Promise.all(to.map(p => send(p, { update: true, id: 'update', title: say[p.lang][0], h: say[p.lang][1], lang: p.lang, time: Date.now() }, key).catch(() => false)));
  console.log(`VERSION ${build}: sent to ${ok.filter(Boolean).length} of ${to.length} phones`);
}
/* Once a day, at seven in the evening in Baghdad, every phone is invited to the news of the day. The words are the publisher's own; Alerts.java has the same. */
async function daily() {
  const t = new Date(Date.now() + 3 * 36e5), day = t.toISOString().slice(0, 10), h = t.getUTCHours(); if (h < 19 || h >= 22 || sent.daily === day) return;
  const to = await list(key); sent.daily = day; writeFileSync('told.json', JSON.stringify(sent));
  const say = { ar: ['تفضلوا أغاتي!', 'أدخلوا على التطبيق واستمعوا للاخبار الي تهمكم اليوم!'], en: ['Welcome!', 'Open the app and listen to the news that matters to you today!'] };
  const ok = await Promise.all(to.map(p => send(p, { update: true, id: 'daily', title: say[p.lang][0], h: say[p.lang][1], lang: p.lang, time: Date.now() }, key).catch(() => false)));
  console.log(`DAILY ${day}: sent to ${ok.filter(Boolean).length} of ${to.length} phones`);
}
/* The site is refreshed ten minutes after the last refresh ended, or as soon as something breaks. */
function refresh(now) {
  const w = JSON.parse(gh('api', `repos/${REPO}/actions/workflows/web.yml/runs?branch=main&per_page=5`)).workflow_runs;
  if (w.some(x => x.status !== 'completed') && !(now && !w.some(x => x.status !== 'completed' && x.status !== 'in_progress'))) return;
  if (!now && w[0] && Date.now() - Date.parse(w[0].updated_at) < 6e5) return;
  gh('workflow', 'run', 'web.yml', '-R', REPO); console.log('The site is being refreshed');
}
let fine = 0, wrong = 0;
do {
  const began = Date.now(); let news = 0;
  try { news = await look(); fine++ } catch (e) { wrong++; console.log('::warning::' + e.message) }
  if (!DRY && key) try { await welcome() } catch (e) { console.log('::warning::welcome: ' + String(e.message).slice(0, 200)) }
  if (!DRY && key) try { await version() } catch (e) { console.log('::warning::version: ' + String(e.message).slice(0, 200)) }
  if (!DRY && key) try { await daily() } catch (e) { console.log('::warning::daily: ' + String(e.message).slice(0, 200)) }
  if (!DRY) try { refresh(news) } catch (e) { console.log('::warning::refresh: ' + String(e.message).slice(0, 200)) }
  if (Date.now() + EVERY > end) break;
  await sleep(Math.max(1000, EVERY - (Date.now() - began)));
} while (true);
console.log(`${fine} looks, ${wrong} failed`); if (!fine) process.exit(1);
