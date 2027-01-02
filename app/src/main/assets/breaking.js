/* Decides which news is breaking. Plain JavaScript without a page, because three places share it:
   the app's own page, the background check on Android and the one on iPhone. */
var NPBreaking = (() => {
  const IRAQ = /\biraqi?s?\b|baghdad|basra|kurdistan|\berbil|mosul|kirkuk|najaf|karbala|sulaiman|duhok|nineveh|العراق|عراقي|بغداد|البصرة|كردستان|كوردستان|أربيل|اربيل|الموصل|كركوك|النجف|كربلاء|السليمانية|دهوك|نينوى/i;
  /* The mark needs its colon or dash: "Breaking down barriers" is not breaking news. */
  const SAYS = /^\s*(?:(?:breaking|urgent)(?:\s+news)?\s*(?:[:|]|\s[-–—]\s)|عاجل(?![\u0600-\u06ff]))\s*[:|.\-–—]*\s*/i;
  /* Explainers, live pages, opinion and sport are not breaking news, however many outlets carry them. */
  const NOT = /[?؟]|\blive\b|\bwatch\b|\banalysis\b|\bopinion\b|\bexplain|\bin pictures\b|\bpodcast\b|\bq&a\b|\brecap\b|what we know|\bcup\b|\bleague\b|\bhow\b|\bwhy\b|مباشر|مباريات|مباراة|دوري|كأس|تحليل|فيديو|بالصور|رأي|ماذا نعرف|كيف|لماذا|سعر |أسعار|\bprices? today\b/i;
  /* "(video)" after a headline only says that there is one. */
  const bare = h => h.replace(/\s*[(（\[]\s*(?:فيديو|بالفيديو|صور|بالصور|video|photos?|watch)[^)\]]*[)\]]\s*$/i, '');
  const SPORT = /\/(?:sports?|football|soccer|cricket|رياضة|entertainment|lifestyle|culture|travel|opinions?|features?)\//i;
  const GRAVE = /kill|dead|death|\bdies?\b|attack|strike|explo|blast|bomb|missile|drone|earthquake|quake|crash|flood|fire\b|shoot|assassin|coup|resign|ceasefire|truce|invasion|state of emergency|evacuat|hostage|قتل|قتيل|مقتل|وفاة|استشهاد|شهداء|هجوم|غارة|غارات|قصف|انفجار|تفجير|صاروخ|صواريخ|مسي[ّ]?ر|زلزال|تحطم|فيضان|حريق|اغتيال|انقلاب|استقال|هدنة|وقف إطلاق|طوارئ|إجلاء|رهائن/i;
  /* How much a headline from Iraq weighs. Alerts are for events that everybody there would want to know at once,
     so an event gains points for its kind, its victims, its place and each outlet that carries it, and loses them for talk about an event.
     The Arabic is written the way fold() leaves it. */
  const ELSE = /(?:^|[^\u0621-\u064a])(?:[وفبلك]|لل)?(?:ال)?(?:لبنان|بيروت|ايران|طهران|هرمز|سوريا|سوري|دمشق|حلب|درعا|الحسكه|كوباني|يمن|تعز|حوثي|اسرائيل|غزه|حماس|تركيا|تركي|انقره|اسطنبول|سعودي|رياض|كويت|امارات|قطر|عمان|اردن|مصر|القاهره|روسيا|روسي|كييف|موسكو|اوكراني|اميركا|اميركي|امريكا|امريكي|واشنطن|ترامب|ترمب|كوبا|برازيل|كونغو|يابان|صين|هند|اوروبا|اوروبي|فرنسا|فرنسي|بريطاني|افغانستان|افغاني|باكستان|سودان|ليبيا|ليبي|تونس|جزاير|مغرب|صومال|اثيوبيا|نيجيريا|كينيا|افريقيا|فنزويلا|مكسيك|كولومبيا|ارجنتين|كندا|كندي|استراليا|اندونيسيا|فلبين|تايوان|كوريا|كوري|تايلاند|ماليزيا|فيتنام|نيبال|بنغلاديش|كازاخستان|اذربيجان|ارمينيا|جورجيا|المانيا|الماني|برلين|لندن|باريس|ايطاليا|ايطالي|روما|اسبانيا|اسباني|يونان|بولندا|رومانيا|سويد|هولندا|بلجيكا|سويسرا|نمسا|فلسطين|قدس|الضفه|صنعاء|عدن|دبي|الدوحه|بحرين|نيويورك)(?:ي|يه|ه|ين|ون|يين|يون|ا)?(?![\u0621-\u064a])|\b(?:leban|beirut|iran|tehran|irgc|hormuz|syria|damasc|aleppo|hasakah|kobani|azaz|yemen|houthi|taiz|israel|gaza|hamas|turk|saudi|jubail|kuwait|emirat|uae|qatar|oman|jordan|egypt|russia|ukrain|kyiv|moscow|us\b|american|washington|trump|cuba|brazil|congo|japan|china|india|europe|france|afghan|pakistan|sudan|libya|tunisia|algeria|morocc|somali|ethiopia|nigeria|kenya|africa|venezuel|mexic|colombia|argentin|canad|australia|indonesia|philippin|taiwan|korea|thai|malaysia|vietnam|nepal|banglad|kazakh|azerbaijan|armenia|german|berlin|london|paris|ital|rome|spain|spanish|greece|greek|poland|romania|swed|dutch|belgi|swiss|austria|palestin|jerusalem|west bank|sanaa|aden\b|dubai|doha|bahrain|new york)/i;
  /* The outlets' own sections for news that is not from Iraq, or not about events. */
  const ABROAD = /سوريا|المنطقه|العالم|دولي|عربي|منوع|رياضه|syria|middle.east|international|world|sport|variet/i;
  const POINTS = [
    [12, /(?:اغتيال|استقاله|اقاله|وفاه|مقتل|استشهاد) (?:رييس (?:الوزراء|الجمهوريه|البرلمان|مجلس النواب|الحكومه)|المرجع|السيستاني)|انقلاب عسكري|حاله الطواري|(?:prime minister|\bpm\b|president|speaker|sistani).{0,20}(?:resigns|dies|killed|assassinated|dismissed)|\bcoup\b|state of emergency/i],
    [6, /(?:رفع|اعلان|تعلن|يعلن|يوجه|توجه).{0,30}(?:الانذار|انذار|الاستعداد القتالي|الطواري)|حظر (?:ال)?تجو|محاوله انقلاب|اغتيال|زلزال (?:بقوه [5-9]|قوي|مدمر)|(?:اغلاق|[يت]غلق|تعليق|[يت]علق|توقف|ايقاف) .{0,20}(?:الاجواء|اجواء|المجال الجوي|مطار|الرحلات الجويه)|(?:استقاله|اقاله|وفاه|مقتل|استشهاد) (?:وزير|محافظ|قايد)|military alert|highest (?:level of )?alert|curfew|assassinat(?:ed|ion of)|(?:airport|airspace|flights).{0,20}(?:clos|suspend|halt)|(?:\bbars?|clos\w+|shuts?) .{0,30}airspace|(?:minister|governor).{0,20}(?:resigns|dies|killed|dismissed|sacked)/i],
    [4, /قصف|(?:^| |ال|ب|و)غار(?:ه|ات)|ضرب(?:ه|ات) جويه|انفجار|تفجير|هجوم|استهداف|يستهدف|تستهدف|اشتباك|انزال جوي|زلزال|انهيار (?:مبني|سد|جسر)|تحطم|غرق|حريق (?:كبير|هايل|ضخم)|air ?strikes?|bombing|bomb|blast|explosion|explodes|rocket|missile|drone|attack|clashes|earthquake|collapses?|crash|\bhit\b(?! (?:a |its |new )?(?:record|high|low|\d))|\bstrikes?\b/i],
    [9, /(?:بدء|انطلاق|اطلاق|يشن|تشن|شن) .{0,14}(?:عمليه عسكريه|عمليات عسكريه|حرب|غزو|هجوم بري)|(?:يعلن|تعلن|اعلان) (?:ال)?حرب|(?:launch|begin|start|announce)\w* .{0,24}(?:military operation|invasion|ground offensive)|declares? war/i],
    [2, /قتل|قتيل|شهيد|شهداء|استشهاد|مصرع|ضحايا|ضحيه|kill|\bdead\b|death toll|\bdies?\b/i],
    [2, /(?:\d{2,}|[3-9]|ثلاثه|عشرات) ?(?:شهداء|شهيد|قتلي|قتيل|ضحايا)|(?:مقتل|مصرع|استشهاد) (?:\d{2,}|[3-9]|عشرات)|(?:kills?|toll rises to) (?:\d+|three|four|five|six|seven|eight|nine|ten|dozens)|(?:\d+|dozens) (?:killed|dead)/i],
    [6, /(?:اعتقال|القبض علي|توقيف) (?:رييس|وزير|محافظ|قايد|زعيم)|(?:chairman|minister|governor|speaker|commander|chief) (?:arrested|detained)|arrests? .{0,12}(?:minister|governor|chairman)/i],
    [5, /(?:البرلمان|مجلس النواب|مجلس الوزراء|الحكومه|بغداد|النواب) .{0,12}(?:يقر|تقر|يصوت|تصوت|يوجل|توجل|يقيل|يحل) .{0,30}(?:موازنه|قانون|الحكومه|رييس|وزير|حل )|(?:تاجيل|اقرار) (?:التصويت علي )?(?:ال)?موازنه|(?:parliament|cabinet) (?:passes|approves|votes|dismisses|dissolve)|budget (?:vote (?:delayed|postponed)|passed|approved)|(?:المحكمه الاتحاديه) .{0,10}(?:تقضي|تلغي|تحكم)|تعطيل الدوام الرسمي|public holiday/i],
    [5, /(?:اعتقال|القبض علي|توقيف|الاطاحه ب).{0,24}(?:مجزره|سبايكر|عضو مجلس|نايب|قيادي|قاضي|سفير|مدير عام|وكيل وزير)|arrests? .{0,30}(?:massacre|council member|lawmaker|ambassador|provincial official)|(?:lawmaker|provincial official|council member|suspect) (?:arrested|detained)/i],
    [5, /(?:مجلس النواب|البرلمان|مجلس الوزراء|رييس الوزراء|القايد العام) .{0,24}(?:يعين|تعيين|يكلف|تكليف|يعفي|اعفاء|يقيل|اقاله)|(?:تكليف|تعيين|اعفاء|اقاله) (?:قايد|وزير|محافظ|رييس)|new .{0,30}(?:commanders?|minister|governor)s? appointed/i],
    [5, /(?:مسير|هجمات|صواريخ).{0,20}من العراق|attacks?.{0,12} from iraq/i],
    [4, /تعزيزات عسكريه|انتشار (?:امني|عسكري)|حاله استنفار|troops (?:deploy|surround)|reinforcements/i],
    /* What else a listener in Iraq calls urgent: killings, arrests and sentences of officials, movements of troops, decisions of the prime minister, large fires, mass graves. */
    [9, /يغتال|(?:يفجر|يفجرون|يهاجم|يهاجمون|يقتحم|يقتحمون|تقتحم) /i],
    [4, /(?:مسلح|مجهول)(?:ون|ين|ان)? .{0,16}(?:يقتل|يخطف|يختطف|يطلق)|(?:^| |[وبل])(?:اختطاف|خطف) |gunmen|kidnap|abduct/i],
    [5, /(?:الحبس|السجن|الحكم|حكم|مذكره (?:قبض|اعتقال)|استدعاء|رفع الحصانه).{0,22}(?:نايب|وزير|محافظ|مدير|مسوول|قاضي|موظفين|رييس)|(?:jail|sentenc|prison|warrant).{0,40}(?:lawmaker|minister|governor|official|\bmps?\b)|(?:lawmaker|minister|governor|official|\bmp\b).{0,24}(?:jailed|sentenced)/i],
    [4, /(?:القوات|قوات|الجيش|الحشد|مكافحه الارهاب).{0,24}(?:تدخل|يدخل|تنتشر|ينتشر|تحاصر|يحاصر|تغلق|يغلق|تسيطر|تنسحب|ينسحب)|(?:iraqi )?(?:forces|army|troops) (?:enter|deploy|withdraw|surround|seal)/i],
    [4, /(?:الزيدي|رييس الوزراء|القايد العام|مجلس الوزراء|حكومه الاقليم|اقليم كوردستان) (?:يامر|يقرر|يعلن|يعفي|يقيل|يكلف|يعطل|يوافق|يلغي)|(?:pm|prime minister|al-zaidi|cabinet) (?:orders|directs|dismisses|appoints|approves|cancels)/i],
    [4, /(?:تكليف|تعيين|اعفاء|اقاله) (?:قايد|مدير|رييس)ين/i],
    [4, /(?:الافراج|اطلاق سراح|يفرج|تفرج).{0,24}(?:معتقل|موقوف|مختطف|رهين|قيادي)|(?:releas|free)\w* .{0,20}(?:detainee|hostage|prisoner)/i],
    [5, /(?:اندلاع )?حريق.{0,20}(?:نفط|انبوب|مصف|حقل|مستشفي|سوق|مول|مجمع|وزاره|محطه)|fire .{0,24}(?:oil|pipeline|refinery|hospital|market|mall|ministry)/i],
    [4, /مقبره جماعيه|mass grave/i],
    /* A war next door: who strikes whom, explosions in its cities, sirens, its leaders killed, and what Iraq's army and embassies do about it. */
    [9, /(?:يعلن|تعلن|اعلان) (?:عن )?(?:شن|بدء) .{0,8}(?:هجوم|هجمات|ضربات)|\b(?:launch|begin|start|announce)\w* .{0,14}(?:strikes|attacks?) (?:on|against) (?:iran|israel|iraq|us\b)/i],
    [16, /\b(?:us|america|israel|iran) (?:struck|strikes?|hits?|attacks?|bombs?) (?:iran|israel|iraq)\b/i],
    [4, /(?:انفجار|قصف|ضربات|غارات).{0,44}(?:ايران|طهران|اسراييل|تل ابيب)|(?:explosions?|blasts?|strikes?) .{0,44}(?:iran|tehran|israeli? cit|tel aviv)/i],
    [5, /(?:تجدد|اندلاع|استيناف) (?:ال)?(?:حرب|معارك|قتال)|\bwar (?:resumes|breaks out)/i],
    [8, /(?:صافرات|صفارات) الانذار|\b(?:air.raid )?sirens (?:sound|blare|wail)/i],
    [4, /(?:ايران|الحرس الثوري|اسراييل|واشنطن) (?:تبدا|يبدا) .{0,8}(?:رد|هجوم|ضرب)|(?:iran|guards?|israel) .{0,10}(?:retaliat|responds with)/i],
    [6, /(?:اغتيال|مقتل|استهداف) .{0,8}(?:المرشد|خامنيي|خامنءي|نتنياهو|رييس|قادة|قاده|لقاد)|(?:khamenei|supreme leader|netanyahu) .{0,14}(?:killed|assassinat|targeted)|assassinat\w* .{0,14}(?:khamenei|supreme leader)/i],
    [4, /(?:تتصدي|يتصدي|اعتراض|[يت]عترض).{0,14}(?:صاروخ|صواريخ|مسير)|intercepts? .{0,20}(?:missile|drone)/i],
    [6, /(?:القاده|الضباط|المنتسبين|العسكريين|امرين).{0,16}(?:ب)?(?:ال)?التحاق|استدعاء الاحتياط|تعبيه عامه|النفير العام|(?:recalls|mobili[sz]es) .{0,16}(?:troops|officers|reserv)/i],
    [6, /العراق .{0,10}تعرض.{0,10}(?:اعتداء|هجوم|هجمات|قصف)|iraq .{0,24}(?:came|comes|was) under attack/i],
    [6, /السفاره العراقيه .{0,24}(?:بيان|تدعو|تحذر|رعايا|اجلاء|الجاليه)/i],
    [8, /^(?=.*(?:السعوديه|الكويت|الامارات|قطر|البحرين|الاردن))(?=.*(?:صاروخ|صواريخ|مسير|اهداف|هجوم))(?=.*(?:اعتراض|[يت]عترض|تتصدي|ضرب|قصف|تتعرض|استهداف|[يت]ستهدف))/i],
    /* Leaders of ISIS caught, and whole offices arrested for corruption. */
    [6, /(?:اعتقال|القبض|يعتقل|تعتقل|الاطاحه|قتل).{0,24}(?:قيادي|قاده|قيادات|امير|والي|زعيم).{0,24}(?:داعش|التنظيم|القاعده)|(?:captur|arrest|kill|detain)\w* .{0,24}(?:senior|leader|top|commander).{0,14}(?:isis|daesh)|(?:captur|arrest|kill|detain)\w* .{0,12}(?:isis|daesh) (?:leader|commander|emir)/i],
    [6, /(?:اعتقال|تعتقل|يعتقل|القبض علي|توقيف|تداهم|يداهم) .{0,40}(?:محافظ|وزير|وكيل وزاره|مدير عام|نايب|رييس (?:هييه|بلديه|مجلس)|بلديه|مسوولين|\d+ (?:متهم|موظف)).{0,40}(?:فساد|رشو|اختلاس)|(?:arrest|detain)\w* .{0,40}(?:minister|governor|mayor|director|officials?) .{0,30}(?:corrupt|brib|embezzl)/i],
    [-8, /كلاب|كلب|\bdogs?\b/i],
    /* Ships burning in the Gulf and armies at their highest alert concern everybody in Iraq, wherever they are. */
    [4, /(?:انفجار|استهداف|تستهدف|يستهدف|هجوم|قصف|احتراق|غرق).{0,24}(?:ناقل|سفين)|(?:explo|attack|hit|strike|sink|blast)\w* .{0,24}tankers?\b|tankers? .{0,24}(?:explo|attack|hit|struck|sink)/i],
    [8, /التاهب .{0,10}(?:القصوي|اقصي|الاقصي)|(?:maximum|highest) (?:level of )?(?:alert|readiness)/i],
    [8, /(?:اجتماع|جلسه|توجيه|بيان) (?:عاجل|طاري)|emergency (?:meeting|session)/i],
    [4, /(?:قطع|اغلاق|غلق) .{0,16}(?:الطريق|طريق|طرق|جسر|منفذ|المنافذ|الحدود)|(?:road|bridge|border|crossing)s? (?:closed|blocked|shut)/i],
    [4, /انقطاع (?:شبه )?(?:تام|شامل|كامل|عام)|اطفاء (?:تام|شامل)|(?:nationwide|total) (?:blackout|outage)/i],
    [2, /ناقل|مينا|موان|مطار|سفاره|القصر|حقل|المنطقه الخضراء|مصفي|مصفاه|محطه كهرباء|قاعده|العاصمه|وسط بغداد|البنك المركزي|tanker|port\b|airport|embassy|palace|oil ?field|green zone|refinery|power plant|central bank|\bbase\b/i],
    [-4, /يدعو|تدعو|يحذر|تحذر|يبحث|تبحث|لبحث|يطالب|تطالب|طالبت|تدين|تدينان|يدين|يستنكر|يوكد|توكد|يشكك|يناقش|يهني|يعزي|نفي|ينفي|تنفي|بعد |تداعيات|خساير|خسار|حصيله|تفاصيل|كواليس|تتبني|تهديد|مخاوف|ضغوط|احباط|تحبط|يحبط|ضبط|تضبط|جهود|ذكري|\b(?:warns?|urges?|condemns?|denies|deny|mourns?|calls? for|rebukes?|threat\w*|claims?|foil\w*|seiz\w*|estimate|cost\w*|talks?|after|over|amid|unknown|cannot|links?)\b/i],
    [-12, /(?:مطالب|يطالب|تطالب|دعوات|دعوه).{0,24}(?:اقاله|استقاله|اعتقال|توقيف)|calls? for .{0,24}(?:resign|dismissal|arrest)/i],
    [-6, /انتحار|حادث سير|بحادث (?:دهس|تصادم|مروري)|دهس واصطدام|حوادث سير|نزاع عشايري|علي يد|غاز مدفاه|مدفي|مشاجره|مخدرات|الكتروني|مباريات|suicide|traffic|tribal|drug|heater|cyber/i],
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
  /* The same, also for headlines of two or three words. */
  const akin = (a, b, share) => alike(a, b, share) || (Math.min(a.size, b.size) > 1 && Math.min(a.size, b.size) < 4 && [...(a.size < b.size ? a : b)].every(w => (a.size < b.size ? b : a).has(w)));
  const site = s => { const m = /^https?:\/\/([^/]+)/.exec(s.url); return (m ? m[1] : s.name).replace(/\.(?:com|net|org|co|uk|fr|de|jo|iq)(?=\.|$)/g, '').split('.').pop() };
  const HOUR = 36e5;
  /* What an alert must weigh. There is no limit on how many a day brings: a quiet day has none, a grave one has many.
     News from abroad must weigh more, because some wars would bring an alert every hour. */
  const NEED = 4, NEED_ABROAD = 8;
  /* The gravest events in the countries around Iraq, such as the first hour of a war, are told to those who chose Iraq alone too. */
  const NEED_NEXT = 12, NEXT = /ايران|طهران|سوريا|دمشق|تركيا|الكويت|الاردن|\b(?:iran|tehran|syria|damascus|turk|kuwait|jordan)/i;

  /* ---------- is it true? ----------
     An event is confirmed when an authority announced it, or when two outlets that do not belong together report it.
     An agency that carries trust in feeds.json answers for its own reports: one is enough, and the alert names the agency.
     Until then it is no alert, and the page says that it is not confirmed yet. */
  /* Iraq's authorities: the name to show in both languages, and how reports name them (the Arabic as fold() leaves it). */
  const BODIES = [
    ['الأمانة العامة لمجلس الوزراء', 'General Secretariat of the Council of Ministers', 'الامانه العامه لمجلس الوزراء', 'general secretariat of the (?:council of ministers|cabinet)|cabinet secretariat'],
    ['خلية الإعلام الأمني', 'Security Media Cell', 'خليه الاعلام الامني|(?:^| )الاعلام الامني', 'security media cell'],
    ['القائد العام للقوات المسلحة', 'Commander-in-Chief', 'القايد العام للقوات المسلحه|القايد العام', 'commander.in.chief'],
    ['رئيس الوزراء', 'Prime Minister', 'رييس (?:مجلس )?الوزراء|المكتب الاعلامي لرييس|رياسه الوزراء', 'prime minister|\\bpm\\b|premier'],
    ['مجلس الوزراء', 'Cabinet', 'مجلس الوزراء|الحكومه العراقيه|المتحدث باسم الحكومه', '\\bcabinet|council of ministers|iraqi government|government spokes\\w+'],
    ['رئاسة الجمهورية', 'Presidency', 'رياسه الجمهوريه|رييس الجمهوريه', "iraq(?:i|['’]s) presiden\\w+"],
    ['مجلس النواب', 'Parliament', 'مجلس النواب|البرلمان|الدايره الاعلاميه للبرلمان', 'iraqi parliament|\\bparliament|council of representatives'],
    ['مجلس القضاء الأعلى', 'Supreme Judicial Council', 'مجلس القضاء|محكمه التحقيق|المحكمه الجنايات|محكمه جنايات', 'judicial council'],
    ['المحكمة الاتحادية', 'Federal Supreme Court', 'المحكمه الاتحاديه', 'federal (?:supreme )?court'],
    ['قيادة العمليات', 'Operations Command', '(?:قياده )?العمليات المشتركه|قياده عمليات|قياده العمليات', 'operations command'],
    ['هيئة الحشد الشعبي', 'Popular Mobilization Forces', 'هييه الحشد', 'popular mobilization (?:commission|authority)'],
    ['جهاز مكافحة الإرهاب', 'Counter-Terrorism Service', 'جهاز مكافحه الارهاب', 'counter.terrorism service'],
    ['مديرية الدفاع المدني', 'Civil Defence', 'الدفاع المدني', 'civil defen[cs]e'],
    ['مديرية المرور', 'Traffic Directorate', 'مديريه المرور', 'traffic directorate'],
    ['هيئة الأنواء الجوية', 'Meteorological Organization', '(?:هييه )?الانواء الجويه|الرصد الزلزالي', 'meteorolog\\w+'],
    ['البنك المركزي', 'Central Bank', 'البنك المركزي', 'central bank'],
    ['مفوضية الانتخابات', 'Electoral Commission', 'مفوضيه الانتخابات|المفوضيه العليا', 'electoral commission|\\bihec\\b'],
    ['هيئة النزاهة', 'Integrity Commission', 'هييه النزاهه|النزاهه الاتحاديه', 'integrity commission'],
    ['هيئة المنافذ الحدودية', 'Border Ports Commission', 'هييه المنافذ', 'border (?:ports|crossings) (?:commission|authority)'],
    ['هيئة التقاعد', 'Pension Authority', 'هييه التقاعد', 'pension (?:authority|department)'],
    ['مصرف الرافدين', 'Rafidain Bank', 'مصرف الرافدين', 'rafidain bank'], ['مصرف الرشيد', 'Rasheed Bank', 'مصرف الرشيد', 'rasheed bank'],
    ['وزارة الداخلية', 'Interior Ministry', 'وزاره الداخليه|وزير الداخليه|(?:^| )الداخليه|قياده شرطه', 'interior minist\\w+|police command'], ['وزارة الدفاع', 'Defence Ministry', 'وزاره الدفاع|وزير الدفاع', 'defen[cs]e minist\\w+'],
    ['وزارة التعليم العالي', 'Higher Education Ministry', 'وزاره التعليم العالي|وزير التعليم|(?:^| )التعليم العالي|(?:^| )التعليم(?= ت)', 'higher education minist\\w+|ministry of higher education'], ['وزارة التربية', 'Education Ministry', 'وزاره التربيه|وزير التربيه|(?:^| )التربيه', 'education minist\\w+|ministry of education'],
    ['وزارة الصحة', 'Health Ministry', 'وزاره الصحه|وزير الصحه|(?:^| )الصحه(?= ت)', 'health minist\\w+'], ['وزارة النفط', 'Oil Ministry', 'وزاره النفط|وزير النفط|(?:^| )النفط(?= ت)', 'oil minist\\w+'],
    ['وزارة المالية', 'Finance Ministry', 'وزاره الماليه|وزير الماليه|(?:^| )الماليه(?= ت)', 'finance minist\\w+'], ['وزارة الكهرباء', 'Electricity Ministry', 'وزاره الكهرباء|وزير الكهرباء|(?:^| )الكهرباء(?= ت)', 'electricity minist\\w+'],
    ['وزارة العمل', 'Labour Ministry', 'وزاره العمل|وزير العمل|(?:^| )العمل(?= ت)', 'labou?r minist\\w+'], ['وزارة النقل', 'Transport Ministry', 'وزاره النقل|وزير النقل|الخطوط الجويه العراقيه|سلطه الطيران', 'transport minist\\w+|iraqi airways|civil aviation'],
    ['وزارة التجارة', 'Trade Ministry', 'وزاره التجاره|وزير التجاره', 'trade minist\\w+'], ['وزارة الخارجية', 'Foreign Ministry', 'وزاره الخارجيه|وزير الخارجيه', 'iraqi foreign minist\\w+|iraq.s foreign minist\\w+'],
    ['حكومة إقليم كردستان', 'Kurdistan Regional Government', 'حكومه (?:اقليم )?ك[و]?ردستان|حكومه الاقليم', 'kurdistan regional government|\\bkrg\\b'],
    ['المحافظة', 'Governorate', '(?:^| )محافظ(?:ه)? [\u0621-\u064a]+|مجلس محافظه', '\\bgovernor|governorate|provincial council']
  ].map(([ar, en, a, e]) => ({ ar, en, re: { ar: RegExp(a, 'g'), en: RegExp(e, 'gi') } }));
  const SAID = { ar: /(?:^|[^\u0621-\u064a])[وف]?(?:[اتي]?علن|قال|ذكر|[اتي]?وكد|اكد|افاد|كشف|[اتي]صدر|[تي]?قرر|[تي]?وجه|[تي]صوت|صوت|[تي]قر|اقر|[تي]حدد|حدد|[تي]منح|[تي]عطل|عطل|[تي]طلق|اطلق|نفي|[تي]نفي|نفت|امر|[تي]امر|اوضح|اضاف|[تي]نشر|نشر|[تي]باشر|باشر|[تي]وجل|بيان)(?:ت|وا)?(?![\u0621-\u064a])/, en: /\b(?:sa(?:id|ys)|announc\w+|order\w*|approv\w+|decid\w+|declar\w+|confirm\w*|report\w*|statement|according to|told|den(?:y|ies|ied)|postpon\w+|set|sets|grant\w*|releas\w+|suspend\w*|publish\w*|vot\w+|warn\w*)\b/i };
  /* Authorities abroad are not named, only recognised. */
  const POWERS = { ar: /(?:وزاره|وزير|السلطات|سلطات|الجيش|الشرطه|الرييس|الحكومه|الدفاع المدني|هييه|البيت الابيض|المسح الجيولوجي)/g, en: /\b(?:ministry|minister|authorities|military|army|police|president|government|civil defen[cs]e|white house|geological survey|officials?)\b/gi };
  const near2 = (f, i, n, lang) => SAID[lang].test(' ' + f.slice(Math.max(0, i - 45), i)) || SAID[lang].test(f.slice(i + n, i + n + 60));
  const ANON = { ar: /(?:^| )(?:ال)?(?:مصدر|مصادر) (?!القلق)/, en: /\b(?:informed|security|medical|police|government|political|local|a|the|several)? ?sources?\b(?! of)/i };
  /* Who announced it: {ar, en}, or null. Only the headline and the first sentences count. An unnamed source is nobody. */
  function official(h, lead, lang, iraq) {
    for (const x of [h, (lead || '').slice(0, 420)]) {
      const f = lang === 'ar' ? fold(x) : x; if (/^[^:]{0,24}(?:مصدر|مصادر|\bsources?)[^:]{0,20}:/i.test(f)) return null;
      if (!iraq) { for (const m of f.matchAll(POWERS[lang])) if (near2(f, m.index, m[0].length, lang)) return { ar: 'السلطات', en: 'the authorities' }; continue }
      let best = null;
      for (const b of BODIES) for (const m of f.matchAll(b.re[lang])) if (!ELSE.test(f.slice(m.index + m[0].length, m.index + m[0].length + 14)) && near2(f, m.index, m[0].length, lang) && (!best || m.index < best.at)) best = { at: m.index, ar: b.ar, en: b.en };
      const no = ANON[lang].exec(f); if (no && (!best || no.index < best.at)) return null;
      if (best) return { ar: best.ar, en: best.en };
    }
    return null;
  }
  /* What touches everybody's day: holidays, office hours, exams, salaries, storm warnings. It needs no victims, but only an authority can announce it. */
  const NOTICE = /عطله (?:رسميه|عامه)|(?:[تي]عطل|تعطيل) (?:ال)?(?:دوام|مدارس|دراسه|جامعات|موسسات)|(?:ال)?عطله .{0,20}(?:الخميس|الاحد|الاثنين|الثلاثاء|الاربعاء|العيد|عيد)|(?:تاجيل|موعد|مواعيد|نتايج|جدول) .{0,18}(?:امتحان|سادس|الثالث المتوسط|القبول|العام الدراسي)|(?:اطلاق|صرف|تمويل|موعد|توزيع) .{0,14}(?:رواتب|منحه|معاشات)|(?:ساعات|توقيتات|تغيير) (?:ال)?دوام|(?:انذار|تحذير) (?:اصفر|احمر|برتقالي|جوي)|\b(?:public|official|national) holiday|\bsuspend\w* (?:work|school|classes|official (?:working )?hours)|\bexam(?:ination)?s? (?:dates?|results?|postponed|schedule)|\b(?:salar(?:y|ies)|pensions?) (?:payments?|paid|released|disburse\w*)|\bdisburse\w* .{0,20}(?:salaries|pensions)|\bworking hours\b/i;
  const notice = h => NOTICE.test(fold(h));
  const DENY = /(?:^| )(?:[تي]?نفي|نفت|لا صحه|غير صحيح|شايع|[تي]كذب|مفبرك)|\b(?:den(?:y|ies|ied)|false|fake|rumou?rs?|not true)\b/i;
  /* What even a trusted agency passes on without answering for it. */
  const HEDGE = /(?:^| )(?:انباء|شايعات|تسريبات|مواقع التواصل|غير موكد)|\b(?:reportedly|unconfirmed|allegedly|rumou?rs?)\b/i;
  /* The same event told in two languages, or in other words: of the same kind, and at the same place when both name one. */
  const SPOTS = ['baghdad|بغداد', 'basra|بصره', 'erbil|اربيل', 'mosul|nineveh|موصل|نينوي', 'kirkuk|كركوك', 'najaf|نجف', 'karbala|كربلاء', 'sulaim|sulaym|سليمانيه', 'duhok|دهوك', 'anbar|انبار', 'diyala|ديالي', 'saladin|salah|صلاح الدين', 'maysan|ميسان', 'dhi qar|nasiri|ذي قار|ناصريه', 'babil|babylon|hillah|بابل|حله', 'wasit|واسط', 'muthanna|مثني', 'diwani|qadis|ديوانيه|قادسيه', 'qaim|القايم', 'sinjar|سنجار', 'tehran|طهران', 'mashhad|مشهد', 'isfahan|اصفهان', 'bandar|بندر عباس', 'tel aviv|تل ابيب', 'beirut|بيروت', 'damascus|دمشق'].map(x => RegExp(x, 'i'));
  const kinds = h => { const f = fold(h); return POINTS.flatMap(([n, re], i) => n >= 4 && re.test(f) ? [i] : []) }, spots = h => { const f = fold(h); return SPOTS.flatMap((re, i) => re.test(f) ? [i] : []) };
  const meet = (a, b) => a.some(x => b.includes(x));
  /* Headlines in the same words that name different places tell of two events. */
  const apart = (a, b) => { const p = spots(a), q = spots(b); return !!p.length && !!q.length && !meet(p, q) };
  function twin(a, b) { const k = kinds(a).filter(i => kinds(b).includes(i)), p = spots(a), q = spots(b); return !!k.length && (p.length && q.length ? meet(p, q) : k.some(i => POINTS[i][0] >= 6)) }

  /* stories: {id, h, lead (its first sentences), lang, name, url, time (ms), home (Iraqi news of an Iraqi outlet)}. Gives back the breaking ones, the gravest first,
     each with the names of the outlets that carry it, who announced it, and sure: whether it is confirmed. The same event is given once, unless all is set. */
  function find(stories, now, all) {
    const a = stories.filter(s => s.time <= now + HOUR && now - s.time < 30 * HOUR && !SPORT.test(s.url)).map(s => ({ s, w: words(s.h), site: site(s) })), out = [];
    for (const x of a) {
      const old = now - x.s.time; if (old > 3 * HOUR || NOT.test(bare(x.s.h)) || DENY.test(fold(x.s.h))) continue;
      const iraq = IRAQ.test(x.s.h) || !!x.s.home, says = SAYS.test(x.s.h), tells = iraq && notice(x.s.h), weight = weigh(x.s.h);
      const near = a.filter(y => y !== x && y.s.lang === x.s.lang && akin(x.w, y.w, .45));
      const same = near.filter(y => Math.abs(y.s.time - x.s.time) < 5 * HOUR), sites = new Map([[x.site, x.s.name]]);
      for (const y of same) if (!sites.has(y.site)) sites.set(y.site, y.s.name);
      /* Reports of the same thing from many hours ago mean that this is a follow-up, not news. */
      if (near.filter(y => x.s.time - y.s.time > 8 * HOUR).length > 1) continue;
      const n = sites.size, score = Math.max(tells ? NEED : -9, weight + (n - 1) * 2 + (says ? 3 : 0));
      if (!(iraq ? score >= NEED : says || n >= 4 || score >= NEED_ABROAD || (GRAVE.test(x.s.h) && n >= 3))) continue;
      /* Somebody says that it is not so: then it waits. */
      if (a.some(y => y !== x && y.s.time > x.s.time && DENY.test(fold(y.s.h)) && akin(x.w, y.w, .4))) continue;
      const by = [x, ...same].reduce((o, y) => o || official(y.s.h, y.s.lead, y.s.lang, iraq), null);
      /* An outlet of the other language confirms it too, but not the same newsroom twice. */
      const other = !tells && a.some(y => y.s.lang !== x.s.lang && y.site !== x.site && Math.abs(y.s.time - x.s.time) < 3 * HOUR && (!iraq || IRAQ.test(y.s.h) || y.s.home) && twin(x.s.h, y.s.h));
      out.push({ ...x.s, iraq, outlets: [...sites.values()], score, notice: tells, by, sure: !!by || (x.s.trust && !HEDGE.test(fold(x.s.h))) || (!tells && (n > 1 || other)), w: x.w });
    }
    out.sort((x, y) => y.score - x.score || y.time - x.time);
    if (all) return out;
    const once = []; for (const x of out) { const i = once.findIndex(y => y.lang === x.lang && akin(x.w, y.w, .4) && !apart(x.h, y.h)); if (i < 0) once.push(x); else if (x.sure && !once[i].sure) once[i] = x }
    return once;
  }
  const hash = s => { let a = 5381, b = 52711; for (const c of s) { const k = c.codePointAt(0); a = a * 33 ^ k; b = b * 31 ^ k } return 'l' + (a >>> 0).toString(36) + (b >>> 0).toString(36) };
  const plain = s => s.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&(?:apos|#0*39|#x27);/gi, "'").replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n)).replace(/&#x([\da-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16))).replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
  /* Headlines from a feed's text, without the parser that only a page has. */
  function parse(xml, f) {
    return (xml.match(/<(item|entry)[\s>][\s\S]*?<\/\1>/g) || []).slice(0, 40).map(e => {
      const one = n => { const m = new RegExp(`<(?:\\w+:)?${n}(?:\\s[^>]*)?>([\\s\\S]*?)</(?:\\w+:)?${n}>`).exec(e); return m ? plain(m[1]) : '' };
      let url = one('link') || (/<link[^>]+href=["']([^"']+)/.exec(e) || [])[1] || one('guid'); url = plain(url).replace(/^http:/, 'https:'); if (/[^\x00-\x7f]/.test(url)) url = encodeURI(url);
      const sections = (e.match(/<category[\s>][\s\S]*?<\/category>/g) || []).map(plain).join(' ');
      const raw = (/<(?:\w+:)?(description|summary)(?:\s[^>]*)?>([\s\S]*?)<\/(?:\w+:)?\1>/.exec(e) || [])[2] || '', h = one('title'), lead = plain(one('description') || one('summary')).slice(0, 500), time = Date.parse(one('pubDate') || one('date') || one('published') || one('updated'));
      return /^https:/.test(url) && h && !isNaN(time) ? { id: hash(url.split('?')[0]), h, lead, text: f.agreed ? report(raw) : '', lang: f.lang, name: f.name, show: f[f.lang], trust: !!f.agreed, url, time, sections, home: f.region === 'iraq' && local(h, sections) } : null;
    }).filter(Boolean);
  }
  /* The words of a report, for a page that has not got it yet: up to the end of a sentence. */
  const report = xml => {
    const a = xml.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/<(?:\/(?:p|div|li|h\d)|br)[^>]*>/gi, '\n').split('\n').map(plain).filter(Boolean).join('\n');
    return a.length <= 900 ? a : a.slice(0, 900).replace(/[^.!؟?\n]*$/, '');
  };
  /* What a notification says above the headline: the authority that announced it, if one did. The outlet is named at the end of the story itself. */
  const title = (x, lang) => {
    const ar = lang === 'ar', who = x.by && x.iraq ? ' · ' + x.by[lang] : '';
    return ((x.notice ? (ar ? 'إعلان رسمي' : 'Official') : ar ? 'خبر عاجل' : 'Breaking news') + who).slice(0, 90);
  };
  /* One background check. pages: [{feed, text}] of both languages, told: headlines already sent, [{h, at}].
     mode: off, world (Iraq and the world), anything else is Iraq alone. Answers with every new and confirmed event, the gravest first, at most three at once: the next check brings the rest.
     Ordinary news is no notification: the listeners found those too many. */
  function check(pages, mode, lang, told, now) {
    const items = []; for (const p of pages) try { items.push(...parse(p.text, p.feed)) } catch (e) { }
    const mine = items.filter(s => s.lang === lang), read = mine.length; if (mode === 'off') return { alerts: [], read };
    const sent = told.filter(x => now - x.at < 36 * HOUR).map(x => ({ ...x, w: words(x.h) })), alerts = [];
    for (const x of find(items, now)) {
      if (x.lang !== lang || !x.sure || !(x.iraq || mode === 'world' || (x.score >= NEED_NEXT && NEXT.test(fold(x.h))))) continue;
      if (sent.some(y => y.h === x.h || (akin(x.w, y.w, .4) && !apart(x.h, y.h)) || (now - y.at < 2 * HOUR && spots(x.h).length && twin(x.h, y.h) && [...x.w].filter(w => y.w.has(w)).length > 1))) continue;
      sent.push({ h: x.h, at: now, w: x.w }); const h = x.h.replace(SAYS, '');
      alerts.push({ id: x.id, h, title: title(x, lang), url: x.url, source: x.show || x.name, from: x.name, outlets: x.outlets, time: x.time, text: x.text, iraq: !!x.iraq });
      if (alerts.length === 3) break;
    }
    return { read, alerts };
  }
  return { find, parse, check, weigh, local, notice, official, hash, IRAQ, words, alike };
})();
if (typeof module !== 'undefined') module.exports = NPBreaking;
