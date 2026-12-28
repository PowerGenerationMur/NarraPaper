import subprocess, sys, base64, numpy as np, torch
sys.path.insert(0, 'tools'); K = sys.argv[1]; sys.argv = ['voice.py', 'ar', '0', '1', '1']; import voice, seal, voxcpm.model.voxcpm2 as v2
from voxcpm import VoxCPM; from listen import Listener
from speechbrain.inference.speaker import EncoderClassifier
if 'avx512_bf16' not in open('/proc/cpuinfo').read(): v2.pick_runtime_dtype = lambda *a: 'float32'
ec = EncoderClassifier.from_hparams(source='speechbrain/spkrec-ecapa-voxceleb', savedir='/tmp/ec')
def E(y):
    with torch.no_grad(): return torch.nn.functional.normalize(ec.encode_batch(torch.from_numpy(y.copy())[None]).flatten(), dim=0)
def load(f, sr=16000): return np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-'], capture_output=True, check=True).stdout, dtype='<f4')
def low(a): return torch.nn.functional.interpolate(torch.zeros(1,1,1),1) if 0 else __import__('torchaudio').functional.resample(torch.from_numpy(a.copy()), 48000, 16000).numpy()
for n, f in (('eq', 'tools/announcer.sealed'), ('raw', 'a0.sealed'), ('happy', 'happy.sealed'), ('up', 'up.sealed')): seal.run('open', f, f'/tmp/{n}.flac')
seal.run('open', 'approved.sealed', '/tmp/ap.mp3'); own, ap = E(load('/tmp/eq.flac')), E(load('/tmp/ap.mp3'))
for n in ('raw', 'happy', 'up'): e = E(load(f'/tmp/{n}.flac')); print(f'RESULT reference {n}: own {float(e @ own):.3f} approved {float(e @ ap):.3f} pitch {voice.pitch(load(f"/tmp/{n}.flac", 48000))}', flush=True)
print(f'RESULT approved: own {float(ap @ own):.3f}, reference pitch {voice.pitch(load("/tmp/eq.flac", 48000))}')
def shift(a, lift, pace): return np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'f32le', '-ar', '48000', '-ac', '1', '-i', '-', '-af', f'rubberband=pitch={lift}:tempo={pace}:formant=preserved:pitchq=quality', '-f', 'f32le', '-'], input=a.astype('<f4').tobytes(), capture_output=True, check=True).stdout, dtype='<f4')
S = voice.SMILE; V = {'plain': ('eq', ''), 'smile': ('eq', S), 'warm': ('eq', '(warm and cheerful)'), 'happyref': ('happy', ''), 'happysmile': ('happy', S), 'upref': ('up', '')}; ref, st = V[K]
L = ['أَعْلَنَتْ وِزَارَةُ النِّفْطِ العِرَاقِيَّةُ اِرْتِفَاعَ صَادِرَاتِ النِّفْطِ الخَامِ مِنْ مَوَانِئِ البَصْرَةِ خِلَالَ الشَّهْرِ المَاضِي.', 'كَشَفَتْ مُدِيرِيَّةُ المُرُورِ عَنْ خُطَّةٍ جَدِيدَةٍ لِتَنْظِيمِ السَّيْرِ فِي العَاصِمَةِ.', 'اِفْتَتَحَ المُحَافِظُ مُسْتَشْفًى جَدِيدًا يَضُمُّ مِئَةَ سَرِيرٍ فِي مَدِينَةِ النَّاصِرِيَّةِ.']
vox = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False, device='cpu'); ear = Listener(); keep = []
for i, x in enumerate(L):
    for seed in (1, 2):
        torch.manual_seed(seed); a = voice.flowing(voice.tidy(vox.generate(text=st + x, reference_wav_path=f'/tmp/{ref}.flac')), .13); w = ear.wrong(x, a, 48000); out = []
        for lift, pace in ((1, 1), (1.05, 1.03), (1.1, 1.05)):
            e = E(low(a if lift == 1 else shift(a, lift, pace))); out.append(f'x{lift}: own {float(e @ own):.3f} app {float(e @ ap):.3f}')
        print(f'RESULT {K} line {i} seed {seed}: wrong {w:.0%}, pitch {voice.pitch(a) or 0:.0f}, {len(a)/48000:.1f} s; ' + '; '.join(out), flush=True)
        if seed == 1: keep += [a, np.zeros(24000, dtype=np.float32)]
a = np.concatenate(keep); voice.ffmpeg(a, f'{K}.mp3', '-ar', '48000', '-b:a', '80k'); seal.run('close', f'{K}.mp3', f'{K}.s'); print('FILE', f'{K}.s', base64.b64encode(open(f'{K}.s', 'rb').read()).decode(), flush=True)
