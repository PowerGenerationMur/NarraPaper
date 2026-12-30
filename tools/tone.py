"""How the Arabic announcer reads a story, from its words: at ease in sport, calm and serious in worrying news, as he is in everything else.
The owner chose these by ear on 30 December 2026, and turned down a laugh, an ahem and a cough: they are not to come back."""
import hashlib, re

SPORT, WORRY = '(relaxed, cheerful, slightly slower) ', '(serious, calm, lower voice) '
HUM = '[Uhm] '
HUMS = 3  # One in so many of the worrying stories without victims has a short hum before its first line.

def words(s):
    return re.compile(r'(?<![ء-ي])[وف]?(?:[بك]?ال|لل|[بلك])?(?:' + s.replace('*', '[ء-ي]*') + r')(?![ء-ي])')

VICTIMS = words('قتل|قتلى|قتيل*|قتلت|قتلوا|مقتل*|يقتل*|تقتل*|مصرع*|وفاة|وفيات|توفي*|يتوفى|موت*|مات|ماتت|شهيد*|شهداء|استشهاد*|استشهد*|ضحية|ضحايا|جثة|جثث|جثمان|جنازة|تشييع|رحيل|اغتيال*|اغتصاب*|انتحار*|انتحر*|إعدام*|اعدام*|مجزرة|مذبحة|إبادة|جريح*|جرحى|إصابة|إصابات|اصابات|مصاب*|غرق*|طعن*|سرطان|عزاء|حداد')
WORRYING = words('حرب|هجوم|هجمات|قصف*|غارة|غارات|انفجار*|تفجير*|حريق|حرائق|زلزال|هزة أرضية|فيضان*|سيول|إعصار|كارثة|كارثي*|وباء|كوليرا|مجاعة|جفاف|تلوث|تسمم|أزمة|أزمات|تحذير*|يحذر*|تحذر*|حذر|حذرت|مخاوف|قلق|مقلق*|توتر*|تصعيد|تهديد*|يهدد*|تهدد*|خطر|مخاطر|مفقود*|فقدان|اختفاء|انهيار|اختطاف|خطف|إرهابي*|نزوح')
SURE = words('مباراة|مباريات|كرة القدم|كرة السلة|كأس العالم|كأس آسيا|كأس الخليج|كأس أفريقيا|كأس العرب|لاعب|لاعبا|لاعبة|لاعبي|لاعبين|لاعبون|فيفا|أولمبياد|أولمبي*|ريال مدريد|برشلونة|دوري أبطال*|دوري نجوم|دوري المحترفين')
MAYBE = words('دوري|منتخب|مدرب|بطولة|كأس|رياضي|رياضية|رياضيين|ملعب|نادي|هدف|أهداف|فريق|نهائي|تأهل|يتأهل|فوز|يفوز|فاز')

def plain(s):
    return re.sub('[\u0640\u064b-\u0652]', '', s)

def tone(lines):
    head, first, text = plain(lines[0]), plain(' '.join(lines[:2])), plain(' '.join(lines))
    if VICTIMS.search(head) or WORRYING.search(head):
        # "The team is worried about its goalkeeper" is still sport.
        return SPORT if SURE.search(head) and not VICTIMS.search(text) else WORRY
    if VICTIMS.search(text):
        return ''
    return SPORT if SURE.search(first) or len(set(re.sub('^[وفبكل]?(?:ال)?', '', w) for w in MAYBE.findall(first))) > 2 else ''

def tones(stories):
    """{line: (how it is read, what comes before its first word)}"""
    out = {}
    for s in stories:
        lines = s['lines']
        how = tone(lines)
        hum = how == WORRY and len(lines) > 1 and not VICTIMS.search(plain(' '.join(lines))) and int(hashlib.sha256(lines[0].encode()).hexdigest(), 16) % HUMS == 0
        for i, l in enumerate(lines):
            out.setdefault(l, (how, HUM if hum and i == 1 else ''))
    return out
