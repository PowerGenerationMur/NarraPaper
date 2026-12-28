// Makes the web version in dist: the app's page, the files in web, and fresh copies of the feeds and picture links.
import { createHash } from 'node:crypto';
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, utimesSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { keys } from './alert-keys.mjs';
const A = 'app/src/main/assets/', live = process.env.LIVE || '';
rmSync('dist', { recursive: true, force: true }); cpSync(A, 'dist', { recursive: true }); cpSync('web', 'dist', { recursive: true }); mkdirSync('dist/feeds');

const HEAD = '<meta name="robots" content="noindex"><meta name="theme-color" content="#1a0d06"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="NarraPaper"><meta name="apple-mobile-web-app-status-bar-style" content="black"><link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="icon-180.png"><link rel="icon" href="icon-192.png"><script src="web.js"></script>';
const page = readFileSync('dist/index.html', 'utf8'), made = page.replace('<meta charset="utf-8">', m => m + '\n' + HEAD);
if (made === page) throw Error('the page has no place for the web tags');
// An open page compares this with the newest one and starts itself again (web/web.js).
const build = createHash('sha256').update(made); for (const f of readdirSync('dist', { recursive: true }).sort()) if (/\.(js|css|json)$/.test(f)) build.update(readFileSync('dist/' + f)); const id = build.digest('hex').slice(0, 12);
writeFileSync('dist/index.html', made.replace('<script src="web.js">', `<meta name="np-build" content="${id}">$&`)); writeFileSync('dist/build.json', JSON.stringify({ id }));

