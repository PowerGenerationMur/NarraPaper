import base64, os, re, subprocess, sys, numpy as np, torch
K = sys.argv[1]; sys.path.insert(0, 'tools'); sys.argv = ['voice.py', 'ar', '0', '1', '1']
import voice, seal, voxcpm.model.voxcpm2 as v2
from voxcpm import VoxCPM; from listen import Listener; from owner import Owner
if 'avx512_bf16' not in open('/proc/cpuinfo').read(): v2.pick_runtime_dtype = lambda *a: 'float32'
seal.run('open', 'tools/announcer.sealed', '/tmp/r.flac'); own, ear = Owner('/tmp/r.flac'), Listener()
ST = {'warm': '(warm and cheerful)', 'radio': '(a warm, smiling radio presenter, crystal clear studio recording)', 'studio': '(professional voice-over, clear and bright, slight smile)', 'plain': ''}[K]
L = ['أَهْلًا بِكُمْ، وَإِلَيْكُمْ أَبْرَزَ أَخْبَارِ اليَوْمِ.', 'أَعْلَنَتْ وِزَارَةُ النِّفْطِ العِرَاقِيَّةُ اِرْتِفَاعَ صَادِرَاتِ النِّفْطِ الخَامِ مِنْ مَوَانِئِ البَصْرَةِ خِلَالَ الشَّهْرِ المَاضِي.', 'اِفْتَتَحَ المُحَافِظُ مُسْتَشْفًى جَدِيدًا يَضُمُّ مِئَةَ سَرِيرٍ فِي مَدِينَةِ النَّاصِرِيَّةِ.', 'اِبْقَوْا مَعَنَا، فَالقَادِمُ أَجْمَلُ.']
vox = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False, device='cpu')
for i, x in enumerate(L):
    x = re.sub('[\u064b-\u0650\u0652]+(?=[.،!؟]|$)', '', x)
    for seed in (1, 2, 3):
        torch.manual_seed(seed); a = voice.tidy(vox.generate(text=ST + x, reference_wav_path='/tmp/r.flac', inference_timesteps=16))
        n = f'{K}-{i}-{seed}'; print('RESULT', n, f'{ear.wrong(x, a, 48000):.0%}', own.like(a, 48000), f'{len(a)/48000:.1f} s', flush=True)
        voice.ffmpeg(a, f'/tmp/{n}.flac', '-sample_fmt', 's16'); seal.run('close', f'/tmp/{n}.flac', f'/tmp/{n}.sealed')
        b = base64.b64encode(open(f'/tmp/{n}.sealed', 'rb').read()).decode()
        for k in range(0, len(b), 60000): print('PART', n, b[k:k + 60000], flush=True)
