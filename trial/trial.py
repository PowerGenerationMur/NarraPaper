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
STYLE = '(clear open voice, relaxed, smooth long phrases without pauses)' if K == 'eqc' else ''; MORE = {'cfg_value': 2.6, 'inference_timesteps': 20} if K == 'eqh' else {}
def who(a):
    with torch.no_grad(): return torch.nn.functional.normalize(sv(**fe(librosa.resample(a, orig_sr=48000, target_sr=16000), sampling_rate=16000, return_tensors='pt')).embeddings, dim=-1)[0]
def about(name, a, text=None):
    y = librosa.resample(a, orig_sr=48000, target_sr=16000); f0, on, _ = librosa.pyin(y, fmin=50, fmax=320, sr=16000); f = f0[~np.isnan(f0)]
    S = np.abs(librosa.stft(a, n_fft=2048)) ** 2; hz = librosa.fft_frequencies(sr=48000, n_fft=2048); e = lambda lo, hi: S[(hz >= lo) & (hz < hi)].sum(); d = lambda x, y: 10 * np.log10(x / y)
    w = ear.wrong(text, a, 48000) if text else -1
    print(f'RESULT {name}: natural {float(mos(torch.from_numpy(y)[None], 16000)):.2f}, like the owner {float(who(a) @ OWN):.3f}, pitch {np.median(f):.0f} Hz, moves {12 * np.std(np.log2(f)):.1f}, warmth {d(e(100, 500), e(1000, 4000)):.1f}, hiss {d(e(5000, 10000), e(100, 4000)):.1f}, wrong {w:.0%}, {len(a) / 48000:.1f} s', flush=True)
def load(n):
    seal.run('open', f'trial/{n}.sealed', f'out/{n}.flac'); a, _ = sf.read(f'out/{n}.flac', dtype='float32'); return a
refs = {n: load(n) for n in ('a', 'a0', 'b')}
OWN = who(refs['a0']); a, _ = sf.read('out/ref.flac', dtype='float32'); sf.write(f'out/{K}.flac', a, 48000); seal.run('close', f'out/{K}.flac', f'out/{K}.sealed'); print('FILE', f'{K}.flac.sealed', base64.b64encode(open(f'out/{K}.sealed', 'rb').read()).decode(), flush=True)
about(f'recording {K}', a)
for seed in (1, 2):
    out = []
    for x in L: torch.manual_seed(seed); out += [voice.tidy(vox.generate(text=STYLE + x, **MORE, reference_wav_path=f'out/{K}.flac')), np.zeros(24000, dtype=np.float32)]
    a = np.concatenate(out[:-1]); about(f'reads {K}-{seed}', a, ' '.join(L)); f = f'out/{K}-{seed}.mp3'; voice.ffmpeg(a, f, '-ar', '32000', '-b:a', '56k'); seal.run('close', f, f + '.sealed')
    print('FILE', f'{K}-{seed}.mp3.sealed', base64.b64encode(open(f + '.sealed', 'rb').read()).decode(), flush=True)
