"""Reads stories aloud. English: out/<key>.mp3, and out/en-<part>.json with the second at which every line starts.
Arabic is slow to make, so its parts share out the lines, not the stories: out/<name>.flac. "join" then puts every story together whose lines are all there,
and leaves the lines of the others in lines/ for the next run.
Arabic: VoxCPM2 (Apache 2.0) in the voice of the app's owner, who recorded it for this. The recording is sealed in announcer.sealed (seal.py) and opens with the secret SIGNING_KEY.
The owner's decision of 28 December 2026: this voice, as they approved it, reads all Arabic news and never changes. So the recording, the way of speaking and the models are
fixed (LOCK), every reading is compared with the owner's recording (owner.py), and one that is not the owner's voice throughout, or has sounds that are not in the text, is never published:
its story waits for a better reading.
The announcer gets the vowel marks that two models agree on (arabic.py) and reads a line up to four times until a listener finds it right (listen.py).
American English: Kokoro, am_michael (Apache 2.0).
A story that has just come in is wanted at once: "now" shares out its lines in pieces, one or two for each machine, and "join" puts them together first (now.yml).
Usage: voice.py LANG PART PARTS MINUTES, voice.py now PART PARTS, voice.py join, or voice.py try"""
import glob, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile, time
import numpy as np
import seal

JOIN = sys.argv[1] == 'join'
NOW = sys.argv[1] == 'now'
TRY = sys.argv[1] == 'try'
LANG = 'ar' if JOIN or NOW or TRY else sys.argv[1]
RATE = {'ar': 48000, 'en': 24000}[LANG]
HERE = os.path.dirname(os.path.abspath(__file__))
# Raise a language's number to have its stories recorded again.
VERSION = json.load(open(os.path.join(HERE, 'voice-version.json')))[LANG]
AFTER_HEADLINE, AFTER_LINE, AFTER_STORY = .7, .32, .82  # Half a second more before the next story, as the owner asked on 30 December 2026.
# Silence before a story's first word: a phone, a car or a headset needs a moment to wake up, and it swallowed the start of the word.
BEFORE = .45
# The owner's voice as it is, a touch brighter and livelier. Nothing more: a described style ("a happy radio host") or a higher pitch makes the model somebody else
# (measured on 28 December 2026: .75 like the owner without them, down to .3 with them). The two calm ones in tone.py keep him: .70 to .80.
LIFT, PACE = 1.04, 1.04
MODEL = 'openbmb/VoxCPM2', '7936080b41163874f38610f46f438e2c0757f9fd'
# This voice stays as it is: with another recording nothing is read. The number is the SHA-256 of announcer.sealed.
LOCK = '459b20bd110328b3257f06782c8f414271efd9af2efcb809b04ac57d70807ed2'
# A reading is taken at once with fewer wrong sounds than GOOD, and never with more than WORST.
GOOD, WORST = .3, .42

