// Says which outlets answer. Fails only when a third or more do not, because one outlet having a bad day should not stop a release.
import { readFileSync } from 'node:fs';
const feeds = JSON.parse(readFileSync('app/src/main/assets/feeds.json', 'utf8'));
const rows = await Promise.all(feeds.map(async f => {
  try {
    const r = await fetch(f.url, { headers: { 'user-agent': 'Mozilla/5.0 (Android) NarraPaper/1.0' }, signal: AbortSignal.timeout(20000) }), t = await r.text();
    const n = (t.match(/<(item|entry)[\s>]/g) || []).length;
    return { ...f, ok: r.ok && n > 0, note: `HTTP ${r.status}, ${n} stories` };
  } catch (e) { return { ...f, ok: false, note: e.cause?.code || e.message } }
}));
for (const r of rows) console.log(r.ok ? 'ok  ' : 'FAIL', r.name, r.lang, r.url, r.note);
const bad = rows.filter(r => !r.ok).length;
console.log(`${rows.length - bad} of ${rows.length} answer`);
if (bad * 3 >= rows.length) process.exit(1);
