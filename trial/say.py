import sys,re,os,json,numpy as np,soundfile as sf
AR={'open-1':"فَاصِلٌ إِعْلَانِيٌّ قَصِيرٌ، وَنَعُودُ إِلَيْكُمْ بَعْدَ لَحَظَاتٍ. اِبْقَوْا مَعَنَا!",'open-2':"خَمْسُ ثَوَانٍ فَقَطْ، ثُمَّ نُكْمِلُ الأَخْبَارَ. لَا تَذْهَبُوا بَعِيدًا!",
'open-3':"رَشْفَةُ شَايٍ سَرِيعَةٌ، وَفَاصِلٌ قَصِيرٌ، وَالأَخْبَارُ فِي انْتِظَارِكُمْ.",'open-4':"نَتَوَقَّفُ قَلِيلًا مَعَ هَذَا الفَاصِلِ، وَالقَادِمُ أَهَمّ. كُونُوا مَعَنَا!",
'back-1':"أَهْلًا بِكُمْ مِنْ جَدِيدٍ. نُوَاصِلُ الأَخْبَارَ.",'back-2':"عُدْنَا إِلَيْكُمْ، وَإِلَى الخَبَرِ التَّالِي.",'back-3':"شُكْرًا لِبَقَائِكُمْ مَعَنَا. نُتَابِعُ النَّشْرَةَ.",'back-4':"نَعُودُ الآنَ إِلَى أَخْبَارِنَا."}
EN={'open-1':"A short break, and we'll be right back. Stay with us!",'open-2':"Just five seconds, then more news. Don't go far!",'open-3':"Time for a quick sip of tea. The news is waiting for you.",'open-4':"We pause for a moment. There is more to come. Stay with us!",
'back-1':"Welcome back. Here is more news.",'back-2':"And we're back, with the next story.",'back-3':"Thanks for staying with us. Let's carry on.",'back-4':"Now, back to the news."}
os.makedirs('out',exist_ok=True)
if sys.argv[1]=='en':
    from kokoro import KPipeline
    p=KPipeline(lang_code='a',repo_id='hexgrad/Kokoro-82M')
    for k,x in EN.items():sf.write(f'out/en-{k}.wav',np.concatenate([np.asarray(a) for _,_,a in p(x,voice='am_michael')]),24000)
else:
    import torch,voxcpm.model.voxcpm2 as v2
    from voxcpm import VoxCPM
    if 'avx512_bf16' not in open('/proc/cpuinfo').read():v2.pick_runtime_dtype=lambda *a:'float32'
    m=VoxCPM.from_pretrained('openbmb/VoxCPM2',load_denoiser=False,optimize=False,device='cpu')
    for k,x in [(k,x) for k,x in AR.items() if k[-1]==sys.argv[3]]:
        torch.manual_seed(int(sys.argv[2]));x=re.sub('[\u064c-\u0650\u0652]+(?=[.،!؟])','',x);w=m.generate(text=x,reference_wav_path='tools/announcer.wav');sf.write(f'out/ar-{k}-{sys.argv[2]}.wav',w,48000);print('SAID',k,len(w)/48000,flush=True)
