import base64,json,re,subprocess,difflib,os,sys,numpy as np
# Written out by hand: what a trained announcer would say.
G=["أَعْلَنَتْ وِزَارَةُ النِّفْطِ العِرَاقِيَّةُ اِرْتِفَاعَ صَادِرَاتِ النِّفْطِ الخَامِ مِنْ مَوَانِئِ البَصْرَةِ خِلَالَ الشَّهْرِ المَاضِي.",
"أَكَّدَ رَئِيسُ الوُزَرَاءِ أَنَّ الحُكُومَةَ مُلْتَزِمَةٌ بِدَعْمِ إِقْلِيمِ كُرْدِسْتَانَ وَصَرْفِ رَوَاتِبِ المُوَظَّفِينَ.",
"قُتِلَ ثَلَاثَةُ أَشْخَاصٍ وَأُصِيبَ سَبْعَةٌ آخَرُونَ فِي اِنْفِجَارِ سَيَّارَةٍ مُفَخَّخَةٍ شَرْقَ بَغْدَادَ.",
"كَشَفَتْ مُدِيرِيَّةُ المُرُورِ عَنْ خُطَّةٍ جَدِيدَةٍ لِتَنْظِيمِ السَّيْرِ فِي العَاصِمَةِ.",
"حَذَّرَتِ الأُمَمُ المُتَّحِدَةُ مِنْ تَدَهْوُرِ الوَضْعِ الإِنْسَانِيِّ فِي قِطَاعِ غَزَّةَ.",
"اِفْتَتَحَ المُحَافِظُ مُسْتَشْفًى جَدِيدًا يَضُمُّ مِئَةَ سَرِيرٍ فِي مَدِينَةِ النَّاصِرِيَّةِ."]
D='\u064b-\u0652\u0670'
strip=lambda s:re.sub(f'[{D}]','',s)
P=[strip(x) for x in G]
def pairs(s):
    out=[]
    for m in re.finditer(rf'([ء-غف-ي])([{D}]*)',s.replace('ٱ','ا')):
        c=re.sub('[أإآ]','ا',m[1]);d=m[2].replace('\u0670','')
        out.append((c,'\u0651' in d,''.join(x for x in d if x not in '\u0651\u0652')))
    return out
def words(s):return [pairs(w) for w in s.split() if pairs(w)]
def score(ref,hyp):
    """Vowels and doubled letters inside the words, and apart from them the grammatical endings, over letters that both have."""
    R=[(c,sh,v,i==len(w)-1) for w in words(ref) for i,(c,sh,v) in enumerate(w)];H=[x for w in words(hyp) for x in w]
    sm=difflib.SequenceMatcher(None,[x[0] for x in R],[x[0] for x in H],autojunk=False);n=bad=sn=sb=en=eb=0
    for a,b,k in sm.get_matching_blocks():
        for i in range(k):
            r,h=R[a+i],H[b+i]
            if r[3]:
                if r[2]:en+=1;eb+=r[2]!=h[2]
                continue
            if r[0] in 'اويى' and not r[1]:continue
            n+=1;bad+=r[2]!=h[2]
            if r[1]:sn+=1;sb+=not h[1]
    return n,bad,sn,sb,en,eb,sm.ratio()
def total(name,hyps):
    a=[score(r,h) for r,h in zip(G,hyps)];t=[sum(x[i] for x in a) for i in range(6)];L=sum(x[6] for x in a)/len(a)
    print(f'RESULT {name}: wrong inner vowels {t[1]}/{t[0]} = {t[1]/t[0]:.0%}, lost shadda {t[3]}/{t[2]}, wrong endings {t[5]}/{t[4]}, letters {L:.3f}',flush=True)
