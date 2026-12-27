// Looks for breaking news every minute and a half and sends it to phones that use the web version. Android's app looks by itself.
// It also starts the refresh of the site (web.yml), at once when something is breaking.
// Usage: watch.mjs MINUTES. With DRY=1 nothing is sent or started.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { keys } from './alert-keys.mjs';
import { id, list, send, sendAll } from './phones.mjs';
const B = createRequire(import.meta.url)('../app/src/main/assets/breaking.js'), feeds = JSON.parse(readFileSync('app/src/main/assets/feeds.json', 'utf8')).filter(f => f.alert);
const SITE = process.env.SITE ?? JSON.parse(readFileSync('tools/site.json', 'utf8')).address, EVERY = 9e4, DRY = !!process.env.DRY, key = keys(process.env.SIGNING_KEY), end = Date.now() + process.argv[2] * 6e4, sleep = ms => new Promise(r => setTimeout(r, ms));
const kept = new Map(), sent = existsSync('told.json') ? JSON.parse(readFileSync('told.json', 'utf8')) : {}, REPO = process.env.GITHUB_REPOSITORY;
const gh = (...a) => execFileSync('gh', a, { encoding: 'utf8', timeout: 30000 });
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
async function look() {
  const pages = (await Promise.all(feeds.map(page))).filter(Boolean); let news = 0, phones = null;
  for (const lang of ['ar', 'en']) for (const mode of ['all', 'world']) {
    const t = `${lang}-${mode}`, { alerts, read } = B.check(pages, mode, lang, told(t), Date.now());
    if (mode === 'all') console.log(new Date().toISOString().slice(11, 16), lang, read, 'headlines');
    for (const alert of alerts) {
      const d = { ...alert, outlets: alert.outlets.length, lang }; console.log('BREAKING', t, JSON.stringify(d)); news++;
      sent[t] = [...told(t), { h: alert.h, at: Date.now() }];
      if (DRY || !key) continue;
      writeFileSync('told.json', JSON.stringify(sent));
      const to = (phones ??= await list(key)).filter(p => p.lang === lang && p.mode === mode), ok = await sendAll(to, () => d, key);
      console.log(`sent to ${ok} of ${to.length} phones`);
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
/* Tells every phone when the app itself has changed, which build.json shows. Several changes within six hours are told as one. */
async function updated() {
  const r = await fetch(SITE + 'build.json', { signal: AbortSignal.timeout(20000) }); if (!r.ok) throw Error('HTTP ' + r.status);
  const { id: now } = await r.json(), last = sent.build; if (!/^[0-9a-f]{12}$/.test(now) || last?.id === now) return;
  if (last && Date.now() - last.at < 6 * 36e5) return;
  // Written down first: a machine that stops halfway must not tell everybody twice. The first look only learns the number.
  sent.build = { id: now, at: last ? Date.now() : 0 }; writeFileSync('told.json', JSON.stringify(sent)); if (!last) return;
  const to = await list(key), say = { ar: 'وصل تحديث جديد للتطبيق. اضغط لفتحه.', en: 'NarraPaper has been updated. Tap to open it.' };
  // The other fields are for phones that still have the older sw.js.
  console.log(`update ${now} told to ${await sendAll(to, p => ({ update: true, id: 'update', title: 'NarraPaper', h: say[p.lang], source: 'NarraPaper', outlets: 1, time: Date.now(), lang: p.lang }), key)} of ${to.length} phones`);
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
  if (!DRY && key) try { await updated() } catch (e) { console.log('::warning::update: ' + String(e.message).slice(0, 200)) }
  if (!DRY && !process.env.BETA) try { refresh(news) } catch (e) { console.log('::warning::refresh: ' + String(e.message).slice(0, 200)) }
  if (Date.now() + EVERY > end) break;
  await sleep(Math.max(1000, EVERY - (Date.now() - began)));
} while (true);
console.log(`${fine} looks, ${wrong} failed`); if (!fine) process.exit(1);
