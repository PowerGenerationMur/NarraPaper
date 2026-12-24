import re,time,subprocess,base64,json,numpy as np,soundfile as sf,os
T={'ar':["انفجار مجهول يودي بحياة طفلين في بغداد.","أعلنت وزارة النفط العراقية، يوم الخميس، ارتفاع صادرات النفط الخام من موانئ البصرة خلال الشهر الماضي.","أكد رئيس اللجنة الأمنية في مجلس محافظة البصرة أن استهداف ناقلات النفط تم بطائرات مسيّرة من خارج العراق.","ارتفعت أسعار صرف الدولار أمام الدينار في أسواق بغداد، وسجلت 168500 دينار مقابل كل مئة دولار.","قال المتحدث باسم الحكومة إن المفاوضات مع تركيا وإيران ستستأنف الأسبوع المقبل في إسطنبول."],
'en':["Unidentified blast kills two children in Baghdad.","Iraq's oil ministry said on Thursday that crude exports from the ports of Basra rose last month.","The United Nations General Assembly has approved a new plan to protect shipping in the Strait of Hormuz.","The dollar rose against the dinar in Baghdad, reaching 168,500 dinars for every hundred dollars.","A government spokesman said talks with Turkey and Iran would resume next week in Istanbul."]}
os.makedirs('out',exist_ok=True);R=[]
def put(name,lang,wavs,sr,sec):
    gap=np.zeros(int(sr*.35),dtype=np.float32);a=np.concatenate([x for w in wavs for x in(np.asarray(w,dtype=np.float32).reshape(-1),gap)]);sf.write(f'out/{lang}-{name}.wav',a,sr);R.append(dict(name=name,lang=lang,sr=sr,dur=len(a)/sr,rtf=sec/(len(a)/sr)))
def tryit(f):
    try:f()
    except Exception as e:print('SKIP',f.__name__,repr(e)[:400])
def supertonic():
    from supertonic import TTS
    t=TTS(auto_download=True)
    for v in['M1','M2','M3','M4','M5']:
        s=t.get_voice_style(voice_name=v)
        for l in T:
            t0=time.time();w=[t.synthesize(text=x,voice_style=s,lang=l,total_steps=10,speed=1.0)[0] for x in T[l]];put('supertonic-'+v,l,w,getattr(t,'sample_rate',44100),time.time()-t0)
def piper():
    from piper import PiperVoice
    for l,v in[('ar','ar_JO-kareem-medium'),('en','en_US-norman-medium'),('en','en_US-hfc_male-medium')]:
        subprocess.run(['python','-m','piper.download_voices',v],check=True);p=PiperVoice.load(v+'.onnx');t0=time.time()
        put('piper-'+v.split('-')[1],l,[np.concatenate([c.audio_float_array for c in p.synthesize(x)]) for x in T[l]],p.config.sample_rate,time.time()-t0)
def kokoro():
    from kokoro import KPipeline
    k=KPipeline(lang_code='a')
    for v in['am_michael','am_fenrir','am_puck']:
        t0=time.time();put('kokoro-'+v,'en',[np.concatenate([np.asarray(a) for _,_,a in k(x,voice=v)]) for x in T['en']],24000,time.time()-t0)
for f in(supertonic,piper,kokoro):tryit(f)
from faster_whisper import WhisperModel;import librosa
m=WhisperModel('large-v3-turbo',device='cpu',compute_type='int8')
def norm(s):
    s=re.sub('[\u064b-\u0652\u0640]','',s.lower());s=re.sub('[أإآ]','ا',s).replace('ة','ه').replace('ى','ي');return re.sub(r'[^\w ]','',s).split()
def ed(a,b):
    d=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        p,d[0]=d[0],i
        for j,y in enumerate(b,1):p,d[j]=d[j],min(d[j]+1,d[j-1]+1,p+(x!=y))
    return d[-1]
for r in R:
    f=f"out/{r['lang']}-{r['name']}.wav";y,sr=librosa.load(f,sr=16000);h=' '.join(s.text for s in m.transcribe(y,language=r['lang'],beam_size=3)[0]);a,b=norm(' '.join(T[r['lang']])),norm(h)
    f0=librosa.yin(y,fmin=60,fmax=350,sr=sr);e=librosa.feature.rms(y=y)[0];n=min(len(f0),len(e));f0=f0[:n][e[:n]>.3*e.max()]
    r.update(wer=round(ed(a,b)/len(a),3),cer=round(ed(''.join(a),''.join(b))/len(''.join(a)),3),f0=round(float(np.median(f0))),spread=round(float(np.percentile(f0,80)-np.percentile(f0,20))),cps=round(sum(map(len,T[r['lang']]))/r['dur'],1),rtf=round(r['rtf'],2),dur=round(r['dur'],1))
    print('RESULT',json.dumps(r));print('HEARD',r['name'],h)
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',f,'-ac','1','-b:a','48k',f[:-3]+'mp3'],check=True)
    print('AUDIO',f"{r['lang']}-{r['name']}",base64.b64encode(open(f[:-3]+'mp3','rb').read()).decode())
