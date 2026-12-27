// The page may run only its own scripts and talk only to the addresses it needs, so a story that smuggles in code can do nothing.
// The scripts inside index.html are named by their fingerprints: run "node tools/csp.mjs" after every change to that file. "node tools/csp.mjs check" only looks, as the build does.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
const F = 'app/src/main/assets/index.html', page = readFileSync(F, 'utf8');
const marks = [...page.matchAll(/<script>([\s\S]*?)<\/script>(?=\n|$)/g)].map(m => `'sha256-${createHash('sha256').update(m[1]).digest('base64')}'`);
if (marks.length !== 3) throw Error(`the page has ${marks.length} scripts of its own, not 3`);
// np: is the app's own address on an iPhone.
const rule = ["default-src 'none'", `script-src 'self' np: ${marks.join(' ')}`, "style-src 'self' np: 'unsafe-inline' https://fonts.googleapis.com", "font-src 'self' np: https://fonts.gstatic.com", "img-src 'self' np: data: blob: https:",
  "media-src 'self' np: data: blob: https://powergenerationmur.github.io", "connect-src 'self' np: https://powergenerationmur.github.io https://api.gold-api.com https://raw.githubusercontent.com https://cdn.jsdelivr.net",
  "manifest-src 'self'", "worker-src 'self'", "base-uri 'none'", "form-action 'none'", "object-src 'none'"].join('; ');
const made = page.replace(/(<meta http-equiv="Content-Security-Policy" content=")[^"]*/, (_, a) => a + rule);
if (!made.includes(rule)) throw Error('the page has no place for the rule');
if (process.argv[2] === 'check') { if (made !== page) { console.log('BAD  index.html changed: run "node tools/csp.mjs"'); process.exit(1) } console.log('ok   the page runs only its own scripts') }
else { writeFileSync(F, made); console.log('index.html is up to date') }