def words(text):
    """What the voice should say. The Arabic voice misreads long figures, so it gets them as words."""
    text = re.sub(r'https?://\S+', '', text)
    if LANG == 'en':  # A post quoted in Arabic or Persian would be spelled out letter by letter: the announcer leaves it out.
        text = re.sub('[^\\s]*[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufefc][^\\s]*', ' ', html.unescape(html.unescape(text)))
        return re.sub(r'\s+', ' ', text).strip()
    from arabic import figures
    from short import expand
    text = re.sub('[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]', '', text)
    for a, b in {'عراقچ': 'عراقج', 'ژ': 'ج', 'گ': 'ك', 'ک': 'ك', 'چ': 'تش', 'پ': 'ب', 'ڤ': 'ف', 'ی': 'ي', 'ھ': 'ه', 'ە': 'ه', 'ێ': 'ي', 'ۆ': 'و', 'ڕ': 'ر', 'ڵ': 'ل'}.items():
        text = text.replace(a, b)
    text = text.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩٫٬٪', '0123456789.,%'))
    text = re.sub(r'(?<=\d),(?=\d{3})', '', text)
    text = re.sub(r'(?<![ء-ي])([وفبلك]?)ترمب(?![ء-ي])', r'\1ترامب', expand(text))  # One name in two spellings: the owner chose تْرامب.
    text = re.sub(r'(?<![ء-ي])ام(?= [ء-ي])', 'أم', text)
    # A hamza that a hurried editor left out changes the word for the voice.
    for a, b in {'إرشدات': 'إرشادات', 'أخرين': 'آخرين', 'اخرين': 'آخرين', 'الاخرين': 'الآخرين', 'اركان': 'أركان', 'امني': 'أمني', 'امنية': 'أمنية', 'الامن': 'الأمن', 'الامني': 'الأمني', 'الامنية': 'الأمنية', 'انباء': 'أنباء', 'الانباء': 'الأنباء', 'امس': 'أمس', 'ايران': 'إيران', 'الايراني': 'الإيراني', 'الايرانية': 'الإيرانية',
                 'اربيل': 'أربيل', 'اسرائيل': 'إسرائيل', 'الاسرائيلي': 'الإسرائيلي', 'الاسرائيلية': 'الإسرائيلية', 'الانبار': 'الأنبار', 'اصابة': 'إصابة', 'اصابات': 'إصابات', 'اطلاق': 'إطلاق', 'اعلان': 'إعلان', 'ادارة': 'إدارة', 'الادارة': 'الإدارة',
                 'الاميركي': 'الأميركي', 'الاميركية': 'الأميركية', 'الامريكي': 'الأمريكي', 'الامريكية': 'الأمريكية', 'اقليم': 'إقليم', 'الاقليم': 'الإقليم', 'الاعلام': 'الإعلام', 'اعلام': 'إعلام', 'الارهاب': 'الإرهاب', 'الاردن': 'الأردن', 'اكثر': 'أكثر', 'اكد': 'أكد', 'اعلن': 'أعلن', 'اعلنت': 'أعلنت', 'افاد': 'أفاد', 'اضاف': 'أضاف', 'اوضح': 'أوضح'}.items():
        text = re.sub(rf'(?<![ء-ي])([وفبلك]?){a}(?![ء-ي])', rf'\1{b}', text)
    # News that opens with this word reports a death: "was killed", not "killed".
    text = re.sub(r'^قتل(ت?)(?= )', r'قُتِل\1', text)
    text = re.sub(r'\d{1,3}(?:\.\d{3}){2,}', lambda m: m[0].replace('.', ''), text)
    text = re.sub(r'(\d+(?:\.\d+)?)\s*%', r'\1 بالمئة', text)
    text = re.sub(r'\$\s*(\d+(?:\.\d+)?)((?:\s+(?:ألف|آلاف|مليون|ملايين|مليار|مليارات|تريليون))?)|(\d+(?:\.\d+)?)((?:\s+(?:ألف|آلاف|مليون|ملايين|مليار|مليارات|تريليون))?)\s*\$', lambda m: (m[1] or m[3]) + (m[2] or m[4] or '') + ' دولار', text)
    text = re.sub(r'(?<=\d)\s*[-–]\s*(?=\d)', ' إلى ', text)
    text = re.sub(r'(?<!\d)(\d{1,2}):(\d{2})(?!\d)', lambda m: m[1] + (' و' + m[2] if int(m[2]) else ''), text)
    text = re.sub(r'(?<=[^\W\d])-(?=\d)', ' ', text).replace('بـ', 'ب')
    text = re.sub(r'\s*\([^()\u0621-\u064a]*[A-Za-z][^()\u0621-\u064a]*\)', '', text)  # A foreign name after its Arabic spelling is said once.
    # Words in brackets say again what stands before them: they are read as an aside, between two short rests.
    text = re.sub(r'\s*\(([^()]*[\u0621-\u064a][^()]*)\)(\s*[.،؛:!؟,]|\s*$)?', lambda m: ('، ' if m.start() else '') + m[1].strip() + (m[2].strip() if m[2] is not None else '،'), text)
    text = re.sub(r'\((\d+)\)', r'\1', text)
    text = re.sub(r'(?<![ء-ي])([وفبلك]?(?:ال)?)اطنان(?![ء-ي])', r'\1أطنان', re.sub(r'(?<![ء-ي])([وف]?(?:ال)?)موكد(ة|ا|اً|ين)?(?![ء-ي])', r'\1مؤكد\2', text))
    text = re.sub(r'(?<![ء-ي])((?:ال)?فريق) (ال)?اول(?= (?:ال)?ركن)', r'\1 \2أول', text)
    text = re.sub(r' {2,}', ' ', figures(text)).strip()
    return re.sub(r'((?<!ملاي)ين|عشر) (دولار|دينار)(?=[\s،.؛]|$)', r'\1 \2اً', text)