const get = async (url, ms = 20000) => { const r = await fetch(url, { headers: { 'user-agent': 'Mozilla/5.0 (Android) NarraPaper/1.0' }, signal: AbortSignal.timeout(ms) }); if (!r.ok) throw Error('HTTP ' + r.status); return r };
const before = async name => { if (!live) return null; try { return await (await get(live + 'feeds/' + name)).text() } catch { return null } };
// What the page needs for notifications: the repository, and its two public keys (tools/alert-keys.mjs).
const key = keys(process.env.SIGNING_KEY); console.log(key ? 'Notifications are on' : 'NOTIFICATIONS ARE OFF: no key');
if (key) writeFileSync('dist/push.json', JSON.stringify({ push: key.push.public, phones: key.phones.public, repo: process.env.GITHUB_REPOSITORY || 'PowerGenerationMur/NarraPaper' }));
const oldIndex = JSON.parse(await before('index.json') || '{}'), index = {}, bare = [], fails = [];
const feeds = JSON.parse(readFileSync(A + 'feeds.json', 'utf8')), urls = [...new Set(feeds.map(f => f.url))], textOnly = new Set(feeds.filter(f => f.nophoto).map(f => f.url));
// A feed marked more is made here: it keeps four days of an agency's main feed, which itself reaches back only a few hours.
// What is missing from it comes from the agency's section feeds, which reach back further. They glue words together where a line ends, so the words are taken from the story's own page, and only if they are the same.
const DAYS = 4, MOST = 320, sections = {}, linkOf = x => x.match(/<link>\s*(?:<!\[CDATA\[)?\s*(https?:[^<\]\s]+)/)?.[1];
const bodyOf = x => (x.match(/<description>([\s\S]*?)<\/description>/)?.[1] || '').replace(/^\s*<!\[CDATA\[|\]\]>\s*$/g, '');
const letters = s => s.replace(/&#(\d+);/g, (m, n) => String.fromCodePoint(+n)).replace(/&#x([\da-f]+);/gi, (m, n) => String.fromCodePoint(parseInt(n, 16))).replace(/&nbsp;/g, ' ').replace(/&quot;/g, '"').replace(/&(?:apos|rsquo|lsquo);/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const bareText = h => letters(h.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>|<!--[\s\S]*?-->|<\?xml[^>]*>/g, '').replace(/<\/(p|h\d|li|div)>|<br[^>]*>/gi, '\u0001').replace(/<[^>]+>/g, ''));
export function respace(glued, page) {
  const want = bareText(glued).replace(/[\s\u0001]+/g, ''), all = bareText(page); if (want.length < 60) return null;
  const at = [], tight = []; for (let i = 0; i < all.length; i++) if (!/[\s\u0001]/.test(all[i])) { at.push(i); tight.push(all[i]) }
  const i = tight.join('').indexOf(want); if (i < 0) return null;
  const paras = all.slice(at[i], at[i + want.length - 1] + 1).split('\u0001').map(p => p.replace(/\s+/g, ' ').trim()).filter(Boolean); let n = 0; const out = [];
  for (const p of paras) { out.push(p); if ((n += p.length) > 1600) break }   // the app shows about 650 letters
  return out.map(p => `<p>${p.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')}</p>`).join('');
}
async function further(f, have) {
  const root = new URL(f.more), lang = root.pathname.split('/').pop(), names = new Set();
  for (const l of have.map(linkOf)) if (l) { const p = new URL(l).pathname.split('/'); if (p[1] === lang && p.length > 3) names.add(decodeURIComponent(p[2])) }
  const texts = await Promise.all([...names].slice(0, 16).map(n => get(f.more + '/' + encodeURIComponent(n)).then(r => r.text(), () => ''))); sections[f.url] = texts;
  const known = new Set(have.map(linkOf)), todo = [...new Map(texts.join('\n').match(/<item>[\s\S]*?<\/item>/g)?.map(x => [linkOf(x), x]) || []).entries()].filter(([l, x]) => l && !known.has(l) && Date.now() - Date.parse(x.match(/<pubDate>(.*?)<\/pubDate>/)?.[1]) < DAYS * 864e5).map(([, x]) => x);
  const out = [], until = Date.now() + 9e4; let bad = 0;
  await Promise.all([...Array(5)].map(async () => { for (let x; Date.now() < until && (x = todo.shift());) try { const t = respace(bodyOf(x), await (await get(linkOf(x), 15000)).text()); if (t) out.push(x.replace(/<description>[\s\S]*?<\/description>/, () => `<description><![CDATA[${t}]]></description>`)); else bad++ } catch { bad++ } }));
  console.log(`${f.name} ${f.lang}: ${out.length} older stories from ${names.size} sections, ${bad} left out`); return out;
}
const mores = feeds.filter(f => f.more);
await Promise.all(urls.map(async (url, i) => {
  if (mores.some(f => f.url === url)) return;
  const name = `${i}.txt`; let t = null;
  try { t = await (await get(url)).text(); if (!/<(item|entry)[\s>]/.test(t)) throw Error('not a feed') }
  catch (e) { t = oldIndex[url] ? await before(oldIndex[url].slice(6)) : null; fails.push(`${url} ${e.message}${t ? ', kept the last copy' : ''}`); if (!t) return }
  writeFileSync('dist/feeds/' + name, t); index[url] = 'feeds/' + name;
  // The first stories of a feed without pictures: their own pages know the picture.
  if (!textOnly.has(url)) for (const x of (t.match(/<(item|entry)[\s>][\s\S]*?<\/\1>/g) || []).slice(0, 15)) if (!/<img|&lt;img|<media:|<enclosure/.test(x)) { const l = x.match(/<link>\s*(?:<!\[CDATA\[)?\s*(https?:[^<\]\s]+)/)?.[1] || x.match(/<link[^>]+href="([^"]+)"/)?.[1]; if (l) bare.push(new URL(l.replace(/&amp;/g, '&').replace(/^http:/, 'https:')).href) }
}));
for (const f of mores) {
  const name = f.url.split('/').pop(), now = index[f.more] ? readFileSync('dist/' + index[f.more], 'utf8') : '', kept = new Map(), part = (x, n) => x.match(RegExp(`<${n}>([\\s\\S]*?)</${n}>`))?.[1] || '';
  const had = (now + (await before(name) || '')).match(/<item>[\s\S]*?<\/item>/g) || [];
  for (const x of [...had, ...await further(f, had)]) { const l = part(x, 'link'), t = Date.parse(part(x, 'pubDate')); if (l && Date.now() - t < DAYS * 864e5 && !kept.has(l)) kept.set(l, [t, x.replace(/&#(\d+);/g, (m, n) => +n > 159 ? String.fromCodePoint(+n) : m)]) }
  const a = [...kept.values()].sort((a, b) => b[0] - a[0]).slice(0, MOST); if (!a.length) { fails.push(f.url + ' has no stories yet'); continue }
  writeFileSync('dist/feeds/' + name, `<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel>${a.map(x => x[1]).join('\n')}</channel></rss>`); index[f.url] = 'feeds/' + name; console.log(`${f.name} ${f.lang}: ${a.length} stories of ${DAYS} days`);
}
writeFileSync('dist/feeds/index.json', JSON.stringify(index));
// Which outlets let their pages stand inside another page: the web version opens those in its own frame (web/web.js).
const frames = {}; await Promise.all(feeds.filter((f, i) => index[f.url] && feeds.findIndex(x => x.name === f.name) === i).map(async f => {
  try {
    const x = readFileSync('dist/' + index[f.url], 'utf8').match(/<(item|entry)[\s>][\s\S]*?<\/\1>/)[0], u = (x.match(/<link>\s*(?:<!\[CDATA\[)?\s*(https?:[^<\]\s]+)/) || x.match(/<link[^>]+href="([^"]+)"/))[1].replace(/&amp;/g, '&').replace(/^http:/, 'https:');
    const r = await get(u), no = r.headers.has('x-frame-options') || /frame-ancestors/i.test(r.headers.get('content-security-policy') || ''); await r.body?.cancel(); frames[new URL(u).host] = !no; console.log(`${f.name} ${no ? 'refuses frames' : 'may stand in a frame'}`);
  } catch (e) { console.log(`${f.name}: no page to try, ${e.message}`) }
})); writeFileSync('dist/feeds/frames.json', JSON.stringify(Object.keys(frames).filter(h => frames[h])));

// An agency's section feeds reach further back than its main one. Their text is not used, only which story has which picture.
const pictures = {}, media = x => (x.match(/<(?:media:content|media:thumbnail|enclosure)[^>]+url="([^"]+)"/) || x.match(/(?:<|&lt;)img[^>]+src=(?:"|'|&quot;)([^"'&]+)/))?.[1], links = x => x.match(/<link>\s*(?:<!\[CDATA\[)?\s*(https?:[^<\]\s]+)/)?.[1];
for (const f of mores) {
  const main = index[f.more] ? readFileSync('dist/' + index[f.more], 'utf8') : '', own = index[f.url] ? readFileSync('dist/' + index[f.url], 'utf8') : '', texts = sections[f.url] || []; let n = 0;
  for (const x of [main, own, ...texts].join('\n').match(/<item>[\s\S]*?<\/item>/g) || []) { const l = links(x), p = media(x); if (l && p) { pictures[new URL(l.replace(/^http:/, 'https:')).href] = p.replace(/&amp;/g, '&'); n++ } }
  console.log(`${f.name} ${f.lang}: ${n} pictures`);
}
// Outlets' pictures weigh up to three megabytes. The app takes a copy made for a phone; pics/ is kept from one run to the next.
mkdirSync('pics', { recursive: true }); let sharp = null; try { sharp = createRequire(import.meta.url)('sharp') } catch { console.log('Pictures stay as they are: sharp is not installed') }
if (sharp) {
  const { hash } = createRequire(import.meta.url)('../' + A + 'breaking.js'), todo = [...new Set(Object.values(pictures))].filter(u => { const f = `pics/${hash(u)}.webp`; if (!existsSync(f)) return true; utimesSync(f, new Date(), new Date()) }), until = Date.now() + 15e4; let was = 0, is = 0, bad = 0;
  await Promise.all([...Array(8)].map(async () => { for (let u; Date.now() < until && (u = todo.shift());) try { const b = Buffer.from(await (await get(u, 15000)).arrayBuffer()), s = await sharp(b).rotate().resize({ width: 720, withoutEnlargement: true }).flatten({ background: '#ffffff' }).webp({ quality: 58 }).toBuffer(); was += b.length; is += s.length; writeFileSync(`pics/${hash(u)}.webp`, s) } catch { bad++ } }));
  for (const f of readdirSync('pics')) if (Date.now() - statSync('pics/' + f).mtimeMs > 8 * 864e5) rmSync('pics/' + f);
  console.log(`Pictures: ${(was / 1e6).toFixed(1)} MB made into ${(is / 1e6).toFixed(1)} MB, ${bad} failed, ${todo.length} left for the next run`);
}
cpSync('pics', 'dist/pics', { recursive: true }); writeFileSync('dist/pics/index.json', JSON.stringify(readdirSync('pics').filter(f => f.endsWith('.webp')).map(f => f.slice(0, -5))));

const known = JSON.parse(await before('pictures.json') || '{}'), pics = {}, ask = [];
for (const u of new Set(bare)) if (known[u]) pics[u] = known[u]; else ask.push(u);
await Promise.all([...Array(12)].map(async () => { for (let u; u = ask.pop();) try { const h = (await (await get(u, 8000)).text()).slice(0, 2e5), m = h.match(/<meta[^>]+property=["']og:image["'][^>]*content=["']([^"']+)/i) || h.match(/<meta[^>]+content=["']([^"']+)["'][^>]*property=["']og:image["']/i); if (m) pics[u] = m[1].replace(/&amp;/g, '&') } catch { } }));
writeFileSync('dist/feeds/pictures.json', JSON.stringify({ ...pictures, ...pics }));
fails.forEach(x => console.log('FAIL ' + x)); console.log(`${Object.keys(index).length} of ${urls.length} files, ${Object.keys(pics).length} pictures looked up`);
if (Object.keys(index).length * 3 < urls.length * 2) process.exit(1);
