/* Runs inside the app on the iPhone simulator, in test builds only. Uses the app and writes down what happened; the job reads the log. */
(async () => {
  const $ = s => document.querySelector(s), wait = ms => new Promise(r => setTimeout(r, ms)), say = (n, ok, more = '') => console.log(`NP_TEST ${ok ? 'ok' : 'FAIL'} ${n} ${more}`);
  const until = async (f, ms) => { for (let t = 0; t < ms; t += 250) { if (f()) return true; await wait(250) } return false };
  const snap = async n => { console.log('NP_SNAP ' + n); await wait(9000) };
  if (window.NP_TESTED) return; window.NP_TESTED = true;
  const second = localStorage.getItem('test') === '1';
  say('news arrived', await until(() => +($('#pn').textContent.split('/')[1] || 0) > (second ? 0 : 5), 90000)); await wait(4000);
  const alerts = NP_LIVE.canAlert;
  if (second) { say('kept the news and the choices after closing', !alerts || localStorage.getItem('np-alerts') === 'all'); console.log('NP_TEST done'); return }
  say('asks about alerts only if there are some', await until(() => $('#want').hidden === !alerts, 20000)); await snap('1-ask');
  if (alerts) $('#wy').click(); say('alerts turn on', !alerts || await until(() => localStorage.getItem('np-alerts') === 'all', 10000)); Native.check(); await snap('2-news');
  const at = $('#pn').textContent; say('shows prices', await until(() => !$('#tick').hidden && /168|1\d\d,\d{3}/.test($('#tick').textContent), 15000), $('#tick').getAttribute('aria-label')); loud(.6); say('the volume knob turns', await until(() => $('#kp').style.getPropertyValue('--k') !== '135deg', 10000));
  $('#kt').click(); say('the right knob turns to the next story', await until(() => $('#pn').textContent !== at, 15000), $('#pn').textContent);
  const go = async (lang, label) => { $('#cfg1').click(); await wait(900); await snap(label + '-options'); $('#yes').click(); say('reads ' + lang, await until(() => $('#radio').classList.contains('live') && $('#rl .now'), 45000), $('#vn').textContent); await snap(label + '-reading'); if (label[0] === '3') { $('#open').click(); say('opens the full story', await until(() => document.body.classList.contains('full') && !!$('.w.now'), 20000)); await snap('3-story') } NP_PAUSE(); await wait(500); say('pauses', $('#q').textContent); while (NP_BACK()) await wait(500); await wait(600) };
  const first = document.documentElement.lang; await go(first, '3-' + first); $('#lang').click(); await wait(1500); await go(first === 'ar' ? 'en' : 'ar', '4-other');
  $('#shot1').click(); say('saves a photo', await until(() => !$('#toast button').hidden && $('#toast').classList.contains('up'), 25000), $('#toast').textContent); await snap('5-saved');
  const s = JSON.parse(localStorage.getItem('np-live')).stories.find(x => x[document.documentElement.lang]); await NP_OPEN({ id: s.id, lang: document.documentElement.lang }); say('an alert opens its story', await until(() => document.body.classList.contains('full') && $('#sh').textContent.replace(/\s+/g, '') === s[document.documentElement.lang].h.replace(/\s+/g, ''), 15000)); await snap('6-from-alert');
  NP_BACK(); Native.turn('side'); say('the radio turns on its side', await until(() => innerWidth > innerHeight && !$('#pic').offsetParent, 8000)); await wait(800); await snap('7-radio');
  $('#kp').click(); say('the radio reads', await until(() => $('#radio').classList.contains('live') && $('#rl .now'), 20000), $('#rq').textContent); await wait(3000); say('the voice keeps going', $('#radio').classList.contains('live')); await snap('8-radio-on');
  $('#kf').click(); await wait(500); Native.turn('up'); say('turns back', await until(() => !!$('#pic').offsetParent, 8000)); NP_PAUSE();
  localStorage.setItem('test', '1'); await wait(500); console.log('NP_TEST done');
})().catch(e => console.log('NP_TEST FAIL threw ' + e));
