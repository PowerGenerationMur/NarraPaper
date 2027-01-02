"""Prepares Arabic news for the announcer. Figures become words as he would say them: the number agrees with what it counts (ثلاث محافظات, ثلاثة أشخاص),
takes the right case (بعد عشرين عاماً), and becomes "the thirteenth" or "four o'clock" where that is meant."""
import os, re

ONES = ['', 'واحد', 'اثنان', 'ثلاثة', 'أربعة', 'خمسة', 'ستة', 'سبعة', 'ثمانية', 'تسعة', 'عشرة']
FEM = ['', 'واحدة', 'اثنتان', 'ثلاث', 'أربع', 'خمس', 'ست', 'سبع', 'ثماني', 'تسع', 'عشر']
TENS = ['', '', 'عشرون', 'ثلاثون', 'أربعون', 'خمسون', 'ستون', 'سبعون', 'ثمانون', 'تسعون']
HUNDREDS = ['', 'مئة', 'مئتان', 'ثلاثمئة', 'أربعمئة', 'خمسمئة', 'ستمئة', 'سبعمئة', 'ثمانمئة', 'تسعمئة']
FIRST = {1: ('الأول', 'الأولى'), 2: ('الثاني', 'الثانية'), 3: ('الثالث', 'الثالثة'), 4: ('الرابع', 'الرابعة'), 5: ('الخامس', 'الخامسة'), 6: ('السادس', 'السادسة'),
         7: ('السابع', 'السابعة'), 8: ('الثامن', 'الثامنة'), 9: ('التاسع', 'التاسعة'), 10: ('العاشر', 'العاشرة')}
MARKS = re.compile('[\u064b-\u0652\u0670\u0640]')
# Broken plurals whose singular is feminine, and sound plurals in ات whose singular is masculine: neither shows in the word.
FEMALE = set('''مدن دول قرى نساء ليال ليالي فرق مدارس قنابل جثث بنادق آبار أسر عوائل قطع مناطق قوائم وظائف جزر غرف لجان كتل سفن نقاط مواد طوابق رسائل عواصم حدائق
حقائب قذائف صفحات سنين فئات نسخ جوائز شحنات قضايا خطط حصص مزارع منشآت وثائق صور شقق بؤر محطات مواقع'''.split()) - {'طوابق', 'مواقع'}
MALE = set('''ملفات مطارات قطاعات حسابات مليارات تريليونات دولارات يوروات كيلومترات كيلوغرامات مترات لترات سنتيمترات مليمترات غرامات ملليغرامات ملليلترات بلاغات صراعات نزاعات خطابات قرارات خلافات نداءات لقاءات
هواتف مخيمات معسكرات مستشفيات مؤتمرات مشروعات مسلسلات مقترحات منتخبات محركات مؤشرات مصابات ممرات مستودعات مخططات برلمانات باصات حمامات جنيهات ريالات
إعلانات إجراءات إضرابات إنذارات إصدارات إنجازات إعدامات إيرادات أعوام'''.split())
# After these a number is the one who acts, or is counted: عشرون, not عشرين.
SUBJECT = set('قتل قُتل يقتل استشهد أصيب يصاب جرح لقي نجا توفي شارك يشارك هناك وصل سقط يوجد ثمة غرق فقد نزح اعتقل أعدم'.split())
SHE = 'الجولة النسخة الدورة المرحلة القمة الذكرى الدقيقة المرتبة الليلة الحلقة الطبعة السنة الجلسة'.split()
HE = 'اليوم الأسبوع الشهر العام القرن الشوط المركز الفصل'.split()

def feminine(noun):
    """Whether one of what is counted is a feminine word."""
    w = MARKS.sub('', noun)
    if w in MALE:
        return False
    if w in FEMALE or re.search('[ةى]$', w) and w not in ('قتلى', 'جرحى', 'مرضى', 'أسرى', 'مستشفى'):
        return True
    if w.endswith('ات'):  # A deed, as in انتصارات, اجتماعات, استثمارات, تفجيرات, is masculine.
        return not (re.search('^(ا..?ت?[^ا]*ا.|ان..ا.|است..ا.|ت..?ي.|إ..ا.)ات$', w) and not w.startswith(('اتفاقي', 'استراتيج')))
    return w in ('سنوات', 'دورة', 'نقطة', 'ليلة', 'امرأة', 'عين', 'أرض', 'طن') and w != 'طن'

