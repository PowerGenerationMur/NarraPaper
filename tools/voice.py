"""Reads stories aloud. English: out/<key>.mp3, and out/en-<part>.json with the second at which every line starts.
Arabic is slow to make, so its parts share out the lines, not the stories: out/<name>.flac. "join" then puts every story together whose lines are all there,
and leaves the lines of the others in lines/ for the next run.
Arabic: VoxCPM2 (Apache 2.0) in the voice of the app's owner, who recorded it for this. The recording is sealed in announcer.sealed (seal.py) and opens with the secret SIGNING_KEY.
He gets the vowel marks that two models agree on (arabic.py), reads every line up to three times, and the reading with the fewest wrong sounds stays (listen.py).
American English: Kokoro, am_michael (Apache 2.0).
Usage: voice.py LANG PART PARTS MINUTES, or voice.py join"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
import numpy as np
import seal

JOIN = sys.argv[1] == 'join'
LANG = 'ar' if JOIN else sys.argv[1]
RATE = {'ar': 48000, 'en': 24000}[LANG]
HERE = os.path.dirname(os.path.abspath(__file__))
# Raise a language's number to have its stories recorded again.
VERSION = json.load(open(os.path.join(HERE, 'voice-version.json')))[LANG]
AFTER_HEADLINE, AFTER_LINE = .7, .32
# The Arabic announcer smiles: this is how the model is told, and the pitch his voice is lifted towards.
SMILE, PITCH, PACE = '(a happy, friendly radio host, bright and reassuring)', 93, 1.05
# He does not smile over deaths and accidents.
GRAVE = re.compile('قتل|قتيل|وفاة|وفيات|توف[يى]|رحيل|استشه|شهيد|شهداء|ضحايا|ضحية|جرح|جريح|إصاب|مصاب|مصرع|انفجار|تفجير|انتحار|قصف|هجوم|هجمات|غارة|غارات|غرق|حريق|زلزال|انهيار|اغتيال|جثة|جثث|جثمان|تشييع|حداد|مجزرة|مجازر|إبادة|إعدام|اعتداء|اختطاف|خطف|تعذيب|اغتصاب|سرطان|كارثة|نكبة|مأساة|مجاعة|نازح|حادث سير|حوادث')

def words(text):
    """What the voice should say. The Arabic voice misreads long figures, so it gets them as words."""
    text = re.sub(r'https?://\S+', '', text)
    if LANG == 'en':
        return text
    from arabic import figures
    text = re.sub('[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]', '', text)
    for a, b in {'؛': '،', 'ژ': 'ج', 'گ': 'ك', 'ک': 'ك', 'چ': 'تش', 'پ': 'ب', 'ڤ': 'ف', 'ی': 'ي', 'ھ': 'ه', 'ە': 'ه', 'ێ': 'ي', 'ۆ': 'و', 'ڕ': 'ر', 'ڵ': 'ل'}.items():
        text = text.replace(a, b)
    text = text.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩٫٬٪', '0123456789.,%'))
    text = re.sub(r'(?<=\d),(?=\d{3})', '', text)
    # News that opens with this word reports a death: "was killed", not "killed".
    text = re.sub(r'^قتل(ت?)(?= )', r'قُتل\1', text)
    text = re.sub(r'\d{1,3}(?:\.\d{3}){2,}', lambda m: m[0].replace('.', ''), text)
    text = re.sub(r'(\d+(?:\.\d+)?)\s*%', r'\1 بالمئة', text)
    text = re.sub(r'\$\s*(\d+(?:\.\d+)?)((?:\s+(?:ألف|آلاف|مليون|ملايين|مليار|مليارات|تريليون))?)|(\d+(?:\.\d+)?)((?:\s+(?:ألف|آلاف|مليون|ملايين|مليار|مليارات|تريليون))?)\s*\$', lambda m: (m[1] or m[3]) + (m[2] or m[4] or '') + ' دولار', text)
    text = re.sub(r'(?<=\d)\s*[-–]\s*(?=\d)', ' إلى ', text)
    text = re.sub(r'(?<!\d)(\d{1,2}):(\d{2})(?!\d)', lambda m: m[1] + (' و' + m[2] if int(m[2]) else ''), text)
    text = re.sub(r'(?<=[^\W\d])-(?=\d)', ' ', text).replace('بـ', 'ب')
    text = re.sub(r'\s*\([^()\u0621-\u064a]*[A-Za-z][^()\u0621-\u064a]*\)', '', text)  # A foreign name after its Arabic spelling is said once.
    text = re.sub(r' {2,}', ' ', figures(text)).strip()
    return re.sub(r'((?<!ملاي)ين|عشر) (دولار|دينار)(?=[\s،.؛]|$)', r'\1 \2اً', text)

def pieces(text):
    """Long lines in parts of a few sentences or clauses: the voice may lose its way in a very long one."""
    out = ['']
    for x in re.split(r'(?<=[.!؟،:])\s+', text):
        if out[-1] and len(out[-1] + x) > 200:
            out.append('')
        out[-1] = (out[-1] + ' ' + x).strip()
    return [x if x[-1] in '.!؟' else x.rstrip('،:') + '.' for x in out if re.search(r'\w', x)]

def arabic():
    import torch
    import voxcpm.model.voxcpm2 as model
    from voxcpm import VoxCPM
    if 'avx512_bf16' not in open('/proc/cpuinfo').read():  # Older machines only imitate the short numbers, very slowly.
        model.pick_runtime_dtype = lambda *a: 'float32'
    print(re.search('model name.*', open('/proc/cpuinfo').read())[0], torch.get_num_threads(), flush=True)
    vox = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False, device='cpu')
    from catt_tashkeel import CATTEncoderDecoder, CATTEncoderOnly
    from arabic import vowels
    from listen import Listener
    voice = os.path.join(tempfile.mkdtemp(), 'announcer.flac')
    seal.run('open', os.path.join(HERE, 'announcer.sealed'), voice)
    first, second, ear = CATTEncoderDecoder(), CATTEncoderOnly(), Listener()
    def one(x, grave):
        letters, best, began = len(x), None, time.time()
        x = vowels(x, first.do_tashkeel(x, verbose=False), second.do_tashkeel(x, verbose=False))
        for seed in (1, 2, 3):
            torch.manual_seed(seed)
            a = tidy(vox.generate(text=x if grave else SMILE + x, reference_wav_path=voice))
            pace = letters / (len(a) / RATE)
            # A pace no announcer has means that words were lost or repeated.
            wrong = ear.wrong(x, a, RATE) + (0 if letters < 20 or 7 < pace < 19 else 1)
            print(f'{letters} letters, {pace:.0f} a second, {wrong:.0%} of the sounds differ, after {(time.time() - began) / len(a) * RATE:.0f} times its length', flush=True)
            if best is None or wrong < best[0]:
                best = wrong, a
            if wrong < .3:
                break
        a = flowing(best[1], .3 if '،' in x else .13)
        return a if grave else brighter(a)
    def say(line, grave):
        out = []
        for x in pieces(words(line)):
            out += [one(x, grave), np.zeros(int(RATE * .15), dtype=np.float32)]
        return np.concatenate(out[:-1]) if out else np.zeros(RATE // 5, dtype=np.float32)
    return say

def english():
    from kokoro import KPipeline
    pipe = KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M')
    return lambda x: np.concatenate([np.asarray(a) for _, _, a in pipe(x, voice='am_michael')])

def pitch(a):
    """The middle pitch of a voice in hertz, or nothing if there is hardly any voice."""
    x, found = a[:len(a) // 6 * 6].reshape(-1, 6).mean(axis=1), []  # 8,000 a second
    for i in range(0, len(x) - 640, 160):
        y = x[i:i + 640] - x[i:i + 640].mean()
        if np.sqrt(np.mean(y ** 2)) < .02:
            continue
        c = np.correlate(y, y, 'full')[639:]
        k = 33 + int(np.argmax(c[33:134]))  # 60 to 240 hertz
        if c[k] > .6 * c[0]:
            found.append(8000 / k)
    return float(np.median(found)) if len(found) > 10 else None

def brighter(a):
    """A little higher and livelier; how much higher depends on the reading, so that all lines sound alike."""
    p = pitch(a)
    lift = min(1.1, max(1, PITCH / p)) if p else 1.045
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-af', f'rubberband=pitch={lift:.3f}:tempo={PACE}:formant=preserved:pitchq=quality', '-f', 'f32le', '-'], input=a.astype('<f4').tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype='<f4')

def flowing(a, longest):
    """Long breath: a pause inside a sentence is no longer than this many seconds."""
    n, keep, parts, start, i = RATE // 100, int(longest * 100), [], 0, 0
    level = np.sqrt(np.mean(a[:len(a) // n * n].reshape(-1, n) ** 2, axis=1))
    quiet, fade = level < max(.004, .07 * np.percentile(level, 90)), np.linspace(0, 1, n, dtype=np.float32)
    while i < len(quiet):
        j = i
        while j < len(quiet) and quiet[j]:
            j += 1
        if j - i > keep and 0 < i and j < len(quiet):
            parts.append(a[start * n:(i + keep // 2) * n])
            start = j - (keep - keep // 2)
        i = max(j, i + 1)
    out = a[start * n:].copy()
    for x in reversed(parts):  # The cut lies in silence, and is blended over a hundredth of a second.
        out = np.concatenate([x[:-n], x[-n:] * (1 - fade) + out[:n] * fade, out[n:]])
    return out

def tidy(a):
    """One loudness for every line, and no silence at its ends."""
    a = np.asarray(a, dtype=np.float32).reshape(-1)
    n = RATE // 50
    level = np.sqrt(np.mean(a[:len(a) // n * n].reshape(-1, n) ** 2, axis=1))
    loud = np.where(level > .02 * level.max())[0]
    a = a[max(0, loud[0] - 2) * n:(loud[-1] + 4) * n]
    a = a * (.11 / np.sqrt(np.mean(level[level > .1 * level.max()] ** 2)))
    return a * min(1, .95 / np.abs(a).max())

def ffmpeg(a, f, *more):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', '-', *more, f], input=a.astype('<f4').tobytes(), check=True)

def story(key, lines):
    """One recording of the lines, and what the app must know about it."""
    parts, starts, at = [], [], 0
    for i, a in enumerate(lines):
        starts.append(round(at / RATE, 2))
        a = np.concatenate([a, np.zeros(int(RATE * (AFTER_LINE if i else AFTER_HEADLINE)), dtype=np.float32)])
        parts.append(a)
        at += len(a)
    ffmpeg(np.concatenate(parts), f'out/{key}.mp3', '-ar', '24000', '-b:a', '40k')
    return {'t': starts + [round(at / RATE, 2)], 'at': int(time.time()), 'v': VERSION}

def stories():
    return [x for x in json.load(open('voice-todo.json')) if x['lang'] == LANG]

def name(line, grave):
    return hashlib.sha256(f'{VERSION}{" grave" if grave else ""} {line}'.encode()).hexdigest()[:24]

def grave(story):
    return bool(GRAVE.search(story['lines'][0]))

def read_lines(part, parts, minutes):
    todo = stories()
    if os.environ.get('SHORTEST'):  # A test: finish one story.
        todo = sorted(todo, key=lambda x: len(''.join(x['lines'])))[:1]
    lines = [x for x in dict.fromkeys((l, grave(s)) for s in todo for l in s['lines']) if not os.path.exists(f'lines/{name(*x)}.flac')][part::parts]
    if not lines:
        return print('Nothing to read')
    say, began, done, sound = arabic(), time.time(), 0, 0
    for x in lines:
        if time.time() - began > minutes * 60:
            break
        try:
            a = say(*x)
            ffmpeg(a, f'out/{name(*x)}.flac')
        except Exception as e:  # One bad line must not stop the rest: its story waits for the next run.
            print('SKIP', x[0][:60], repr(e)[:200])
            continue
        done += 1
        sound += len(a) / RATE
    print(f'ar {part + 1}/{parts}: {done} of {len(lines)} lines, {sound / 60:.1f} minutes of sound in {(time.time() - began) / 60:.1f} minutes')
    if not done:
        sys.exit(1)

def join():
    os.makedirs('lines', exist_ok=True)
    for f in glob.glob('new/new-ar-*/*.flac'):
        shutil.move(f, 'lines/' + os.path.basename(f))
    os.makedirs('new/joined', exist_ok=True)
    os.makedirs('out', exist_ok=True)
    made, waiting, todo = {}, set(), stories()
    for x in todo:
        files = [f'lines/{name(l, grave(x))}.flac' for l in x['lines']]
        if not all(map(os.path.exists, files)):
            waiting.update(files)
            continue
        sound = [np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-'], capture_output=True, check=True).stdout, dtype='<f4') for f in files]
        made[x['key']] = story(x['key'], sound)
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
            lines = [tidy(say(words(l))) for l in x['lines']]
            for l, a in zip(x['lines'], lines):
                pace = len(l) / (len(a) / RATE)
                if len(l) > 30 and not 5 < pace < 28:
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
    if JOIN:
        join()
    else:
        (read_lines if LANG == 'ar' else read_stories)(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]))
