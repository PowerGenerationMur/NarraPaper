/* Loaded in the Android and iPhone apps, and in the web version for iPhone (web/web.js). Gives the page two things:
   1. in the apps, speechSynthesis backed by the phone's own voices, with the position of every word;
   2. NP_LIVE: news straight from the outlets' feeds, kept on the phone for a month (two months for Iraq). */
{
const N = window.Native || window.NP_WEB;

/* ---------- voices ---------- */
let list = [];
if (window.Native) {
let current = null, serial = 0, said = false;
const listeners = [];
const readVoices = () => { list = JSON.parse(N.voices()).sort((a, b) => b.quality - a.quality).map(v => ({ name: v.name || label(v), voiceURI: v.name || 'lang-' + v.lang, raw: v.name, lang: v.lang, localService: v.local })) };
const seen = {};
const label = v => { const base = new Intl.DisplayNames([v.lang.slice(0, 2)], { type: 'language' }).of(v.lang), k = v.lang + v.name; seen[k] ??= Object.keys(seen).filter(x => x.startsWith(v.lang)).length + 1; return `${base} ${seen[k]}`};
class Utterance { constructor(text) { this.text = text; this.rate = 1; this.lang = 'en-US'; this.voice = null } }
const synth = {
  getVoices: () => list,
  addEventListener: (type, f) => { if (type === 'voiceschanged') listeners.push(f) },
  cancel() { current = null; N.stop() },
  speak(u) { const id = 'u' + ++serial; current = { id, u }; N.speak(id, u.text, u.lang, u.voice?.raw || '', u.rate) }
};
window.NP_TTS = {
  voices() { readVoices(); console.log('NP_VOICES ' + list.map(v => v.raw || v.lang).join(' ')); listeners.forEach(f => f()) },
  on(id, type, at) {
    if (!current || current.id !== id) return;
    const u = current.u; if (type === 'start') console.log(`NP_SPEAKS ${u.lang} with ${u.voice?.name || 'the default voice'}`);
    if (type === 'start') u.onstart?.({});
    else if (type === 'word') { if (said !== u.lang) { said = u.lang; console.log('NP_WORD the phone reports each word in ' + u.lang) } u.onboundary?.({ name: 'word', charIndex: at }) }
    else { current = null; type === 'end' ? u.onend?.({}) : u.onerror?.({ error: type === 'stop' ? 'interrupted' : 'synthesis-failed' }) }
  }
};
Object.defineProperty(window, 'speechSynthesis', { value: synth, configurable: true });
window.SpeechSynthesisUtterance = Utterance;
readVoices();
}

/* ---------- live news ---------- */
const SITE = window.Native ? 'https://powergenerationmur.github.io/NarraPaper/' : '', OWN = 'https://narrapaper.pages.dev/';
/* The app's own address also has the recordings of the last minutes (site/_worker.js). Without it the older ones do. */
let VOICES = SITE + 'voice/';
const KEEP_DAYS = 30, KEEP_IRAQ = 60, MAX = 2000, KEY = 'np-live';
const { IRAQ, hash } = NPBreaking;
const MIDEAST = /\bgaza|israel|palestin|west bank|lebanon|lebanese|beirut|hezbollah|syria|damascus|\biran|tehran|yemen|houthi|saudi|riyadh|qatar|kuwait|bahrain|emirates|\buae\b|\boman\b|\bjordan\b|egypt|cairo|hormuz|غزة|إسرائيل|اسرائيل|فلسطين|الضفة|لبنان|بيروت|حزب الله|سوريا|سورية|دمشق|إيران|ايران|طهران|اليمن|الحوثي|السعودية|(?<!\p{L})قطر(?!\p{L})|الكويت|البحرين|الإمارات|عمان|الأردن|(?<!\p{L})[بولف]?مصر(?!\p{L})|المصري|القاهرة|هرمز/iu;
const waiting = {};
let n = 0;
const get = url => new Promise((ok, no) => { const id = 'g' + ++n; waiting[id] = [ok, no]; N.get(id, url) });
/* Only the start of a web page: enough to find its picture. */
const head = url => new Promise((ok, no) => { const id = 'h' + ++n; waiting[id] = [ok, no]; N.head(id, url) }), looked = new Set();
const text = html => { const d = new DOMParser().parseFromString(String(html || '').replace(/<\?xml[^>]*\?>/g, '').replace(/<(br|\/p|\/div|\/li|\/h\d)[^>]*>/gi, '\n$&'), 'text/html'); d.querySelectorAll('script,style,figure,blockquote,iframe,figcaption').forEach(e => e.remove()); const t = d.createElement('textarea'); t.innerHTML = d.body.textContent.replace(/<\//g, '&lt;/'); /* some outlets escape a sign twice: &amp;ldquo; */ return t.value.replace(/[^\S\n]+/g, ' ').replace(/\s*\n\s*/g, '\n').trim() };
const flat = s => s.replace(/\s+/g, ' ');
const plain = s => s.toLowerCase().replace(/[^\p{L}\p{N}]/gu, '');
/* Agency datelines ("Shafaq News- Baghdad") are often a paragraph of their own. */
const story = raw => { const ps = text(raw).split('\n'); if (/^(Shafaq News|شفق نيوز)/.test(ps[0])) { if (ps[0].length < 60 && ps.length > 1) ps.shift(); else ps[0] = ps[0].replace(/^(Shafaq News|شفق نيوز)[\s\-–ـ/]*/, '') } return ps.join(' ').replace(/^European Commission .{0,40}?[A-Z][\w-]+, \d{1,2} \w+ \d{4}\s+(?=\S)/, '') };
const sentences = s => { const out = []; let size = 0; for (const x of s.match(/[^.!?؟]+(?:[.!?؟]+(?=\s|$)["”»’)]*|$)|[^\s]+/g) || []) { const y = x.trim(); if (!y) continue; const last = out.length - 1; if (last >= 0 && (y.length < 25 || out[last].length < 25)) out[last] += ' ' + y; else out.push(y); size += y.length; if (size > 2600) break } return out.slice(0, 24).map(x => x.length > 900 ? x.slice(0, 900).replace(/\s+\S*$/, '') + '…' : x) };
/* Only outlets that openly license their text (open in feeds.json), or that agreed in writing (agreed), are shown at length. Of the others: the headline, a short quotation with the outlet's name, and the way to the full report. */
const SHORT = 280, brief = a => { const out = []; let n = 0; for (const x of a) { if (n && n + x.length > SHORT) break; out.push(x.length > SHORT ? x.slice(0, SHORT).replace(/\s+\S*$/, '') + '…' : x); n += x.length } return out };
/* A story is told in brief: about one page of a phone, up to the end of a sentence. The rest is one tap away, at the outlet. */
const LONG = 650, most = a => { let n = 0; return a.filter(x => (n += x.length) <= LONG || n === x.length) };
const https = u => { try { const x = new URL(String(u).replace(/^http:/, 'https:')); return x.protocol === 'https:' ? x.href : '' } catch { return '' } };

function parse(xml, f) {
  const d = new DOMParser().parseFromString(xml.trim(), 'text/xml'), kids = (e, name) => [...e.children].filter(c => c.localName === name), one = (e, name) => kids(e, name)[0]?.textContent.trim() || '';
  if (d.querySelector('parsererror')) throw Error('not a feed');
  const items = [...d.getElementsByTagName('*')].filter(e => e.localName === 'item' || e.localName === 'entry');
  if (!items.length) throw Error('empty feed');
  return items.slice(0, f.more ? 320 : 40).map(e => {
    const link = https(one(e, 'link') || kids(e, 'link').map(x => x.getAttribute('href')).find(Boolean) || one(e, 'guid')), h = flat(text(one(e, 'title'))).replace(/\s*\*+$/, '');
    const full = one(e, 'encoded'), raw = [one(e, 'description'), one(e, 'summary'), full, one(e, 'content')].reduce((a, b) => b.length > a.length && text(b).length > text(a).length ? b : a, '');
    const time = Date.parse(one(e, 'pubDate') || one(e, 'date') || one(e, 'published') || one(e, 'updated'));
    if (!link || !h || isNaN(time)) return null;
    /* Some outlets also carry other agencies' reports, which their licence does not cover: only lets in by the author, skip leaves out by the headline. */
    const by = flat(text(one(e, 'creator') || one(e, 'author')));
    if ((f.only && !RegExp(f.only).test(by)) || (f.skip && RegExp(f.skip).test(h))) return null;
    const media = [...e.getElementsByTagName('*')].filter(x => ['thumbnail', 'content', 'enclosure'].includes(x.localName) && x.getAttribute('url') && (!x.getAttribute('type') || /image/.test(x.getAttribute('type')))).sort((a, b) => (+b.getAttribute('width') || 0) - (+a.getAttribute('width') || 0))[0]?.getAttribute('url');
    const img = https(media || (raw + full).match(/<img[^>]+src=["']([^"']+)/i)?.[1] || '').replace(/&amp;/g, '&').replace(/(ichef\.bbci\.co\.uk\/ace\/(?:standard|ws))\/\d+\//, '$1/800/');
    const known = plain(h), lead = story(raw), all0 = sentences((lead.startsWith(h) && !/^[,،]/.test(lead.slice(h.length)) ? lead.slice(h.length).replace(/^[\s.:|–-]+/, '') : lead).replace(/\s*(Read more:|The post |Continue reading|اقرأ أيضا).*$/s, '')).filter(x => !known.includes(plain(x))), body = f.open || f.agreed ? most(all0) : brief(all0);
    const all = h + ' ' + (body[0] || ''), region = IRAQ.test(h) || (f.region !== 'small' && IRAQ.test(all)) || ((f.home || f.alert) && NPBreaking.local(all, kids(e, 'category').map(c => c.textContent).join(' '))) ? 'iraq' : f.region === 'iraq' || f.region === 'world' ? (MIDEAST.test(all) ? 'mideast' : 'world') : f.region;
    return { id: hash(link.split('?')[0]), region, breaking: false, time: new Date(Math.min(time, Date.now())).toISOString(), photo: img && !f.nophoto ? { url: img, credit: f.name } : null, sources: [{ name: f.name, url: link, ...(f.nophoto && { bare: true }), ...(f.agreed && { agreed: true }), ...((f.agreed || f.open) && body.length === all0.length && { whole: true }), ...(f.open && { open: f.open, ...(by && !/@/.test(by) && { by }) }) }], lines: body.map(() => [0]), [f.lang]: { h, body } };
  }).filter(Boolean);
}
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || { at: 0, stories: [] } } catch { return { at: 0, stories: [] } } };
const store = x => { for (let k = x.stories.length; k > 0; k = k / 2 | 0) { try { localStorage.setItem(KEY, JSON.stringify({ at: x.at, watch: x.watch, seen: x.seen, small: x.small, stories: x.stories.slice(0, k) })); return } catch { } } };
let box = load(), little = new Set(box.small);
const edition = extra => ({ date: 'live', updated: new Date(box.at || Date.now()).toISOString(), stories: box.stories, ...extra });
window.NP_LIVE = {
  got(id, ok, body) { const w = waiting[id]; delete waiting[id]; if (w) ok ? w[0](body) : w[1](Error(body)) },
  page: get,
  /* The announcers' recordings: for each, the second at which every line starts. */
  voices: async () => {
    const ask = async at => { const r = await fetch(at + 'index.json', { cache: 'no-cache' }); if (!r.ok) throw Error('HTTP ' + r.status); const x = await r.json(); VOICES = at; return x };
    return window.Native ? ask(OWN + 'voice/').catch(() => ask(SITE + 'voice/')) : ask(VOICES);
  },
  /* What the announcers say in a break, and the advertisements. */
  breaks: async () => { const r = await fetch(SITE + 'breaks/breaks.json', { cache: 'no-cache' }); if (!r.ok) throw Error('HTTP ' + r.status); return r.json() },
  breakUrl: src => SITE + 'breaks/' + src,
  clipUrl: (key, at) => VOICES + key + '.mp3?' + at,
  /* The name of a story's recording, from its exact words (tools/voice-list.mjs). */
  clip: (lang, lines) => { const s = lines.join('\n'); return lang + hash(s) + s.length.toString(36) },
  /* A picture made small for a phone (tools/build-web.mjs), or nothing if there is none. */
  small: url => { const h = hash(url); return little.has(h) ? SITE + 'pics/' + h + '.webp' : '' },
  cached: () => edition({}),
  /* A story that came with a notification, before its outlet's feed is read again: {id, h, url, time, lang, from, text, iraq}. */
  async add(x) {
    if (!x.text || !x.url || box.stories.some(s => s.id === x.id)) return edition({});
    const f = (await (await fetch('feeds.json')).json()).find(f => f.alert && f.agreed && f.lang === x.lang && f.name === x.from), e = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;'); if (!f) return edition({});
    const [s] = parse(`<rss><item><title>${e(x.h)}</title><link>${e(x.url)}</link><description>${e(x.text.split('\n').map(p => `<p>${e(p)}</p>`).join(''))}</description><pubDate>${new Date(x.time).toUTCString()}</pubDate></item></rss>`, f); if (!s) return edition({});
    if (x.iraq) s.region = 'iraq'; else if (s.region === 'iraq') s.region = 'world';
    s.id = x.id; box.stories = [s, ...box.stories].sort((a, b) => b.time.localeCompare(a.time)); console.log('NP_ADDED ' + s.id); return edition({});
  },
  /* A picture as data, so that the page may draw on it. */
  image: url => new Promise((ok, no) => { const id = 'i' + ++n; waiting[id] = [ok, no]; N.image(id, url) }),
  save: (jpeg, name) => new Promise((ok, no) => { const id = 's' + ++n; waiting[id] = [ok, no]; N.savePhoto(id, jpeg, name) }),
  /* Without an outlet to watch (alert in feeds.json) the app offers no alerts, rather than promise some that never come. */
  get canAlert() { return !!N.alerts && !!box.watch },
  alerts: (mode, lang) => new Promise(ok => { const id = 'b' + ++n; waiting[id] = [ok, () => ok('denied')]; N.alerts(id, mode, lang) }),
  stale: (minutes = 30) => Date.now() - box.at > minutes * 60e3,
  /* quiet: the app looks by itself. Then the outlets with breaking news are asked, and the others only every half hour. */
  async refresh(progress, quiet) {
    const every = await (await fetch('feeds.json')).json(), seen = box.seen || {}, feeds = every.filter(f => !quiet || f.alert || Date.now() - (seen[f.url] || 0) > 30 * 6e4), old = new Map(box.stories.map(s => [s.id, s])), titles = new Set(), lists = [];
    let done = 0, failed = 0; const failures = [];
    progress(0, feeds.length);
    const tiny = fetch(SITE + 'pics/index.json', { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).catch(() => null);
    await Promise.all(feeds.map(async (f, i) => { try { lists[i] = parse(await get(f.url), f); seen[f.url] = Date.now() } catch (e) { failed++; failures.push(f.url + ' ' + e.message) } progress(++done, feeds.length) }));
    /* A story that two feeds carry is taken from the first one in feeds.json, so that its words, and with them its recording, are the same everywhere. */
    const fresh = [...new Map(lists.flat().filter(Boolean).reverse().map(s => [s.id, s])).values()];
    window.NP_FAILED = failures;
    if (failed === feeds.length) return edition({ ok: false });
    const before = new Set(old.keys());
    for (const s of fresh) { const o = old.get(s.id); if (o && !s.photo && o.photo) s.photo = o.photo; if (!o || o.region !== 'iraq') old.set(s.id, s); else old.set(s.id, { ...s, region: o.region }) }
    const cut = s => Date.now() - (s.region === 'iraq' ? KEEP_IRAQ : KEEP_DAYS) * 864e5, names = new Set(every.map(f => f.name)), agreed = new Set(every.filter(f => f.agreed).map(f => f.name)), home = new Set(every.filter(f => f.alert).map(f => f.name));
    const all = [...old.values()].filter(s => Date.parse(s.time) > cut(s) && names.has(s.sources[0].name)).sort((a, b) => b.time.localeCompare(a.time)).filter(s => { const k = (s.en ? 'e' : 'a') + (s.en || s.ar).h.toLowerCase().replace(/[^\p{L}\p{N}]/gu, ''); return !titles.has(k) && titles.add(k) }).slice(0, MAX);
    /* The same rule that sends the alerts decides what the page marks as breaking, who announced it, and what is not confirmed yet. */
    { const now = Date.now(), one = s => s.ar ? 'ar' : 'en', m = new Map(NPBreaking.find(all.map(s => { const lang = one(s); return { id: s.id, h: s[lang].h, lead: s[lang].body.join(' '), lang, name: s.sources[0].name, trust: !!s.sources[0].agreed, url: s.sources[0].url, time: Date.parse(s.time), home: s.region === 'iraq' && home.has(s.sources[0].name) } }), now, true).map(x => [x.id, x]));
      for (const s of all) { const x = m.get(s.id), young = now - Date.parse(s.time) < 6 * 36e5; if (x) { s.breaking = x.sure; s.unsure = !x.sure; s.by = x.iraq && x.by || null; s.notice = x.notice } else { s.breaking = !!s.breaking && young; s.unsure = !!s.unsure && young } } }
    /* Stories kept from before the agency agreed may show their picture now. */
    for (const s of all) { const o = s.sources[0]; if (agreed.has(o.name)) { o.agreed = true; if (o.bare) { delete o.bare; looked.delete(s.id) } } }
    { const x = await tiny; if (Array.isArray(x)) little = new Set(x) }
    const added = all.filter(s => !before.has(s.id)).length;
    box = { at: Date.now(), stories: all, watch: every.some(f => f.alert), seen, small: [...little] }; store(box);
    console.log(`NP_READY ${all.length} stories, ${added} new, ${all.filter(s => s.breaking).length} breaking, ${failed} of ${feeds.length} feeds failed, ${list.length} voices`); failures.forEach(x => console.log('NP_FAILED ' + x));
    { const b = all.find(s => s.en); if (b) console.log('NP_TOP ' + JSON.stringify({ id: b.id, lang: 'en' })) }
    return edition({ ok: true, added, failed });
  },
  /* Feeds without pictures: look the picture up on the story's own page when its card comes near. */
  photos(stories, show) { for (const s of stories) { if (looked.has(s.id) || s.sources[0].bare || s.sources[0].open) continue; looked.add(s.id); head(s.sources[0].url).then(h => { const m = h.match(/<meta[^>]+property=["']og:image["'][^>]*content=["']([^"']+)/i) || h.match(/<meta[^>]+content=["']([^"']+)["'][^>]*property=["']og:image["']/i), u = m && https(m[1].replace(/&amp;/g, '&')); if (u) { s.photo = { url: u, credit: s.sources[0].name }; store(box); show(s) } }).catch(() => { }) } }
};
/* The first time each day that the app is open, one is added to that day's number (site/_worker.js). Nothing about the phone or the person is sent: only android, iphone or web. The day is remembered here. */
const tally = () => {
  const day = new Date(Date.now() + 108e5).toISOString().slice(0, 10), ios = /iPhone|iPad|iPod/.test(navigator.userAgent), test = !window.Native && !/^narrapaper\.pages\.dev$|\.github\.io$/.test(location.hostname);
  if ((test && !window.NP_TALLY) || document.hidden || !navigator.onLine || tally.busy) return;
  try { if (localStorage.getItem('np-day') === day) return } catch { return }
  tally.busy = true;
  fetch((window.NP_TALLY || OWN) + 'count?on=' + (ios ? 'iphone' : window.Native ? 'android' : 'web'), { method: 'POST', credentials: 'omit', referrerPolicy: 'no-referrer' }).then(r => { if (r.ok) localStorage.setItem('np-day', day) }).catch(() => { }).finally(() => { tally.busy = false });
};
setTimeout(tally, 4000); document.addEventListener('visibilitychange', tally); addEventListener('online', tally);
}
