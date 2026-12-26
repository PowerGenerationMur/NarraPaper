/* Sorts stories by country and by issue, and finds the ones that belong together. Works from the words of the headline,
   or of the first line when the headline names nothing. Needs breaking.js, which knows when two headlines tell the same event. */
var NPTopics = (() => {
  /* key, English name, Arabic name, English words, Arabic words. A star ends a stem; without it the word must end there. */
  const PLACES = [
    ['iq-baghdad', 'Baghdad', 'بغداد', 'baghdad*', 'بغداد*'],
    ['iq-basra', 'Basra', 'البصرة', 'basra*|umm qasr', 'بصرة|بصري|أم قصر'],
    ['iq-kurdistan', 'Kurdistan', 'كردستان', 'kurdistan*|kurdish|erbil|sulaimani*|sulaymani*|duhok|barzani|talabani|kdp|puk', 'كردستان*|كوردستان*|أربيل|اربيل|سليمانية|دهوك|بارزاني|طالباني'],
    ['iq-mosul', 'Mosul and Nineveh', 'الموصل ونينوى', 'mosul*|nineveh|sinjar', 'موصل|نينوى|سنجار'],
    ['iq-kirkuk', 'Kirkuk', 'كركوك', 'kirkuk', 'كركوك'],
    ['iq-south', 'Southern Iraq', 'جنوب العراق', 'najaf|karbala|maysan|dhi qar|nasiriyah|muthanna|samawah|diwaniyah|amarah', 'نجف|كربلاء|ميسان|ذي قار|ناصرية|مثنى|سماوة|ديوانية|عمارة'],
    ['iq-west', 'Anbar and Salahaddin', 'الأنبار وصلاح الدين', 'anbar|fallujah|ramadi|salahaddin|salah al-din|tikrit|diyala', 'أنبار|فلوجة|رمادي|صلاح الدين|تكريت|ديالى'],
    ['iran', 'Iran', 'إيران', 'iran*|tehran|irgc|khamenei', 'إيران*|ايران*|طهران|حرس الثوري|خامنئي'],
    ['israel', 'Israel', 'إسرائيل', 'israel*|netanyahu|tel aviv|idf', 'إسرائيل*|اسرائيل*|نتنياهو|تل أبيب'],
    ['palestine', 'Palestine', 'فلسطين', 'gaza*|palestin*|west bank|hamas|rafah', 'غزة|فلسطين*|ضفة|ضفة الغربية|حماس|رفح'],
    ['lebanon', 'Lebanon', 'لبنان', 'lebanon|lebanese|beirut|hezbollah', 'لبنان*|بيروت|حزب الله'],
    ['syria', 'Syria', 'سوريا', 'syria*|damascus|aleppo|sharaa', 'سوريا|سورية|سوري|سوريين|دمشق|حلب|شرع'],
    ['turkey', 'Türkiye', 'تركيا', 'turkey|turkish|türkiye|turkiye|ankara|istanbul|erdogan|erdoğan', 'تركيا|تركي|تركية|أنقرة|انقرة|إسطنبول|أردوغان|اردوغان'],
    ['saudi', 'Saudi Arabia', 'السعودية', 'saudi*|riyadh|jeddah', 'سعودي*|رياض'],
    ['uae', 'UAE', 'الإمارات', 'uae|emirates|emirati*|dubai|abu dhabi', 'إمارات|إماراتي*|دبي|أبوظبي|أبو ظبي'],
    ['qatar', 'Qatar', 'قطر', 'qatar*|doha', 'قطر|قطري|قطرية|دوحة'],
    ['kuwait', 'Kuwait', 'الكويت', 'kuwait*', 'كويت*'],
    ['bahrain', 'Bahrain', 'البحرين', 'bahrain*', 'بحرين|بحريني*'],
    ['oman', 'Oman', 'عُمان', 'oman|omani|muscat', 'سلطنة عمان|سلطنة عُمان|عماني*|مسقط'],
    ['yemen', 'Yemen', 'اليمن', 'yemen*|houthi*|sanaa|aden', 'يمن|يمني*|حوثي*|صنعاء'],
    ['jordan', 'Jordan', 'الأردن', 'jordan|jordanian*|amman', 'أردن|أردني*|اردن'],
    ['egypt', 'Egypt', 'مصر', 'egypt*|cairo|suez', 'مصر|مصري|مصرية|مصريين|مصريون|قاهرة|سويس'],
    ['libya', 'Libya', 'ليبيا', 'libya*', 'ليبيا|ليبي|ليبية'],
    ['tunisia', 'Tunisia', 'تونس', 'tunisia*', 'تونس*'],
    ['algeria', 'Algeria', 'الجزائر', 'algeria*', 'جزائر*'],
    ['morocco', 'Morocco', 'المغرب', 'morocc*', 'مغرب|مغربي*'],
    ['sudan', 'Sudan', 'السودان', 'sudan*|khartoum|darfur', 'سودان*|خرطوم|دارفور'],
    ['somalia', 'Somalia', 'الصومال', 'somalia*|somali', 'صومال*'],
    ['ethiopia', 'Ethiopia', 'إثيوبيا', 'ethiopia*|tigray', 'إثيوبيا|إثيوبي*|اثيوبيا'],
    ['nigeria', 'Nigeria', 'نيجيريا', 'nigeria*', 'نيجيريا|نيجيري*'],
    ['kenya', 'Kenya', 'كينيا', 'kenya*', 'كينيا|كيني'],
    ['congo', 'Congo', 'الكونغو', 'congo*', 'كونغو*'],
    ['southafrica', 'South Africa', 'جنوب أفريقيا', 'south africa*', 'جنوب أفريقيا|جنوب إفريقيا'],
    ['usa', 'United States', 'الولايات المتحدة', 'trump|(?<!south )(?<!latin )(?<!central )america|(?<!south )(?<!latin )(?<!central )american*|washington|white house|pentagon|united states|california|texas|florida|new york|~US|~U\\.S\\.', '[أا]م(?:ري|ير)ك(?!ا (?:الجنوبية|اللاتينية|الوسطى))*|ترامب|ترمب|واشنطن|ولايات المتحدة|بيت الأبيض|بنتاغون'],
    ['canada', 'Canada', 'كندا', 'canad*|ottawa|toronto', 'كندا|كندي|كندية'],
    ['mexico', 'Mexico', 'المكسيك', 'mexic*', 'مكسيك*'],
    ['brazil', 'Brazil', 'البرازيل', 'brazil*|lula', 'برازيل*'],
    ['venezuela', 'Venezuela', 'فنزويلا', 'venezuela*|caracas|maduro', 'فنزويل*|مادورو'],
    ['colombia', 'Colombia', 'كولومبيا', 'colombia*', 'كولومبي*'],
    ['argentina', 'Argentina', 'الأرجنتين', 'argentin*|milei', 'أرجنتين*'],
    ['chile', 'Chile', 'تشيلي', 'chile|chilean*', 'تشيلي*'],
    ['uk', 'United Kingdom', 'بريطانيا', 'britain|british|uk|london|england|scotland|wales|starmer', 'بريطاني*|لندن|إنجلترا|اسكتلندا'],
    ['france', 'France', 'فرنسا', 'france|french|paris|macron', 'فرنسا|فرنسي*|باريس|ماكرون'],
    ['germany', 'Germany', 'ألمانيا', 'german*|berlin|merz', 'ألمانيا|ألماني*|المانيا|برلين'],
    ['italy', 'Italy', 'إيطاليا', 'italy|italian*|meloni', 'إيطاليا|إيطالي*|ايطاليا'],
    ['spain', 'Spain', 'إسبانيا', 'spain|spanish|madrid|catalonia', 'إسبانيا|إسباني*|اسبانيا'],
    ['poland', 'Poland', 'بولندا', 'poland|polish|warsaw', 'بولندا|بولندي*|بولند*'],
    ['ukraine', 'Ukraine', 'أوكرانيا', 'ukrain*|kyiv|zelensky*|zelenskyy|kharkiv|odesa', 'أوكراني*|اوكراني*|كييف|زيلينسكي'],
    ['russia', 'Russia', 'روسيا', 'russia*|moscow|putin|kremlin', 'روسيا|روسي|روسية|موسكو|بوتين|كرملين'],
    ['china', 'China', 'الصين', 'china|chinese|beijing|xi jinping|hong kong', 'صين|صيني*|بكين|هونغ كونغ'],
    ['taiwan', 'Taiwan', 'تايوان', 'taiwan*', 'تايوان*'],
    ['japan', 'Japan', 'اليابان', 'japan*|tokyo', 'يابان*|طوكيو'],
    ['korea', 'Korea', 'كوريا', 'korea*|seoul|pyongyang|kim jong*', 'كوريا|كوري*|سيول|بيونغ يانغ'],
    ['india', 'India', 'الهند', 'india|indian|indians|delhi|modi|mumbai', 'هند|هندي|هندية|نيودلهي|مودي'],
    ['pakistan', 'Pakistan', 'باكستان', 'pakistan*|islamabad|karachi', 'باكستان*|إسلام آباد'],
    ['afghanistan', 'Afghanistan', 'أفغانستان', 'afghan*|kabul|taliban', 'أفغان*|كابل|كابول|طالبان'],
    ['bangladesh', 'Bangladesh', 'بنغلاديش', 'bangladesh*|dhaka', 'بنغلاديش*|بنجلاديش'],
    ['indonesia', 'Indonesia', 'إندونيسيا', 'indonesia*|jakarta', 'إندونيسيا|إندونيسي*|اندونيسيا'],
    ['malaysia', 'Malaysia', 'ماليزيا', 'malaysia*', 'ماليزيا|ماليزي*'],
    ['philippines', 'Philippines', 'الفلبين', 'philippine*|filipino*|manila', 'فلبين*|فيليبين*'],
    ['myanmar', 'Myanmar', 'ميانمار', 'myanmar*|burma|rohingya', 'ميانمار|بورما|روهينغا'],
    ['australia', 'Australia', 'أستراليا', 'australia*|sydney|melbourne', 'أستراليا|أسترالي*|استراليا|سيدني'],
  ];
  const ISSUES = [
    ['notice', 'Holidays and official notices', 'العطل والإعلانات الرسمية', 'public holiday*|official holiday*|national holiday*|exam|exams|exam results|salaries|pension*|working hours|school closure*', 'عطلة رسمية|عطلة الرسمية|عطلة|عطل|تعطيل الدوام|تعطيل المدارس|دوام الرسمي|ساعات الدوام|امتحان|امتحانات|رواتب|متقاعدين|قبول المركزي|إنذار أصفر|إنذار أحمر'],
    ['war', 'War and security', 'الحرب والأمن', 'war|wars|attack*|strike*|airstrike*|drone*|missile*|bomb*|kill*|troops|army|military|militia*|militant*|ceasefire|truce|shoot*|shot|explosion*|blast*|terror*|weapon*|raid*|soldier*|security forces', 'حرب|هجوم|هجمات|ضربة|ضربات|غارة|غارات|قصف|مسيّرة|مسيرة|مسيّرات|مسيرات|صاروخ*|صواريخ|قتل*|مقتل|جيش|عسكري*|هدنة|انفجار*|تفجير*|إرهاب*|ارهاب*|سلاح|أسلحة|فصائل|قوات|أمني*|وقف إطلاق النار|استهداف*'],
    ['energy', 'Oil and energy', 'النفط والطاقة', 'oil|gas|fuel|opec*|energy|electricity|power plant*|power cuts|crude|tanker*|pipeline*|solar|nuclear plant*|refiner*', 'نفط|نفطي*|غاز|وقود|طاقة|كهرباء*|أوبك|ناقلة|ناقلات|ناقلتي|مصفى|مصفاة|محطة كهرباء|خام'],
    ['economy', 'Money and trade', 'الاقتصاد والتجارة', 'econom*|budget*|trade(?! blame)|tariff*|bank*|inflation|dinar*|dollar*|market*|price|prices|salar*|tax|taxes|invest*|stock*|gold|jobs|customs|billion', 'اقتصاد*|موازنة|تجارة|تجاري*|رسوم|مصرف|مصارف|بنك|تضخم|دينار|دولار|أسواق|سوق|أسعار|سعر|رواتب|ضريبة|ضرائب|استثمار*|بورصة|ذهب|جمارك|مليار|مركزي'],
    ['politics', 'Politics', 'السياسة', 'parliament*|election*|vote|votes|voters|president*|prime minister|cabinet|government*|minister*|coalition|opposition|summit|diplomat*|sanction*|senate|congress|treaty|talks|referendum|law|bill', 'برلمان*|نواب|انتخابات|انتخابي*|رئيس|رئاسة|حكومة|حكومي*|وزير|وزراء|وزارة|معارضة|قمة|دبلوماسي*|عقوبات|كونغرس|محادثات|مفاوضات|استفتاء|قانون|ائتلاف|إطار التنسيقي'],
    ['justice', 'Courts and crime', 'القضاء والجريمة', 'court*|judge*|trial*|prison*|jail*|arrest*|police|crime*|murder*|verdict*|sentenc*|corruption|fraud|lawsuit*|smuggl*|drug|drugs|trafficking', 'محكمة|محاكم|قاضٍ|قاضي|قضاء|قضائي*|سجن|اعتقال*|توقيف|ضبط|شرطة|جريمة|جرائم|حكم|فساد|احتيال|تهريب|مخدرات|تزوير|ابتزاز'],
    ['climate', 'Weather and climate', 'الطقس والمناخ', 'climate|weather|flood*|drought*|storm*|rain|rains|snow*|heatwave*|earthquake*|quake*|wildfire*|hurricane*|cyclone*|typhoon*|pollution|emission*|water|river*|environment*|species|wildlife|forest*', 'مناخ*|طقس|فيضان*|سيول|جفاف|عاصفة|عواصف|أمطار|ثلوج|حرارة|زلزال|هزة أرضية|حرائق|إعصار|تلوث|مياه|بيئة|بيئي*|أنهار|غابات'],
    ['health', 'Health', 'الصحة', 'health*|hospital*|virus*|vaccin*|disease*|doctor*|patient*|cancer|outbreak*|medicine*|medical|cholera|malaria|mental', 'صحة|صحي|صحية|مستشفى|مستشفيات|فيروس*|لقاح*|مرض|أمراض|طبيب|أطباء|مرضى|سرطان|دواء|أدوية|كوليرا|وباء'],
    ['science', 'Science and technology', 'العلوم والتقنية', 'ai|artificial intelligence|tech|technolog*|scien*|space|spacex|starlink|nasa|satellite*|research*|robot*|chip|chips|nvidia|google|apple|openai|tiktok|cyber*|study finds|internet', 'ذكاء الاصطناعي|تقنية|تقنيات|تكنولوجي*|علماء|علمي*|فضاء|قمر صناعي|أقمار|ناسا|روبوت*|رقائق|إنفيديا|غوغل|آبل|تيك توك|سيبراني*|دراسة|إنترنت|ستارلينك|سبيس إكس'],
    ['people', 'People and rights', 'الناس والحقوق', 'refugee*|migrant*|migration|displaced|women|children|school*|student*|education|rights|protest*|minorit*|asylum|humanitarian|aid|famine|hunger|poverty|famil*|human rights', 'لاجئ*|لاجئين|مهاجر*|هجرة|نازح*|نازحين|نساء|أطفال|طلاب|طلبة|مدارس|مدرسة|تعليم|حقوق|احتجاج*|تظاهرات|متظاهر*|أقليات|لجوء|إنساني*|مساعدات|مجاعة|جوع|فقر|عائلات'],
    ['culture', 'Culture and faith', 'الثقافة والدين', 'culture*|cultural|film*|music*|art|artist*|museum*|book|books|heritage|archaeolog*|ancient|festival*|church*|mosque*|christmas|christian*|pope|theatre|cinema', 'ثقاف*|فيلم|أفلام|سينما|موسيقى|فنان*|فنون|متحف|كتاب|تراث|آثار|أثري*|مهرجان*|كنيسة|كنائس|مسجد|ميلاد|مسيحي*|بابا الفاتيكان|مسرح'],
    ['sport', 'Sport', 'الرياضة', 'football*|soccer|world cup|olympic*|league|championship*|tennis|cricket|basketball|coach|fifa|match|goal|goals|athlete*', 'كرة القدم|كأس|منتخب|دوري|أولمبي*|بطولة|مباراة|مباريات|مدرب|فيفا|لاعب|ملعب|رياضي*|ريال مدريد|برشلونة'],
  ];
  const rx = (en, ar) => {
    const cut = (s, end) => s.split('|').filter(x => x[0] !== '~').map(x => x.endsWith('*') ? x.slice(0, -1) + '\\p{L}*' : x + end).join('|');
    const caps = en.split('|').filter(x => x[0] === '~').map(x => x.slice(1));
    return {
      en: new RegExp(`(?<!\\p{L})(?:${cut(en, "(?!\\p{L})")})`, 'iu'), caps: caps.length ? new RegExp(`(?<!\\p{L})(?:${caps.join('|')})(?!\\p{L})`, 'u') : null,
      ar: new RegExp(`(?<!\\p{L})[وف]?(?:[بك]?ال|لل|[بلك])?(?:${cut(ar, '(?!\\p{L})')})`, 'u')
    };
  };
  const all = [...PLACES.map(x => ({ x, kind: 'place' })), ...ISSUES.map(x => ({ x, kind: 'issue' }))].map(({ x, kind }) => ({ key: x[0], en: x[1], ar: x[2], kind, rx: rx(x[3], x[4]) }));
  const by = Object.fromEntries(all.map(x => [x.key, x]));
  const plain = s => s.normalize('NFC').replace(/[\u064B-\u0650\u0652\u0640]/g, '').replace(/[’‘]/g, "'");
  const hit = (c, s, lang) => c.rx[lang].test(s) || (lang === 'en' && !!c.rx.caps?.test(s));
  /* The categories of one story: up to three places and two issues. */
  function tags(h, first, lang) {
    /* Iraq's own Hezbollah Brigades are not news from Lebanon. */
    [h, first] = [h, first].map(x => (x || '').replace(/kata['’]?ib hezbollah|hezbollah brigades|كتائب حزب الله/gi, ' '));
    const out = []; h = plain(h); first = plain(first || '').slice(0, 260);
    for (const kind of ['place', 'issue']) {
      const of = all.filter(c => c.kind === kind); let a = of.filter(c => hit(c, h, lang)); if (!a.length) a = of.filter(c => hit(c, first, lang));
      out.push(...a.slice(0, kind === 'place' ? 3 : 2).map(c => c.key));
    }
    return out;
  }
  /* What these stories (each a list of tags) offer to choose from, the fullest first. */
  function menu(list, least = 2, most = 16) {
    const n = {}; for (const a of list) for (const k of a) n[k] = (n[k] || 0) + 1;
    return Object.entries(n).filter(([k, c]) => c >= least && c < list.length).sort((a, b) => b[1] - a[1]).slice(0, most).map(([key, count]) => ({ key, count }));
  }
  /* How closely two stories belong together: 0 not at all, 10 or more the same event. x: {w: words of the headline, tags: a function} */
  function near(a, b) {
    let n = 0; for (const w of a.w) if (b.w.has(w)) n++;
    if (n > 2 && NPBreaking.alike(a.w, b.w, .4)) return 10 + n;
    const same = a.tags().filter(k => b.tags().includes(k)), place = same.some(k => by[k].kind === 'place'), issue = same.some(k => by[k].kind === 'issue');
    return n >= 2 && (place || issue) ? n * 2 + same.length : place && issue ? n + 1 : 0;
  }
  /* Puts reports of one event next to each other and keeps the order otherwise. */
  function together(list, words) {
    const left = new Set(list), out = [];
    for (const s of list) { if (!left.delete(s)) continue; out.push(s); const a = words(s); for (const o of [...left]) if (NPBreaking.alike(a, words(o), .4)) { left.delete(o); out.push(o) } }
    return out;
  }
  return { tags, menu, near, together, name: (k, lang) => by[k]?.[lang] || '', kind: k => by[k]?.kind };
})();
if (typeof module !== 'undefined') module.exports = NPTopics;
