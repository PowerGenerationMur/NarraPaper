"""Writes out the abbreviations of abbreviations.txt as an announcer says them, in the form that the number before them asks for: خمسة كيلوغرامات, عشرين كيلوغراماً."""
import os, re

FIXED = 'واط ميغاواط كيلوواط غيغاواط غيغابايت ميغابايت تيرابايت كيلوفولت يورو في الساعة ساعة الثانية يوميا إسترليني'.split()
BIG = 'ألف|ألفاً|ألفا|آلاف|مليون|ملايين|مليار|مليارات|تريليون'
BEFORE_YEAR = 'عام|سنة|العام|لعام|بعام|الثاني|الأول|شباط|آذار|نيسان|أيار|حزيران|تموز|آب|أيلول|يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر'

def lists(file=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'abbreviations.txt')):
    out, part = {'عدد': {}, 'لقب': {}, 'دائما': {}}, None
    for line in open(file, encoding='utf-8'):
        line = line.split('#')[0].strip()
        if line.startswith('['):
            part = line.strip('[]')
        elif line:
            short, *said = [x.strip() for x in line.split('|')]
            for s in short.split():
                out[part][s] = said
    return out

LISTS = lists()

def one_of(words):
    return '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True))

def counted(number, big, forms):
    """The unit behind this number, and the number itself unless the unit says it."""
    one, two, many = forms
    if big or not re.fullmatch(r'\d+', number):
        return f'{number}{big} {one}'
    n = int(number)
    if n == 1:
        first, _, rest = one.partition(' ')
        return f"{first} {'واحدة' if first.endswith('ة') else 'واحد'}{' ' + rest if rest else ''}" if first not in FIXED else f'1 {one}'
    if n == 2 and two != one:
        return re.sub(r'ان\b', 'ين', two)
    if 3 <= n % 100 <= 10:
        return f'{number} {many}'
    if n % 100 > 10:
        return number + ' ' + ' '.join(w if w in FIXED or w.endswith('ة') else w + 'اً' for w in one.split())
    return f'{number} {one}'

def expand(text, unknown=None):
    edge, end = r'(?<![ء-يA-Za-z.])', r'(?![ء-يA-Za-z²³٢٣\d])'
    text = re.sub(rf'(الساعة\s+\d{{1,2}}(?::\d{{2}})?|\d{{1,2}}:\d{{2}})\s*([صم])\.?{end}', lambda m: m[1] + (' صباحا' if m[2] == 'ص' else ' مساء'), text)
    text = re.sub(rf'\b(\d{{3,4}})\s*(?:هـ|ه){end}\.?', r'\1 هجرية', text)
    text = re.sub(rf'((?:{BEFORE_YEAR})\s+\d{{3,4}})\s*م{end}\.?', r'\1 ميلادية', text)
    # A dot that ends the sentence stays; the dots inside an abbreviation go with it.
    text = re.sub(rf'{edge}({one_of(LISTS["دائما"])})\.?{end}', lambda m: LISTS['دائما'][m[1]][0] + ('.' if m[0].endswith('.') and not text[m.end():].strip() else ''), text)
    units = LISTS['عدد']
    text = re.sub(rf'(?<![\d.])(\d+(?:\.\d+)?)((?:\s+(?:{BIG}))?)\s*({one_of(units)}){end}', lambda m: counted(m[1], m[2], units[m[3]]), text)
    text = re.sub(rf'{edge}({one_of(LISTS["لقب"])})(?:\.\s*|\s*/\s*)(?=[ء-ي]{{2}})', lambda m: LISTS['لقب'][m[1]][0] + ' ', text)
    if unknown is not None:
        unknown += re.findall(r'(?<![ء-ي.])(?:[ء-ي]\.){1,3}[ء-ي]?(?![ء-ي])|(?<=\d)\s?(?:[ء-ي]{1,2}|[A-Za-z]{1,4})(?![ء-يA-Za-z])', text)
    return text
