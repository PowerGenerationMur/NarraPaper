// Notifications for the web version go through ntfy.sh, a free push service that needs no account. Its topics are open to anyone,
// so every alert is signed here and the page (web/sw.js) shows only what carries a good signature. The signing key is worked out
// from the repository's secret SIGNING_KEY by a one-way function: nothing about that secret can be learned from it.
import { createECDH, createHmac, createPrivateKey, sign } from 'node:crypto';
export const PUSH = 'https://ntfy.sh', TOPICS = 'narrapaper-news-k7w2', topic = (lang, mode) => `${TOPICS}-${lang}-${mode}`;
export function keys(secret) {
  if (!secret) return null;
  const e = createECDH('prime256v1'), d = createHmac('sha256', secret.trim()).update('NarraPaper alerts 1').digest(); e.setPrivateKey(d);
  const p = e.getPublicKey(), b = x => x.toString('base64url'), jwk = { kty: 'EC', crv: 'P-256', x: b(p.subarray(1, 33)), y: b(p.subarray(33)) };
  const key = createPrivateKey({ key: { ...jwk, d: b(d) }, format: 'jwk' });
  return { public: jwk, sign: text => sign('sha256', Buffer.from(text), { key, dsaEncoding: 'ieee-p1363' }).toString('base64url') };
}
