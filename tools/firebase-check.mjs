import { createSign } from 'node:crypto';
let raw = (process.env.KEY || '').trim(); console.log('secret set:', !!raw, 'length', raw.length); if (!raw) process.exit(1);
let k; try { k = JSON.parse(raw); } catch { console.log('not JSON; starts with a brace:', raw[0] === '{'); process.exit(1); }
console.log('type', k.type, 'has key', !!k.private_key, 'package file instead:', !!k.project_info);
const b = x => Buffer.from(JSON.stringify(x)).toString('base64url'), now = Math.floor(Date.now() / 1000), h = b({ alg: 'RS256', typ: 'JWT' }) + '.' + b({ iss: k.client_email, scope: 'https://www.googleapis.com/auth/cloud-platform https://www.googleapis.com/auth/firebase', aud: 'https://oauth2.googleapis.com/token', iat: now, exp: now + 600 });
const t = await (await fetch('https://oauth2.googleapis.com/token', { method: 'POST', body: new URLSearchParams({ grant_type: 'urn:ietf:params:oauth:grant-type:jwt-bearer', assertion: h + '.' + createSign('RSA-SHA256').update(h).sign(k.private_key, 'base64url') }) })).json();
console.log('token', !!t.access_token, t.error || ''); const H = { authorization: 'Bearer ' + t.access_token };
const a = await fetch(`https://firebase.googleapis.com/v1beta1/projects/${k.project_id}/androidApps`, { headers: H }), j = await a.json(); console.log('apps', a.status, (j.apps || []).map(x => x.packageName + ' ' + x.state).join(', '), j.error?.status || '');
for (const x of j.apps || []) { const c = await fetch(`https://firebase.googleapis.com/v1beta1/${x.name}/config`, { headers: H }); console.log('config', c.status); }
const m = await fetch(`https://fcm.googleapis.com/v1/projects/${k.project_id}/messages:send`, { method: 'POST', headers: { ...H, 'content-type': 'application/json' }, body: JSON.stringify({ validate_only: true, message: { topic: 'try', data: { a: '1' } } }) }); console.log('messaging', m.status, (await m.json()).error?.status || 'fine');
