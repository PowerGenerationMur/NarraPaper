// Users of the real Android app on a virtual phone, one after the other. Each starts with an empty app, is asked for permission by Android, gets every alert while the app is closed,
// and uses everything in it (page.js). The page is reached through the web view's debugging port, which only the test build opens. Usage: android.mjs FIRST COUNT
import { execFileSync } from 'node:child_process'; import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { heads } from './feeds.mjs'; import { who } from './who.mjs';
const [first, count] = process.argv.slice(2).map(Number), PAGE = readFileSync('tools/users/page.js', 'utf8'), APP = 'app.narrapaper', sleep = ms => new Promise(r => setTimeout(r, ms)); mkdirSync('out', { recursive: true });
const adb = (...a) => execFileSync('adb', a, { encoding: 'utf8', timeout: 60000, maxBuffer: 1e8, stdio: ['ignore', 'pipe', 'pipe'] }), sh = c => { try { return adb('shell', c) } catch (e) { return String(e.stdout || '') + String(e.stderr || '') } };
const until = async (f, ms) => { const end = Date.now() + ms; for (;;) { const x = await f(); if (x) return x; if (Date.now() > end) return null; await sleep(300) } };
// Five kinds of phone: usual, small and cheap, large, tall, and a tablet; some with big letters and some dark.
const KINDS = [['1080x2400', 420, 1], ['720x1600', 320, 1], ['1440x3120', 560, 1], ['1080x2340', 440, 1.3], ['1600x2560', 320, 1]];
const log = () => sh('logcat -d -v raw'), shot = n => writeFileSync(`out/${n}.png`, execFileSync('adb', ['exec-out', 'screencap', '-p'], { maxBuffer: 1e8 }));
const nodes = () => { sh('rm -f /sdcard/ui.xml; uiautomator dump /sdcard/ui.xml'); const x = sh('cat /sdcard/ui.xml'); return [...x.matchAll(/<node [^>]*>/g)].map(([n]) => { const g = k => (n.match(new RegExp(`${k}="([^"]*)"`)) || [])[1] || '', b = g('bounds').match(/\d+/g)?.map(Number) || [0, 0, 0, 0]; return { id: g('resource-id'), text: g('text'), at: [(b[0] + b[2]) >> 1, (b[1] + b[3]) >> 1] } }) };
const tap = async (f, ms) => { const n = await until(() => nodes().find(f), ms); if (n) sh(`input tap ${n.at.join(' ')}`); return !!n };
let port = 9300, ws = null, seq = 0; const asks = new Map();
async function join(ms = 60000) {
  try { ws?.close() } catch { } const t = await until(async () => { const pid = sh(`pidof ${APP}`).trim(); if (!pid) return; try { adb('forward', '--remove-all'); adb('forward', `tcp:${++port}`, `localabstract:webview_devtools_remote_${pid.split(' ')[0]}`); return (await (await fetch(`http://127.0.0.1:${port}/json`, { signal: AbortSignal.timeout(3000) })).json()).find(x => x.url.includes('appassets')) } catch { } }, ms);
  if (!t) throw Error('the app shows no page'); ws = new WebSocket(t.webSocketDebuggerUrl.replace(/\/\/[^/]*/, `//127.0.0.1:${port}`)); await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = () => no(Error('no way into the page')) });
  ws.onmessage = m => { const d = JSON.parse(m.data), f = asks.get(d.id); if (f) { asks.delete(d.id); f(d) } };
}
const js = (expression, ms = 170000) => new Promise((ok, no) => { const id = ++seq, t = setTimeout(() => { asks.delete(id); no(Error('the page did not answer')) }, ms); asks.set(id, d => { clearTimeout(t); d.result?.exceptionDetails ? no(Error(d.result.exceptionDetails.exception?.description || 'error')) : ok(d.result?.result?.value) }); ws.send(JSON.stringify({ id, method: 'Runtime.evaluate', params: { expression, awaitPromise: true, returnByValue: true, userGesture: true } })) });
const start = (more = '') => { const x = sh(`am start -W -n ${APP}/.MainActivity ${more}`); return +(x.match(/TotalTime: (\d+)/) || [])[1] || 0 };
const shown = () => { const d = sh('dumpsys notification --noredact'), list = d.slice(d.indexOf('Notification List:'), d.indexOf('mArchive') > 0 ? d.indexOf('mArchive') : undefined); return list.split('NotificationRecord(').filter(x => x.includes(`pkg=${APP}`)).map(x => ({ title: (x.match(/android\.title=String \((.*)\)/) || [])[1] || '', text: (x.match(/android\.text=String \((.*)\)/) || [])[1] || '' })) };
const enter = async u => { await join(); await js(`window.NP_ME=${JSON.stringify(u)};${PAGE};1`) };

