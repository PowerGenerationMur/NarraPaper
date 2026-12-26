// Checks the categories with headlines whose country and issue are plain.
import { createRequire } from 'node:module';
const need = createRequire(import.meta.url), B = globalThis.NPBreaking = need('../app/src/main/assets/breaking.js'), T = need('../app/src/main/assets/topics.js');
let bad = 0;
const ok = (name, yes, got = '') => { console.log(yes ? 'ok  ' : 'FAIL', name, yes ? '' : JSON.stringify(got)); if (!yes) bad++ };
const has = (h, ...keys) => { const got = T.tags(h, '', /[a-z]/i.test(h) ? 'en' : 'ar'); ok(h, keys.every(k => got.includes(k)), got) };
const not = (h, key) => { const got = T.tags(h, '', /[a-z]/i.test(h) ? 'en' : 'ar'); ok(`${h} (not ${key})`, !got.includes(key), got) };
has('Three oil tankers attacked off Basra port', 'iq-basra', 'energy', 'war'); has('US and China extend trade truce by 6 months', 'usa', 'china', 'economy');
has('العراق وتركيا يوقعان اتفاقاً لتمويل طريق التنمية', 'turkey'); has('واشنطن: تمديد الهدنة التجارية مع الصين', 'usa', 'china'); has('هزة أرضية تضرب سيدني', 'climate', 'australia');
not('Tell us what you think', 'usa'); not('استنفار أمني في بغداد عقب تهديدات كتائب حزب الله', 'lebanon'); not('Kataib Hezbollah official threatens PM', 'lebanon'); not('Floods across South America', 'usa'); not('تركيز الحكومة على الخدمات', 'turkey'); not('مصرف الرافدين يعلن موعد الرواتب', 'egypt'); not('فيضانات في أميركا الجنوبية', 'usa'); not('Paid family leave expands', 'science');
const s = (h, ...t) => ({ h, w: B.words(h), tags: () => T.tags(h, '', 'en') }), a = s('Three oil tankers attacked off Basra port'), b = s('Oil tankers attacked near Basra port, sources say'), c = s('Iraq seeks help to guard tankers off Basra after attack'), d = s('Chile closes a giant copper mine');
ok('one event scores highest', T.near(a, b) >= 10, T.near(a, b)); ok('a follow-up is related', T.near(a, c) > 0 && T.near(a, c) < T.near(a, b), T.near(a, c)); ok('another subject is not', T.near(a, d) === 0);
ok('reports of one event stand together', T.together([a, d, b], x => x.w).indexOf(b) === 1);
ok('the fullest category comes first', T.menu([['iran', 'war'], ['iran'], ['war', 'iran'], ['usa'], []])[0].key === 'iran');
process.exit(bad ? 1 : 0);
