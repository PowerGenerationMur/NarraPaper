import json,os,re,subprocess,sys,difflib,time,glob,numpy as np
sys.path.insert(0,'tools')
G=["أَعْلَنَتْ وِزَارَةُ النِّفْطِ العِرَاقِيَّةُ اِرْتِفَاعَ صَادِرَاتِ النِّفْطِ الخَامِ مِنْ مَوَانِئِ البَصْرَةِ خِلَالَ الشَّهْرِ المَاضِي.",
"أَكَّدَ رَئِيسُ الوُزَرَاءِ أَنَّ الحُكُومَةَ مُلْتَزِمَةٌ بِدَعْمِ إِقْلِيمِ كُرْدِسْتَانَ وَصَرْفِ رَوَاتِبِ المُوَظَّفِينَ.",
"قُتِلَ ثَلَاثَةُ أَشْخَاصٍ وَأُصِيبَ سَبْعَةٌ آخَرُونَ فِي اِنْفِجَارِ سَيَّارَةٍ مُفَخَّخَةٍ شَرْقَ بَغْدَادَ.",
"حَذَّرَتِ الأُمَمُ المُتَّحِدَةُ مِنْ تَدَهْوُرِ الوَضْعِ الإِنْسَانِيِّ فِي قِطَاعِ غَزَّةَ.",
"أَعَادَتْ قِيَادَةُ عَمَلِيَّاتِ بَغْدَادَ فَتْحَ شَارِعٍ حَيَوِيٍّ فِي الكَرَّادَةِ بَعْدَ عِشْرِينَ عَامًا عَلَى غَلْقِهِ.",
"اِعْتَقَلَتْ قُوَّاتُ الشُّرْطَةِ الاِتِّحَادِيَّةِ عَشَرَاتِ المَطْلُوبِينَ وَضَبَطَتْ أَسْلِحَةً ثَقِيلَةً فِي ثَلَاثِ مُحَافَظَاتٍ.",
"اِنْخَفَضَتْ أَسْعَارُ صَرْفِ الدُّولَارِ الأَمِيرِكِيِّ فِي أَسْوَاقِ العَاصِمَةِ بَغْدَادَ وَفِي أَرْبِيلَ عَاصِمَةِ إِقْلِيمِ كُرْدِسْتَانَ.",
"طَالَبَتْ عَائِلَاتٌ مِنَ الفَلَّاحِينَ بِتَعْوِيضَاتٍ عَنِ الأَضْرَارِ الَّتِي لَحِقَتْ بِمَحَاصِيلِهِمْ.",
"يُشَارُ إِلَى أَنَّ هَذَا الشَّارِعَ أُغْلِقَ خِلَالَ الأَحْدَاثِ الأَمْنِيَّةِ الَّتِي كَانَتْ تَشْهَدُهَا العَاصِمَةُ فِي حِينِهَا.",
"نَفَى مَصْدَرٌ أَمْنِيٌّ مَا تَنَاقَلَتْهُ وَسَائِلُ إِعْلَامٍ عَنْ فَرْضِ حَظْرٍ لِلتَّجْوَالِ فِي المُحَافَظَةِ."]
D='\u064b-\u0652\u0670'
P=[re.sub(f'[{D}]','',x) for x in G]
W=re.compile(rf'[ء-ي][ء-ي{D}]*')
def letters(w):return [(m[1],''.join(sorted(m[2].replace('\u0652','')))) for m in re.finditer(rf'([ء-ي])([{D}]*)',w)]
def join(l):return ''.join(c+''.join(sorted(d,key=lambda q:q!='\u0651')) for c,d in l)
def pause(x):return re.sub('[\u064c-\u0650\u0652]+(?=[.،!؟]|$)','',x)
def wrong(ref,hyp):
    n=b=en=eb=0
    for r,h in zip(W.findall(ref),W.findall(hyp)):
        r,h=letters(r),letters(h)
        for i,(x,y) in enumerate(zip(r,h)):
            if not x[1]:continue
            if i>=len(r)-1:en+=1;eb+=x[1]!=y[1] and y[1]!=''
            else:n+=1;b+=x[1]!=y[1] and y[1]!=''
    return n,b,en,eb
