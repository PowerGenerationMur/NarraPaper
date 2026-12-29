"""Reads the lines of the advert in the voice of the app's owner, who asked for it in both languages. say.py LANG ID,ID  (iq: what the two drivers think, in Iraqi Arabic)"""
import json, os, re, sys, time
lang, ids = sys.argv[1], sys.argv[2].split(',')
sys.path.insert(0, 'tools'); sys.argv = ['voice.py', 'ar', '0', '1', '1']
import numpy as np, hashlib, tempfile
import voice as V, seal
import torch, torchaudio, voxcpm.model.voxcpm2 as model
from huggingface_hub import snapshot_download
from voxcpm import VoxCPM
L = json.load(open('tvc/lines.json'))[lang]; os.makedirs('out', exist_ok=True)
if 'avx512_bf16' not in open('/proc/cpuinfo').read(): model.pick_runtime_dtype = lambda *a: 'float32'
vox = VoxCPM.from_pretrained(snapshot_download(V.MODEL[0], revision=V.MODEL[1]), load_denoiser=False, optimize=False, device='cpu')
from listen import Listener; from owner import Owner
assert hashlib.sha256(open('tools/announcer.sealed', 'rb').read()).hexdigest() == V.LOCK
ref = os.path.join(tempfile.mkdtemp(), 'a.flac'); seal.run('open', 'tools/announcer.sealed', ref)
owner = Owner(ref)
if lang != 'en':
    ear = Listener(); wrong = ear.wrong
    def heard(a):  # The sounds themselves, to see how one word was said.
        with torch.no_grad(): q = ear.model(**ear.ear(torchaudio.functional.resample(torch.from_numpy(np.array(a, dtype=np.float32)), V.RATE, 16000).numpy(), sampling_rate=16000, return_tensors='pt')).logits[0].argmax(-1).tolist()
        return ''.join(ear.names[k] for k, b in zip(q, [None] + q) if k != b and not ear.names[k].startswith('<'))
else:  # The same check for English: how many of the letters are not heard.
    from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
    name = 'facebook/wav2vec2-large-960h-lv60-self'; pro, net = Wav2Vec2Processor.from_pretrained(name), Wav2Vec2ForCTC.from_pretrained(name)
    def wrong(x, a, rate):
        w = torchaudio.functional.resample(torch.from_numpy(np.array(a, dtype=np.float32)), rate, 16000)
        with torch.no_grad(): h = pro.batch_decode(net(pro(w.numpy(), sampling_rate=16000, return_tensors='pt').input_values).logits.argmax(-1))[0]
        p, q = (re.sub('[^A-Z]', '', s.upper()) for s in (x, h)); d = list(range(len(q) + 1))
        for i, c in enumerate(p, 1):
            e = [i]
            for j, k in enumerate(q, 1): e.append(min(e[-1] + 1, d[j] + 1, d[j - 1] + (c != k)))
            d = e
        print(h, flush=True); return d[-1] / len(p)
# The name is said with P, as in paper: an English listener writes down what it hears in the first second and a half.
name = None
if lang == 'iq' and ids[0][0] == 'n':
    from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
    n = 'facebook/wav2vec2-large-960h-lv60-self'; ep, en = Wav2Vec2Processor.from_pretrained(n), Wav2Vec2ForCTC.from_pretrained(n)
    def name(a):
        w = torchaudio.functional.resample(torch.from_numpy(np.array(a[:int(V.RATE * 1.5)], dtype=np.float32)), V.RATE, 16000)
        with torch.no_grad(): return ep.batch_decode(en(ep(w.numpy(), sampling_rate=16000, return_tensors='pt').input_values).logits.argmax(-1))[0]
for k in ids:
    t0, log = time.time(), []
    for seed in range(1, 13):
        if time.time() - t0 > 13 * 60: break
        torch.manual_seed(seed * 7)
        a = V.tidy(vox.generate(text=L[k], reference_wav_path=ref)); like, his = owner.like(a, V.RATE)
        r = dict(id=k, seed=seed, sec=round(len(a) / V.RATE, 2), wrong=round(float(wrong(L[k], a, V.RATE)), 2), like=like, his=bool(his), **(dict(name=name(a)) if name else {}), **(dict(heard=heard(a)) if lang == 'iq' else {})); print(r, flush=True); log.append(r)
        V.ffmpeg(V.brighter(V.flowing(a, .6 if lang == 'iq' else .3)), f'out/{lang}-{k}-{seed}.flac')
    json.dump(log, open(f'out/{lang}-{k}.json', 'w'))
