// The iPhones and browsers that want breaking news, and how to reach them: straight through Apple's, Google's or Mozilla's push service, with no other service between.
// A phone signs up at the site's own address (site/_worker.js), named in tools/site.json, or with an issue in this repository when it uses the copy on GitHub Pages.
// Either way its address is encrypted, and only the repository's secret opens it. An open issue is a phone that gets alerts; closing it ends them. Usage: phones.mjs welcome ISSUE
import { createCipheriv, createDecipheriv, createECDH, createHash, createPrivateKey, hkdfSync, randomBytes, sign } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { keys } from './alert-keys.mjs';
const SITE = process.env.SITE ?? JSON.parse(readFileSync(new URL('site.json', import.meta.url), 'utf8')).address;
const REPO = process.env.GITHUB_REPOSITORY, gh = (...a) => execFileSync('gh', ['api', ...a], { encoding: 'utf8', timeout: 30000, maxBuffer: 2e8 }), b64 = x => Buffer.from(x).toString('base64url'), un = x => Buffer.from(x, 'base64url');
const derive = (ikm, salt, info, n) => Buffer.from(hkdfSync('sha256', ikm, salt, info, n));
// Anyone can open an issue, so only the real push services are ever called.
const SERVICE = /^https:\/\/(web\.push\.apple\.com|fcm\.googleapis\.com|updates\.push\.services\.mozilla\.com)\//, MOST = 500;

export function open(body, key) {
  try {
    const x = un(body.match(/NP1\.([\w-]{100,3000})/)[1]), from = x.subarray(0, 65), iv = x.subarray(65, 77), end = x.length - 16;
    const d = createDecipheriv('aes-256-gcm', derive(key.phones.e.computeSecret(from), from, 'NarraPaper phone', 32), iv); d.setAuthTag(x.subarray(end));
    const p = JSON.parse(Buffer.concat([d.update(x.subarray(77, end)), d.final()]).toString());
    return SERVICE.test(p.endpoint) && un(p.p256dh).length === 65 && un(p.auth).length === 16 && ['ar', 'en'].includes(p.lang) && ['iraq', 'all', 'world'].includes(p.mode) ? { ...p, mode: p.mode === 'world' ? 'world' : 'all' } : null;
  } catch { return null }
}
/* The newest issue of a phone counts. Older ones by the same phone are closed. */
export async function list(key) {
  const all = new Map();
  for (let page = 1; page <= 5; page++) {
    const a = JSON.parse(gh(`repos/${REPO}/issues?state=open&per_page=100&page=${page}`));
    for (const i of a) { const p = !i.pull_request && open(i.body || '', key); if (!p) continue; if (all.has(p.endpoint)) close(i.number); else if (all.size < MOST) all.set(p.endpoint, { ...p, issue: i.number }) }
    if (a.length < 100) break;
  }
  if (SITE) try {
    const r = await fetch(SITE + 'phones', { signal: AbortSignal.timeout(20000) }); if (!r.ok) throw Error('HTTP ' + r.status);
    for (const code of await r.json()) { const p = open(code, key); if (p && (all.has(p.endpoint) || all.size < MOST)) all.set(p.endpoint, { ...p, site: true }) }
  } catch (e) { console.log('::warning::the phones at the site: ' + e.message) }
  return [...all.values()];
}
/* A phone that turned its notifications off is forgotten. */
const forget = async p => { if (p.issue) close(p.issue); if (p.site) await fetch(SITE + 'phones', { method: 'DELETE', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ id: createHash('sha256').update(p.endpoint).digest('hex') }), signal: AbortSignal.timeout(20000) }).catch(e => console.log('::warning::' + e.message)) };
const close = n => { try { gh('-X', 'PATCH', `repos/${REPO}/issues/${n}`, '-f', 'state=closed') } catch (e) { console.log('::warning::issue ' + n + ' stays open') } };

/* One notification, encrypted for the phone (RFC 8291) and signed for the push service (RFC 8292). */
export async function send(p, data, key) {
  const me = createECDH('prime256v1'), mine = me.generateKeys(), theirs = un(p.p256dh), salt = randomBytes(16);
  const ikm = derive(me.computeSecret(theirs), un(p.auth), Buffer.concat([Buffer.from('WebPush: info\0'), theirs, mine]), 32);
  const c = createCipheriv('aes-128-gcm', derive(ikm, salt, 'Content-Encoding: aes128gcm\0', 16), derive(ikm, salt, 'Content-Encoding: nonce\0', 12));
  const size = Buffer.alloc(5); size.writeUInt32BE(4096); size[4] = 65;
  const body = Buffer.concat([salt, size, mine, c.update(Buffer.concat([Buffer.from(JSON.stringify(data)), Buffer.from([2])])), c.final(), c.getAuthTag()]);
  const pub = un(key.push.public), jwk = { kty: 'EC', crv: 'P-256', x: b64(pub.subarray(1, 33)), y: b64(pub.subarray(33)), d: b64(Buffer.concat([Buffer.alloc(32), key.push.e.getPrivateKey()]).subarray(-32)) };
  const said = b64('{"typ":"JWT","alg":"ES256"}') + '.' + b64(JSON.stringify({ aud: new URL(p.endpoint).origin, exp: Math.floor(Date.now() / 1000) + 36000, sub: SITE || 'https://github.com/' + REPO }));
  const proof = said + '.' + b64(sign('sha256', Buffer.from(said), { key: createPrivateKey({ key: jwk, format: 'jwk' }), dsaEncoding: 'ieee-p1363' }));
  const r = await fetch(p.endpoint, { method: 'POST', redirect: 'manual', body, signal: AbortSignal.timeout(20000), headers: { ttl: data.id === 'daily' ? '28800' : '7200', urgency: 'high', 'content-type': 'application/octet-stream', 'content-encoding': 'aes128gcm', authorization: `vapid t=${proof}, k=${key.push.public}` } });
  if (r.ok) return true;
  console.log(`::warning::phone ${id(p)}: ${new URL(p.endpoint).host} says HTTP ${r.status} ${(await r.text()).slice(0, 200)}`);
  if (r.status === 404 || r.status === 410) await forget(p); // This phone turned its notifications off.
  return false;
}
export const id = p => createHash('sha256').update(p.endpoint).digest('hex').slice(0, 8);

if (process.argv[2] === 'welcome' && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const key = keys(process.env.SIGNING_KEY), n = +process.argv[3], p = key && open(JSON.parse(gh(`repos/${REPO}/issues/${n}`)).body || '', key);
  if (!p) console.log('This issue is not a phone'); else { const ok = await send({ ...p, issue: n }, { welcome: true, lang: p.lang }, key); console.log(`Phone ${id(p)}, ${p.lang} ${p.mode}: ${ok ? 'welcomed' : 'NOT REACHED'}`); await list(key); if (!ok) process.exit(1) }
}
