import { gzipSync } from 'node:zlib';
const o = {}; for (const u of ['https://almadapaper.net/feed/', 'https://baghdadtoday.news/rss']) { const r = await fetch(u, { headers: { 'user-agent': 'Mozilla/5.0 (Android) NarraPaper/1.0' } }); o[u] = await r.text() }
const s = gzipSync(JSON.stringify(o), { level: 9 }).toString('base64'); console.log('FDN', s.length); for (let i = 0; i < s.length; i += 6000) console.log('FD ' + s.slice(i, i + 6000));
