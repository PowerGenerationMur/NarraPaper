"""Reads stories aloud into dist-style files: out/<key>.mp3, and out/<part>.json with the second at which every line starts.
Arabic: Supertonic 3, voice M5 (OpenRAIL-M: say that the voice is made by a computer), after CATT (Apache 2.0) has added the vowel marks. American English: Kokoro, am_michael (Apache 2.0).
Usage: voice.py LANG PART PARTS MINUTES"""
import ast, json, os, re, subprocess, sys, time
import numpy as np

LANG, PART, PARTS, MINUTES = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
RATE = {'ar': 44100, 'en': 24000}[LANG]
# Raise a language's number to have its stories recorded again.
VERSION = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voice-version.json')))[LANG]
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

def speaker():
    if LANG == 'ar':
        from catt_tashkeel import CATTEncoderOnly
        from supertonic import TTS
        catt = CATTEncoderOnly()
        tts = TTS(auto_download=True)
        style = tts.get_voice_style(voice_name='M5')
        def say(x):
            x = vowels(x, lambda w: catt.do_tashkeel(w, verbose=False))
            try:
                return tts.synthesize(text=x, voice_style=style, lang='ar', total_steps=8, speed=1.0)[0]
            except ValueError as e:  # The voice names the characters it does not know. Leave them out.
                odd = re.search(r'unsupported character\(s\): (\[.*\])', str(e))
                if not odd:
                    raise
                return tts.synthesize(text=''.join(c for c in x if c not in ast.literal_eval(odd[1])), voice_style=style, lang='ar', total_steps=8, speed=1.0)[0]
        return say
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

def main():
    os.makedirs('out', exist_ok=True)
    todo = [x for x in json.load(open('voice-todo.json')) if x['lang'] == LANG][PART::PARTS]
    say, began, made, sound = speaker(), time.time(), {}, 0
    for x in todo:
        if time.time() - began > MINUTES * 60:
            break
        try:
            parts, starts, at = [], [], 0
            for i, line in enumerate(x['lines']):
                a = tidy(say(words(line)))
                pace = len(line) / (len(a) / RATE)
                if len(line) > 30 and not 5 < pace < 28:
                    raise ValueError(f'{pace:.0f} letters a second')
                starts.append(round(at / RATE, 2))
                a = np.concatenate([a, np.zeros(int(RATE * (AFTER_LINE if i else AFTER_HEADLINE)), dtype=np.float32)])
                parts.append(a)
                at += len(a)
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-ar', '24000', '-b:a', '40k', f"out/{x['key']}.mp3"], input=np.concatenate(parts).astype('<f4').tobytes(), check=True)
        except Exception as e:  # One bad story must not stop the rest: the phone's own voice reads it.
            print('SKIP', x['key'], repr(e)[:200])
            continue
        made[x['key']] = {'t': starts + [round(at / RATE, 2)], 'at': int(time.time()), 'v': VERSION}
        sound += at / RATE
    json.dump(made, open(f'out/{LANG}-{PART}.json', 'w'))
    print(f'{LANG} {PART + 1}/{PARTS}: {len(made)} of {len(todo)} stories, {sound / 60:.0f} minutes of sound in {(time.time() - began) / 60:.1f} minutes')
    if todo and not made:
        sys.exit(1)

if __name__ == '__main__':
    main()
