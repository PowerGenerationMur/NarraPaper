// Says which outlets answer. Fails only when a third or more do not, because one outlet having a bad day should not stop a release.
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const feeds = JSON.parse(readFileSync('app/src/main/assets/feeds.json', 'utf8'));
const rows = await Promise.all(feeds.map(async f => {
  try {
    const r = await fetch(f.url, { headers: { 'user-agent': 'Mozilla/5.0 (Android) NarraPaper/1.0' }, signal: AbortSignal.timeout(20000) }), t = await r.text();
    const n = (t.match(/<(item|entry)[\s>]/g) || []).length;
    return { ...f, text: t, ok: r.ok && n > 0, note: `HTTP ${r.status}, ${n} stories` };
  } catch (e) { return { ...f, ok: false, note: e.cause?.code || e.message } }
}));
for (const r of rows) console.log(r.ok ? 'ok  ' : 'FAIL', r.name, r.lang, r.url, r.note);
// What the breaking news rule makes of these feeds, for the last day in steps of two hours.
const rule = createRequire(import.meta.url)('../app/src/main/assets/breaking.js'), items = rows.filter(r => r.ok && r.alert).flatMap(r => rule.parse(r.text, r));
for (const lang of ['en', 'ar']) { const seen = new Set(); for (let h = 24; h >= 0; h--) for (const x of rule.find(items.filter(s => s.lang === lang), Date.now() - h * 36e5)) if (!seen.has(x.h)) { seen.add(x.h); console.log(`${lang} ${h}h ago: ${x.h} [${x.outlets.join(', ')}]`) } }
const bad = rows.filter(r => !r.ok).length;
console.log(`${rows.length - bad} of ${rows.length} answer`);
if (bad * 3 >= rows.length) process.exit(1);
