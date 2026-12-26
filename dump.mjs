import { gzipSync } from 'node:zlib';
const B = 'https://narrapaper.pages.dev/', m = await (await fetch(B + 'feeds/index.json')).json(), o = { map: m, files: {} };
for (const f of new Set(Object.values(m))) { const r = await fetch(B + (String(f).startsWith('feeds') ? f : 'feeds/' + f)); o.files[f] = r.ok ? await r.text() : 'X' + r.status }
const s = gzipSync(JSON.stringify(o), { level: 9 }).toString('base64'); console.log('FDN', s.length); for (let i = 0; i < s.length; i += 6000) console.log('FD ' + s.slice(i, i + 6000));