def texts():
    from catt_tashkeel import CATTEncoderDecoder,CATTEncoderOnly
    a,b=CATTEncoderDecoder(),CATTEncoderOnly();ed=[a.do_tashkeel(x,verbose=False) for x in P];eo=[b.do_tashkeel(x,verbose=False) for x in P]
    T={'plain':P,'eo':[pause(x)+'.' for x in eo]};both=[];sparse=[];inner=[]
    for p,x,y in zip(P,ed,eo):
        X,Y=W.findall(x),W.findall(y);i=iter(zip(X,Y));k=[0]
        def f(m,kind):
            x,y=X[k[0]],Y[k[0]];k[0]+=1;x,y=letters(x),letters(y)
            if [c for c,_ in x]!=[c for c,_ in y]:return m[0]
            l=[(c,d if d==e else '') for (c,d),(_,e) in zip(x,y)]
            if kind=='inner':l[-1]=(l[-1][0],''.join(q for q in l[-1][1] if q=='\u0651'))
            if kind=='sparse':  # Only what is not the first guess of a reader: doubled letters, u and i inside, and the endings.
                l=[(c,d if i==len(l)-1 or '\u0651' in d or '\u064f' in d else '') for i,(c,d) in enumerate(l)]
            return join(l)
        for kind,out in (('both',both),('inner',inner),('sparse',sparse)):
            k[0]=0;out.append(pause(W.sub(lambda m:f(m,kind),p)))
    T.update(both=both,inner=inner,sparse=sparse)
    for k,v in T.items():
        s=np.sum([wrong(r,h) for r,h in zip(G,v)],axis=0);print(f'RESULT text {k}: wrong marks inside {s[1]}/{s[0]}, wrong endings {s[3]}/{s[2]}');print('TEXT',k,' | '.join(v[:6]))
    return T
def make(kind,seed):
    import torch,soundfile as sf,voxcpm.model.voxcpm2 as v2
    from voxcpm import VoxCPM
    T=texts()[kind]
    if 'avx512_bf16' not in open('/proc/cpuinfo').read():v2.pick_runtime_dtype=lambda *a:'float32'
    m=VoxCPM.from_pretrained('openbmb/VoxCPM2',load_denoiser=False,optimize=False,device='cpu');os.makedirs('out',exist_ok=True)
    for i,x in enumerate(T):
        torch.manual_seed(int(seed));w=m.generate(text=x,reference_wav_path='tools/announcer.wav');sf.write(f'out/{kind}-{seed}-{i}.wav',w,48000)
    json.dump(T,open(f'out/{kind}.json','w'))
def hear():
    import torch,librosa,soundfile as sf
    from transformers import AutoModelForCTC,Wav2Vec2FeatureExtractor
    from huggingface_hub import hf_hub_download
    M='facebook/wav2vec2-xlsr-53-espeak-cv-ft';m=AutoModelForCTC.from_pretrained(M).eval();fe=Wav2Vec2FeatureExtractor.from_pretrained(M)
    names={v:k for k,v in json.load(open(hf_hub_download(M,'vocab.json'))).items()}
    ipa=lambda x:subprocess.run(['espeak-ng','-v','ar','-q','--ipa',x],capture_output=True,text=True).stdout
    fold={'æ':'a','ɑ':'a','ɐ':'a','ə':'a','ʌ':'a','ɛ':'i','e':'i','ɪ':'i','ᵻ':'i','y':'i','ʊ':'u','o':'u','ɔ':'u','ɒ':'a'}
    def flat(s):
        out=[]
        for c in re.sub('[ˈˌ ˤˠʲʰ\\n.‿͡ʔʕ|]','',s):
            if c=='ː':
                if out:out[-1]+='ː'
            else:out.append(fold.get(c,c))
        return out
    def lev(a,b):
        d=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            p,d[0]=d[0],i
            for j,y in enumerate(b,1):p,d[j]=d[j],min(d[j]+1,d[j-1]+1,p+(x!=y))
        return d[-1]
    vow=lambda s:[x[0] for x in s if x[0] in 'aiu']
    mos=torch.hub.load('tarepan/SpeechMOS:v1.2.0','utmos22_strong',trust_repo=True,skip_validation=True)
    truth=[flat(ipa(pause(x))) for x in G];both=json.load(open('all/both.json'));guess=[flat(ipa(x)) for x in both]
    def sound(f):
        y=librosa.load(f,sr=16000)[0]
        with torch.no_grad():ids=m(**fe(y,sampling_rate=16000,return_tensors='pt')).logits[0].argmax(-1).tolist();q=float(mos(torch.from_numpy(y)[None],16000))
        s='';last=None
        for k in ids:
            if k!=last and not names[k].startswith('<'):s+=names[k]
            last=k
        return flat(s),q,len(y)/16000
    for kind in ('plain','eo','both','inner','sparse'):
        H={}
        for f in glob.glob(f'all/{kind}-*.wav'):
            s,i=map(int,re.findall(r'-(\d+)-(\d+)\.wav',f)[0]);H[s,i]=sound(f)
        seeds=sorted({s for s,_ in H})
        def row(name,pick):
            e=n=ve=vn=0;q=[];d=0
            for i in range(len(G)):
                h,k,l=H[pick(i),i];e+=lev(truth[i],h);n+=len(truth[i]);a,b=vow(truth[i]),vow(h);ve+=lev(a,b);vn+=len(a);q.append(k);d+=l
            print(f'RESULT heard {kind} {name}: wrong sounds {e/n:.1%}, wrong vowels {ve/vn:.1%}, natural {np.mean(q):.2f}, {sum(map(len,P))/d:.1f} letters a second',flush=True)
        for s in seeds:row(f'seed {s}',lambda i:s)
        row('best of 3',lambda i:min(seeds,key=lambda s:lev(guess[i],H[s,i][0])))
if sys.argv[1]=='make':make(*sys.argv[2:])
else:hear()