def pieces(text, longest=200, signs=False):
    """Long lines in parts of a few sentences or clauses: the voice may lose its way in a very long one. With signs: only what each part ends with."""
    out = ['']
    for x in re.split(r'(?<=[.!؟،؛:])\s+', text):
        if out[-1] and len(out[-1] + x) > longest:
            out.append('')
        out[-1] = (out[-1] + ' ' + x).strip()
    while len(out) > 1 and len(min(out, key=len)) < 30:  # The voice can't be told from a word or two.
        i = out.index(min(out, key=len)) or 1
        out[i - 1:i + 1] = [out[i - 1] + ' ' + out[i]]
    if len(out) == 1 and re.search(r'\w', out[0]) and len(out[0]) < 22:
        out[0] = 'في هذا الخبر: ' + out[0]
    out = [x for x in out if re.search(r'\w', x)]
    return [x[-1] for x in out] if signs else [x if x[-1] in '.!؟' else x.rstrip('،؛:') + '.' for x in out]

def arabic():
    import torch
    import voxcpm.model.voxcpm2 as model
    from huggingface_hub import snapshot_download
    from voxcpm import VoxCPM
    if 'avx512_bf16' not in open('/proc/cpuinfo').read():  # Older machines only imitate the short numbers, very slowly.
        model.pick_runtime_dtype = lambda *a: 'float32'
    print(re.search('model name.*', open('/proc/cpuinfo').read())[0], torch.get_num_threads(), flush=True)
    vox = VoxCPM.from_pretrained(snapshot_download(MODEL[0], revision=MODEL[1]), load_denoiser=False, optimize=False, device='cpu')
    from catt_tashkeel import CATTEncoderDecoder, CATTEncoderOnly
    from arabic import foreign, spoken, vowels
    from listen import Listener
    from owner import Owner
    if hashlib.sha256(open(os.path.join(HERE, 'announcer.sealed'), 'rb').read()).hexdigest() != LOCK:
        sys.exit("announcer.sealed is not the voice that the app's owner chose")
    voice = os.path.join(tempfile.mkdtemp(), 'announcer.flac')
    seal.run('open', os.path.join(HERE, 'announcer.sealed'), voice)
    first, second, ear, owner = CATTEncoderDecoder(), CATTEncoderOnly(), Listener(), Owner(voice)
    # Other readings than in the last run, in case none of those was good enough.
    seeds = [int(os.environ.get('GITHUB_RUN_NUMBER', 0)) * 10 + i for i in range(1, 5)]
    def one(x, written=False, tries=4, how='', hum=''):
        full, x = x, re.sub(r'\[[^\]]*\]\s*|^\([A-Za-z ,]+\)\s*', '', x) if written else x  # A tag such as [laughing] is for the voice; nobody should hear a word of it.
        letters, best, began = len(re.sub('[\u064b-\u0652]', '', x) if written else x), None, time.time()
        if not written:
            x = foreign(vowels(x, first.do_tashkeel(x, verbose=False), second.do_tashkeel(x, verbose=False), say.doubts))
        for n, seed in enumerate(seeds[:tries]):
            torch.manual_seed(seed)
            a = tidy(vox.generate(text=(full if written else (hum or how) * (n < 2) + spoken(x)).replace('؛', '،'), reference_wav_path=voice))
            pace = letters / (len(a) / RATE)
            # A pace no announcer has means that words were lost or repeated.
            heard = ear.hear(a, RATE)
            wrong = ear.wrong(x, a, RATE, heard) + (0 if letters < 20 or 7 < pace < 19 else 1)
            missed = ear.words(x.replace('گ', 'غ'), a, RATE, heard)
            like, his = owner.like(a, RATE)
            print(f'{letters} letters, {pace:.0f} a second, {wrong:.0%} of the sounds differ, {like} the owner{"" if his else ": NOT THE VOICE"}, after {(time.time() - began) / len(a) * RATE:.0f} times its length', flush=True)
            if missed:
                print('  not sure of', ' '.join(f'{w} ({what})' for w, what in missed), flush=True)
            first_lost = bool(missed) and re.findall('[\u0621-\u0652\u0670]+', x)[0] == missed[0][0] and missed[0][1] == 'حرف'
            # The words he may have missed choose between readings that are good enough. They never make one bad: the listener errs too.
            if his and wrong < WORST and (best is None or wrong + .03 * len(missed) + .15 * first_lost < best[0]):
                best = wrong + .03 * len(missed) + .15 * first_lost, a, wrong, heard, first_lost
            if best and best[2] < GOOD and (not best[4] or n):  # The first word is never let go at once when a letter of it is missing.
                break
        if best is None:
            raise ValueError('no reading was good enough')
        return brighter(flowing(best[1], *ear.stops(x.replace('گ', 'غ'), best[1], RATE, best[3])))
    def say(line, how='', hum=''):
        text = words(line)  # A tone or a hum that gives no good reading in two tries is left out.
        return together([one(x, how=how, hum='' if i else hum) for i, x in enumerate(pieces(text))], pieces(text, signs=True))
    def fronts(them, texts):
        """Does something written before the first word keep the voice from swallowing it? Only numbers for the log."""
        for f in them:
            for x in texts:
                x = foreign(vowels(x, first.do_tashkeel(x, verbose=False), second.do_tashkeel(x, verbose=False)))
                for seed in (11, 12):
                    torch.manual_seed(seed)
                    a = tidy(vox.generate(text=f + spoken(x), reference_wav_path=voice))
                    heard = ear.hear(a, RATE)
                    print(f'FRONT {f!r} {ear.wrong(x, a, RATE, heard):.0%} like {owner.like(a, RATE)[0]} {len(a) / RATE:.1f}s', x.split()[0], '|', ''.join(k for k, _ in heard)[:22], '|', ' '.join(f'{t:.2f}' for _, t in heard[:8]), '|', ear.words(x, a, RATE, heard)[:2], flush=True)
    say.one, say.doubts, say.fronts = one, [], fronts
    return say

