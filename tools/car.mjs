// The stories that the announcers have read, for the radio in the car (Car.java): dist/car/ar.json and en.json, with what the break plays.
// voice-list.mjs writes voice-car.json, every story with the name of its recording; this keeps those whose recording is there. The app's address adds the ones of the last hours (site/_worker.js).
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
const json = f => JSON.parse(readFileSync(f, 'utf8')), all = json('voice-car.json'), have = json('dist/voice/index.json'), br = json('dist/breaks/breaks.json'); mkdirSync('dist/car', { recursive: true });
for (const lang of ['ar', 'en']) {
  const stories = all.filter(x => x.lang === lang && have[x.key]).sort((a, b) => b.time - a.time).slice(0, 150).map(({ id, key, h, region, time, pic }) => ({ id, key, h, region, time, pic: pic && existsSync(`dist/pics/${pic}.webp`) ? `pics/${pic}.webp` : null, sec: Math.round(have[key].t.at(-1) * 10) / 10 }));
  writeFileSync(`dist/car/${lang}.json`, JSON.stringify({ stories, breaks: { music: br.music, parts: br[lang] || [] } })); console.log(`car ${lang}: ${stories.length} stories, ${stories.filter(x => x.pic).length} with a picture`);
}
