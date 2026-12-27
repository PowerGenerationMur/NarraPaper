"""Restores a phone recording: out/in.flac to out/ref.flac. Runs without any secret."""
import sys, types, torch, soundfile as sf, numpy as np, torchaudio
K = sys.argv[1]; a, sr = sf.read('out/in.flac', dtype='float32')
def moss(a, name='MossFormer2_SE_48K', task='speech_enhancement'):
    from clearvoice import ClearVoice
    sf.write('out/x.wav', a, 48000); y = ClearVoice(task=task, model_names=[name])(input_path='out/x.wav', online_write=False)
    if isinstance(y, dict): y = list(y.values())[0]
    return np.asarray(y, dtype=np.float32).reshape(-1)
def res(a, lambd):
    for n in ('deepspeed', 'deepspeed.accelerator', 'deepspeed.runtime', 'deepspeed.runtime.engine', 'deepspeed.runtime.utils'): sys.modules[n] = types.ModuleType(n)
    d = sys.modules; d['deepspeed'].DeepSpeedConfig = object; d['deepspeed.accelerator'].get_accelerator = None; d['deepspeed.runtime.engine'].DeepSpeedEngine = object; d['deepspeed.runtime.utils'].clip_grad_norm_ = None
    old = torch.load; torch.load = lambda *x, **k: old(*x, **{**k, 'weights_only': False})
    from pathlib import Path
    from huggingface_hub import snapshot_download
    from resemble_enhance.enhancer.inference import enhance
    run = Path(snapshot_download('ResembleAI/resemble-enhance', allow_patterns='enhancer_stage2/*')) / 'enhancer_stage2'
    torch.manual_seed(1); x = torchaudio.functional.resample(torch.from_numpy(a), 48000, 44100)
    y, r = enhance(x, 44100, 'cpu', nfe=64, lambd=lambd, tau=.5, run_dir=run)
    return torchaudio.functional.resample(y, r, 48000).numpy()
if K == 'moss': a = moss(a)
if K == 'sr': a = moss(moss(a), 'MossFormer2_SR_48K', 'speech_super_resolution')
if K == 'res': a = res(a, .1)
if K == 'resd': a = res(a, .9)
sf.write('out/ref.flac', a / np.abs(a).max() * .7, 48000); print('restored', len(a) / 48000)