def tell_doubts(say):
    """Words that no rule and no model could settle, for pronunciation.txt. Only in the log: voice-merge.mjs takes every file in out for a recording."""
    seen = {}
    for w, a, b in say.doubts:
        seen.setdefault(w, [0, a, b])[0] += 1
    for w, (n, a, b) in sorted(seen.items(), key=lambda q: -q[1][0])[:15]:
        print(f'DOUBT {n} {w}: {a} / {b}')

def attempt():
    """Samples for the owner's ear, published nowhere."""
    import base64
    say, began, took = arabic(), time.time(), {}
    def keep(name, make):
        t = time.time()
        try:
            a = make()
        except ValueError as e:
            return print('SAMPLE', name, 'none:', e, flush=True)
        took[name] = time.time() - t
        ffmpeg(a, f'out/{name}.mp3', '-ar', '48000', '-b:a', '64k')
        print(f'SAMPLE {name} {took[name]:.0f}s', base64.b64encode(open(f'out/{name}.mp3', 'rb').read()).decode(), flush=True)
    todo = json.load(open(os.path.join(HERE, 'samples.json')))
    if todo.get('fronts'):
        return say.fronts(todo['fronts'], todo['texts'])
    for i, x in enumerate(todo['news'], 1):
        keep(f'news-{i}', lambda: say(*(x if isinstance(x, list) else [x])))
    for i, x in enumerate(todo.get('written', []), 1):  # Exactly as it is written there, to compare ways of writing.
        keep(f'written-{i}', lambda: say.one(x, True, 2))
    tell_doubts(say)

