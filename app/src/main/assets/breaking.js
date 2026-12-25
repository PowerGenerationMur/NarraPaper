/* Decides which news is breaking. Plain JavaScript without a page, because three places share it:
   the app's own page, the background check on Android and the one on iPhone. */
var NPBreaking = (() => {
  const IRAQ = /\biraqi?s?\b|baghdad|basra|kurdistan|\berbil|mosul|kirkuk|najaf|karbala|sulaiman|duhok|nineveh|العراق|عراقي|بغداد|البصرة|كردستان|كوردستان|أربيل|اربيل|الموصل|كركوك|النجف|كربلاء|السليمانية|دهوك|نينوى/i;
  /* The mark needs its colon or dash: "Breaking down barriers" is not breaking news. */
  const SAYS = /^\s*(?:(?:breaking|urgent)(?:\s+news)?\s*(?:[:|]|\s[-–—]\s)|عاجل(?![\u0600-\u06ff]))\s*[:|.\-–—]*\s*/i;
  /* Explainers, live pages, opinion and sport are not breaking news, however many outlets carry them. */
  const NOT = /[?؟]|\blive\b|\bwatch\b|\banalysis\b|\bopinion\b|\bexplain|\bin pictures\b|\bpodcast\b|\bq&a\b|\brecap\b|what we know|\bcup\b|\bleague\b|\bhow\b|\bwhy\b|مباشر|مباريات|مباراة|دوري|كأس|تحليل|فيديو|بالصور|رأي|ماذا نعرف|كيف|لماذا|سعر |أسعار|\bprices? today\b/i;
  const SPORT = /\/(?:sports?|football|soccer|cricket|رياضة|entertainment|lifestyle|culture|travel|opinions?|features?)\//i;
  const GRAVE = /kill|dead|death|\bdies?\b|attack|strike|explo|blast|bomb|missile|drone|earthquake|quake|crash|flood|fire\b|shoot|assassin|coup|resign|ceasefire|truce|invasion|state of emergency|evacuat|hostage|قتل|قتيل|مقتل|وفاة|استشهاد|شهداء|هجوم|غارة|غارات|قصف|انفجار|تفجير|صاروخ|صواريخ|مسي[ّ]?ر|زلزال|تحطم|فيضان|حريق|اغتيال|انقلاب|استقال|هدنة|وقف إطلاق|طوارئ|إجلاء|رهائن/i;
  const STOP = new Set('the and for with from that this after before over into amid against near says say said will would could has have had was were are his her their its out off new more than about between during under who whom not but all first last year years day days week people man woman men women report reports reported news world official officials government president minister pm في من على إلى عن بعد قبل مع بين خلال ضد نحو حول عند هذا هذه ذلك التي الذي أن إن كان كانت قال قالت يقول تقول بشأن وفق بحسب أكثر أول آخر يوم اليوم عام رئيس وزير الرئيس وزارة عاجل أنباء مصدر مصادر شفق نيوز'.split(' ').map(x => fold(x)));
  function fold(w) { return w.toLowerCase().replace(/[\u064B-\u0652\u0640]/g, '').replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي') }
  function stem(w) {
    if (/[\u0600-\u06ff]/.test(w)) { const p = w.replace(/^(?:وال|بال|فال|كال|لل|ال)/, ''), a = p.length >= 3 ? p : w, b = a.length > 4 ? a.replace(/(?:ات|ون|ين|يه|ها|ان)$/, '') : a; return b.length >= 3 ? b : a }
    const a = w.replace(/'s$/, ''); return a.length > 5 ? a.replace(/(?:ings?|ed|es|s|ians?|i)$/, '') : a.length > 3 ? a.replace(/s$/, '') : a;
  }
  const words = h => new Set((h.replace(/[’‘]/g, "'").match(/[\p{L}\p{N}']+/gu) || []).map(fold).filter(w => (w.length > 2 || /^\d\d$/.test(w)) && !STOP.has(w)).map(stem));
  const alike = (a, b, share) => { let n = 0; for (const w of a) if (b.has(w)) n++; return n >= 3 && n / Math.min(a.size, b.size) >= share };
  const site = s => { const m = /^https?:\/\/([^/]+)/.exec(s.url); return (m ? m[1] : s.name).replace(/\.(?:com|net|org|co|uk|fr|de|jo|iq)(?=\.|$)/g, '').split('.').pop() };
  const HOUR = 36e5;
  /* stories: {id, h, lang, name, url, time (ms)}. Gives back the breaking ones, the most widely reported first,
     each with the names of the outlets that carry it. The same event is given once, unless all is set. */
  function find(stories, now, all) {
    const a = stories.filter(s => s.time <= now + HOUR && now - s.time < 30 * HOUR && !SPORT.test(s.url)).map(s => ({ s, w: words(s.h), site: site(s) })), out = [];
    for (const x of a) {
      const old = now - x.s.time; if (old > 3 * HOUR || NOT.test(x.s.h)) continue;
      const near = a.filter(y => y !== x && y.s.lang === x.s.lang && alike(x.w, y.w, .45));
      const same = near.filter(y => Math.abs(y.s.time - x.s.time) < 5 * HOUR), sites = new Map([[x.site, x.s.name]]);
      for (const y of same) if (!sites.has(y.site)) sites.set(y.site, y.s.name);
      /* Reports of the same thing from many hours ago mean that this is a follow-up, not news. */
      if (near.filter(y => x.s.time - y.s.time > 8 * HOUR).length > 1) continue;
      const n = sites.size, says = SAYS.test(x.s.h), grave = GRAVE.test(x.s.h);
      if (says || n >= 4 || (grave && n >= 3) || (grave && n >= 2 && IRAQ.test(x.s.h))) out.push({ ...x.s, iraq: IRAQ.test(x.s.h), outlets: [...sites.values()], score: n + (says ? 3 : 0) + (IRAQ.test(x.s.h) ? 1 : 0), w: x.w });
    }
    out.sort((x, y) => y.score - x.score || y.time - x.time);
    if (all) return out;
    const once = []; for (const x of out) if (!once.some(y => alike(x.w, y.w, .4))) once.push(x);
    return once;
  }
  const hash = s => { let a = 5381, b = 52711; for (const c of s) { const k = c.codePointAt(0); a = a * 33 ^ k; b = b * 31 ^ k } return 'l' + (a >>> 0).toString(36) + (b >>> 0).toString(36) };
  const plain = s => s.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&(?:apos|#0*39|#x27);/gi, "'").replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n)).replace(/&#x([\da-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16))).replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
  /* Headlines from a feed's text, without the parser that only a page has. */
  function parse(xml, f) {
    return (xml.match(/<(item|entry)[\s>][\s\S]*?<\/\1>/g) || []).slice(0, 40).map(e => {
      const one = n => { const m = new RegExp(`<(?:\\w+:)?${n}(?:\\s[^>]*)?>([\\s\\S]*?)</(?:\\w+:)?${n}>`).exec(e); return m ? plain(m[1]) : '' };
      let url = one('link') || (/<link[^>]+href=["']([^"']+)/.exec(e) || [])[1] || one('guid'); url = plain(url).replace(/^http:/, 'https:'); if (/[^\x00-\x7f]/.test(url)) url = encodeURI(url);
      const h = one('title'), time = Date.parse(one('pubDate') || one('date') || one('published') || one('updated'));
      return /^https:/.test(url) && h && !isNaN(time) ? { id: hash(url.split('?')[0]), h, lang: f.lang, name: f.name, url, time } : null;
    }).filter(Boolean);
  }
  /* One background check. pages: [{feed, text}], told: headlines already sent, [{h, at}]. Answers with at most one alert. */
  function check(pages, mode, lang, told, now) {
    const items = []; for (const p of pages) try { items.push(...parse(p.text, p.feed)) } catch (e) { }
    const sent = told.filter(x => now - x.at < 36 * HOUR);
    if (mode === 'off' || sent.filter(x => now - x.at < 24 * HOUR).length >= 8) return { alert: null, read: items.length };
    const x = find(items.filter(s => s.lang === lang), now).find(s => (mode !== 'iraq' || s.iraq) && !sent.some(y => y.h === s.h || alike(words(s.h), words(y.h), .4)));
    return { read: items.length, alert: x ? { id: x.id, h: x.h.replace(SAYS, ''), url: x.url, source: x.name, outlets: x.outlets, time: x.time } : null };
  }
  return { find, parse, check, hash, IRAQ, words, alike };
})();
if (typeof module !== 'undefined') module.exports = NPBreaking;
