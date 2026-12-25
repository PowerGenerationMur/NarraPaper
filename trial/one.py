"""Is it always the same announcer, and is he understood? Marks or no marks, and with or without the clip's own words as the start."""
import difflib, glob, json, os, re, subprocess, sys, time
import numpy as np
sys.path.insert(0, 'tools')
way = sys.argv[1]
def load(f):
    return np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-i',f,'-f','f32le','-ar','16000','-ac','1','-'],capture_output=True,check=True).stdout,dtype='<f4').copy()
from resemblyzer import VoiceEncoder
enc = VoiceEncoder('cpu', verbose=False)
who = lambda a: enc.embed_utterance(a / max(1e-6, np.abs(a).max()) * .9)
ref = who(load('tools/announcer.wav'))
def report(names, embs):
    E = np.array(embs); m = E.mean(0); m /= np.linalg.norm(m)
    s = E @ ref; c = E @ m
    print(f'LIKE THE CLIP mean {s.mean():.3f} min {s.min():.3f} | LIKE EACH OTHER mean {c.mean():.3f} min {c.min():.3f}')
    return s, c
if way == 'old':
    idx = json.load(open('voice/index.json')); ks = [k for k in idx if k.startswith('ar')]
    print('versions', {v: sum(1 for k in ks if idx[k].get('v', 1) == v) for v in {idx[k].get('v', 1) for k in ks}})
    ks = sorted(ks, key=lambda k: -idx[k]['at'])[:60]; lines = []; per = []
    for k in ks:
        a = load(f'voice/{k}.mp3'); t = idx[k]['t']
        e = [who(a[int(x * 16000):int(y * 16000)]) for x, y in zip(t, t[1:]) if y - x > 2.5]
        lines += e; per.append(who(a))
    print('STORIES'); s, c = report(ks, per); print('WORST', [(ks[i], round(float(s[i]), 2)) for i in np.argsort(s)[:6]])
    print('LINES'); s, c = report(None, lines); print('deciles', np.round(np.percentile(s, [1, 5, 10, 25, 50, 75]), 3))
    sys.exit()
T = ["أعلنت وزارة الصحة تسجيل إصابات جديدة في محافظة ذي قار خلال الأسبوع الماضي.", "قتل ثلاثة أشخاص وأصيب خمسة آخرون في انفجار وقع مساء الخميس شمالي بابل.", "قال رئيس الوزراء إن الحكومة ملتزمة بدعم إقليم كردستان وصرف رواتب الموظفين.", "ارتفعت أسعار النفط بعد هجمات على ناقلات قبالة سواحل البصرة.", "وأضاف المتحدث أن وفداً عراقياً سيتوجه إلى طهران خلال يومين.", "الأمم المتحدة تحذر من أزمة إنسانية في اليمن", "وكانت المدينة قد شهدت احتجاجات واسعة طالبت بتحسين الخدمات والكهرباء.", "فتحت السلطات المطار أمام الرحلات التجارية بعد إغلاق دام اثني عشر عاماً."]
sys.argv[1] = "ar"; import voice, soundfile as sf
from faster_whisper import WhisperModel
hear = WhisperModel('large-v3', device='cpu', compute_type='int8')
listen = lambda f: ' '.join(s.text for s in hear.transcribe(load(f), language='ar', beam_size=5)[0]).strip()
said = listen('tools/announcer.wav'); print('CLIP SAYS', said)
import torch, voxcpm.model.voxcpm2 as model
from voxcpm import VoxCPM
if 'avx512_bf16' not in open('/proc/cpuinfo').read(): model.pick_runtime_dtype = lambda *a: 'float32'
vox = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False, device='cpu')
kw = {'reference_wav_path': 'tools/announcer.wav'}
if way == 'marks':
    from catt_tashkeel import CATTEncoderOnly
    catt = CATTEncoderOnly(); f = lambda x: voice.vowels(voice.words(x), lambda w: catt.do_tashkeel(w, verbose=False))
else: f = voice.words
if way == 'lead': kw |= {'prompt_wav_path': 'tools/announcer.wav', 'prompt_text': said}
clean = lambda x: re.sub(r'[^\u0621-\u064a ]', '', re.sub('[أإآ]', 'ا', x)).replace('ة', 'ه').replace('ى', 'ي').split()
os.makedirs('out', exist_ok=True); E = []; W = []
for i, x in enumerate(T[:6]):
    torch.manual_seed(1); b = time.time(); a = voice.tidy(vox.generate(text=f(x), **kw)); d = time.time() - b
    n = f'out/{way}-{i}.wav'; sf.write(n, a, 48000); E.append(who(load(n))); h = listen(n); r = difflib.SequenceMatcher(None, clean(x), clean(h)).ratio(); W.append(r)
    print(f'{way} {i} like {E[-1] @ ref:.3f} words {r:.2f} {len(x) / len(a) * 48000:.0f} a second, {d / len(a) * 48000:.0f} times | {h}', flush=True)
report(None, E); print(f'WORDS RIGHT {np.mean(W):.3f}')
