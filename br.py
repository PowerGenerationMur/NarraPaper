import subprocess, sys, glob, numpy as np, torch
sys.path.insert(0, 'tools'); sys.argv = ['voice.py', 'ar', '0', '1', '1']; import seal
from speechbrain.inference.speaker import EncoderClassifier
ec = EncoderClassifier.from_hparams(source='speechbrain/spkrec-ecapa-voxceleb', savedir='/tmp/ec')
def E(y):
    with torch.no_grad(): return torch.nn.functional.normalize(ec.encode_batch(torch.from_numpy(y.copy())[None]).flatten(), dim=0)
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-f', 'f32le', '-ar', '16000', '-ac', '1', '-'], capture_output=True, check=True).stdout, dtype='<f4')
E0 = {}
for n, f in (('eq', 'tools/announcer.sealed'), ('raw', 'a0.sealed'), ('happy', 'happy.sealed'), ('up', 'up.sealed'), ('a', 'a.sealed'), ('b', 'b.sealed'), ('approved', 'approved.sealed')):
    seal.run('open', f, f'/tmp/{n}.x'); y = load(f'/tmp/{n}.x'); E0[n] = E(y); print(f'RESULT {n} {len(y)/16000:.0f}s: {float(E0[n] @ E0["eq"]):.3f}')
y = load('/tmp/eq.x'); print('RESULT parts of the recording against the whole', *(f'{float(E(y[i:i+s*16000]) @ E0["eq"]):.2f}' for s in (2, 4) for i in range(0, len(y) - s * 16000, 32000)))
for f in sorted(glob.glob('web/breaks/ar-*.mp3')): e = E(load(f)); print('RESULT', f[11:], *(f'{k} {float(e @ v):.3f}' for k, v in E0.items()))
