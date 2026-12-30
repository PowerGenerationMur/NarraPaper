// Puts the folder site on Cloudflare Pages, and makes the project and the box for phones the first time. Used by .github/workflows/site.yml.
import { execFileSync } from 'node:child_process';
const { CLOUDFLARE_API_TOKEN: token, NAME = 'narrapaper' } = process.env;
if (!token) { console.log('::notice::The secret CLOUDFLARE_API_TOKEN is missing, so there is nothing to do yet.'); process.exit() }
const api = async (path, body, method = body ? 'POST' : 'GET') => {
  const r = await fetch('https://api.cloudflare.com/client/v4/' + path, { method, headers: { authorization: 'Bearer ' + token, 'content-type': 'application/json' }, body: body && JSON.stringify(body), signal: AbortSignal.timeout(30000) }), x = await r.json();
  if (!x.success) throw Object.assign(Error(`${path.replace(/[0-9a-f]{32}/g, '…')}: HTTP ${r.status} ${JSON.stringify(x.errors)}`), { status: r.status }); return x.result;
};
const accounts = await api('accounts'); if (accounts.length !== 1) throw Error(`the token reaches ${accounts.length} accounts, and must reach one`);
const at = `accounts/${accounts[0].id}/`; console.log('::add-mask::' + accounts[0].id);
const title = NAME + '-phones', box = (await api(at + 'storage/kv/namespaces?per_page=100')).find(x => x.title === title) || await api(at + 'storage/kv/namespaces', { title });
// The daily numbers. A token without "D1: Edit" still puts the site there, only without them.
let days = null; try {
  days = (await api(at + 'd1/database?per_page=100')).find(x => x.name === NAME + '-counts') || await api(at + 'd1/database', { name: NAME + '-counts' });
  await api(at + `d1/database/${days.uuid}/query`, { sql: 'CREATE TABLE IF NOT EXISTS days (day TEXT NOT NULL, kind TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, kind)) WITHOUT ROWID' });
  await api(at + `d1/database/${days.uuid}/query`, { sql: 'CREATE TABLE IF NOT EXISTS testers (email TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL, day TEXT NOT NULL) WITHOUT ROWID' });
  await api(at + `d1/database/${days.uuid}/query`, { sql: 'CREATE TABLE IF NOT EXISTS ratings (id TEXT PRIMARY KEY, stars INTEGER NOT NULL, text TEXT NOT NULL, kind TEXT NOT NULL, day TEXT NOT NULL) WITHOUT ROWID' });
  await api(at + `d1/database/${days.uuid}/query`, { sql: 'CREATE TABLE IF NOT EXISTS tries (hour TEXT PRIMARY KEY, n INTEGER NOT NULL) WITHOUT ROWID' });
} catch (e) { days = null; console.log('::warning::No daily numbers: add "D1: Edit" to the Cloudflare token. ' + e.message) }
const secret = process.env.NUMBERS_PASSWORD; if (!secret) console.log('::notice::The page with the numbers needs the secret NUMBERS_PASSWORD.');
const settings = { compatibility_date: '2026-12-01', kv_namespaces: { PHONES: { namespace_id: box.id } }, ...(days && { d1_databases: { COUNTS: { id: days.uuid } } }), ...(secret && { env_vars: { NUMBERS_PASSWORD: { type: 'secret_text', value: secret } } }) }, deployment_configs = { production: settings, preview: settings };
const there = await api(at + 'pages/projects/' + NAME).catch(e => { if (e.status !== 404) throw e; return null });
const project = there ? await api(at + 'pages/projects/' + NAME, { deployment_configs }, 'PATCH') : await api(at + 'pages/projects', { name: NAME, production_branch: 'main', deployment_configs });
execFileSync('npx', ['--yes', 'wrangler@4.177.0', 'pages', 'deploy', 'site', '--project-name=' + NAME, '--branch=main', '--commit-dirty=true'], { stdio: 'inherit', env: { ...process.env, CLOUDFLARE_ACCOUNT_ID: accounts[0].id } });
const base = `https://${project.subdomain}/`; console.log('::notice::The app is at ' + base);
// The page, the app and the box answer, and nothing in the headers names GitHub.
let bad = 0;
for (const [path, min] of [['get', 1500], ['privacy', 1500], ['', 50000], ['push.json', 50], ['phones', 2], ['NarraPaper.apk', 100000]]) {
  let r, n; for (let i = 0; i < 12; i++) { try { r = await fetch(base + path); n = (await r.arrayBuffer()).byteLength; if (r.ok) break } catch { } await new Promise(x => setTimeout(x, 10000)) }
  const h = JSON.stringify([...(r?.headers || [])]), ok = r?.ok && n >= min && !/github|powergeneration/i.test(h); console.log(ok ? 'ok  ' : 'BAD ', path || '/', r?.status, n, ok ? '' : h); if (!ok) bad++;
}
process.exit(bad ? 1 : 0);
