// Looks for breaking news every five minutes and sends it to phones that use the web version. Android's app looks by itself.
// It also starts the refresh of the site (web.yml), at once when something is breaking.
// Usage: watch.mjs MINUTES. With DRY=1 nothing is sent or started.
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { PUSH, keys, topic } from './alert-keys.mjs';
const B = createRequire(import.meta.url)('../app/src/main/assets/breaking.js'), feeds = JSON.parse(readFileSync('app/src/main/assets/feeds.json', 'utf8')).filter(f => f.alert);
const DRY = !!process.env.DRY, key = keys(process.env.SIGNING_KEY), end = Date.now() + process.argv[2] * 6e4, sleep = ms => new Promise(r => setTimeout(r, ms));
const kept = new Map(), sent = {}, REPO = process.env.GITHUB_REPOSITORY;
const gh = (...a) => execFileSync('gh', a, { encoding: 'utf8', timeout: 30000 });
/* A feed that has not changed is not sent again, which spares the outlets. */
async function page(f) {
  const old = kept.get(f.url), h = { 'user-agent': 'Mozilla/5.0 (Android) NarraPaper/1.0', ...(old?.tag && { 'if-none-match': old.tag }), ...(old?.date && { 'if-modified-since': old.date }) };
  try {
    const r = await fetch(f.url, { headers: h, signal: AbortSignal.timeout(20000) }); if (r.status === 304) return { feed: f, text: old.text };
    if (!r.ok) throw Error('HTTP ' + r.status); const text = await r.text(); kept.set(f.url, { text, tag: r.headers.get('etag'), date: r.headers.get('last-modified') }); return { feed: f, text };
  } catch (e) { console.log('missed', f.name, f.lang, e.cause?.code || e.message); return null }
}
/* What this repository sent before, as the push service remembers it for twelve hours. Messages by others do not count. */
async function told(t) {
  if (DRY) return sent[t] || [];
  const r = await fetch(`${PUSH}/${t}/json?poll=1&since=12h`, { signal: AbortSignal.timeout(20000) }); if (!r.ok) throw Error('the push service says HTTP ' + r.status);
  const a = (await r.text()).split('\n').flatMap(l => { try { const m = JSON.parse(JSON.parse(l).message); return key.sign && good(m) ? [{ h: JSON.parse(m.d).h, at: JSON.parse(l).time * 1000 }] : [] } catch { return [] } });
  return [...a, ...(sent[t] || [])];
}
const { createPublicKey, verify } = await import('node:crypto'), pub = key && createPublicKey({ key: key.public, format: 'jwk' });
const good = m => verify('sha256', Buffer.from(m.d), { key: pub, dsaEncoding: 'ieee-p1363' }, Buffer.from(m.s, 'base64url'));
async function look() {
  const pages = (await Promise.all(feeds.map(page))).filter(Boolean); let news = 0;
  for (const lang of ['ar', 'en']) for (const mode of ['iraq', 'all']) {
    const t = topic(lang, mode), { alert, read } = B.check(pages.filter(p => p.feed.lang === lang), mode, lang, key || DRY ? await told(t) : [], Date.now());
    if (mode === 'all') console.log(new Date().toISOString().slice(11, 16), lang, read, 'headlines');
    if (!alert) continue;
    const d = JSON.stringify({ ...alert, outlets: alert.outlets.length, lang, topic: t }); console.log('BREAKING', t, d); news++;
    (sent[t] ??= []).push({ h: alert.h, at: Date.now() });
    if (DRY || !key) continue;
    const r = await fetch(PUSH, { method: 'POST', body: JSON.stringify({ topic: t, title: alert.h, message: JSON.stringify({ d, s: key.sign(d) }), priority: 4 }), signal: AbortSignal.timeout(20000) });
    if (!r.ok) { sent[t].pop(); throw Error(`not sent, HTTP ${r.status} ${(await r.text()).slice(0, 200)}`) }
  }
  return news;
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
  if (!DRY) try { refresh(news) } catch (e) { console.log('::warning::refresh: ' + String(e.message).slice(0, 200)) }
  if (Date.now() + 3e5 > end) break;
  await sleep(Math.max(1000, 3e5 - (Date.now() - began)));
} while (true);
console.log(`${fine} looks, ${wrong} failed`); if (!fine) process.exit(1);
