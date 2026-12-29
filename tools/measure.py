"""How well the announcer's text is vowelled, on the 50 fixed sentences of readings.txt. Usage: measure.py [json with both models' readings, one pair a sentence]
Without a file it asks the two CATT models that voice.py uses."""
import importlib.util, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arabic

def gold():
    for line in open(os.path.join(HERE, 'readings.txt'), encoding='utf-8'):
        if line.strip() and line[0] != '#':
            kind, _, said = line.partition('|')
            yield kind.strip(), said.strip()

def expected(word):
    """[(letter, mark it needs, or None where nothing is to be judged)]"""
    w, out = arabic.letters(word), []
    at = arabic.article(arabic.bare(word))
    for i, (c, d) in enumerate(w):
        d = d.replace(arabic.SUKUN, '')
        after = w[i + 1] if i + 1 < len(w) else ('', '')
        if c in 'اىآ' and not d.strip('\u064b') or i < at and c in 'ال' or i == 0 and c == 'ا':
            out.append((c, None))
        elif d.strip(arabic.SHADDA):
            out.append((c, d))
        elif after[0] and after[0] in 'اىة':
            out.append((c, ''.join(sorted(d + arabic.FATHA))))
        elif after[0] in ('و', 'ي') and not after[1]:
            out.append((c, ''.join(sorted(d + (arabic.DAMMA if after[0] == 'و' else arabic.KASRA)))))
        elif c in 'وي' and not d and i and not w[i - 1][1].replace(arabic.SHADDA, ''):
            out.append((c, None))
        else:
            out.append((c, d))
    return out

def judge(right, said, doubts):
    """Counts for one sentence: {what: [letters, wrong, guessed]}"""
    n = {k: [0, 0, 0] for k in ('حركات', 'شدة', 'مد', 'أسماء ومدن', 'وقف', 'آخر الكلمة')}
    a, b = [list(arabic.WORD.finditer(x)) for x in (right, said)]
    unsure = {w for w, *_ in doubts}
    for k, (x, y) in enumerate(zip(a, b)):
        want, got, w = expected(x[0]), arabic.letters(y[0]), arabic.bare(x[0])
        ends = re.match('[\\s»"]*([.،؛:!؟]|$)', right[x.end():])
        name = arabic.known(w) is not None or w in NAMES
        for i, ((c, need), (_, have)) in enumerate(zip(want, got)):
            if need is None:
                continue
            have, last = have.replace(arabic.SUKUN, ''), i == len(want) - 1
            blank = not have and bool(need)
            fine = have == need or blank and need == arabic.FATHA and i + 1 < len(want) and want[i + 1][0] in 'اىة' or \
                blank and i + 1 < len(want) and want[i + 1][0] in 'وي' and not got[i + 1][1] and need in (arabic.DAMMA, arabic.KASRA)
            kinds = ['وقف'] if last and ends else ['آخر الكلمة'] if last else ['حركات']
            if not last or ends:
                kinds += ['شدة'] if arabic.SHADDA in need or arabic.SHADDA in have else []
            kinds += ['مد'] if i + 1 < len(want) and want[i + 1][0] in 'اىوي' and not want[i + 1][1] else []
            kinds += ['أسماء ومدن'] if name and not last else []
            if 'شدة' in kinds:
                miss = (arabic.SHADDA in need) != (arabic.SHADDA in have)
            for q in kinds:
                n[q][0] += 1
                if q == 'شدة':
                    n[q][2 if blank else 1] += miss
                elif not fine:
                    n[q][2 if blank else 1] += 1
    return n

NAMES = set('ميسان كربلاء بعقوبة البصرة الكرخ بالرصافة السليمانية النجف نينوى سنجار الفلوجة الكرادة الصدر السوداني بارزاني ترامب المالكي الحلبوسي الحوثيون محمد شياع مسعود دونالد نوري العراق دجلة'.split())

def table(maker, pairs):
    total, wrong = {}, []
    for (kind, right), (one, two) in zip(gold(), pairs):
        text, doubts = arabic.bare(right), []
        try:
            said = maker(text, one, two, doubts)
        except TypeError:
            said = maker(text, one, two)
        for k, v in judge(right, said, doubts).items():
            t = total.setdefault(k, [0, 0, 0])
            for i in range(3):
                t[i] += v[i]
        wrong.append((right, said, doubts))
    return total, wrong

if __name__ == '__main__':
    texts = [arabic.bare(s) for _, s in gold()]
    if len(sys.argv) > 1:
        pairs = json.load(open(sys.argv[1]))
    else:
        from catt_tashkeel import CATTEncoderDecoder, CATTEncoderOnly
        first, second = CATTEncoderDecoder(), CATTEncoderOnly()
        pairs = [(first.do_tashkeel(t, verbose=False), second.do_tashkeel(t, verbose=False)) for t in texts]
        os.makedirs('out', exist_ok=True)
        json.dump(pairs, open('out/readings.json', 'w'), ensure_ascii=False, indent=1)
    makers = [('now', arabic.vowels)]
    if os.environ.get('BEFORE'):
        spec = importlib.util.spec_from_file_location('before', os.environ['BEFORE'])
        old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
        makers.insert(0, ('before', old.vowels))
    for name, maker in makers:
        total, lines = table(maker, pairs)
        print(f'\n{name}: letters, wrong, left to the voice')
        for k, (n, w, g) in total.items():
            print(f'{k:12} {n:5} {w / max(n, 1):6.1%} {g / max(n, 1):6.1%}')
        if os.environ.get('SHOW') == name:
            for r, s, d in lines:
                print('\n' + r + '\n' + s + '\n   ' + ' '.join(x[0] for x in d))
