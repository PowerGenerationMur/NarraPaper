// The test copy. "beta.mjs mark" writes Test on the page's name plate, before the page and the Android app are built. "beta.mjs join" puts the site's own files and the app beside the page in dist.
// Only beta.yml uses this: it changes files of the checkout.
import { copyFileSync, readFileSync, statSync, writeFileSync } from 'node:fs';
const swap = (f, a, b) => { const s = readFileSync(f, 'utf8'); if (!s.includes(a)) throw Error(`${f} has no ${a}`); writeFileSync(f, s.replaceAll(a, b)) };
if (process.argv[2] === 'mark') {
  swap('app/src/main/assets/index.html', '<small>Beta</small>', '<small>Test</small>');
  swap('web/manifest.webmanifest', '"NarraPaper"', '"NarraPaper Test"'); swap('tools/build-web.mjs', 'apple-mobile-web-app-title" content="NarraPaper"', 'apple-mobile-web-app-title" content="NarraPaper Test"');
  swap('site/get.html', '<h1 dir="ltr">NarraPaper</h1>', '<h1 dir="ltr">NarraPaper Test</h1>');
} else if (process.argv[2] === 'join') {
  copyFileSync('site/_worker.js', 'dist/_worker.js'); copyFileSync('site/get.html', 'dist/get.html'); copyFileSync('NarraPaper.apk', 'dist/NarraPaper.apk');
  writeFileSync('dist/version.json', JSON.stringify({ code: +process.env.BUILD_NO })); console.log('the app takes', statSync('dist/NarraPaper.apk').size, 'bytes');
} else throw Error('mark or join?');
