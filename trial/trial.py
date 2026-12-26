"""Designs a warm, calm announcer from a description, lets him read the news, and measures him."""
import base64, os, sys, numpy as np, torch, librosa, soundfile as sf
K = sys.argv[1]; sys.argv = ['voice.py', 'ar', '0', '1', '30']
sys.path.insert(0, 'tools'); os.makedirs('out', exist_ok=True)
import voice, voxcpm.model.voxcpm2 as v2
from voxcpm import VoxCPM
from listen import Listener
D = ['A gentle Arab man in his late thirties, warm soft baritone, speaks quietly, kindly and calmly, close to the microphone, unhurried, smooth and intimate late-night radio',
 'An Iraqi man in his forties, warm, tender and calm low voice, soft-spoken storyteller, relaxed, slow steady pace, natural Modern Standard Arabic, close studio microphone',
 'رجل عراقي في الثلاثين، صوته دافئ وهادئ ولطيف، يتكلم بنعومة وطمأنينة مثل مذيع إذاعة ليلية، قريب من الميكروفون',
 'A calm middle-aged man with a warm, velvety, soothing voice, soft and friendly, audiobook narrator, gentle smile in the voice, studio quality',
 'A young Arab man, light warm voice, kind and relaxed, conversational, calm, clear and pleasant podcast host, studio quality',
 'Warm mellow male voice, low pitch, soft, serene and reassuring, documentary narrator, clean studio recording',
 'مذيع هادئ بصوت رخيم دافئ وناعم، يقرأ ببطء ولطف كأنه يحكي قصة لصديق',
 'A soft-spoken fatherly Arab man, mellow warm timbre, peaceful, slow, gentle intonation, no shouting, no news-anchor intensity']
OPEN = 'أَهْلًا بِكُمْ مَعَنَا. فِي هَذَا المَسَاءِ الهَادِئِ نَجْمَعُ لَكُمْ أَهَمَّ مَا جَرَى فِي العِرَاقِ وَالعَالَمِ، وَنَرْوِيهِ لَكُمْ بِهُدُوءٍ وَوُضُوحٍ.'
L = ['أَعْلَنَتْ وِزَارَةُ النِّفْطِ العِرَاقِيَّةُ اِرْتِفَاعَ صَادِرَاتِ النِّفْطِ الخَامِ مِنْ مَوَانِئِ البَصْرَةِ خِلَالَ الشَّهْرِ المَاضِي.',
 'كَشَفَتْ مُدِيرِيَّةُ المُرُورِ عَنْ خُطَّةٍ جَدِيدَةٍ لِتَنْظِيمِ السَّيْرِ فِي العَاصِمَةِ.', 'اِفْتَتَحَ المُحَافِظُ مُسْتَشْفًى جَدِيدًا يَضُمُّ مِئَةَ سَرِيرٍ فِي مَدِينَةِ النَّاصِرِيَّةِ.']
if 'avx512_bf16' not in open('/proc/cpuinfo').read(): v2.pick_runtime_dtype = lambda *a: 'float32'
vox = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False, device='cpu'); ear = Listener()
mos = torch.hub.load('tarepan/SpeechMOS:v1.2.0', 'utmos22_strong', trust_repo=True, skip_validation=True)
def about(name, a, text):
    y = librosa.resample(a, orig_sr=48000, target_sr=16000); f0, on, _ = librosa.pyin(y, fmin=60, fmax=320, sr=16000); f = f0[~np.isnan(f0)]
    S = np.abs(librosa.stft(a, n_fft=2048)) ** 2; hz = librosa.fft_frequencies(sr=48000, n_fft=2048); e = lambda lo, hi: S[(hz >= lo) & (hz < hi)].sum(); d = lambda x, y: 10 * np.log10(x / y)
    m, w = float(mos(torch.from_numpy(y)[None], 16000)), ear.wrong(text, a, 48000)
    print(f'RESULT {name}: natural {m:.2f}, pitch {np.median(f):.0f} Hz, moves {12 * np.std(np.log2(f)):.1f} semitones, warmth {d(e(100, 500), e(1000, 4000)):.1f} dB, hiss {d(e(5000, 10000), e(100, 4000)):.1f} dB, wrong {w:.0%}, {len(text) / (len(a) / 48000):.1f} signs a second', flush=True)
    return m - 5 * w
def give(name, f): print('FILE', name, base64.b64encode(open(f, 'rb').read()).decode(), flush=True)
if K == 'now': refs = [('now', 'tools/announcer.wav')]
else:
    c = []
    for s in (1, 2, 3):
        torch.manual_seed(s); a = voice.tidy(vox.generate(text=f'({D[int(K)]})' + OPEN)); f = f'out/{K}-{s}.wav'; sf.write(f, a, 48000); c.append((about(f'design {K}-{s}', a, OPEN), f'{K}-{s}', f))
    c.sort(reverse=True); refs = [(n, f) for _, n, f in c[:2]]
for n, f in refs:
    a, _ = sf.read(f, dtype='float32')
    if K != 'now': voice.ffmpeg(a, f'out/{n}.flac'); give(n + '.flac', f'out/{n}.flac')
    out = []
    for x in L: torch.manual_seed(1); out += [voice.tidy(vox.generate(text=x, reference_wav_path=f)), np.zeros(24000, dtype=np.float32)]
    a = np.concatenate(out[:-1]); about(f'reads {n}', a, ' '.join(L)); voice.ffmpeg(a, f'out/{n}.mp3', '-ar', '32000', '-b:a', '56k'); give(n + '.mp3', f'out/{n}.mp3')