def small(n, she):
    out = [HUNDREDS[n // 100]] if n >= 100 else []
    n %= 100
    if 0 < n <= 10:
        out.append((FEM if she else ONES)[n])
    elif n in (11, 12):
        out.append([('أحد', 'إحدى'), ('اثنا', 'اثنتا')][n - 11][she] + (' عشرة' if she else ' عشر'))
    elif 12 < n < 20:
        out.append((FEM if she else ONES)[n - 10] + (' عشرة' if she else ' عشر'))
    elif n:
        if n % 10:
            out.append('إحدى' if she and n % 10 == 1 else 'ثمانٍ' if she and n % 10 == 8 else (FEM if she else ONES)[n % 10])
        out.append(TENS[n // 10])
    return ' و'.join(out)

def number(n, she=False, subject=False, counts=False):
    """n in words. she: it counts a feminine word; subject: nominative; counts: the counted word follows at once."""
    if not n:
        return 'صفر'
    out = []
    for size, one, two, many in ((10 ** 9, 'مليار', 'ملياران', 'مليارات'), (10 ** 6, 'مليون', 'مليونان', 'ملايين'), (1000, 'ألف', 'ألفان', 'آلاف')):
        k, n = divmod(n, size)
        if k == 1:
            out.append(one)
        elif k == 2:
            out.append(two)
        elif k:
            out.append(small(k, False) + ' ' + (many if 3 <= k % 100 <= 10 else one + 'اً' if k % 100 > 10 and n else one))
    if n:
        out.append(small(n, she))
    said = ' و'.join(out)
    if not subject:
        said = re.sub(r'(عشر|ثلاث|أربع|خمس|ست|سبع|ثمان|تسع)ون\b', r'\1ين', said)
        said = re.sub(r'اثنا\b', 'اثني', re.sub(r'اثنتا\b', 'اثنتي', said))
        said = re.sub(r'(اثن|اثنت|مئت|ألف|مليون|مليار)ان\b', r'\1ين', said)
    said = re.sub(r'(مئت|ألف|مليون|مليار)(ا|ي)ن(?= (?:ألف|مليون|مليار)\b)', r'\1\2', said)
    return re.sub(r'(مئت|ألف|مليون|مليار)(ا|ي)ن$', r'\1\2', said) if counts else said

def nth(n, she):
    """The thirteenth, up to the ninety-ninth."""
    if n <= 10:
        return FIRST[n][she]
    unit = {1: ('الحادي', 'الحادية')}.get(n % 10) or FIRST.get(n % 10)
    if n < 20:
        return unit[she] + (' عشرة' if she else ' عشر')
    tens = 'ال' + TENS[n // 10].replace('ون', 'ين')
    return unit[she] + ' و' + tens if unit else tens

def hour(m):
    h, minutes = int(m[2]), int(m[3] or 0)
    if not 1 <= h <= 24 or minutes > 59:
        return m[0]
    h = h - 12 if h > 12 else h
    said = {11: 'الحادية عشرة', 12: 'الثانية عشرة'}.get(h) or FIRST[h][1]
    said = 'الواحدة' if h == 1 else said
    more = {0: '', 15: ' والربع', 20: ' والثلث', 30: ' والنصف'}.get(minutes)
    return m[1] + ' ' + said + (f' و{number(minutes, True)} دقيقة' if more is None else more)

def figures(text):
    """The text with every figure in words. Separators of thousands must be gone already."""
    text = re.sub(r'(الساعة)\s+(\d{1,2})(?::(\d{2}))?(?![\d:.])', hour, text)
    text = re.sub(r'(?<!\d)(\d{1,2}):(\d{2})(?!\d)', lambda m: m[1] + (' و' + m[2] if int(m[2]) else ''), text)
    for words, she in ((SHE, True), (HE, False)):
        text = re.sub(rf'\b((?:[وفبل]|لل)?(?:{"|".join(words)}))\s+(?:ال)?([1-9]\d?)(?![\d.])(?!\s*(?:{"|".join(TENS[2:])}|من [أ-ي]+ (?:الجاري|المقبل|الماضي)))', lambda m: m[1] + ' ' + nth(int(m[2]), she), text)
    def figure(m):
        before, after = text[:m.start()], text[m.end():]
        whole, _, part = m[0].partition('.')
        if len(whole) > 12:
            return ' '.join(whole)
        noun = re.match(r'\s*([ء-ي\u064b-\u0652]+)', after)
        noun = noun[1] if noun and not re.match('ب?ال|لل|(من|في|على|إلى|عن|أو|حتى|مقابل|ضمن|خلال|بعد|قبل|منذ|مع|بين)$', noun[1]) else ''
        last = (re.findall(r'[\w\u064b-\u0652]+', before) or [''])[-1]
        n = int(whole)
        year = 1900 <= n < 2100 and not part and (re.search(r'(عام|سنة|العام|لعام|بعام|الثاني|الأول|شباط|آذار|نيسان|أيار|حزيران|تموز|آب|أيلول|يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر|مطلع|نهاية|منتصف|أواخر|حتى|منذ|مونديال|موسم|انتخابات)$', last) is not None)
        she = MARKS.sub('', last).endswith('سنة') if year else feminine(noun)
        start = not before.strip() or before.rstrip()[-1] in '.!؟:"«'
        subject = not year and (start or MARKS.sub('', re.sub('^[وف](?=[^ا]..)', '', last)) in SUBJECT)
        counts = bool(noun) and not year and not part and re.match(r'(من|في|على|إلى|عن|و|بالمئة|مقابل|ضمن|خلال)\b|و', noun) is None
        said = number(n, she, subject, counts)
        if part:
            said += ' فاصلة ' + ' '.join(['صفر'] * (len(part) - len(part.lstrip('0'))) + ([number(int(part))] if int(part) else []))
        return ('' if re.search(r'(^|[\s"(«])[وفبلك]ـ?$', before) else ' ') + said + ' '
    return re.sub(r' +(?=[،.؛:!؟)»]|$)', '', re.sub(r'\d+(?:\.\d+)?', figure, text))


MARK = '\u064b-\u0652\u0670'
WORD = re.compile(f'[ء-ي][ء-ي{MARK}]*')
FATHA, DAMMA, KASRA, SHADDA, SUKUN = '\u064e\u064f\u0650\u0651\u0652'
SUN = 'تثدذرزسشصضطظلن'
FRONTS = ('', 'و', 'ف', 'ب', 'ل', 'ك', 'وب', 'ول', 'فب', 'فل')
ARTICLES = ('ال', 'لل', 'بال', 'وال', 'فال', 'كال', 'ولل', 'فلل', 'وبال', 'وكال', 'فبال')

def names(file=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'names.txt')):
    out, part = {}, None
    for line in open(file, encoding='utf-8'):
        line = line.split('#')[0].strip()
        if line.startswith('['):
            part = out.setdefault(line.strip('[]'), set())
        else:
            part is not None and part.update(line.split())
    return out

NAMES = names()
TITLES = set('الرئيس الوزير النائب القائد اللواء الفريق العميد العقيد المقدم الرائد النقيب الدكتور السيد السيدة الشيخ المهندس الأستاذ المحامي القاضي الجنرال السفير المدعو الشهيد الشاعر الفنان اللاعب المدرب الصحفي'.split())

def people(words):
    """Which of these words belong to the name of a person. A name that is a common word too counts only beside another name or a title."""
    sure = [w in NAMES['أشخاص'] or w[:1] in 'ولب' and w[1:] in NAMES['أشخاص'] for w in words]
    for k, w in enumerate(words):
        if not sure[k] and w in NAMES['مشترك'] and (k and (sure[k - 1] or words[k - 1] in TITLES or words[k - 1] == 'عبد') or k + 1 < len(words) and (sure[k + 1] or words[k + 1] in NAMES['مشترك'] and words[k + 1] not in ('باسم', 'صباح', 'نجم', 'رياض', 'أمل', 'نور') and w not in ('باسم', 'صباح', 'نجم', 'رياض', 'أمل', 'نور', 'مدينة'))):
            sure[k] = True
        elif not sure[k] and k and sure[k - 1] and re.fullmatch('(ال)?[ء-ي]{3,}ي', w) and not w.startswith('ي') and w not in ('الذي', 'التي', 'الماضي', 'الحالي', 'التالي'):
            sure[k] = True  # A family name: عبدي, الحلبوسي.
    return sure

def bare(word):
    return re.sub(f'[{MARK}]', '', word)

def letters(word):
    return [(m[1], ''.join(sorted(m[2]))) for m in re.finditer(f'([ء-ي])([{MARK}]*)', word)]

def spell(word):
    """Written out, the doubling first."""
    return ''.join(c + ''.join(sorted(d, key=lambda q: q != SHADDA)) for c, d in word)

def whole(w, marks):
    """The marks with everything that needs no model: a fatha before ا, ى and ة, and the ل of ال. A letter that has no vowel says so with a sukun
    (the owner heard on 29 December 2026 that the announcer reads يَمْنَعُ right and يَمنَعُ wrong), but a long vowel and what stands bare in doubt have none."""
    out, at = list(marks), article(w)
    for i, c in enumerate(w):
        before = out[i - 1] if i else ''
        if c == 'و' and i and i == len(w) - 2 and w[-1] == 'ا' and not set(out[i]) & VOWELS and set(before) & {FATHA, DAMMA}:
            out[i] = '' if DAMMA in before else SUKUN  # The و of وصلوا and ابقَوا: the ا after it is silent.
        elif i + 1 < len(w) and w[i + 1] in 'اىة' and not out[i].replace(SHADDA, '').replace(SUKUN, '') and c not in 'اىآ' and i >= at and (SUKUN in out[i] or SHADDA in out[i]):
            out[i] = ''.join(sorted(out[i].replace(SUKUN, '') + FATHA))
        elif c in 'اىآ' or c == 'و' and DAMMA in before or c == 'ي' and KASRA in before:
            out[i] = out[i].replace(SUKUN, '')
    if at and w[at] not in SUN + 'ا' and w[at - 1] == 'ل':
        out[at - 1] = SUKUN
    if len(w) > 1 and w[-1] == 'ا' and '\u064b' in out[-1] and '\u064b' in out[-2]:  # متراً: written on the ا and given by the models before it, it is one tanwin.
        out[-1] = ''
    if OWN.match(w):
        out[w.index('الت') + 1] = SUKUN
    return out

def dictionary(file=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pronunciation.txt')):
    """{word: (the word with its marks, an example)}. A word written with ال there is meant only with ال."""
    out = {}
    for line in open(file, encoding='utf-8'):
        said, _, example = line.split('#')[0].partition('|')
        if said.strip():
            out[bare(said.strip())] = said.strip(), example.strip()
    return out

KNOWN = dictionary()
# Words that are only sure beside each other, as صَدَرَ قَرارٌ.
PHRASES = {k: KNOWN.pop(k) for k in list(KNOWN) if ' ' in k}

# Words that look as if they began with ال and do not follow its rules: their doubling is on the ل. They are read in one way only.
WHOLE = {bare(w): w for w in 'الَّتِي الَّذِي الَّذِينَ اللَّذَانِ اللَّذَيْنِ اللَّتَانِ اللَّتَيْنِ اللَّاتِي اللَّوَاتِي لِلَّتِي لِلَّذِي لِلَّذِينَ'.split()}
WHOLE.update({f + k: m + w for k, w in list(WHOLE.items()) for f, m in (('و', 'وَ'), ('ف', 'فَ'), *((('ب', 'بِ'), ('ك', 'كَ'), ('وب', 'وَبِ')) if k[0] == 'ا' else ()))})

def known(word):
    """The marks of a word from pronunciation.txt, also behind و, ف, ب, ل, ك or ال. It comes before what any model thinks."""
    if word in KNOWN and not word.startswith('ال'):
        return letters(KNOWN[word][0])
    for front in sorted(ARTICLES, key=len, reverse=True):
        rest = word[len(front):]
        if word.startswith(front) and (rest in KNOWN or 'ال' + rest in KNOWN):
            inside = letters(KNOWN['ال' + rest][0])[2:] if 'ال' + rest in KNOWN else letters(KNOWN[rest][0])
            if inside[0][0] in SUN and SHADDA not in inside[0][1]:
                inside[0] = (inside[0][0], ''.join(sorted(inside[0][1] + SHADDA)))
            return [(c, '') for c in front] + inside
    for front in sorted(FRONTS[1:], key=len, reverse=True):
        if word.startswith(front) and word[len(front):] in KNOWN and not word[len(front):].startswith('ال'):
            return [(c, '') for c in front] + letters(KNOWN[word[len(front):]][0])
    return None

# التقى and التزام begin with الت of their own: there is no ال, and the ل is heard.
OWN = re.compile('^[وفبلك]?الت(ق(ى$|ت$|وا$|يا$|اء|ينا|ط|اط(?!ع))|زم|زام(?!ن)|حق(?![يق])|حاق|مس(?!ك)|ماس(?!ك)|هاب|هام|هب|فت(?!ي)|فات|فاف)')

# للجنة is ل and اللجنة: the ل of the word itself is doubled.
TWICE = re.compile('^([وف]?)لل(جنة|جان|جنتين|اعب|اعبين|اعبات|اعبي|غة|غات|غوي|قاء|قاءات|واء|يل|يلة|يالي|اجئ|اجئين|حظة|حظات|حوم)$')

# ب, و, ف or ك and ا ل belong to the word itself here.
PLAIN = set('باليستي باليستية باليستيا باليستيين بالغ بالغة بالغا بالغين بالغون بالون بالونات بالونا والدة والده والدها والدته والدتها والدي والدين والدان والدهم والدا والية واليا فالح فالحة كالة فالنسيا بالي'.split())

def article(word):
    """Where the word begins behind its ال, or 0."""
    if OWN.match(word) or word in WHOLE or word in PLAIN or TWICE.match(word):
        return 0
    for front in sorted(ARTICLES, key=len, reverse=True):
        if word.startswith(front) and len(word) > len(front) + 1:
            return len(front)
    return 0

GENITIVE = set('في من إلى على عن حتى منذ خلال بعد قبل بين ضد نحو عند تحت فوق ضمن وفي ومن وإلى وعلى وعن'.split())
ACCUSATIVE = set('إن أن لكن لأن كأن لعل وإن وأن بأن'.split())

def settle(i, word, one, two, before):
    """What a letter must have where the two models differ, or None if nobody can tell."""
    after, last = word[i + 1:i + 2], i == len(word) - 1
    if after == 'ا' and i == article(word) - 1 and KASRA in one + two:
        return KASRA  # الِانتخابات, الِانضباط: the ا is silent, and the ل of the article leans on what follows.
    if after and after in 'اىة' and not (i == 0 and word[0] in 'ا'):
        keep = SHADDA if SHADDA in one and SHADDA in two else ''
        return None if (SHADDA in one) != (SHADDA in two) else ''.join(sorted(FATHA + keep))
    if i == 0 and word[0] == 'إ':
        return KASRA
    if word[i] == 'أ' and not (one and two):  # One of the models leaves the vowel of أ out where it is plain: أنْدِيَة beside أَنْدِيَة.
        return one or two
    if last and before:  # The words before it decide its ending, when one of the models heard that too.
        for these, mark in ((GENITIVE, KASRA), (ACCUSATIVE, FATHA)):
            # With and without tanwin is a question of meaning, and names may take neither: those stay open.
            if bare(before) in these and mark in one + two and not re.search('[\u064b-\u064d]', one + two) and not known(word):
                return ''.join(sorted(mark + (SHADDA if SHADDA in one and SHADDA in two else '')))
        if bare(before) in ('لن', 'كي', 'لكي') and FATHA in one + two:
            return FATHA
        if bare(before) in ('لم', 'ولم') and SUKUN in one + two:
            return SUKUN
    return None

# One spelling, two words: وَقَّعَ is to sign, وَقَعَ to fall or to happen. What comes after it tells.
PAPER = set('اتفاق اتفاقا اتفاقية اتفاقيات اتفاقات عقد عقدا عقود عقودا مذكرة مذكرتي مذكرات مرسوم مرسوما بروتوكول بروتوكولا وثيقة معاهدة'.split())
SIGNS = PAPER | set('على قرار قرارا قانون قانونا رئيس وزير وزارة حكومة شركة طرفان جانبان بلدان مجلس هيئة عراق'.split())
FALLS = set('في حادث حادثة حوادث انفجار انفجارات هجوم هجمات زلزال هزة اشتباك اشتباكات مشاجرة خلاف ضحية ضحايا خطأ قتلى جريمة بين قرب داخل عند أمام أسير قصف غارة صباح مساء ليلا أمس ضمن أرضا'.split())
REVEALS = set('في عن من إلى الى على بعد قبل تم يتم سيتم جرى خلال دون عند مع كل عملية عمليات أجل بهدف بغية محاولة طلب'.split())
ARMED = set('مجموعة جماعة جماعات عناصر أفراد عدد عشرات مئات آلاف مجاميع قوات مع بين اشتباكات اشتباك مواجهات هجمات رجال أشخاص عدة'.split())
NUMBED = 'امرأة|فتاة|طفلة|طفل|رجل|شاب|شابة|مريض|مريضة|ضحية|سيدة|حيوان|أسد|نمر'
def sense(text):
    def one(m):
        after = [bare(w) for w in WORD.findall(re.split('[.،؛:!؟]', text[m.end():])[0])[:5]]
        near = [re.sub('^(ال|لل)', '', w) for w in after]
        if not near or near[0] in FALLS:
            signs = False if near else None
        else:
            signs = True if near[0] in SIGNS or PAPER & set(near) else None
        return m[0] if signs is None else m[1] + ('وَقَّعَ' if signs else 'وَقَعَ') + ('ت' if m[2] else '')
    text = re.sub(f'(?<![ء-ي{MARK}])([وف]?)وقع(ت?)(?![ء-ي{MARK}])', one, text)
    # Drugs are مُخَدِّرة, what makes numb; a person who was given them is مُخَدَّرة.
    text = re.sub(f'(?<![ء-ي{MARK}])((?:ال)?(?:{NUMBED})(?:ها|ه)?\\s+(?:ال)?)مخدر(ة|ا|ين)?(?![ء-ي{MARK}])', lambda m: m[1] + 'مُخَدَّر' + {'ة': 'َة', 'ا': 'ًا', 'ين': 'ِين'}.get(m[2], ''), text)
    def swap(pattern, put):
        nonlocal text
        text = re.sub(f'(?<![ء-ي{MARK}])([وف]?){pattern}(?![ء-ي{MARK}])', put, text)
    # The owner's words of 30 December 2026 whose reading hangs on the words around them.
    swap('منفذ(ي|و)?(?=\\s+(?:ال)?(?:هجوم|عملية|عمليات|جريمة|جرائم|اعتداء|تفجير|اغتيال|قتل|إطلاق)(?![ء-ي]))', lambda m: m[1] + 'مُنَفِّذ' + (m[2] or ''))
    swap('المنفذة(?=\\s+لل)', lambda m: m[1] + 'المُنَفِّذة')
    swap('((?:غير|حكم|قرار)\\s+)منفذ', lambda m: m[1] + m[2] + 'مُنَفَّذ')
    swap('((?:الجهة|جهة|الجهات|الشركة|شركة|الشركات|القوة|القوات)\\s+(?:ال)?)منفذة', lambda m: m[1] + m[2] + 'مُنَفِّذة')
    swap('([يت])وقع(?=(?:\\s+[ء-ي]+){0,2}\\s+(?:ال)?(?:' + '|'.join(sorted(PAPER | {'قانون', 'قانونا', 'قانوناً', 'قرارا', 'قراراً', 'أمر', 'أمرا'})) + ')(?![ء-ي]))', lambda m: m[1] + m[2] + 'ُوَقِّع')
    swap('سترحل(?=\\s+(?:السلطات|سلطات|الحكومة|حكومة|الوزارة|وزارة|الداخلية|دائرة|مديرية|تركيا|إيران|واشنطن|ألمانيا))', lambda m: m[1] + 'سَتُرَحِّل')
    swap('قدمت(?=\\s+(?:من|إلى)(?![ء-ي]))', lambda m: m[1] + 'قَدِمَت')
    swap('((?:من|عن|إلى|بحسب|حسب|وفق|لدى)\\s+)مصدر أمني', lambda m: m[1] + m[2] + 'مَصدَرٍ أَمنِيٍّ')
    # حصيلةٌ مُؤَكَّدة is confirmed; مُؤَكِّدةً أنّ is somebody confirming.
    swap('((?:غير|حصيلة|حصيلة نهائية|معلومات|أنباء|إصابة|إصابات|حالة|حالات|تقارير|أدلة|مصادر|بصورة|بصفة)\\s+)مؤكد(ة|ا)?(?!\\s+أن)', lambda m: m[1] + m[2] + 'مُؤَكَّد' + {'ة': 'َة'}.get(m[3], m[3] or ''))
    swap('س\u064f?مع(ت?)(?=\\s+(?:دوي|صوت|أصوات|انفجار|إطلاق|صفارات|صافرات))', lambda m: m[1] + 'سُمِع' + ('َت' if m[2] else 'َ'))
    swap('سُمع(ت?)', lambda m: m[1] + 'سُمِع' + ('َت' if m[2] else 'َ'))
    swap('((?:سُمِعَ|سُمِعَت)\\s+)دوي', lambda m: m[1] + m[2] + 'دَوِيُّ')
    swap('إن(?=\\s+(?:دوي|قصف))', lambda m: (m[1] and m[1] + FATHA) + 'إِنَّ')
    swap('((?:حمل|يحمل|تحمل|حملت|حاملا|حاملاً)\\s+)رقم', lambda m: m[1] + m[2] + 'رَقْمَ')
    swap('((?:الذي|التي)\\s+)حمل', lambda m: m[1] + m[2] + 'حَمَلَ')
    swap('((?:تصدر|يصدر|أصدر|أصدرت|صدور)\\s+["“«]?)البيان رقم', lambda m: m[1] + m[2] + ('البَيانِ رَقْمِ' if m[2].startswith('صدور') else 'البَيانَ رَقْمَ'))
    swap('([يت])عبر(?=\\s+(?:ال)?(?:أجواء|حدود|مضيق|جسر|نهر|قناة|بحر|طريق|شارع|سماء))', lambda m: m[1] + m[2] + 'َعْبُرُ')
    swap('([يت])وجّ?ه(?=\\s+(?:رسالة|رسائل|دعوة|كلمة|ضربة|ضربات|تحذير|تحذيرا|القادة|اتهام|نداء|ب[ء-ي]))', lambda m: m[1] + m[2] + 'ُوَجِّهُ')
    swap('(تُوَجِّهُ\\s+|يُوَجِّهُ\\s+)رسالة', lambda m: m[1] + m[2] + 'رِسالَةً')
    city = '|'.join(CITIES)
    swap(f'((?:طالبت|أعلنت|أكدت|قالت|دعت|حذرت|اتهمت|رفضت|نفت|أدانت|استنكرت)\\s+)({city})', lambda m: m[1] + m[2] + CITIES[m[3]])
    swap(f'({city})(?=\\s+ت[ء-يُِّ])', lambda m: (m[1] and m[1] + FATHA) + CITIES[m[2]] if not re.search('(?:في|من|إلى|على|عن|بين|مع|سفارة|حكومة|العاصمة|محافظة|عمليات|مدينة|[،])\\s+$', text[:m.start()]) else m[0])
    swap('قصف (أميركي|أمريكي|إسرائيلي|إيراني|جوي|صاروخي|مدفعي)(?=\\s+(?:ي|على|في))', lambda m: (m[1] and m[1] + FATHA) + 'قَصفٌ ' + m[2] + '\u064c\u0651')
    swap('يطال(?=\\s+["“«]?(?:ال|جبل|مو|مق|مد|من|مح))', lambda m: m[1] + 'يَطالُ')
    swap('(يَطالُ\\s+["“«]?)جبل', lambda m: m[1] + m[2] + 'جَبَلَ')
    swap('((?:' + '|'.join(CITIES.values()) + ')\\s+)دول', lambda m: m[1] + m[2] + 'دُوَلَ')
    swap('((?:ذكر|أعلن|قال|أفاد|أكد|أوضح|بين)\\s+)الإعلام', lambda m: m[1] + m[2] + 'الإِعلامُ')
    text = re.sub('(رئيس الوزراء(?: العراقي)?، )القائد العام(?= للقوات)', r'\1القائِدُ العامُّ', text)
    swap('((?:عن|من|إلى|بحسب|وفق)\\s+)مصدر (دبلوماسي|حكومي|عسكري|سياسي|طبي|محلي|مطلع|رسمي)', lambda m: m[1] + m[2] + 'مَصدَرٍ ' + m[3] + ('ٍ' if m[3] == 'مطلع' else 'ٍّ'))
    swap('((?:أكد|أكدت|أعلن|أعلنت|أفاد|ذكر|ذكرت|كشفت|نفى|نفت)(?:\\s+["“«]?[ء-ي]+["”»]?){1,6}\\s+)تعرض(?=\\s+(?:مواقع|موقع|مقر|مبنى|عدة|مدن|مدينة|مناطق|منطقة|منشآت|منشأة|قاعدة|سفينة|ناقلة|مطار|قوات))', lambda m: m[1] + m[2] + 'تَعَرُّضَ')
    swap('(جنوب|شمال|شرق|غرب)ي(?=\\s+(?:البلاد|العاصمة|قضاء|مدينة|المدينة|محافظة|بغداد|إيران|العراق|سوريا|لبنان))', lambda m: m[1] + {'جنوب': 'جَنُوبِ', 'شمال': 'شَمالِ', 'شرق': 'شَرقِ', 'غرب': 'غَربِ'}[m[2]] + 'يَّ')
    swap('((?:جَنُوبِيَّ|شَمالِيَّ|شَرقِيَّ|غَربِيَّ)\\s+)قضاء', lambda m: m[1] + m[2] + 'قَضاءِ')
    def armed(m):  # Two gunmen, unless the words around speak of more.
        before = [bare(w) for w in WORD.findall(re.split('[.،؛:!؟]', text[:m.start()])[-1])[-2:]]
        after = [bare(w) for w in WORD.findall(re.split('[.،؛:!؟]', text[m.end():])[0])[:4]]
        many = set(before) & ARMED or any(re.fullmatch('[ء-ي]{2,}(?:وا|ون)', w) for w in after) or before and re.fullmatch('(?:ثلاث|أربع|خمس|ست|سبع|ثماني|تسع|عشر)ة?', before[-1])
        return m[1] + ('مُسَلَّحِين' if many and 'اثنين' not in after else 'مُسَلَّحَينِ')
    text = re.sub(f'(?<![ء-ي{MARK}])([وفبلك]?)مسلحين(?![ء-ي{MARK}])', armed, text)
    text = re.sub('(مُسَلَّحَينِ\\s+)مجهولين', r'\1مَجهُولَينِ', text)
    def told(m):  # كَشَفَ المصدر, but بعد كَشْف الجريمة: a noun stands after these words, or before these.
        before, after = WORD.findall(text[:m.start()])[-1:], WORD.findall(text[m.end():])[:1]
        noun = before and bare(before[0]) in REVEALS and not re.search('[.،؛:!؟]\\s*$', text[:m.start()]) or after and bare(after[0]) in ('حساب', 'حسابات', 'طبي', 'الدلالة', 'دلالة', 'بأسماء')
        return m[1] + ('كَشْف' if noun else 'كَشَفَ')
    return re.sub(f'(?<![ء-ي{MARK}])([وف]?)كشف(?![ء-ي{MARK}])', told, text)

# Names of places that take no kasra and no tanwin.
FIXED = set('طهران إيران بغداد بابل كربلاء ميسان لبنان إسرائيل دمشق بيروت عمان أنقرة إسطنبول واشنطن موسكو لندن باريس برلين مشهد أصفهان شيراز تبريز كرمانشاه أربيل كركوك سنجار بعقوبة سامراء واسط نينوى مصر تونس اليمن عدن صنعاء الكويت قطر أبوظبي دبي طوكيو بكين كابل إسلام حلب حمص إدلب درعا غزة كوردستان كردستان أذربيجان أرمينيا باكستان أفغانستان أوكرانيا نيويورك'.split()) - set('واسط اليمن الكويت إسلام'.split())

CITIES = {'طهران': 'طَهرانُ', 'بغداد': 'بَغدادُ', 'واشنطن': 'واشِنطُنُ', 'أنقرة': 'أَنقَرةُ', 'دمشق': 'دِمَشقُ', 'بيروت': 'بَيرُوتُ', 'أربيل': 'أَربِيلُ', 'لندن': 'لَندَنُ', 'باريس': 'بارِيسُ', 'الرياض': 'الرِّياضُ', 'الدوحة': 'الدَّوحةُ', 'إسرائيل': 'إِسرائِيلُ'}

# What opens a clause in ة and is an adverb all the same: خاصةً, ليلةَ أمس.
ADVERBS = set('خاصة نتيجة إضافة عادة فجأة بغية ليلة ساعة لحظة عشية رغبة مرة سنة صبيحة غداة كافة قرابة'.split())
OPENS = re.compile('[.:!؟]')  # A comma opens nothing: what follows it may go on with the case before it.
BOUND = set('دوي مصرع مقتل وفاة اعتقال إخماد اندلاع شبه'.split())  # Always the killing, the death, the half OF something: never with tanwin.
TANWIN = {'\u064b': '\u064e', '\u064c': '\u064f', '\u064d': '\u0650'}
STEMS = set('لجنة لجان بلدة بلدية بعثة بورصة بطولة بغداد بابل وزارة وزير وكالة وفاة ولاية وفد وثيقة فرقة فرق فصيلة كتلة كلية كوبا كتائب لقاء لبنان'.split())
def taught_end(w):
    said = known(w)
    return bool(said) and bool(set(said[-1][1]) & VOWELS)
def opening(words, gaps, out, ends, sure):
    """What opens a headline or a clause is its subject: ضربةٌ جويةٌ تستهدف, الإطاحةُ بمنتحل. The models like to give it the ending that it has inside a sentence.
    gaps: what stands before each word; ends: the last marks that the two models gave it."""
    for k, w in enumerate(words):
        last, follows = out[k][0][-1], k + 1 < len(words) and not PAUSE.search(gaps[k + 1])
        if follows and last and (words[k + 1] in NAMES['أماكن'] and w[-1] == 'ة' or words[k + 1] in ('أي', 'ذي')):  # جامعةُ كركوك, تداعياتِ أيِّ هجوم
            last = out[k][0][-1] = ''.join(TANWIN.get(c, c) for c in last)
        if w == 'واحد' and '\u064c' in last and follows and re.fullmatch('و(?:عشر|ثلاث|أربع|خمس|ست|سبع|ثمان|تسع)ين', words[k + 1]):
            last = out[k][0][-1] = '\u064b'  # واحداً وعشرين: the tens tell that it is no subject.
        if (w in BOUND or w[:1] == 'و' and w[1:] in BOUND) and follows and not re.match('[بل]', words[k + 1]) and words[k + 1] not in GENITIVE:
            last = out[k][0][-1] = ''.join(TANWIN.get(c, c) for c in last)
        if follows and w[-1] == 'ة' and not article(w) and '\u064d' in out[k + 1][0][-1] and words[k + 1].endswith('ية') and KASRA in last:
            last = out[k][0][-1] = last.replace(KASRA, '\u064d')  # لضربةٍ جويةٍ
        if k and not OPENS.search(gaps[k]) or w in GENITIVE or w in ADVERBS or len(w) < 3 or taught_end(w):
            continue
        place, the = w in NAMES['أماكن'], bool(re.match('ال', w) and article(w))
        own = w[0] not in 'بلكوف' or w in STEMS  # The first letter is the word's own, no and, in or to.
        fits = '\u064d' in last and own or KASRA in last and (the or own and len(w) > 3 and not re.search('[^ا]ت$|[يه]$|[اوي]ن$', w) and w != 'أمس') or \
            (FATHA in last or '\u064b' in last) and (place or w[-1] == 'ة' and own)
        if w[-1] == 'ة' and own and follows and not set(last) & VOWELS and re.match('ال', words[k + 1]):
            out[k][0][-1] = DAMMA  # وزارةُ الداخلية
        if not fits and own and follows and not set(last) & VOWELS and not (w in NAMES['أماكن'] or w in NAMES['أشخاص']) and w[-1] not in 'اىوي' or w == 'دوي' and follows and not set(last) & VOWELS:
            heard = {c for e in ends[k] for c in e if c in VOWELS}  # They differ, but one of them heard a subject: دويُّ انفجارات, أسعارُ النفط, هجومٌ جوي.
            if heard & {DAMMA, '\u064c'} and all(ends[k]) and (w in BOUND or sure[k]):
                if w in BOUND or re.match('ال', words[k + 1]) or '\u064c' not in heard:
                    out[k][0][-1] = last + DAMMA
                elif DAMMA not in heard:
                    out[k][0][-1] = last + '\u064c'
            continue
        if not fits:
            continue
        was = next(c for c in last if c in VOWELS)
        j = k
        while True:  # Its adjectives go with it: the same tanwin, or ال like it.
            out[j][0][-1] = out[j][0][-1].replace(was, '\u064c' if was in TANWIN else DAMMA)
            j += 1
            if j == len(words) or PAUSE.search(gaps[j]) or was not in out[j][0][-1] or not (was in TANWIN or the and re.match('ال', words[j]) and article(words[j])):
                break
    for k in range(1, len(words)):  # انقطاعٌ شبهُ كاملٍ: the word before شبه has the tanwin, and both the same vowel.
        if words[k] != 'شبه':
            continue
        if k + 1 < len(words) and not article(words[k + 1]):
            out[k + 1][0][-1] = ''.join('\u064d' if c in TANWIN else c for c in out[k + 1][0][-1])
        if words[k - 1][-1] == 'ا' and '\u064b' in ''.join(out[k - 1][0][-2:]):
            out[k][0][-1] = FATHA  # انقطاعاً شبهَ تامٍّ
        one = [c for c in out[k - 1][0][-1] if c in VOWELS]
        if one and not PAUSE.search(gaps[k]) and not article(words[k - 1]) and words[k - 1] not in GENITIVE and words[k - 1][-1] not in 'هاىي':
            single = TANWIN.get(one[0], one[0])
            out[k - 1][0][-1] = out[k - 1][0][-1].replace(one[0], next(t for t, c in TANWIN.items() if c == single))
            out[k][0][-1] = single

VOWELS, PAUSE = set('\u064b\u064c\u064d\u064e\u064f\u0650'), re.compile('[.،,؛;:!؟?…]')
def linked(word, one, two, before, after):
    """The vowel of a ة that the announcer does not rest on. It is never left without one: مُدِيرِيَّةُ مُكافَحَةِ الْمُخَدِّراتِ.
    What a model heard comes first, then the word before it; tanwin only where neither this word nor the next is bound by ال."""
    ends = [''.join(c for c in letters(x)[-1][1] if c in VOWELS) if bare(x) == word and letters(x) else '' for x in (one, two)]
    plain = {'\u064b': FATHA, '\u064c': DAMMA, '\u064d': KASRA}
    heard = [e for e in ends if e]
    after_noun = before.endswith('ة') and not article(before) and not article(word)
    if before in GENITIVE or after_noun and any(plain.get(e, e) == KASRA for e in heard) or after_noun and not heard:
        heard = [e for e in heard if plain.get(e, e) == KASRA] or [KASRA]
    got = heard[0] if heard else DAMMA if not before or before.endswith('ت') and not before.endswith('ات') else KASRA  # أعلنت مديريةُ, but مدير مكافحةِ
    if word in NAMES['أماكن'] and not article(word) and plain.get(got, got) == KASRA:
        return FATHA  # في بعقوبةَ
    if after.endswith('ية') and not article(after) and not article(word) and word not in BOUND and after not in NAMES['أماكن']:
        return {c: t for t, c in TANWIN.items()}.get(got, got)  # لضربةٍ جويةٍ
    return plain.get(got, got) if word in BOUND or article(word) or article(after) and re.match('ال', after) or word in NAMES['أماكن'] else got

def vowels(text, first, second, doubts=None):
    """The text with its vowel marks. What the text itself has stays, then pronunciation.txt decides, then what both models say, then the rules of reading.
    What nobody can tell is left bare and put in doubts as (word, first model, second model). What ends a sentence is read without its ending."""
    text = sense(text)
    for plain, (said, _) in PHRASES.items():
        text = re.sub(rf'(?<![ء-ي{MARK}]){plain}(?![ء-ي{MARK}])', said, text)
    a, b = WORD.findall(first.replace('ٱ', 'ا')), WORD.findall(second.replace('ٱ', 'ا'))
    found = list(WORD.finditer(text))
    if len(a) != len(found) or len(a) != len(b):
        a = b = [''] * len(found)
    out = []
    for k, m in enumerate(found):
        mine, x, y, w = letters(m[0]), letters(a[k]), letters(b[k]), bare(m[0])
        taught = known(w)
        if taught and all(not d or d == SHADDA and d in t or d == '\u064b' and i > len(w) - 3 and '\u064b' in taught[-1][1] + taught[-2][1] for i, ((_, d), (_, t)) in enumerate(zip(mine, taught))):  # المسيّرة: a doubling in the text must not keep the dictionary away.
            mine = [(c, '') for c, _ in mine]
        same = [[c for c, _ in q] == [c for c, _ in mine] for q in (x, y)]
        x, y = (q if ok else [(c, '') for c, _ in mine] for q, ok in zip((x, y), same))
        # A mark of the text that goes against the models means another word than they read, as قُتل and قَتَلَ: then theirs are worth nothing.
        if any(g.strip(SHADDA) and x[i][1] and set(g) - set(x[i][1]) and set(g) - set(y[i][1]) for i, (_, g) in enumerate(mine)):
            x = y = [(c, '') for c, _ in mine]
            same = [False, False]
        marks, unsure = [], []
        for i, (c, given) in enumerate(mine):
            one, two = x[i][1], y[i][1]
            if given:
                # The text has only a doubling: the vowel on it still comes from the models.
                got = ''.join(sorted(given + one.replace(SHADDA, ''))) if given == SHADDA and one.replace(SHADDA, '') == two.replace(SHADDA, '') else given
            elif one.replace(SUKUN, '') == two.replace(SUKUN, ''):
                got = one if SUKUN in one else two
                if not all(same):
                    unsure.append(i)
            else:
                got = settle(i, w, one, two, found[k - 1][0] if k and not re.search('[.!؟:]', text[found[k - 1].end():m.start()]) else '')
                if got is None:
                    unsure.append(i)
                    got = SHADDA if SHADDA in one and SHADDA in two and not (c in 'يو' and i == len(w) - 1) else ''  # They differ only in the vowel: the doubling is sure.
            marks.append(got)
        said = known(w)
        if said and not any(d for _, d in mine):
            for i in range(front_of(w), len(w)):
                if i == len(w) - 1 and said[i][1] == SHADDA:  # يَفُكّ: the doubling is sure, the vowel on it comes from the sentence.
                    marks[i] = ''.join(sorted(SHADDA + marks[i].replace(SHADDA, '').replace(SUKUN, '')))
                elif said[i][1] or i < len(w) - 1:  # Its ending depends on the sentence, unless the entry has one.
                    marks[i] = said[i][1] or SUKUN
                    unsure = [q for q in unsure if q != i]
        at = article(w)
        if at:
            if w[at] != 'ا':
                marks[at - 1] = ''
            if w[at] in SUN and not marks[at] and x[at][1].replace(SHADDA, '') == y[at][1].replace(SHADDA, ''):
                marks[at] = x[at][1].replace(SHADDA, '')
                unsure = [q for q in unsure if q != at]
            if w[at] in SUN and (SHADDA in x[at][1] or SHADDA in y[at][1] or not all(same)) and SHADDA not in marks[at] and not (SUKUN in x[at - 1][1] and SUKUN in y[at - 1][1]):
                marks[at] = ''.join(sorted(marks[at].replace(SUKUN, '') + SHADDA))
        if TWICE.match(w) and not any(d for _, d in mine):
            n = w.index('لل')
            marks[n], marks[n + 1] = KASRA, ''.join(sorted(SHADDA + (marks[n + 1].replace(SHADDA, '').replace(SUKUN, '') or {'غ': DAMMA, 'ق': KASRA, 'و': KASRA, 'ح': FATHA, 'ي': FATHA, 'ا': FATHA}.get(w[n + 2], FATHA))))
            unsure = [q for q in unsure if q not in (n, n + 1)]
        if w in WHOLE and not any(d for _, d in mine):
            marks, unsure = [d for _, d in letters(WHOLE[w])], []
        if w[0] == 'ا' and k and not mine[0][1]:
            marks[0] = ''  # The first ا of a word is not heard inside a sentence.
            unsure = [q for q in unsure if q]
        out.append((marks, unsure))
    plain = [bare(m[0]) for m in found]
    person = people(plain)
    opening(plain, [text[found[k - 1].end() if k else 0:m.start()] for k, m in enumerate(found)], out,
        [[letters(q[k])[-1][1] if bare(q[k]) == w and letters(q[k]) else '' for q in (a, b)] for k, w in enumerate(plain)],
        [[d.replace(SUKUN, '') for _, d in letters(a[k])[:-1]] == [d.replace(SUKUN, '') for _, d in letters(b[k])[:-1]] for k in range(len(plain))])
    for k, m in enumerate(found):
        marks, unsure = out[k]
        w, after = bare(m[0]), text[m.end():]
        # The next Arabic word, or nothing when only figures, Latin letters or signs follow, as in «قالت الوزارة @».
        nxt = bare(found[k + 1][0]) if k + 1 < len(found) else ''
        ends = not after.strip() or re.match('[\\s"”»)]*(?:[.،,؛;:!؟?…(\\n]|[-–—]\\s)', after)
        if ends:
            marks[-1] = SHADDA if SHADDA in marks[-1] else ''
            if w == 'أحمد' and k and bare(found[k - 1][0]) in ('العود', 'والعود'):
                marks[-1] = DAMMA  # The saying keeps its ending: والعودُ أحمدُ.
            if w[-1] == 'ا' and len(w) > 1:
                marks[-2] = marks[-2].replace('\u064b', FATHA)
            unsure = [q for q in unsure if q != len(w) - 1]
        elif person[k] and not set(letters(m[0])[-1][1]) & VOWELS and not (k + 1 < len(found) and found[k + 1][0][0] == 'ا'):
            # The announcer rests on a name and gives it no tanwin: مظلومْ عبدي.
            marks[-1] = (SHADDA if SHADDA in marks[-1] else '') + ('' if w[-1] in 'اىويةء' else SUKUN)
            unsure = [q for q in unsure if q != len(w) - 1]
        elif k + 1 < len(found) and found[k + 1][0][0] == 'ا' and not re.search('[اىوي]$', w):
            # Two letters without a vowel can't meet: من المدينة is mina l-madina.
            if w in ('من', 'ومن') and marks[0 if w == 'من' else 1] in (KASRA, ''):
                marks[-1] = FATHA if article(bare(found[k + 1][0])) else KASRA
            elif re.search('(هم|كم|تم)$', w) and marks[-1] in ('', SUKUN) and len(w) > 2:
                marks[-1] = DAMMA
            elif marks[-1] == SUKUN or not marks[-1] and {letters(q[k])[-1][1] if letters(q[k]) else '' for q in (a, b)} == {SUKUN, KASRA}:
                marks[-1] = KASRA
            unsure = [q for q in unsure if q != len(w) - 1 or not marks[-1]]
        if person[k] or w in NAMES['أماكن'] or w[1:] in NAMES['أماكن']:  # No name takes a tanwin.
            single = {'\u064b': FATHA, '\u064c': DAMMA, '\u064d': KASRA}
            marks[-1] = ''.join(single[c] if person[k] and c in single else c for c in marks[-1] if person[k] or c not in single)
        if w[-1] == 'ة' and not ends and not person[k] and not set(marks[-1]) & VOWELS:
            marks[-1] = linked(w, a[k], b[k], '' if not k or PAUSE.search(text[found[k - 1].end():m.start()]) else bare(found[k - 1][0]), nxt)
        if re.sub('^[وف]?[بلك]?', '', w) in FIXED or w in FIXED:
            marks[-1] = marks[-1].replace(KASRA, FATHA)  # في طهرانَ: these names take no kasra.
        if article(w):
            marks[-1] = marks[-1].translate({0x64b: FATHA, 0x64c: DAMMA, 0x64d: KASRA})  # No tanwin after ال.
        if not ends and nxt == 'فيديو':  # مقطعُ فيديو: what the video belongs to has no tanwin.
            marks[-1] = marks[-1].translate({0x64b: FATHA, 0x64c: DAMMA, 0x64d: KASRA})
        out[k] = marks, unsure
        if doubts is not None and unsure:
            doubts.append((w, a[k], b[k]))
    parts, at = [], 0
    for (marks, _), m in zip(out, found):
        w = bare(m[0])
        parts += [text[at:m.start()], spell(zip(w, whole(w, marks)))]
        at = m.end()
    return ''.join(parts) + text[at:]

def loans(file=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'foreign.txt')):
    said = [w for line in open(file, encoding='utf-8') if not line.startswith('#') for w in line.split()]
    return {w.replace('گ', c): w for w in said for c in 'غج'}

LOANS = loans()

def foreign(text):
    """The last step before the voice: foreign names have the hard G that the owner chose by ear, البنتاگون. The marks stay as they are."""
    def one(m):
        word = bare(m[0])
        for front in sorted(FRONTS + ARTICLES, key=len, reverse=True):
            said = LOANS.get(word[len(front):]) if word.startswith(front) else None
            if said:
                hard, n, out = front + said, -1, ''
                for c in m[0]:
                    n += not MARKS.match(c)
                    out += 'گ' if c in 'غج' and hard[n] == 'گ' else c
                return out
        return m[0]
    return WORD.sub(one, text)

def doubled(m):
    """مُؤَكِّد as مُؤَكْكِد: a doubling that the voice cannot miss."""
    at = m.start(1) - 1 - m.start()
    return m[0][:at + 1] + '\u0652' + m[0][at] + m[1].replace('\u0651', '') + m[0][at + 1 + len(m[1]):]

def spoken(text):
    """What the voice gets in place of the right spelling, where the owner heard on 29 December 2026 that it reads the right one wrong:
    the ظ of مظلوم came out as a ز, and the doubling of رَجَّحَ was lost. The listener still compares with the right spelling."""
    text = re.sub(f'(م[{MARK}]*)ظ([{MARK}]*ل[{MARK}]*وم)', r'\1ض\2', text)
    text = re.sub(f'(عَراقَ|عَرَاقَ)ج(?=[{MARK}]*ي)', r'\1چ', text)  # عراقچي has the ch of his own language.
    text = re.sub('ج\u064eد(?:\u0651\u064e|\u064e\u0651)(?=د)', 'ج\u064eد\u0652د\u064e', text)  # The doubling of جَدَّدَت is written out, as in رَجَّحَ.
    text = re.sub(f'(ع[{MARK}]*و[{MARK}]*د[{MARK}]*\\s+أ[{MARK}]*ح[{MARK}]*م[{MARK}]*د)[{MARK}]*(?![ء-ي{MARK}])', '\\1\u064fو', text)  # والعود أحمدو: the owner wants the last vowel heard in full.
    text = re.sub(f'ف(?=[{MARK}]*ي[{MARK}]*د[{MARK}]*ي[{MARK}]*و)', 'ڤ', text)  # Video has a V, as the owner asked on 30 December 2026.
    text = re.sub('نِي\u0652?وز\u0652?', 'نِي\u0652وز\u0652', text)  # News, as he spelled it out.
    # Heard wrong on 30 December 2026, though the marks were right: the ظ of مُحافِظ came out as a ز, and these lost their doubling.
    text = re.sub(f'(م[{MARK}]*ح[{MARK}]*ا[{MARK}]*ف[{MARK}]*)ظ', r'\1ض', text)
    for word in ('الَّتِي', 'نَوَّه', 'مُخَدِّر', 'مُؤَكِّد'):
        text = re.sub(''.join(c + (f'(?=[{MARK}]*\u0651)([{MARK}]*)' if '\u0651' in d else f'[{MARK}]*') for c, d in letters(word)), doubled, text)
    return re.sub('(ر\u064e)ج(?:\u0651\u064e|\u064e\u0651)(?=ح)', '\\1ج\u0652ج\u064e', text)

def front_of(word):
    """How many letters stand before the word that pronunciation.txt knows."""
    at = article(word)
    if at and (word[at:] in KNOWN or 'ال' + word[at:] in KNOWN):
        return at
    return 0 if word in KNOWN else max((len(f) for f in FRONTS if f and word.startswith(f) and word[len(f):] in KNOWN), default=0)
