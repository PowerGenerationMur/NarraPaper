"""Reads the lines of the advert, in the same voices as the app. say.py LANG [ID]"""
import json, os, sys, time
lang, only = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
sys.path.insert(0, 'tools'); sys.argv = ['voice.py', lang, '0', '1', '1']
import numpy as np, hashlib, tempfile
import voice as V, seal
L = json.load(open('tvc/lines.json'))[lang]; os.makedirs('out', exist_ok=True)
if lang == 'en':
    say = V.english()
    for k, x in L.items(): V.ffmpeg(V.tidy(say(x)), f'out/en-{k}.flac')
else:
    import torch, voxcpm.model.voxcpm2 as model
    from huggingface_hub import snapshot_download
    from voxcpm import VoxCPM
    if 'avx512_bf16' not in open('/proc/cpuinfo').read(): model.pick_runtime_dtype = lambda *a: 'float32'
    vox = VoxCPM.from_pretrained(snapshot_download(V.MODEL[0], revision=V.MODEL[1]), load_denoiser=False, optimize=False, device='cpu')
    from listen import Listener; from owner import Owner
    assert hashlib.sha256(open('tools/announcer.sealed', 'rb').read()).hexdigest() == V.LOCK
    ref = os.path.join(tempfile.mkdtemp(), 'a.flac'); seal.run('open', 'tools/announcer.sealed', ref)
    ear, owner, x, t0, log = Listener(), Owner(ref), L[only], time.time(), []
    for seed in range(1, 9):
        if time.time() - t0 > 20 * 60: break
        torch.manual_seed(seed * 7)
        a = V.tidy(vox.generate(text=x, reference_wav_path=ref))
        like, his = owner.like(a, V.RATE)
        r = dict(id=only, seed=seed, sec=round(len(a) / V.RATE, 2), wrong=round(ear.wrong(x, a, V.RATE), 2), like=like, his=bool(his)); print(r, flush=True); log.append(r)
        if his: V.ffmpeg(V.brighter(V.flowing(a, .3)), f'out/ar-{only}-{seed}.flac')
    json.dump(log, open(f'out/ar-{only}.json', 'w'))
