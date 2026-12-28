import base64, os, re, sys, torch
J = int(sys.argv[1]); sys.path.insert(0, 'tools')
src = open('tools/voice.py').read()
def r(a, b):
    global src
    assert a in src, a; src = src.replace(a, b)
r("x = vowels(x, first.do_tashkeel(x, verbose=False), second.do_tashkeel(x, verbose=False))", "x = GIVEN; whole = 0")
r("first, second, ear, owner = CATTEncoderDecoder(), CATTEncoderOnly(),", "ear, owner =")
r("range(1, 5)", "range(1, 9)")
r("if best and best[0] < GOOD:", "if best and best[0] < GOOD and float(like[:4]) >= .7:")
r("(best is None or wrong < best[0])", "(best is None or max(wrong, .27) - float(like[:4]) < best[2])")
r("best = wrong, a\n", "best = wrong, a, max(wrong, .27) - float(like[:4]), like\n")
r("return brighter(flowing(", "print('RESULT', NAME, f'{best[0]:.0%}', best[3], flush=True); return brighter(flowing(")
r("    return say\n\ndef english", "    return say, owner\n\ndef english")
sys.argv = ['voice.py', 'ar', '0', '1', '1']; g = {'__name__': 'v', '__file__': os.path.abspath('tools/voice.py')}; exec(src, g)
T = {'open-5': 'اِبْقَوْا مَعَنَا، فَمَا بَعْدَ الفَاصِلِ يَسْتَحِقُّ الِانْتِظَارَ.', 'open-6': 'لَحَظَاتٌ وَنَعُودُ، وَفِي جُعْبَتِنَا خَبَرٌ جَدِيدٌ.', 'open-7': 'لِلْحِكَايَةِ بَقِيَّةٌ، نُكْمِلُهَا مَعًا بَعْدَ هَذَا الفَاصِلِ.', 'open-8': 'العَالَمُ لَا يَتَوَقَّفُ، وَنَحْنُ نَعُودُ إِلَيْكُمْ بَعْدَ لَحَظَاتٍ.', 'open-9': 'فَاصِلٌ قَصِيرٌ، ثُمَّ نَفْتَحُ مَعًا صَفْحَةً جَدِيدَةً مِنَ الأَخْبَارِ.', 'open-10': 'خُذُوا نَفَسًا عَمِيقًا، فَالخَبَرُ القَادِمُ عَلَى الأَبْوَابِ.', 'open-4': 'نَتْرُكُكُمْ مَعَ فَاصِلٍ خَفِيفِ الظِّلِّ، وَنَعُودُ فِي لَمْحِ البَصَرِ!', 'back-5': 'عُدْنَا إِلَيْكُمْ، وَمَعَنَا الجَدِيدُ.', 'back-6': 'شُكْرًا لِانْتِظَارِكُمْ، نُوَاصِلُ رِحْلَتَنَا مَعَ الأَخْبَارِ.', 'back-7': 'نَعُودُ إِلَى حَيْثُ تَوَقَّفْنَا، فَلْنُكْمِلِ الحِكَايَةَ.', 'back-8': 'أَهْلًا بِكُمْ مِنْ جَدِيدٍ، وَإِلَيْكُمُ الخَبَرَ التَّالِيَ.', 'back-9': 'صَفْحَةٌ جَدِيدَةٌ مِنَ الأَخْبَارِ تَبْدَأُ الآنَ.', 'back-10': 'هَا نَحْنُ مَعَكُمْ مِنْ جَدِيدٍ، وَالخَبَرُ بَيْنَ أَيْدِيكُمْ.', 'back-4': 'عُدْنَا، وَالعَوْدُ أَحْمَدُ! إِلَى الخَبَرِ التَّالِي.'}
say, owner = g['arabic']()
for n, x in T.items():
    if int(n.split('-')[1]) - 4 != J: continue
    g['NAME'] = n; g['GIVEN'] = re.sub('[\u064b-\u0650\u0652]+(?=[.،!؟]|$)', '', x)
    try: a = g['tidy'](say(re.sub('[\u064b-\u0652]', '', x)))
    except Exception as e: print('RESULT', n, 'NONE', repr(e)[:200], flush=True); continue
    print('RESULT', n, 'finished', f'{len(a)/48000:.2f} s', owner.like(a, 48000), flush=True)
    a.tofile('/tmp/a.raw')
    import subprocess; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', '48000', '-ac', '1', '-i', '/tmp/a.raw', '-af', 'loudnorm=I=-16:TP=-1.5', '-ar', '48000', '-b:a', '96k', f'/tmp/{n}.mp3'], check=True)
    g['seal'].run('close', f'/tmp/{n}.mp3', f'/tmp/{n}.sealed'); print('FILE', f'{n}.sealed', base64.b64encode(open(f'/tmp/{n}.sealed', 'rb').read()).decode(), flush=True)
