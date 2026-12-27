"""Lets the announcer read the news from one reference, and measures him. Only sealed sound leaves the machine."""
import base64, os, subprocess, sys, numpy as np, torch, librosa, soundfile as sf
K = sys.argv[1]; sys.argv = ['voice.py', 'ar', '0', '1', '30']
sys.path.insert(0, 'tools'); os.makedirs('out', exist_ok=True)
import voice, seal, voxcpm.model.voxcpm2 as v2
from voxcpm import VoxCPM
from listen import Listener
from transformers import WavLMForXVector, Wav2Vec2FeatureExtractor
L = ['أَعْلَنَتْ وِزَارَةُ النِّفْطِ العِرَاقِيَّةُ اِرْتِفَاعَ صَادِرَاتِ النِّفْطِ الخَامِ مِنْ مَوَانِئِ البَصْرَةِ خِلَالَ الشَّهْرِ المَاضِي.',
 'كَشَفَتْ مُدِيرِيَّةُ المُرُورِ عَنْ خُطَّةٍ جَدِيدَةٍ لِتَنْظِيمِ السَّيْرِ فِي العَاصِمَةِ.', 'اِفْتَتَحَ المُحَافِظُ مُسْتَشْفًى جَدِيدًا يَضُمُّ مِئَةَ سَرِيرٍ فِي مَدِينَةِ النَّاصِرِيَّةِ.']

if 'avx512_bf16' not in open('/proc/cpuinfo').read(): v2.pick_runtime_dtype = lambda *a: 'float32'
vox = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False, device='cpu'); ear = Listener()
mos = torch.hub.load('tarepan/SpeechMOS:v1.2.0', 'utmos22_strong', trust_repo=True, skip_validation=True)
M = 'microsoft/wavlm-base-plus-sv'; sv, fe = WavLMForXVector.from_pretrained(M).eval(), Wav2Vec2FeatureExtractor.from_pretrained(M)
KINDS = {'A': ('eq', 'smiling, cheerful and warm, lively intonation'), 'B': ('eq', 'a happy, friendly radio host, bright and reassuring'), 'C': ('up', ''), 'D': ('up2', ''), 'E': ('up', 'smiling, cheerful and warm, lively intonation'), 'F': ('up2', 'gentle smile in the voice, comforting and upbeat'), 'G': ('eq', 'بصوت مبتسم ومبهج، يبعث على الاطمئنان والراحة'), 'H': ('up', 'gentle smile in the voice, comforting and upbeat, slightly faster')}
REF, STYLE = KINDS[K]; STYLE = f'({STYLE})' if STYLE else ''
FUN = ['فَاصِلٌ قَصِيرٌ، أَقْصَرُ مِنْ صَبْرِ العِرَاقِيِّ عَلَى الشَّايِ!', 'أَهْلًا بِمَنِ انْتَظَرَ، فَالصَّبْرُ مِفْتَاحُ الخَبَرِ!']
EMO = 'superb/wav2vec2-base-superb-er'; from transformers import Wav2Vec2ForSequenceClassification
em, ef = Wav2Vec2ForSequenceClassification.from_pretrained(EMO).eval(), Wav2Vec2FeatureExtractor.from_pretrained(EMO)
def mood(a):
    y = librosa.resample(a, orig_sr=48000, target_sr=16000); p = []
    for i in range(0, max(1, len(y) - 32000), 48000):
        with torch.no_grad(): p.append(em(**ef(y[i:i + 64000], sampling_rate=16000, return_tensors='pt')).logits.softmax(-1)[0])
    p = torch.stack(p).mean(0); return ' '.join(f'{em.config.id2label[i]} {p[i]:.2f}' for i in range(len(p)))
def who(a):
    with torch.no_grad(): return torch.nn.functional.normalize(sv(**fe(librosa.resample(a, orig_sr=48000, target_sr=16000), sampling_rate=16000, return_tensors='pt')).embeddings, dim=-1)[0]
def about(name, a, text=None):
    y = librosa.resample(a, orig_sr=48000, target_sr=16000); f0, on, _ = librosa.pyin(y, fmin=50, fmax=320, sr=16000); f = f0[~np.isnan(f0)]
    S = np.abs(librosa.stft(a, n_fft=2048)) ** 2; hz = librosa.fft_frequencies(sr=48000, n_fft=2048); e = lambda lo, hi: S[(hz >= lo) & (hz < hi)].sum(); d = lambda x, y: 10 * np.log10(x / y)
    w = ear.wrong(text, a, 48000) if text else -1
    print(f'RESULT {name}: natural {float(mos(torch.from_numpy(y)[None], 16000)):.2f}, like the owner {float(who(a) @ OWN):.3f}, pitch {np.median(f):.0f} Hz, moves {12 * np.std(np.log2(f)):.1f}, warmth {d(e(100, 500), e(1000, 4000)):.1f}, hiss {d(e(5000, 10000), e(100, 4000)):.1f}, wrong {w:.0%}, {len(a) / 48000:.1f} s', flush=True)
def load(n):
    seal.run('open', f'trial/{n}.sealed', f'out/{n}.flac'); a, _ = sf.read(f'out/{n}.flac', dtype='float32'); return a
OWN = who(load('a0')); a = load(REF); ref = f'out/{REF}.flac'; about(f'recording {REF}', a); print('RESULT mood', REF, mood(a), flush=True)
for seed in (1, 2):
    out = []
    for x in L + FUN[seed - 1:seed]: torch.manual_seed(seed); out += [voice.tidy(vox.generate(text=STYLE + x, reference_wav_path=ref)), np.zeros(24000, dtype=np.float32)]
    a = np.concatenate(out[:-1]); about(f'reads {K}-{seed}', a, ' '.join(L + FUN[seed - 1:seed])); print('RESULT mood', K, seed, mood(a), flush=True); f = f'out/{K}-{seed}.mp3'; voice.ffmpeg(a, f, '-ar', '48000', '-b:a', '80k'); seal.run('close', f, f + '.sealed')
    print('FILE', f'{K}-{seed}.mp3.sealed', base64.b64encode(open(f + '.sealed', 'rb').read()).decode(), flush=True)
