import json, subprocess, sys, numpy as np, torch, urllib.request
sys.path.insert(0, 'tools'); P, N = int(sys.argv[1]), int(sys.argv[2])
import seal; sys.argv = ['voice.py', 'ar', '0', '1', '1']; import voice
from speechbrain.inference.speaker import EncoderClassifier
from transformers import WavLMForXVector, Wav2Vec2FeatureExtractor
ec = EncoderClassifier.from_hparams(source='speechbrain/spkrec-ecapa-voxceleb', savedir='/tmp/ec')
M = 'microsoft/wavlm-base-plus-sv'; sv, fe = WavLMForXVector.from_pretrained(M).eval(), Wav2Vec2FeatureExtractor.from_pretrained(M)
n1 = lambda v: torch.nn.functional.normalize(v.flatten(), dim=0)
def E(y):
    with torch.no_grad(): return n1(ec.encode_batch(torch.from_numpy(y.copy())[None]))
def W(y):
    with torch.no_grad(): return n1(sv(**fe(y, sampling_rate=16000, return_tensors='pt')).embeddings)
def load(f, sr=16000): return np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-'], capture_output=True, check=True).stdout, dtype='<f4')
seal.run('open', 'tools/announcer.sealed', '/tmp/o.flac'); seal.run('open', 'approved.sealed', '/tmp/p.mp3')
o, p = load('/tmp/o.flac'), load('/tmp/p.mp3'); Eo, Ep, Wo, Wp = E(o), E(p), W(o), W(p)
print('RESULT approved against recording', f'{float(Eo @ Ep):.3f} {float(Wo @ Wp):.3f} pitch {voice.pitch(load("/tmp/p.mp3", 48000))}')
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
B = 'https://narrapaper.pages.dev/voice/'; ix = json.loads(get(B + 'index.json'))
ar = sorted(k for k in ix if k[:2] == 'ar'); en = sorted(k for k in ix if k[:2] == 'en')[:16]
for k in (ar + en)[P::N]:
    open('/tmp/k.mp3', 'wb').write(get(B + k + '.mp3')); y = load('/tmp/k.mp3'); t = ix[k]['t']
    for i in range(len(t) - 1):
        a = y[int(t[i] * 16000):int(t[i + 1] * 16000)]
        if len(a) < 12000: continue
        w = [a[j:j + 32000] for j in range(0, max(1, len(a) - 31999), 16000)]
        e = [E(x) for x in w]; pi = voice.pitch(np.repeat(a, 3).astype(np.float32))
        print('LINE', k, ix[k].get('v', 1), i, f'{len(a)/16000:.1f}', *(f'{x:.3f}' for x in (float(E(a) @ Eo), float(E(a) @ Ep), float(W(a) @ Wo), float(W(a) @ Wp), min(float(x @ Ep) for x in e))), f'{pi or 0:.0f}', flush=True)
