import base64, os, re, subprocess, sys, numpy as np, torch
K, N = sys.argv[1], int(sys.argv[2]); sys.path.insert(0, 'tools'); sys.argv = ['voice.py', 'ar', '0', '1', '1']
import voice, seal, voxcpm.model.voxcpm2 as v2
from voxcpm import VoxCPM; from listen import Listener; from owner import Owner
if 'avx512_bf16' not in open('/proc/cpuinfo').read(): v2.pick_runtime_dtype = lambda *a: 'float32'
seal.run('open', 'tools/announcer.sealed', '/tmp/r.flac'); own, ear = Owner('/tmp/r.flac'), Listener()
ST = {'ref': '', 'warm': '(warm and cheerful)', 'radio': '(a warm, smiling radio presenter, crystal clear studio recording)', 'studio': '(professional voice-over, clear and bright, slight smile)', 'plain': ''}[K]
L = ['أَهْلًا بِكُمْ، وَإِلَيْكُمْ أَبْرَزَ أَخْبَارِ اليَوْمِ.', 'أَعْلَنَتْ وِزَارَةُ النِّفْطِ العِرَاقِيَّةُ اِرْتِفَاعَ صَادِرَاتِ النِّفْطِ الخَامِ مِنْ مَوَانِئِ البَصْرَةِ خِلَالَ الشَّهْرِ المَاضِي.', 'اِفْتَتَحَ المُحَافِظُ مُسْتَشْفًى جَدِيدًا يَضُمُّ مِئَةَ سَرِيرٍ فِي مَدِينَةِ النَّاصِرِيَّةِ.', 'اِبْقَوْا مَعَنَا، فَالقَادِمُ أَجْمَلُ.']
import torchaudio, transformers; from huggingface_hub import hf_hub_download as hub, list_repo_files
S = 'sarulab-speech/sidon-v0.1'; print(list_repo_files(S), flush=True)
fe, de = (torch.jit.load(hub(S, f'{x}_cpu.pt'), map_location='cpu').eval() for x in ('feature_extractor', 'decoder'))
pre = transformers.SeamlessM4TFeatureExtractor.from_pretrained('facebook/w2v-bert-2.0')
def restore(a):
    a = torch.from_numpy(np.asarray(a, dtype='float32')); n = len(a); a = .9 * a / a.abs().max()
    w = torchaudio.functional.resample(torchaudio.functional.highpass_biquad(a[None], 48000, 50)[0], 48000, 16000)
    with torch.inference_mode():
        x = pre(torch.nn.functional.pad(w, (40, 24000)), sampling_rate=16000, return_tensors='pt'); h = fe(x['input_features']); h = h['last_hidden_state'] if isinstance(h, dict) else h
        return de(h.transpose(1, 2)).reshape(-1)[:n].float().numpy()
def out(n, a):
    voice.ffmpeg(a, f'/tmp/{n}.flac', '-sample_fmt', 's16'); seal.run('close', f'/tmp/{n}.flac', f'/tmp/{n}.sealed')
    b = base64.b64encode(open(f'/tmp/{n}.sealed', 'rb').read()).decode()
    for k in range(0, len(b), 60000): print('PART', n, b[k:k + 60000], flush=True)
def load(p): return np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', p, '-ar', '48000', '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, '<f4').copy()
if K == 'ref':
    for n in ('full', 'a0'):
        seal.run('open', f'{n}.sealed', f'/tmp/{n}.flac'); a = restore(load(f'/tmp/{n}.flac')); print('RESULT ref', n, own.like(a, 48000), flush=True); out(f'ref-{n}', a)
    sys.exit()
seal.run('open', 'a0.sealed', '/tmp/a0.flac'); r = restore(load('/tmp/a0.flac')); r = r * (.08 / np.sqrt((r ** 2).mean())); voice.ffmpeg(np.clip(r, -.98, .98), '/tmp/c.flac', '-sample_fmt', 's16')
vox = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False, device='cpu')
x = re.sub('[\u064b-\u0650\u0652]+(?=[.،!؟]|$)', '', L[N])
for seed in (1, 2, 3):
    torch.manual_seed(seed); a = voice.tidy(vox.generate(text=ST + x, reference_wav_path='/tmp/c.flac', inference_timesteps=16)); b = restore(a)
    for t, y in (('a', a), ('b', b)): n = f'{t}{K}-{N}-{seed}'; print('RESULT', n, f'{ear.wrong(x, y, 48000):.0%}', own.like(y, 48000), f'{len(y)/48000:.1f} s', flush=True); out(n, y)
