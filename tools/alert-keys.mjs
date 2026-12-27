// The keys for notifications. All are worked out from the repository's secret SIGNING_KEY by a one-way function: nothing about that secret can be learned from them.
// "push" proves to Apple, Google and Mozilla that a notification comes from this repository. "push" also proves to the site's own address that it is the watch that asks for the phones (site/_worker.js). "phones" opens what a phone writes in its issue (tools/phones.mjs).
import { createECDH, createHmac } from 'node:crypto';
export function keys(secret) {
  if (!secret) return null;
  const make = name => { const e = createECDH('prime256v1'); e.setPrivateKey(createHmac('sha256', secret.trim()).update('NarraPaper ' + name).digest()); return { e, public: e.getPublicKey().toString('base64url') } };
  return { push: make('push 1'), phones: make('phones 1') };
}
