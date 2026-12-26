"""Figures in Arabic news as an announcer says them: the number agrees with what it counts (ثلاث محافظات, ثلاثة أشخاص),
takes the right case (بعد عشرين عاماً), and becomes "the thirteenth" or "four o'clock" where that is meant."""
import re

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
MALE = set('''ملفات مطارات قطاعات حسابات مليارات تريليونات دولارات يوروات كيلومترات كيلوغرامات مترات لترات بلاغات صراعات نزاعات خطابات قرارات خلافات نداءات لقاءات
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
# Words of the news that the models misread, without their endings.
KNOWN = {re.sub(f'[{MARK}]', '', w): w for w in """نِفط نِفطي نِفطية كُردستان كُوردستان كُردي كُردية كُوردي كُوردية كَرّادة مُلتزِم مُلتزِمة رُصافة كَرخ أَنبار نَينوى نِينَوى دُهوك أَربيل سُليمانية كَركوك
مَيسان ذِي قار ناصِرية سَماوة مُثنّى دِيوانية حِلّة كَربلاء نَجَف كُوت واسِط دِيالى بَعقوبة فَلّوجة رَمادي مَوصِل سِنجار تَلعفر زاخو بَيشمركة حَشد حُوثي حُوثيون حُوثيين هُرمُز قُدس ضِفّة غَزّة رَفَح
دُولار دُولارات أَمِيركي أَمِيركية أَمريكي أَمريكية تِرامب بِرميل مُسيَّرة مُسيَّرات مِليشيا دِرهَم شَفَق صَدر سُوداني زَيدي بارزاني طالَباني مالِكي حَلبوسي خَزعلي تُركمان تُركمانية إِيزيدي إِيزيدية""".split()}

def letters(word):
    return [(m[1], ''.join(sorted(m[2].replace('\u0652', '')))) for m in re.finditer(f'([ء-ي])([{MARK}]*)', word)]

def spell(word):
    return ''.join(c + ''.join(sorted(d, key=lambda q: q != '\u0651')) for c, d in word)

def known(word):
    """The marks inside a word from the list above, also behind و, ب, ل or ال."""
    for front in ('', 'ال', 'لل', 'بال', 'وال', 'فال', 'كال', 'و', 'ب', 'ل', 'وب', 'ول'):
        if word.startswith(front) and word[len(front):] in KNOWN:
            inside = letters(KNOWN[word[len(front):]])
            sun = front.endswith('ل') and front != 'ل' and front != 'ول' and inside[0][0] in 'تثدذرزسشصضطظلن'
            if sun:
                inside[0] = (inside[0][0], ''.join(sorted(inside[0][1] + '\u0651')))
            return [(c, '') for c in front] + inside
    return None

def vowels(text, first, second, sparse=False):
    """The text with the vowel marks that two models agree on; where they differ the voice reads as it thinks best. What ends a sentence is read without its ending."""
    a, b = WORD.findall(first), WORD.findall(second)
    if len(a) != len(WORD.findall(text)) or len(a) != len(b):
        return text
    i = -1
    def one(m):
        nonlocal i
        i += 1
        x, y, mine = letters(a[i]), letters(b[i]), letters(m[0])
        if [c for c, _ in x] != [c for c, _ in mine] or [c for c, _ in y] != [c for c, _ in mine] or any(d for _, d in mine):
            return m[0]
        out, k = [(c, d if d == e else '') for (c, d), (_, e) in zip(x, y)], known(m[0])
        if k:
            out = [(c, d) for c, d in k[:-1]] + [(out[-1][0], out[-1][1])]
        if sparse:  # Not the short a: a reader guesses that first anyway.
            out = [(c, d if n == len(out) - 1 or '\u0651' in d or '\u064f' in d or k else '') for n, (c, d) in enumerate(out)]
        return spell(out)
    return re.sub('[\u064c-\u0650\u0652]+(?=\\s*(?:[.،؛:!؟]|$))', '', WORD.sub(one, text))
