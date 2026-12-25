// Makes the web version in dist: the app's page, the files in web, and fresh copies of the feeds, prices and picture links.
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { PUSH, TOPICS, keys } from './alert-keys.mjs';
const A = 'app/src/main/assets/', { FEED, MONEY } = createRequire(import.meta.url)('../' + A + 'prices.js'), live = process.env.LIVE || '';
rmSync('dist', { recursive: true, force: true }); cpSync(A, 'dist', { recursive: true }); cpSync('web', 'dist', { recursive: true }); mkdirSync('dist/feeds');

const HEAD = '<meta name="robots" content="noindex"><meta name="theme-color" content="#1a0d06"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="NarraPaper"><meta name="apple-mobile-web-app-status-bar-style" content="black"><link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="icon-180.png"><link rel="icon" href="icon-192.png"><script src="web.js"></script>';
const page = readFileSync('dist/index.html', 'utf8'), made = page.replace('<meta charset="utf-8">', m => m + '\n' + HEAD);
if (made === page) throw Error('the page has no place for the web tags');
writeFileSync('dist/index.html', made);

const get = async (url, ms = 20000) => { const r = await fetch(url, { headers: { 'user-agent': 'Mozilla/5.0 (Android) NarraPaper/1.0' }, signal: AbortSignal.timeout(ms) }); if (!r.ok) throw Error('HTTP ' + r.status); return r };
const before = async name => { if (!live) return null; try { return await (await get(live + 'feeds/' + name)).text() } catch { return null } };
// What the page needs for notifications: the push service's public key, and the public key that proves an alert comes from this repository.
const push = await get(PUSH + '/config.js').then(r => r.text()).then(t => t.match(/web_push_public_key"?:\s*"([\w-]{80,})"/)[1]).catch(() => null) || JSON.parse(await (live ? get(live + 'push.json').then(r => r.text()).catch(() => 'null') : 'null'))?.key, mine = keys(process.env.SIGNING_KEY);
if (push && mine) writeFileSync('dist/push.json', JSON.stringify({ key: push, service: PUSH, topics: TOPICS })); console.log(push && mine ? 'Notifications are on' : 'NOTIFICATIONS ARE OFF: no key');
writeFileSync('dist/sw.js', readFileSync('dist/sw.js', 'utf8').replace("'ALERT KEY'", JSON.stringify(mine?.public || null)));
const oldIndex = JSON.parse(await before('index.json') || '{}'), index = {}, bare = [], fails = [];
const urls = [...new Set([...JSON.parse(readFileSync(A + 'feeds.json', 'utf8')).map(f => f.url), FEED, MONEY])];
await Promise.all(urls.map(async (url, i) => {
  const name = `${i}.txt`; let t = null;
  try { t = await (await get(url)).text(); if (url !== MONEY && !/<(item|entry)[\s>]/.test(t)) throw Error('not a feed') }
  catch (e) { t = oldIndex[url] ? await before(oldIndex[url].slice(6)) : null; fails.push(`${url} ${e.message}${t ? ', kept the last copy' : ''}`); if (!t) return }
  writeFileSync('dist/feeds/' + name, t); index[url] = 'feeds/' + name;
  // The first stories of a feed without pictures: their own pages know the picture.
  if (url !== MONEY) for (const x of (t.match(/<(item|entry)[\s>][\s\S]*?<\/\1>/g) || []).slice(0, 15)) if (!/<img|&lt;img|<media:|<enclosure/.test(x)) { const l = x.match(/<link>\s*(?:<!\[CDATA\[)?\s*(https?:[^<\]\s]+)/)?.[1] || x.match(/<link[^>]+href="([^"]+)"/)?.[1]; if (l) bare.push(new URL(l.replace(/&amp;/g, '&').replace(/^http:/, 'https:')).href) }
}));
writeFileSync('dist/feeds/index.json', JSON.stringify(index));

const known = JSON.parse(await before('pictures.json') || '{}'), pics = {}, ask = [];
for (const u of new Set(bare)) if (known[u]) pics[u] = known[u]; else ask.push(u);
await Promise.all([...Array(12)].map(async () => { for (let u; u = ask.pop();) try { const h = (await (await get(u, 8000)).text()).slice(0, 2e5), m = h.match(/<meta[^>]+property=["']og:image["'][^>]*content=["']([^"']+)/i) || h.match(/<meta[^>]+content=["']([^"']+)["'][^>]*property=["']og:image["']/i); if (m) pics[u] = m[1].replace(/&amp;/g, '&') } catch { } }));
writeFileSync('dist/feeds/pictures.json', JSON.stringify(pics));
fails.forEach(x => console.log('FAIL ' + x)); console.log(`${Object.keys(index).length} of ${urls.length} files, ${Object.keys(pics).length} pictures looked up`);
if (Object.keys(index).length * 3 < urls.length * 2) process.exit(1);