A='An Iraqi man in his forties, professional radio news presenter, deep warm resonant voice, calm, clear and natural Modern Standard Arabic, close studio microphone'
B='مذيع راديو عراقي، رجل في الأربعين، صوت عميق ودافئ ولطيف، يقرأ نشرة الأخبار بهدوء ووضوح بالعربية الفصحى'
C='A friendly mature Arab male radio host, soft baritone, relaxed and natural storytelling tone, steady pace, studio quality'
def make():
    import soundfile as sf,librosa,time,torch
    from catt_tashkeel import CATTEncoderOnly
    eo=CATTEncoderOnly();pause=lambda x:re.sub('[\u064c-\u0650\u0652]+(?=[.،!؟]|$)','',x);T=[pause(eo.do_tashkeel(x,verbose=False))+'.' for x in P]
    kind=sys.argv[2];os.makedirs('out',exist_ok=True);files={}
    hello='أهلاً بكم مستمعينا الكرام، معكم نشرة الأخبار من بغداد. نبدأ بأهم العناوين لهذا اليوم، ثم ننتقل إلى التفاصيل.'
    if kind=='super':
        from supertonic import TTS
        t=TTS(auto_download=True);st=t.get_voice_style(voice_name='M5')
        ways=[('M5',lambda x:(np.asarray(t.synthesize(text=x,voice_style=st,lang='ar',total_steps=8,speed=1.0)[0]).reshape(-1),44100))]
    else:
        import silma_tts.api as api
        api.preprocess_ref_audio_text=lambda f,x,**k:(f,x.rstrip()+' ')
        m=api.SilmaTTS(enable_normalizer=False,force_tashkeel=False,device='cpu')
        def way(steps,speed):
            def go(x):
                w,sr,_=m.infer(f'trial/ref-{kind}.wav',hello,x,nfe_step=steps,speed=speed,seed=3,normalize_numbers=False,force_tashkeel=False,show_info=lambda *a:None);return np.asarray(w),sr
            return go
        ways=[('16',way(16,1)),('32',way(32,1)),('32slow',way(32,.85))]
    for name,say in ways:
        k=f'{kind} {name}';files[k]=[];t0=time.time();n=0
        for i,x in enumerate(T):
            w,sr=say(x);w=w.astype('float32');n+=len(w)/sr;f=f'out/{name}-{i}.wav';sf.write(f,librosa.resample(w,orig_sr=sr,target_sr=16000),16000);files[k].append(f);sf.write(f'out/{name}-{i}-full.wav',w,sr)
        print(f'RESULT speed {k}: {(time.time()-t0)/n:.2f} times the length of the sound, {n:.0f}s for {sum(map(len,P))} letters',flush=True)
        subprocess.run('ffmpeg -loglevel error -y '+' '.join(f'-i out/{name}-{i}-full.wav' for i in range(6))+' -filter_complex concat=n=6:v=0:a=1 -b:a 48k all.mp3',shell=True,check=True)
        print('AUDIO',k.replace(' ','-'),base64.b64encode(open('all.mp3','rb').read()).decode(),flush=True)
    json.dump(files,open('files.json','w'))
def hear():
    """What sounds are in the recording, against the sounds of the text with its vowels written out by hand."""
    import torch,soundfile as sf
    from transformers import AutoModelForCTC,Wav2Vec2FeatureExtractor
    from huggingface_hub import hf_hub_download
    M='facebook/wav2vec2-xlsr-53-espeak-cv-ft';m=AutoModelForCTC.from_pretrained(M).eval();fe=Wav2Vec2FeatureExtractor.from_pretrained(M)
    names={v:k for k,v in json.load(open(hf_hub_download(M,'vocab.json'))).items()}
    ipa=lambda x:subprocess.run(['espeak-ng','-v','ar','-q','--ipa',x],capture_output=True,text=True).stdout
    V='aiu';fold={'æ':'a','ɑ':'a','ɐ':'a','ə':'a','ʌ':'a','ɛ':'i','e':'i','ɪ':'i','ᵻ':'i','y':'i','ʊ':'u','o':'u','ɔ':'u','ɒ':'a'}
    def flat(s):
        s=re.sub('[ˈˌ ˤˠʲʰ\\n.‿͡ʔʕ|]','',s);out=[]
        for c in s:
            if c=='ː':
                if out:out[-1]+='ː'
            else:out.append(fold.get(c,c))
        return out
    def cost(r,h):
        sm=difflib.SequenceMatcher(None,r,h,autojunk=False);return sm
    def lev(a,b):
        d=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            p,d[0]=d[0],i
            for j,y in enumerate(b,1):p,d[j]=d[j],min(d[j]+1,d[j-1]+1,p+(x!=y))
        return d[-1]
    R=[flat(ipa(x)) for x in G];print('REF',''.join(R[2]))
    import librosa,numpy as np;mos=torch.hub.load('tarepan/SpeechMOS:v1.2.0','utmos22_strong',trust_repo=True,skip_validation=True)
    for k,fs in json.load(open('files.json')).items():
        Y=[torch.from_numpy(sf.read(f,dtype='float32')[0]) for f in fs];nat=sum(float(mos(y[None],16000)) for y in Y)/len(Y);f0=librosa.yin(torch.cat(Y).numpy(),fmin=60,fmax=350,sr=16000);print(f'RESULT natural {k}: {nat:.2f} of 5, pitch {np.median(f0):.0f}')
        n=e=vn=ve=0
        for i,f in enumerate(fs):
            y,_=sf.read(f,dtype='float32')
            with torch.no_grad():ids=m(**fe(y,sampling_rate=16000,return_tensors='pt')).logits[0].argmax(-1).tolist()
            s='';last=None
            for q in ids:
                if q!=last and not names[q].startswith('<'):s+=names[q]
                last=q
            h=flat(s);e+=lev(R[i],h);n+=len(R[i])
            # The pattern of vowels alone: what the marks decide.
            rv,hv=[x[0] for x in R[i] if x[0] in V],[x[0] for x in h if x[0] in V];ve+=lev(rv,hv);vn+=len(rv)
            if i==2:heard=''.join(h)
        print(f'RESULT heard {k}: wrong sounds {e/n:.0%}, wrong vowels {ve/vn:.0%}');print('HEARD',k,heard,flush=True)
{'make':make,'hear':hear}[sys.argv[1]]()
