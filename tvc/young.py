"""Two young men think aloud in the advert: voices that the model makes up from a description, of nobody real, and unlike the owner's. young.py WHO-N"""
import json, os, re, sys, time
who, n = sys.argv[1].split('-'); n = int(n)
sys.path.insert(0, 'tools'); sys.argv = ['voice.py', 'ar', '0', '1', '1']
import numpy as np, hashlib, tempfile
import voice as V, seal
import torch, torchaudio, voxcpm.model.voxcpm2 as model
from huggingface_hub import snapshot_download
from voxcpm import VoxCPM
WHO = dict(a=['A young Arab man in his early twenties, light bright youthful tenor voice, thinking out loud to himself, natural and conversational',
              '年轻的阿拉伯男子，二十出头，声音清亮有朝气，自言自语，自然随意',
              'A 21 year old Iraqi man, clear high young male voice, casual, slightly impatient, talking to himself in his car',
              'Young adult male, about 20, fresh and smooth youthful voice, close microphone, natural everyday speech'],
           b=['A young Arab man, twenty five, soft warm youthful voice, relaxed and content, talking quietly to himself',
              '年轻男子，二十五岁，声音温柔年轻，放松惬意，轻声自言自语',
              'A young man in his twenties, gentle smooth light baritone, calm, smiling, close microphone, natural everyday speech',
              'Young adult male, 24, airy soft mellow voice, slow and peaceful, thinking out loud'])[who][n]
TEXT = dict(a='اِزدِحامُ بَغدادَ الَّذي لا يَنتَهي! دَعني أقرَأُ الأخبار.. أخبارٌ عاجِلة؟ ما هِيَ يا تُرى؟', b='ما شاءَ الله! اليَومَ هُدُوءٌ جِدّاً، والشَّوارِعُ فارِغة. دَعني أسمَعُ الأخبارَ مِنَ الراديو.')[who]
os.makedirs('out', exist_ok=True)
if 'avx512_bf16' not in open('/proc/cpuinfo').read(): model.pick_runtime_dtype = lambda *a: 'float32'
vox = VoxCPM.from_pretrained(snapshot_download(V.MODEL[0], revision=V.MODEL[1]), load_denoiser=False, optimize=False, device='cpu')
from listen import Listener; from owner import Owner
assert hashlib.sha256(open('tools/announcer.sealed', 'rb').read()).hexdigest() == V.LOCK
ref = os.path.join(tempfile.mkdtemp(), 'a.flac'); seal.run('open', 'tools/announcer.sealed', ref)
owner = Owner(ref); ear = Listener()
def heard(a):
    with torch.no_grad(): q = ear.model(**ear.ear(torchaudio.functional.resample(torch.from_numpy(np.array(a, dtype=np.float32)), V.RATE, 16000).numpy(), sampling_rate=16000, return_tensors='pt')).logits[0].argmax(-1).tolist()
    return ''.join(ear.names[k] for k, b in zip(q, [None] + q) if k != b and not ear.names[k].startswith('<'))
def pitch(a):
    r, s = V.RATE // 4, np.asarray(a)[::4]; w = int(r * .045); o = []; top = np.abs(s).max()
    for i in range(0, len(s) - w, w // 2):
        x = s[i:i + w] * np.hanning(w)
        if np.abs(x).max() < .1 * top: continue
        c = np.correlate(x, x, 'full')[w - 1:]; lo, hi = r // 330, r // 70; k = lo + c[lo:hi].argmax()
        if c[k] > .5 * c[0]: o.append(r / k)
    return float(np.median(o)) if o else 0
log, first = [], None; began = time.time()
def take(kind, seed, **more):
    global first
    torch.manual_seed(seed * 7 + n * 100); a = V.tidy(vox.generate(retry_badcase_max_times=1, **more)); f = f'out/{who}{n}-{kind}-{seed}.flac'; V.ffmpeg(V.flowing(a, .6), f)
    r = dict(kind=kind, seed=seed, sec=round(len(a) / V.RATE, 2), wrong=round(float(ear.wrong(TEXT, a, V.RATE)), 2), owner=owner.like(a, V.RATE)[0], pitch=round(pitch(a)), heard=heard(a), at=round(time.time() - began)); print(r, flush=True); log.append(r); json.dump(log, open(f'out/{who}{n}.json', 'w'), ensure_ascii=False)
    return r['wrong'] + max(0, float(r['owner'].split()[0]) - .35) * 2 + max(0, 112 - r['pitch']) * .02, f
s = 0; best = None
while time.time() - began < 9 * 60 and s < 8: s += 1; q = take('new', s, text=f'({WHO}){TEXT}'); best = q if best is None or q[0] < best[0] else best
s = 0
while time.time() - began < 21 * 60 and s < 8: s += 1; take('again', s, text=TEXT, reference_wav_path=best[1])  # the best of them reads it again, the same young man
print('the voice kept:', best)
