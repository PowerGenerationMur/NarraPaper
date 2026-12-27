"""Records the breaks with a light heart, three readings each, and measures them."""
import re, sys
src = open('trial/trial.py').read(); JOB = sys.argv[1]
head = src[:src.index('for seed in (1, 2):')].replace("K = sys.argv[1]", "K = 'B'").replace("load(REF)", "load('happy')").replace("f'out/{REF}.flac'", "'out/happy.flac'")
exec(head)
T = {'open-5': 'اِبْقَوْا مَعَنَا، فَمَا بَعْدَ الفَاصِلِ يَسْتَحِقُّ الِانْتِظَارَ.', 'open-6': 'لَحَظَاتٌ وَنَعُودُ، وَفِي جُعْبَتِنَا خَبَرٌ جَدِيدٌ.', 'open-7': 'لِلْحِكَايَةِ بَقِيَّةٌ، نُكْمِلُهَا مَعًا بَعْدَ هَذَا الفَاصِلِ.', 'open-8': 'العَالَمُ لَا يَتَوَقَّفُ، وَنَحْنُ نَعُودُ إِلَيْكُمْ بَعْدَ لَحَظَاتٍ.', 'open-9': 'فَاصِلٌ قَصِيرٌ، ثُمَّ نَفْتَحُ مَعًا صَفْحَةً جَدِيدَةً مِنَ الأَخْبَارِ.', 'open-0': 'خُذُوا نَفَسًا عَمِيقًا، فَالخَبَرُ القَادِمُ عَلَى الأَبْوَابِ.', 'back-5': 'عُدْنَا إِلَيْكُمْ، وَمَعَنَا الجَدِيدُ.', 'back-6': 'شُكْرًا لِانْتِظَارِكُمْ، نُوَاصِلُ رِحْلَتَنَا مَعَ الأَخْبَارِ.', 'back-7': 'نَعُودُ إِلَى حَيْثُ تَوَقَّفْنَا، فَلْنُكْمِلِ الحِكَايَةَ.', 'back-8': 'أَهْلًا بِكُمْ مِنْ جَدِيدٍ، وَإِلَيْكُمُ الخَبَرَ التَّالِيَ.', 'back-9': 'صَفْحَةٌ جَدِيدَةٌ مِنَ الأَخْبَارِ تَبْدَأُ الآنَ.', 'back-0': 'هَا نَحْنُ مَعَكُمْ مِنْ جَدِيدٍ، وَالخَبَرُ بَيْنَ أَيْدِيكُمْ.'}
def give(n, a):
    voice.ffmpeg(a, f'out/{n}.mp3', '-ar', '48000', '-b:a', '96k'); seal.run('close', f'out/{n}.mp3', f'out/{n}.mp3.sealed'); print('FILE', f'{n}.mp3.sealed', base64.b64encode(open(f'out/{n}.mp3.sealed', 'rb').read()).decode(), flush=True)
if JOB[0] == 'n':  # The news again, from the happy reading: without a style, and with one.
    st = {'n1': '', 'n2': '(a happy, friendly radio host, bright and reassuring)', 'n3': '(gentle smile, comforting)'}[JOB]; out = []
    for x in L: torch.manual_seed(1); out += [voice.tidy(vox.generate(text=st + x, reference_wav_path=ref)), np.zeros(24000, dtype=np.float32)]
    a = np.concatenate(out[:-1]); about(f'reads {JOB}', a, ' '.join(L)); print('RESULT mood', JOB, mood(a), flush=True); give(JOB, a)
else:
    for n, x in T.items():
        if n[-1] != JOB: continue
        for seed in (1, 2, 3):
            torch.manual_seed(seed); a = voice.tidy(vox.generate(text='(a happy, friendly radio host, bright and reassuring)' + re.sub('[\u064b-\u0650\u0652]+(?=[.،!؟]|$)', '', x), reference_wav_path=ref)); about(f'fun {n}-{seed}', a, x); print('RESULT mood', n, seed, mood(a), flush=True); give(f'fun-{n}-{seed}', a)