for (let i = first; i < first + count; i++) {
  const u = who(i), [size, density, font] = KINDS[i % 5], steps = [], ok = (n, x, more = '', ms = 0) => steps.push({ n, ok: x === null ? null : !!x, ms, more: String(more).slice(0, 200) }), began = Date.now();
  const go = async (n, ...a) => { try { steps.push(await js(`NP_U.run(${[n, ...a].map(x => JSON.stringify(x)).join()})`)) } catch (e) { ok(n, false, e.message) } };
  try {
    sh('cmd statusbar collapse; input keyevent HOME'); sh(`pm clear ${APP}`); sh(`wm size ${size}; wm density ${density}; settings put system font_scale ${font}; cmd uimode night ${i % 3 ? 'no' : 'yes'}; cmd window user-rotation lock 0`);
    sh(`cmd locale set-app-locales ${APP} --user 0 --locales ${u.lang === 'ar' ? 'ar-IQ' : 'en-US'}`); sh('logcat -c');
    const cold = start(); await enter(u); ok('starts', cold > 0, cold + ' ms', cold); await go('news'); await go('language'); await go('noOverflow'); await go('alertsAsk');
    /* Turn alerts on, and answer Android's own question. */
    const on = js('NP_U.run("alertsOn")'); const asked = await tap(n => /permission_allow_button$/.test(n.id), 14000); ok('androidAsks', asked); steps.push(await on.catch(e => ({ n: 'alertsOn', ok: false, ms: 0, more: e.message }))); await go('alertsMode');
    ok('confirmation', await until(() => shown().some(n => n.text === (u.lang === 'ar' ? 'تنبيهات الأخبار العاجلة مفعّلة، وستظهر هنا.' : 'Breaking news alerts are on. They will appear here.')), 5000), JSON.stringify(shown()).slice(0, 150));
    /* The app is closed. Android runs its background check now instead of in 15 minutes, four times. */
    sh('input keyevent HOME'); await sleep(700); const was = sh(`pidof ${APP}`).trim(); sh(`run-as ${APP} kill -9 ${was}`); await sleep(500); const alone = sh(`pidof ${APP}`).trim() !== was, checks = [], t0 = Date.now(); sh('logcat -c');
    for (let k = 1; k <= 4; k++) { sh(`cmd jobscheduler run -f ${APP} 1`); const n = await until(() => { const x = log().match(/NP_CHECK (?:read|failed).*/g); return x?.length >= k && x }, 25000); if (!n) break; checks.push(n[k - 1]) }
    ok('backgroundCheck', checks.length === 4 && checks.every(c => /read [1-9]/.test(c)), `closed: ${alone}; ` + checks.join(' | '), Math.round((Date.now() - t0) / 4));
    await sleep(600); const seen = shown(), H = heads(u.lang), n = x => seen.filter(s => x.h.includes(s.text)).length, miss = H.filter(x => x.want.includes(u.mode) && !n(x)), extra = H.filter(x => !x.want.includes(u.mode) && n(x));
    ok('alerts', !miss.length, miss.length ? 'missing ' + miss.map(x => x.id) : seen.map(s => s.title).join(' / ')); ok('noFalseAlerts', !extra.length, extra.map(x => x.id)); const said = checks.map(c => c.split('alert: ')[1]); ok('noDoubleAlerts', said[3] === 'none' && seen.length === new Set(seen.map(s => s.text)).size, said.join(' | '));
    /* Taps on the notifications themselves, each with the app closed: one that stands alone, one inside the group that Android makes of four, and the group while it is folded. */
    const top = () => sh('dumpsys activity activities | grep -m1 topResumedActivity').includes(APP), close = async () => { sh('input keyevent HOME'); await sleep(900); const p = sh(`pidof ${APP}`).trim(); if (p) sh(`run-as ${APP} kill -9 ${p}`); await sleep(500); sh('cmd statusbar expand-notifications'); await sleep(1300) };
    const mine = t => H.some(x => x.h.includes(t)), sees = () => nodes().filter(x => mine(x.text)), folded = x => !/id\/(text|big_text)$/.test(x.id);
    const press = async (n, x) => { const t = Date.now(); sh('logcat -c'); sh(`input tap ${x.at.join(' ')}`); if (!await until(top, 8000)) return ok(n, false, `nothing opened, ${x.id}`); await enter(u); const good = await until(() => js(`document.body.classList.contains('full')&&document.getElementById('sh').textContent.replace(/\\s/g,'')===${JSON.stringify(x.text.replace(/\s/g, ''))}`), 12000); const how = (log().match(/START u0.*app\.narrapaper.*/) || [''])[0].slice(0, 90); ok(n, good, good ? '' : `the app opened without the story, ${x.id}; ${how}`, Date.now() - t); await js('NP_U.home()') };
    await close(); if (i % 10 === 0) shot(`android-${i}-alerts`); let see = sees(), lone = see.find(x => !folded(x)); if (lone) await press('tapAlone', lone); else ok('tapAlone', null, see.map(x => x.id).join());
    await close(); see = sees(); let group = see.find(folded); if (group) { await press('tapFolded', group); await close(); group = sees().find(folded); if (group) { const b = nodes().filter(x => /expand_button/.test(x.id) && x.at[1] <= group.at[1]).at(-1); if (b) { sh(`input tap ${b.at.join(' ')}`); await sleep(1200); const x = sees().find(x => x.text === group.text && !folded(x)); if (x) await press('tapUnfolded', x); else ok('tapUnfolded', null, 'did not unfold') } } } else ok('tapFolded', null, 'no group');
    if (!top()) { sh('cmd statusbar collapse'); start(); await enter(u); await go('news') }
    sh('cmd statusbar collapse');
    if (process.env.STEPS !== 'alerts') for (const s of await js('NP_U.CORE')) { await go(s); if (s === 'photo') ok('photoInGallery', /NarraPaper-/.test(sh('content query --uri content://media/external/images/media --projection _display_name')), '') }
    if (i % 10 === 0) shot(`android-${i}`);
    sh('cmd window user-rotation lock 1'); await until(() => js('innerWidth>innerHeight'), 10000); await sleep(600); await go('turned'); if (i % 10 === 0) shot(`android-${i}-side`); sh('cmd window user-rotation lock 0'); await sleep(1200);
    sh('svc wifi disable; svc data disable'); await sleep(1500); await go('offline'); sh('svc wifi enable; svc data enable');
    /* Closed by force and opened again: the news and the choices are still there. */
    sh(`am force-stop ${APP}`); const again = start(); await enter(u); await go('kept'); steps.at(-1).ms = again; await go('alertsOff'); { const gone = !/JOB #\S+\/1:/.test(sh(`dumpsys jobscheduler ${APP}`).split('Registered').at(-1).split('\n').filter(l => l.includes('/.Alerts')).join('\n')); ok('jobGone', gone, gone ? '' : 'the background check is still planned') };
    const mem = +(sh(`dumpsys meminfo ${APP}`).match(/TOTAL(?: PSS)?:?\s+(\d+)/) || [])[1]; ok('memory', mem < 600000, Math.round(mem / 1024) + ' MB');
  } catch (e) { ok('session', false, e.message); console.log('BROKEN ' + log().split('\n').filter(l => /narrapaper|NP_|FATAL|devtools/i.test(l)).slice(-25).join('\n')); try { shot(`android-${i}-broken`) } catch { } sh('svc wifi enable; svc data enable') }
  const L = log(), bad = (L.match(/Process: app\.narrapaper.*|"Uncaught.*|ANR in app\.narrapaper.*|NP_LOST.*/g) || []); ok('noCrash', !bad.some(b => !/NP_LOST/.test(b)), bad.join(' ').slice(0, 200));
  writeFileSync(`out/android-${i}.json`, JSON.stringify({ ...u, platform: 'android', kind: `${size}@${density}x${font}`, sec: Math.round((Date.now() - began) / 1000), steps }));
  console.log(`user ${i} ${u.lang} ${u.mode} ${size} ${Math.round((Date.now() - began) / 1000)}s: ${steps.filter(s => s.ok).length}/${steps.filter(s => s.ok !== null).length} ` + steps.filter(s => s.ok === false).map(s => `${s.n} (${s.more})`).join('; '));
  console.log('DATA ' + JSON.stringify({ ...u, platform: 'android', kind: `${size}@${density}x${font}`, sec: Math.round((Date.now() - began) / 1000), steps }));
}
process.exit(0);
