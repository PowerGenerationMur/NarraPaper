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
  /* How much a headline from Iraq weighs. Alerts are for the few events of a day that everybody there would want to know at once,
     so an event gains points for its kind, its victims, its place and each outlet that carries it, and loses them for talk about an event.
     The Arabic is written the way fold() leaves it. */
  const ELSE = /(?:^|[^\u0621-\u064a])(?:[وفبلك]|لل)?(?:ال)?(?:لبنان|بيروت|ايران|طهران|هرمز|سوريا|سوري|دمشق|حلب|درعا|الحسكه|كوباني|يمن|تعز|حوثي|اسرائيل|غزه|حماس|تركيا|تركي|انقره|اسطنبول|سعودي|رياض|كويت|امارات|قطر|عمان|اردن|مصر|القاهره|روسيا|روسي|كييف|موسكو|اوكراني|اميركا|اميركي|امريكا|امريكي|واشنطن|ترامب|ترمب|كوبا|برازيل|كونغو|يابان|صين|هند|اوروبا|اوروبي|فرنسا|فرنسي|بريطاني|افغانستان|افغاني|باكستان|سودان|ليبيا|ليبي|تونس|جزاير|مغرب|صومال|اثيوبيا|نيجيريا|كينيا|افريقيا|فنزويلا|مكسيك|كولومبيا|ارجنتين|كندا|كندي|استراليا|اندونيسيا|فلبين|تايوان|كوريا|كوري|تايلاند|ماليزيا|فيتنام|نيبال|بنغلاديش|كازاخستان|اذربيجان|ارمينيا|جورجيا|المانيا|الماني|برلين|لندن|باريس|ايطاليا|ايطالي|روما|اسبانيا|اسباني|يونان|بولندا|رومانيا|سويد|هولندا|بلجيكا|سويسرا|نمسا|فلسطين|قدس|الضفه|صنعاء|عدن|دبي|الدوحه|بحرين|نيويورك)(?:ي|يه|ه|ين|ون|يين|يون|ا)?(?![\u0621-\u064a])|\b(?:leban|beirut|iran|tehran|irgc|hormuz|syria|damasc|aleppo|hasakah|kobani|azaz|yemen|houthi|taiz|israel|gaza|hamas|turk|saudi|jubail|kuwait|emirat|uae|qatar|oman|jordan|egypt|russia|ukrain|kyiv|moscow|us\b|american|washington|trump|cuba|brazil|congo|japan|china|india|europe|france|afghan|pakistan|sudan|libya|tunisia|algeria|morocc|somali|ethiopia|nigeria|kenya|africa|venezuel|mexic|colombia|argentin|canad|australia|indonesia|philippin|taiwan|korea|thai|malaysia|vietnam|nepal|banglad|kazakh|azerbaijan|armenia|german|berlin|london|paris|ital|rome|spain|spanish|greece|greek|poland|romania|swed|dutch|belgi|swiss|austria|palestin|jerusalem|west bank|sanaa|aden\b|dubai|doha|bahrain|new york)/i;
  /* The outlets' own sections for news that is not from Iraq, or not about events. */
  const ABROAD = /سوريا|المنطقه|العالم|دولي|عربي|منوع|رياضه|syria|middle.east|international|world|sport|variet/i;
  const POINTS = [
    [12, /(?:اغتيال|استقاله|اقاله|وفاه|مقتل|استشهاد) (?:رييس (?:الوزراء|الجمهوريه|البرلمان|مجلس النواب|الحكومه)|المرجع|السيستاني)|انقلاب عسكري|حاله الطواري|(?:prime minister|\bpm\b|president|speaker|sistani).{0,20}(?:resigns|dies|killed|assassinated|dismissed)|\bcoup\b|state of emergency/i],
    [6, /(?:رفع|اعلان|تعلن|يعلن|يوجه|توجه).{0,30}(?:الانذار|انذار|الاستعداد القتالي|الطواري)|حظر (?:ال)?تجو|محاوله انقلاب|اغتيال|زلزال (?:بقوه [5-9]|قوي|مدمر)|(?:اغلاق|تعليق|توقف|ايقاف) .{0,20}(?:الاجواء|المجال الجوي|مطار|الرحلات الجويه)|(?:استقاله|اقاله|وفاه|مقتل|استشهاد) (?:وزير|محافظ|قايد)|military alert|highest (?:level of )?alert|curfew|assassinat(?:ed|ion of)|(?:airport|airspace|flights).{0,20}(?:clos|suspend|halt)|(?:minister|governor).{0,20}(?:resigns|dies|killed|dismissed|sacked)/i],
    [4, /قصف|(?:^| |ال|ب|و)غار(?:ه|ات)|ضربه جويه|انفجار|تفجير|هجوم|استهداف|يستهدف|تستهدف|اشتباك|انزال جوي|زلزال|انهيار (?:مبني|سد|جسر)|تحطم|غرق|حريق (?:كبير|هايل|ضخم)|air ?strikes?|bombing|bomb|blast|explosion|explodes|rocket|missile|drone|attack|clashes|earthquake|collapses?|crash|\bhit\b|\bstrikes?\b/i],
    [2, /قتل|قتيل|شهيد|شهداء|استشهاد|مصرع|ضحايا|ضحيه|kill|\bdead\b|death toll|\bdies?\b/i],
    [2, /(?:\d{2,}|[3-9]|ثلاثه|عشرات) ?(?:شهداء|شهيد|قتلي|قتيل|ضحايا)|(?:مقتل|مصرع|استشهاد) (?:\d{2,}|[3-9]|عشرات)|(?:kills?|toll rises to) (?:\d+|three|four|five|six|seven|eight|nine|ten|dozens)|(?:\d+|dozens) (?:killed|dead)/i],
    [6, /(?:اعتقال|القبض علي|توقيف) (?:رييس|وزير|محافظ|قايد|زعيم)|(?:chairman|minister|governor|speaker|commander|chief) (?:arrested|detained)|arrests? .{0,12}(?:minister|governor|chairman)/i],
    [5, /(?:البرلمان|مجلس النواب|مجلس الوزراء|الحكومه|بغداد|النواب) .{0,12}(?:يقر|تقر|يصوت|تصوت|يوجل|توجل|يقيل|يحل) .{0,30}(?:موازنه|قانون|الحكومه|رييس|وزير|حل )|(?:تاجيل|اقرار) (?:التصويت علي )?(?:ال)?موازنه|(?:parliament|cabinet) (?:passes|approves|votes|dismisses|dissolve)|budget (?:vote (?:delayed|postponed)|passed|approved)|(?:المحكمه الاتحاديه) .{0,10}(?:تقضي|تلغي|تحكم)|تعطيل الدوام الرسمي|public holiday/i],
    [5, /(?:مسير|هجمات|صواريخ).{0,20}من العراق|attacks?.{0,12} from iraq/i],
    [4, /تعزيزات عسكريه|انتشار (?:امني|عسكري)|حاله استنفار|troops (?:deploy|surround)|reinforcements/i],
    [2, /ناقل|مينا|موان|مطار|سفاره|القصر|حقل|المنطقه الخضراء|مصفي|مصفاه|محطه كهرباء|قاعده|العاصمه|وسط بغداد|البنك المركزي|tanker|port\b|airport|embassy|palace|oil ?field|green zone|refinery|power plant|central bank|\bbase\b/i],
    [-4, /يدعو|تدعو|يحذر|تحذر|يبحث|تبحث|لبحث|يطالب|تطالب|طالبت|تدين|تدينان|يدين|يستنكر|يوكد|توكد|يشكك|يناقش|يهني|يعزي|نفي|ينفي|تنفي|بعد |تداعيات|خساير|خسار|حصيله|تفاصيل|كواليس|تتبني|تهديد|مخاوف|ضغوط|احباط|تحبط|يحبط|ضبط|تضبط|جهود|ذكري|\b(?:warns?|urges?|condemns?|denies|deny|mourns?|calls? for|rebukes?|threat\w*|claims?|foil\w*|seiz\w*|estimate|cost\w*|talks?|after|over|amid|unknown|cannot|links?)\b/i],
    [-6, /انتحار|حادث سير|حوادث سير|نزاع عشايري|علي يد|غاز مدفاه|مدفي|مشاجره|مخدرات|الكتروني|مباريات|suicide|traffic|tribal|drug|heater|cyber/i],
    [-3, /^(?!(?:مصدر|مصادر|الاعلام الامني|عاجل|خليه الاعلام|source|breaking|urgent)[^:]{0,14}:)[^:"]{3,45}: /i]
  ];
  /* An Iraqi outlet seldom names Iraq in its own news, but does name other countries. */
  const local = (h, sections) => IRAQ.test(h) || (!ELSE.test(fold(h)) && !ABROAD.test(fold(sections)));
  const weigh = h => { const f = fold(h); let n = 0; for (const [p, re] of POINTS) if (re.test(f)) n += p; return n };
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
  /* What the first, second … alert of a day must weigh: news apps send four a day on average, and people turn off those that send more.
     So three is the usual limit here, and only something graver gets a fourth or a fifth. */
  const NEEDED = [6, 6, 6, 8, 10], GRAVEST = 10;
  /* stories: {id, h, lang, name, url, time (ms), home (Iraqi news of an Iraqi outlet)}. Gives back the breaking ones, the most widely reported first,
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
      const iraq = IRAQ.test(x.s.h) || !!x.s.home, score = weigh(x.s.h) + (n - 1) * 2 + (says ? 5 : 0);
      if (iraq ? score >= NEEDED[0] : says || n >= 4 || (grave && n >= 3)) out.push({ ...x.s, iraq, outlets: [...sites.values()], score, w: x.w });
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
      return /^https:/.test(url) && h && !isNaN(time) ? { id: hash(url.split('?')[0]), h, lang: f.lang, name: f.name, url, time, home: f.region === 'iraq' && local(h, (e.match(/<category[\s>][\s\S]*?<\/category>/g) || []).map(plain).join(' ')) } : null;
    }).filter(Boolean);
  }
  /* One background check. pages: [{feed, text}], told: headlines already sent, [{h, at}]. Answers with at most one alert, always about Iraq.
     Two alerts are an hour and a half apart, and nobody is woken between 11 at night and 7 in the morning in Baghdad, unless it is of the gravest kind. */
  function check(pages, mode, lang, told, now) {
    const items = []; for (const p of pages) try { items.push(...parse(p.text, p.feed)) } catch (e) { }
    const sent = told.filter(x => now - x.at < 36 * HOUR), today = sent.filter(x => now - x.at < 24 * HOUR), hour = new Date(now + 3 * HOUR).getUTCHours();
    if (mode === 'off' || today.length >= NEEDED.length) return { alert: null, read: items.length };
    const need = hour >= 23 || hour < 7 || today.some(x => now - x.at < 1.5 * HOUR) ? GRAVEST : NEEDED[today.length];
    const x = find(items.filter(s => s.lang === lang), now).find(s => s.iraq && s.score >= need && !sent.some(y => y.h === s.h || alike(words(s.h), words(y.h), .4)));
    return { read: items.length, alert: x ? { id: x.id, h: x.h.replace(SAYS, ''), url: x.url, source: x.name, outlets: x.outlets, time: x.time } : null };
  }
  return { find, parse, check, weigh, local, hash, IRAQ, words, alike };
})();
if (typeof module !== 'undefined') module.exports = NPBreaking;