def together(parts, signs):
    """The parts of a line, with the rest between them that the sign at the end of each one asks for."""
    from sounds import NONE, RESTS
    out = []
    for a, sign in zip(parts, signs):
        out += [a, np.zeros(int(RATE * RESTS.get(sign, NONE)), dtype=np.float32)]
    return np.concatenate(out[:-1]) if out else np.zeros(RATE // 5, dtype=np.float32)

def english():
    from kokoro import KPipeline
    pipe = KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M')
    return lambda x: np.concatenate([np.asarray(a) for _, _, a in pipe(x, voice='am_michael')])

def brighter(a):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-af', f'rubberband=pitch={LIFT}:tempo={PACE}:formant=preserved:pitchq=quality', '-f', 'f32le', '-'], input=a.astype('<f4').tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype='<f4')

def flowing(a, passes, signs):
    """Every sign of the text gets its own rest (sounds.py), and no silence stands where there is no sign."""
    from sounds import rests
    n, i, quiet = RATE // 100, 0, []
    level = np.sqrt(np.mean(a[:len(a) // n * n].reshape(-1, n) ** 2, axis=1))
    still, fade = level < max(.004, .07 * np.percentile(level, 90)), np.linspace(0, 1, n, dtype=np.float32)
    while i < len(still):
        j = i
        while j < len(still) and still[j]:
            j += 1
        if j - i > 3 and 0 < i and j < len(still):
            quiet.append((i / 100, j / 100))
        i = max(j, i + 1)
    out, start = [], 0
    for (x, y), long in zip(quiet, rests(quiet, passes, signs)):
        x, y, long = round(x * 100), round(y * 100), max(4, round(long * 100))
        half = min(long, y - x) // 2  # What is kept of the silence itself on each side; the rest is added or left out in its middle.
        one, two = a[start * n:(x + half) * n].copy(), (y - half) * n
        one[-n:] *= 1 - fade
        out += [one, np.zeros(max(0, long - 2 * half) * n, dtype=np.float32)]
        a = a if a.flags.writeable else a.copy()
        a[two:two + n] = a[two:two + n] * fade
        start = y - half
    return np.concatenate(out + [a[start * n:]])

def tidy(a):
    """One loudness for every line, and no silence at its ends."""
    a = np.asarray(a, dtype=np.float32).reshape(-1)
    n = RATE // 50
    level = np.sqrt(np.mean(a[:len(a) // n * n].reshape(-1, n) ** 2, axis=1))
    loud = np.where(level > .02 * level.max())[0]
    a = a[max(0, loud[0] - 5) * n:(loud[-1] + 4) * n]
    a = a * (.11 / np.sqrt(np.mean(level[level > .1 * level.max()] ** 2)))
    return a * min(1, .95 / np.abs(a).max())

def ffmpeg(a, f, *more):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', '-', *more, f], input=a.astype('<f4').tobytes(), check=True)

def story(key, lines):
    """One recording of the lines, and what the app must know about it."""
    parts, starts, at = [], [], 0
    for i, a in enumerate(lines):
        starts.append(round(at / RATE, 2))  # The silence belongs to the first line, or the app would start behind it.
        if not i:
            a = np.concatenate([np.zeros(int(RATE * BEFORE), dtype=np.float32), a])
        a = np.concatenate([a, np.zeros(int(RATE * (AFTER_STORY if i == len(lines) - 1 else AFTER_LINE if i else AFTER_HEADLINE)), dtype=np.float32)])
        parts.append(a)
        at += len(a)
    ffmpeg(np.concatenate(parts), f'out/{key}.mp3', '-ar', '24000', '-b:a', '40k')
    return {'t': starts + [round(at / RATE, 2)], 'at': int(time.time()), 'v': VERSION}

def stories():
    return [x for x in json.load(open('voice-todo.json')) if x['lang'] == LANG]

def name(line):
    return hashlib.sha256(f'{VERSION} {line}'.encode()).hexdigest()[:24]

def read_lines(part, parts, minutes):
    todo = stories()
    if os.environ.get('SHORTEST'):  # A test: finish one story.
        todo = sorted(todo, key=lambda x: len(''.join(x['lines'])))[:1]
    lines = [x for x in dict.fromkeys(l for s in todo for l in s['lines']) if not os.path.exists(f'lines/{name(x)}.flac')][part::parts]
    if not lines:
        return print('Nothing to read')
    from tone import tones
    say, began, done, sound, how = arabic(), time.time(), 0, 0, tones(stories())
    for x in lines:
        if time.time() - began > minutes * 60:
            break
        try:
            a = say(x, *how[x])
            ffmpeg(a, f'out/{name(x)}.flac')
        except Exception as e:  # One bad line must not stop the rest: its story waits for the next run.
            print('SKIP', x[:60], repr(e)[:200])
            continue
        done += 1
        sound += len(a) / RATE
    tell_doubts(say)
    print(f'ar {part + 1}/{parts}: {done} of {len(lines)} lines, {sound / 60:.1f} minutes of sound in {(time.time() - began) / 60:.1f} minutes')
    if not done:
        sys.exit(1)

SHORT = 130
def read_now(part, parts):
    """The pieces of the newest stories, the longest first, each to the machine that has the least to do."""
    from tone import tones
    tone = tones(stories())
    units = [(name(l), i, x, tone[l][0], '' if i else tone[l][1]) for l in dict.fromkeys(l for s in stories() for l in s['lines']) for i, x in enumerate(pieces(words(l), SHORT))]
    load, mine = [0] * parts, []
    for u in sorted(units, key=lambda u: -len(u[2])):
        k = load.index(min(load))
        load[k] += len(u[2]) + 15
        if k == part:
            mine.append(u)
    if not mine:
        return print('Nothing to read')
    say = arabic()
    for n, i, x, how, hum in mine:  # A piece without a good reading fails the story here. The next refresh of the site tries it again.
        ffmpeg(say.one(x, how=how, hum=hum), f'out/{n}-{i}.flac')
    tell_doubts(say)

def sound(f):
    return np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-'], capture_output=True, check=True).stdout, dtype='<f4')

def join():
    os.makedirs('lines', exist_ok=True)
    for l in dict.fromkeys(l for s in stories() for l in s['lines']):  # Lines that "now" read in pieces.
        files = [(glob.glob(f'new/new-now-*/{name(l)}-{i}.flac') or [None])[0] for i in range(len(pieces(words(l), SHORT)))] if glob.glob('new/new-now-*') else [None]
        if all(files):
            ffmpeg(together([sound(f) for f in files], pieces(words(l), SHORT, True)), f'lines/{name(l)}.flac')
    for f in glob.glob('new/new-ar-*/*.flac'):
        shutil.move(f, 'lines/' + os.path.basename(f))
    os.makedirs('new/joined', exist_ok=True)
    os.makedirs('out', exist_ok=True)
    made, waiting, todo = {}, set(), stories()
    for x in todo:
        files = [f'lines/{name(l)}.flac' for l in x['lines']]
        if not all(map(os.path.exists, files)):
            waiting.update(files)
            continue
        made[x['key']] = story(x['key'], [sound(f) for f in files])
        shutil.move(f"out/{x['key']}.mp3", f"new/joined/{x['key']}.mp3")
    json.dump(made, open('new/joined/ar.json', 'w'))
    for f in glob.glob('lines/*.flac'):
        if f not in waiting:
            os.remove(f)
    print(f'{len(made)} of {len(todo)} Arabic stories are finished, {len(os.listdir("lines"))} lines wait for the rest of theirs')

def read_stories(part, parts, minutes):
    todo = stories()[part::parts]
    say, began, made, sound = english(), time.time(), {}, 0
    for x in todo:
        if time.time() - began > minutes * 60:
            break
        try:
            said = [words(l) for l in x['lines']]
            lines = [tidy(say(l)) if len(re.findall('[A-Za-z]', l)) > 2 else np.zeros(RATE // 5, dtype=np.float32) for l in said]
            for l, a in zip(said, lines):
                pace = len(l) / (len(a) / RATE)
                if len(re.findall('[A-Za-z]', l)) > 30 and not 5 < pace < 28:
                    raise ValueError(f'{pace:.0f} letters a second')
            made[x['key']] = story(x['key'], lines)
        except Exception as e:  # One bad story must not stop the rest: the phone's own voice reads it.
            print('SKIP', x['key'], repr(e)[:200])
            continue
        sound += made[x['key']]['t'][-1]
    json.dump(made, open(f'out/{LANG}-{part}.json', 'w'))
    print(f'{LANG} {part + 1}/{parts}: {len(made)} of {len(todo)} stories, {sound / 60:.0f} minutes of sound in {(time.time() - began) / 60:.1f} minutes')
    if todo and not made:
        sys.exit(1)

if __name__ == '__main__':
    os.makedirs('out', exist_ok=True)
    if TRY:
        attempt()
    elif JOIN:
        join()
    elif NOW:
        read_now(int(sys.argv[2]), int(sys.argv[3]))
    else:
        (read_lines if LANG == 'ar' else read_stories)(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]))
