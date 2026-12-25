"""Reads stories aloud. English: out/<key>.mp3, and out/en-<part>.json with the second at which every line starts.
Arabic is slow to make, so its parts share out the lines, not the stories: out/<name>.flac. "join" then puts every story together whose lines are all there,
and leaves the lines of the others in lines/ for the next run.
Arabic: VoxCPM2 (Apache 2.0) in the voice of announcer.wav, which the same model made from a description (nobody's real voice), after CATT (Apache 2.0) has added the vowel marks.
American English: Kokoro, am_michael (Apache 2.0).
Usage: voice.py LANG PART PARTS MINUTES, or voice.py join"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, time
import numpy as np

JOIN = sys.argv[1] == 'join'
LANG = 'ar' if JOIN else sys.argv[1]
RATE = {'ar': 48000, 'en': 24000}[LANG]
HERE = os.path.dirname(os.path.abspath(__file__))
# Raise a language's number to have its stories recorded again.
VERSION = json.load(open(os.path.join(HERE, 'voice-version.json')))[LANG]
AFTER_HEADLINE, AFTER_LINE = .7, .32

def words(text):
    """What the voice should say. The Arabic voice misreads long figures, so it gets them as words."""
    text = re.sub(r'https?://\S+', '', text)
    if LANG == 'en':
        return text
    from num2words import num2words
    text = re.sub('[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]', '', text)
    for a, b in {'؛': '،', 'ژ': 'ج', 'گ': 'ك', 'ک': 'ك', 'چ': 'تش', 'پ': 'ب', 'ڤ': 'ف', 'ی': 'ي', 'ھ': 'ه', 'ە': 'ه', 'ێ': 'ي', 'ۆ': 'و', 'ڕ': 'ر', 'ڵ': 'ل'}.items():
        text = text.replace(a, b)
    text = text.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩٫٬٪', '0123456789.,%'))
    text = re.sub(r'(?<=\d),(?=\d{3})', '', text)
    text = re.sub(r'\d{1,3}(?:\.\d{3}){2,}', lambda m: m[0].replace('.', ''), text)
    text = re.sub(r'(\d+(?:\.\d+)?)\s*%', r'\1 بالمئة', text)
    text = re.sub(r'\$\s*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*\$', lambda m: (m[1] or m[2]) + ' دولار', text)
    text = re.sub(r'(?<=\d)\s*[-–]\s*(?=\d)', ' إلى ', text)
    text = re.sub(r'(?<!\d)(\d{1,2}):(\d{2})(?!\d)', lambda m: m[1] + (' و' + m[2] if int(m[2]) else ''), text)
    text = re.sub(r'(?<=[^\W\d])-(?=\d)', ' ', text).replace('بـ', 'ب')
    def figure(m):
        whole, _, part = m[0].partition('.')
        if len(whole) > 12:
            return ' '.join(whole)
        said = num2words(int(whole), lang='ar')
        if part:
            said += ' فاصلة ' + ' '.join(['صفر'] * (len(part) - len(part.lstrip('0'))) + ([num2words(int(part), lang='ar')] if int(part) else []))
        said = re.sub(r'\bألفا$', 'ألفان', re.sub(r'\bو ', 'و', said))
        return ('' if re.search(r'[وبلكـ]$', text[:m.start()]) else ' ') + said + ' '
    return re.sub(r' {2,}', ' ', re.sub(r'\d+(?:\.\d+)?', figure, text)).strip()

MARKS = '\u064b-\u0652\u0670'
WORD = f'[\u0621-\u063a\u0641-\u064a][\u0621-\u063a\u0641-\u064a{MARKS}]*'

def vowels(text, mark):
    """Writes the vowel marks: without them the voice guesses, and says qatl for qutila. mark gives them for bare words between spaces."""
    text = re.sub(f'[{MARKS}\u0640]', '', text)
    bare = re.findall(WORD, text)
    if not bare:
        return text
    full = mark(' '.join(bare)).split()
    if [re.sub(f'[{MARKS}]', '', x) for x in full] != bare:
        print('NO MARKS', text[:60])
        return text
    # News that opens with this word reports a death. The marks for "the killing of" are rarely meant there.
    if bare[0] in ('قتل', 'قتلت'):
        full[0] = {'قتل': 'قُتِلَ', 'قتلت': 'قُتِلَتْ'}[bare[0]]
    words = iter(full)
    text = re.sub(WORD, lambda m: next(words), text)
    # An announcer drops the last short vowel before a pause.
    return re.sub(r'[\u064c-\u0650\u0652]+(?=\s*(?:[.،!؟:]|$))', '', text)

def pieces(text):
    """Long lines in parts of a few sentences or clauses: the voice may lose its way in a very long one."""
    out = ['']
    for x in re.split(r'(?<=[.!؟،:])\s+', text):
        if out[-1] and len(re.sub(f'[{MARKS}]', '', out[-1] + x)) > 200:
            out.append('')
        out[-1] = (out[-1] + ' ' + x).strip()
    return [x if x[-1] in '.!؟' else x.rstrip('،:') + '.' for x in out if re.search(r'\w', x)]

def arabic():
    import torch
    import voxcpm.model.voxcpm2 as model
    from voxcpm import VoxCPM
    from catt_tashkeel import CATTEncoderOnly
    for again in (2, 1, 0):  # Its model comes from GitHub, which is slow at times.
        try:
            catt = CATTEncoderOnly()
            break
        except Exception:
            if not again:
                raise
            time.sleep(15)
    if 'avx512_bf16' not in open('/proc/cpuinfo').read():  # Older machines only imitate the short numbers, very slowly.
        model.pick_runtime_dtype = lambda *a: 'float32'
    print(re.search('model name.*', open('/proc/cpuinfo').read())[0], torch.get_num_threads(), flush=True)
    vox = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False, device='cpu')
    def one(x):
        letters, best, began = len(re.sub(f'[{MARKS}]', '', x)), None, time.time()
        for seed in (1, 2):
            torch.manual_seed(seed)
            a = tidy(vox.generate(text=x, reference_wav_path=os.path.join(HERE, 'announcer.wav')))
            pace = letters / (len(a) / RATE)
            # A pace no announcer has means that words were lost or repeated. Try again, and keep the most likely one.
            if best is None or abs(np.log(pace / 12)) < abs(np.log(best[0] / 12)):
                best = pace, a
            print(f'{letters} letters, {pace:.0f} a second, ready after {(time.time() - began) / len(a) * RATE:.0f} times its length', flush=True)
            if letters < 20 or 7 < pace < 19:
                break
        return best[1]
    def say(line):
        out = []
        for x in pieces(vowels(words(line), lambda w: catt.do_tashkeel(w, verbose=False))):
            out += [one(x), np.zeros(int(RATE * .15), dtype=np.float32)]
        return np.concatenate(out[:-1]) if out else np.zeros(RATE // 5, dtype=np.float32)
    return say

def english():
    from kokoro import KPipeline
    pipe = KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M')
    return lambda x: np.concatenate([np.asarray(a) for _, _, a in pipe(x, voice='am_michael')])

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

def name(line):
    return hashlib.sha256(f'{VERSION} {line}'.encode()).hexdigest()[:24]

def read_lines(part, parts, minutes):
    todo = stories()
    if os.environ.get('SHORTEST'):  # A test: finish one story.
        todo = sorted(todo, key=lambda x: len(''.join(x['lines'])))[:1]
    lines = [x for x in dict.fromkeys(l for s in todo for l in s['lines']) if not os.path.exists(f'lines/{name(x)}.flac')][part::parts]
    if not lines:
        return print('Nothing to read')
    say, began, done, sound = arabic(), time.time(), 0, 0
    for x in lines:
        if time.time() - began > minutes * 60:
            break
        try:
            a = say(x)
            ffmpeg(a, f'out/{name(x)}.flac')
        except Exception as e:  # One bad line must not stop the rest: the phone's own voice reads its story.
            print('SKIP', x[:60], repr(e)[:200])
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
        files = [f'lines/{name(l)}.flac' for l in x['lines']]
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
