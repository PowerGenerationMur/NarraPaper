"""Records the breaks with a light heart, three readings each, and measures them."""
import re, sys
src = open('trial/trial.py').read(); JOB = sys.argv[1]
head = src[:src.index('for seed in (1, 2):')].replace("K = sys.argv[1]", "K = 'B'").replace("load(REF)", "load('happy')").replace("f'out/{REF}.flac'", "'out/happy.flac'")
exec(head)
T = {'open-1': 'فَاصِلٌ قَصِيرٌ، أَقْصَرُ مِنْ صَبْرِ العِرَاقِيِّ عَلَى الشَّايِ!', 'open-2': 'نَسْتَرِيحُ لَحْظَةً، فَحَتَّى الأَخْبَارُ تَحْتَاجُ إِلَى فِنْجَانِ قَهْوَةٍ!',
 'open-3': 'خَمْسُ ثَوَانٍ فَقَطْ. لَا تَذْهَبُوا بَعِيدًا، فَلِلْحِكَايَةِ بَقِيَّةٌ!', 'open-4': 'نَتْرُكُكُمْ مَعَ فَاصِلٍ خَفِيفِ الظِّلِّ، وَنَعُودُ فِي لَمْحِ البَصَرِ!',
 'back-1': 'عُدْنَا إِلَيْكُمْ، وَالشَّايُ مَا زَالَ سَاخِنًا!', 'back-2': 'اِشْتَقْنَا إِلَيْكُمْ فِي خَمْسِ ثَوَانٍ! نُكْمِلُ الأَخْبَارَ.',
 'back-3': 'أَهْلًا بِمَنِ انْتَظَرَ، فَالصَّبْرُ مِفْتَاحُ الخَبَرِ!', 'back-4': 'عُدْنَا، وَالعَوْدُ أَحْمَدُ! إِلَى الخَبَرِ التَّالِي.'}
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
            torch.manual_seed(seed); a = voice.tidy(vox.generate(text='(playful, witty and warm, smiling storyteller)' + re.sub('[\u064b-\u0650\u0652]+(?=[.،!؟]|$)', '', x), reference_wav_path=ref)); about(f'fun {n}-{seed}', a, x); print('RESULT mood', n, seed, mood(a), flush=True); give(f'fun-{n}-{seed}', a)
