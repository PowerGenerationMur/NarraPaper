"""Teaches the announcer a word, once and for good. Usage: teach.py "الكلمة بحركاتها" "المثال", or teach.py check
The word goes into pronunciation.txt, and test-arabic.py then holds every change of the program against it."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arabic
FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pronunciation.txt')

def problem(said, example):
    """What is wrong with an entry, in the owner's words, or None."""
    if ' ' in said:
        return next((x for x in (problem(q, q) for q in said.split()) if x), None) or (None if arabic.bare(said) in arabic.bare(example) else 'المثال ما بيه العبارة')
    w, plain = arabic.letters(said), arabic.bare(said)
    if not said or arabic.spell(w) != arabic.spell(arabic.letters(re.sub(f'[^ء-ي{arabic.MARK}]', '', said))) or len(''.join(c + d for c, d in w)) != len(said):
        return 'اكتب كلمة وحدة عربية بحركاتها، بلا رموز أو مسافات'
    if not any(d for _, d in w):
        return 'الكلمة بلا حركات'
    if plain not in [arabic.bare(x) for x in arabic.WORD.findall(example)] and not any(x.endswith(plain) for x in map(arabic.bare, arabic.WORD.findall(example))):
        return 'المثال ما بيه الكلمة'
    at = 2 if plain.startswith('ال') else 0
    quiet = [i for i, (c, d) in enumerate(w) if i >= at and i < len(w) - 1 and not d and c not in 'اىآ' and w[i + 1][0] not in 'اىة' and not (c in 'وي' and i and w[i - 1][1])]
    for i in quiet:
        if i == at:
            return f'أول حرف ({w[i][0]}) يحتاج حركة'
        if i - 1 in quiet:
            return f'حرفين ورا بعض بلا حركة ({w[i - 1][0]}{w[i][0]}): واحد منهم يحتاج حركة'
    return None

def reads(said, example):
    """Whether the announcer gets the word as it was taught."""
    got = arabic.vowels(arabic.bare(example), '', '')
    end = -1 if not arabic.letters(said)[-1][1] else None
    want = arabic.letters(said)[2 if arabic.bare(said).startswith('ال') else 0:]
    for x in arabic.WORD.findall(got):
        tail = arabic.letters(x)[-len(want):]
        if [c for c, _ in tail] == [c for c, _ in want] and all(set(d.replace(arabic.SUKUN, '')) <= set(e) for (_, d), (_, e) in list(zip(want, tail))[:end]):
            return True
    return False

def check():
    bad = 0
    for plain, (said, example) in [*arabic.KNOWN.items(), *arabic.PHRASES.items()]:
        wrong = problem(said, example) or (None if ' ' in said and arabic.spell(arabic.letters(said.split()[0])) in arabic.vowels(example, '', '') or ' ' not in said and reads(said, example) else 'المذيع ما ياخذها مثل ما مكتوبة')
        if wrong:
            bad += 1
            print('FAIL', said, '|', example, ':', wrong)
    return bad

if __name__ == '__main__':
    if sys.argv[1:] == ['check']:
        sys.exit(check() > 0)
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    said, example = (x.strip() for x in sys.argv[1:])
    if wrong := problem(said, example):
        sys.exit(wrong)
    lines, plain = open(FILE, encoding='utf-8').read().rstrip('\n').split('\n'), arabic.bare(said)
    kept = [x for x in lines if x.startswith('#') or arabic.bare(x.partition('|')[0].strip()) != plain]
    open(FILE, 'w', encoding='utf-8').write('\n'.join(kept + [f'{said} | {example}']) + '\n')
    arabic.KNOWN.clear(); arabic.PHRASES.clear()
    for k, v in arabic.dictionary().items():
        (arabic.PHRASES if ' ' in k else arabic.KNOWN)[k] = v
    if check():
        open(FILE, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
        sys.exit('ما انضافت')
    print(('تبدلت' if len(kept) < len(lines) else 'انضافت') + ':', said)
