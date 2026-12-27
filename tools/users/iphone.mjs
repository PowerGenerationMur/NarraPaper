// Users of the real iPhone app on a simulator, one after the other, each with a new installation. The app runs the steps itself (NP_TEST, in test builds only) and this reads what it prints.
// Usage: iphone.mjs APP FIRST COUNT
import { execFileSync, spawn } from 'node:child_process'; import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { heads } from './feeds.mjs'; import { who } from './who.mjs';
const [app, a, b] = process.argv.slice(2), first = +a, count = +b, ID = 'app.narrapaper', PAGE = readFileSync('tools/users/page.js', 'utf8'), sleep = ms => new Promise(r => setTimeout(r, ms)); mkdirSync('out', { recursive: true });
const sim = (...x) => execFileSync('xcrun', ['simctl', ...x], { encoding: 'utf8', timeout: 300000, stdio: ['ignore', 'pipe', 'pipe'] });
const all = Object.entries(JSON.parse(sim('list', 'devices', 'available', '-j')).devices).filter(([k]) => /iOS/.test(k)).sort(([x], [y]) => y.localeCompare(x, 'en', { numeric: true }))[0][1];
const KINDS = [/Pro Max/, /^iPhone (SE|\d+e)|mini/, /^iPhone \d+$|Air/, /^iPad/], phone = all.find(d => KINDS[Math.floor(first / count) % 4].test(d.name)) || all.find(d => /^iPhone/.test(d.name)); console.log('On ' + phone.name);
sim('boot', phone.udid); execFileSync('xcrun', ['simctl', 'bootstatus', phone.udid, '-b'], { stdio: 'ignore', timeout: 1500000 }); // The first start of a simulator can take ten minutes.
const script = u => `(async()=>{if(window.NP_ME)return;window.NP_ME=${JSON.stringify(u)};${PAGE};const say=r=>console.log('NP_STEP '+JSON.stringify(r)),go=async(n,...a)=>say(await NP_U.run(n,...a));
 if(localStorage.getItem('test')){await go('news');await go('kept');await go('alertsOff');console.log('NP_DONE');return}
 for(const n of['news','language','noOverflow','alertsAsk','alertsOn','alertsMode'])await go(n);
 for(let i=0;i<4;i++){Native.check();await new Promise(r=>setTimeout(r,2500))}
 await NP_U.run('related');console.log('NP_PICTURE a');await new Promise(r=>setTimeout(r,1500));
 for(const n of NP_U.CORE){await go(n);if(n==='photo')console.log('NP_PICTURE b')}
 Native.turn('side');await new Promise(r=>setTimeout(r,2500));await go('turned');console.log('NP_PICTURE c');await new Promise(r=>setTimeout(r,1500));Native.turn('up');await new Promise(r=>setTimeout(r,1500));
 localStorage.setItem('test','1');await new Promise(r=>setTimeout(r,500));console.log('NP_DONE')})().catch(e=>console.log('NP_STEP '+JSON.stringify({n:'session',ok:false,ms:0,more:String(e)})));`;
const use = (u, i) => new Promise(ok => {
  let log = '', pics = 0; const c = spawn('xcrun', ['simctl', 'launch', '--console-pty', '--terminate-running-process', phone.udid, ID, '-AppleLanguages', u.lang === 'ar' ? '(ar-IQ)' : '(en-US)', '-AppleLocale', u.lang === 'ar' ? 'ar_IQ' : 'en_US'], { env: { ...process.env, SIMCTL_CHILD_NP_TEST: Buffer.from(script(u)).toString('base64') }, stdio: ['ignore', 'pipe', 'pipe'] });
  const end = async () => { clearTimeout(t); await sleep(300); try { sim('terminate', phone.udid, ID) } catch { } ok(log) }; let over = false; const t = setTimeout(() => { if (!over) { over = true; end() } }, 420000);
  const hear = d => { log += d; const p = [...log.matchAll(/NP_PICTURE (\w)/g)]; if (p.length > pics) { pics = p.length; if (i % 10 === 0) try { sim('io', phone.udid, 'screenshot', `out/iphone-${i}-${p.at(-1)[1]}.png`) } catch { } } if (!over && log.includes('NP_DONE')) { over = true; end() } }; c.stdout.on('data', hear); c.stderr.on('data', hear); c.on('close', () => { if (!over) { over = true; log += '\nNP_CLOSED'; end() } });
});
for (let i = first; i < first + count; i++) {
  const u = who(i), began = Date.now(); let steps = [], log = ''; const ok = (n, x, more = '', ms = 0) => steps.push({ n, ok: x === null ? null : !!x, ms, more: String(more).slice(0, 200) }), read = l => [...l.matchAll(/NP_STEP (\{.*\})/g)].map(m => { try { return JSON.parse(m[1]) } catch { return { n: 'unreadable', ok: false, ms: 0, more: m[1].slice(0, 100) } } });
  try {
    try { sim('uninstall', phone.udid, ID) } catch { } sim('install', phone.udid, app); sim('privacy', phone.udid, 'grant', 'photos-add', ID); sim('ui', phone.udid, 'appearance', i % 3 ? 'light' : 'dark');
    log = await use(u, i); steps = read(log); ok('finished', log.includes('NP_DONE'), log.slice(-150));
    const told = [...log.matchAll(/NP_ALERTED (.*?) \| (.*)/g)].map(m => ({ title: m[1], text: m[2].trim() })), checks = log.match(/NP_CHECK (?:read|failed).*/g) || [], H = heads(u.lang), n = x => told.filter(s => x.h.includes(s.text)).length;
    ok('confirmation', told.some(t => t.title === 'NarraPaper')); ok('backgroundCheck', checks.length === 4 && checks.every(c => /read [1-9]/.test(c)), checks.join(' | '));
    const miss = H.filter(x => x.want.includes(u.mode) && !n(x)), extra = H.filter(x => !x.want.includes(u.mode) && n(x)), twice = H.filter(x => n(x) > 1); ok('alerts', !miss.length, miss.length ? 'missing ' + miss.map(x => x.id) : told.map(s => s.title).join(' / ')); ok('noFalseAlerts', !extra.length, extra.map(x => x.id)); ok('noDoubleAlerts', !twice.length, twice.map(x => x.id));
    const second = await use(u, i + .5); steps.push(...read(second).filter(s => s.n !== 'news')); ok('opensAgain', second.includes('NP_DONE'), second.slice(-150)); log += second;
  } catch (e) { ok('session', false, e.message) }
  const bad = log.match(/Uncaught.*|NP_LOST.*|NP_CLOSED/g) || []; ok('noCrash', !bad.some(x => !/NP_LOST/.test(x)), bad.join(' ')); steps.push({ n: 'voice', ok: null, ms: 0, more: [...new Set((log.match(/NP_SPEAKS .*/g) || []).map(x => x.trim()))].join(' | ').slice(0, 300) });
  writeFileSync(`out/iphone-${i}.json`, JSON.stringify({ ...u, platform: 'iphone', kind: phone.name, sec: Math.round((Date.now() - began) / 1000), steps }));
  console.log(`user ${i} ${u.lang} ${u.mode} ${Math.round((Date.now() - began) / 1000)}s: ${steps.filter(s => s.ok).length}/${steps.filter(s => s.ok !== null).length} ` + steps.filter(s => s.ok === false).map(s => `${s.n} (${s.more})`).join('; ')); console.log('DATA ' + JSON.stringify({ ...u, platform: 'iphone', kind: phone.name, sec: Math.round((Date.now() - began) / 1000), steps }));
}
process.exit(0);
