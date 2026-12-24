import json,re,subprocess,difflib,os,sys,numpy as np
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
def make():
    import soundfile as sf,librosa
    from catt_tashkeel import CATTEncoderDecoder,CATTEncoderOnly
    ed,eo=CATTEncoderDecoder(),CATTEncoderOnly()
    ED=[ed.do_tashkeel(x,verbose=False) for x in P];EO=[eo.do_tashkeel(x,verbose=False) for x in P]
    print('CATT ',ED[2]);total('text CATT ED',ED);total('text CATT EO',EO)
    from supertonic import TTS
    t=TTS(auto_download=True)
    def st(v):
        s=t.get_voice_style(voice_name=v)
        return lambda x:(np.asarray(t.synthesize(text=x,voice_style=s,lang='ar',total_steps=8,speed=1.0)[0]).reshape(-1),44100)
    pause=lambda x:re.sub('[\u064b-\u0650\u0652]+(?=[.،!؟]|$)','',x)
    S={}
    for v in ['M3','M1','M5']:S[f'supertonic {v} plain']=(st(v),P);S[f'supertonic {v} vowels']=(st(v),G)
    S['supertonic M3 CATT']=(st('M3'),[pause(x) for x in ED])
    try:
        from piper import PiperVoice
        subprocess.run([sys.executable,'-m','piper.download_voices','ar_JO-kareem-medium'],check=True);p=PiperVoice.load('ar_JO-kareem-medium.onnx')
        f=lambda x:(np.concatenate([c.audio_float_array for c in p.synthesize(x)]),p.config.sample_rate)
        S['piper plain']=(f,P);S['piper vowels']=(f,G);S['piper CATT']=(f,ED)
    except Exception as e:print('SKIP piper',repr(e)[:200])
    os.makedirs('out',exist_ok=True);files={}
    for k,(f,T) in S.items():
        try:
            files[k]=[]
            for i,x in enumerate(T):
                a,sr=f(x);n=f"out/{k.replace(' ','-')}-{i}.wav";sf.write(n,librosa.resample(np.asarray(a,dtype=np.float32),orig_sr=sr,target_sr=16000),16000);files[k].append(n)
        except Exception as e:print('SKIP',k,repr(e)[:200]);files.pop(k)
    json.dump(files,open('files.json','w'))
def hear():
    import nemo.collections.asr as A
    m=A.models.ASRModel.from_pretrained('nvidia/stt_ar_fastconformer_hybrid_large_pcd_v1.0');m.eval()
    for k,fs in json.load(open('files.json')).items():
        h=[getattr(x,'text',x) for x in m.transcribe(fs,batch_size=1,verbose=False)]
        total('heard '+k,h);print('HEARD',k,'|',h[2],'|',h[3],flush=True)
{'make':make,'hear':hear}[sys.argv[1]]()
