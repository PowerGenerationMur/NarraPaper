// Puts a folder (DIR, else site) on Cloudflare Pages, and makes the project and the box for phones the first time. Used by .github/workflows/site.yml, and with BETA=1 for the test copy by beta.yml.
// Usage: site.mjs [place]. With "place" it only makes the project and says its address.
import { execFileSync } from 'node:child_process'; import { appendFileSync } from 'node:fs';
const { CLOUDFLARE_API_TOKEN: token, NAME = 'narrapaper', DIR = 'site', BETA } = process.env;
if (!token) { console.log('::notice::The secret CLOUDFLARE_API_TOKEN is missing, so there is nothing to do yet.'); process.exit() }
const api = async (path, body, method = body ? 'POST' : 'GET') => {
  const r = await fetch('https://api.cloudflare.com/client/v4/' + path, { method, headers: { authorization: 'Bearer ' + token, 'content-type': 'application/json' }, body: body && JSON.stringify(body), signal: AbortSignal.timeout(30000) }), x = await r.json();
  if (!x.success) throw Object.assign(Error(`${path.replace(/[0-9a-f]{32}/g, '…')}: HTTP ${r.status} ${JSON.stringify(x.errors)}`), { status: r.status }); return x.result;
};
const accounts = await api('accounts'); if (accounts.length !== 1) throw Error(`the token reaches ${accounts.length} accounts, and must reach one`);
const at = `accounts/${accounts[0].id}/`; console.log('::add-mask::' + accounts[0].id);
const title = NAME + '-phones', box = (await api(at + 'storage/kv/namespaces?per_page=100')).find(x => x.title === title) || await api(at + 'storage/kv/namespaces', { title });
const settings = { compatibility_date: '2026-12-01', kv_namespaces: { PHONES: { namespace_id: box.id } }, ...(BETA && { env_vars: { BETA: { type: 'plain_text', value: '1' } } }) }, deployment_configs = { production: settings, preview: settings };
const there = await api(at + 'pages/projects/' + NAME).catch(e => { if (e.status !== 404) throw e; return null });
const project = there ? await api(at + 'pages/projects/' + NAME, { deployment_configs }, 'PATCH') : await api(at + 'pages/projects', { name: NAME, production_branch: 'main', deployment_configs });
const base = `https://${project.subdomain}/`; console.log('::notice::The app is at ' + base);
if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, `address=${base}\n`);
if (process.argv[2] === 'place') process.exit();
execFileSync('npx', ['--yes', 'wrangler@4.177.0', 'pages', 'deploy', DIR, '--project-name=' + NAME, '--branch=main', '--commit-dirty=true'], { stdio: 'inherit', env: { ...process.env, CLOUDFLARE_ACCOUNT_ID: accounts[0].id } });
// The page, the app and the box answer, nothing in the headers names GitHub, and the phones are shown to nobody.
let bad = 0;
for (const [path, min] of [['get', 1500], ['', 50000], ['push.json', 50], ['phones', 2], ['NarraPaper.apk', 100000]]) {
  let r, n; for (let i = 0; i < 12; i++) { try { r = await fetch(base + path); n = (await r.arrayBuffer()).byteLength; if (r.ok || (path === 'phones' && r.status === 401)) break } catch { } await new Promise(x => setTimeout(x, 10000)) }
  const h = JSON.stringify([...(r?.headers || [])]), ok = (path === 'phones' ? r?.status === 401 : r?.ok && r.headers.get('x-frame-options') === 'DENY') && n >= min && !/github|powergeneration/i.test(h); console.log(ok ? 'ok  ' : 'BAD ', path || '/', r?.status, n, ok ? '' : h); if (!ok) bad++;
}
process.exit(bad ? 1 : 0);
