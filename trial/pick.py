import re,json,glob,subprocess,base64,sys,ast,torch,librosa
src=open('trial/say.py').read();AR=ast.literal_eval(re.search(r'^AR=(\{.*?\})\nEN',src,re.S|re.M)[1])
from transformers import AutoModelForCTC,Wav2Vec2FeatureExtractor
from huggingface_hub import hf_hub_download
M='facebook/wav2vec2-xlsr-53-espeak-cv-ft';m=AutoModelForCTC.from_pretrained(M).eval();fe=Wav2Vec2FeatureExtractor.from_pretrained(M)
names={v:k for k,v in json.load(open(hf_hub_download(M,'vocab.json'))).items()}
fold={'æ':'a','ɑ':'a','ɐ':'a','ə':'a','ʌ':'a','ɛ':'i','e':'i','ɪ':'i','ᵻ':'i','y':'i','ʊ':'u','o':'u','ɔ':'u','ɒ':'a'}
flat=lambda s:[fold.get(c,c) for c in re.sub('[ˈˌ ˤˠʲʰ\\n.‿͡ʔʕ|ː]','',s)]
def lev(a,b):
    d=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        p,d[0]=d[0],i
        for j,y in enumerate(b,1):p,d[j]=d[j],min(d[j]+1,d[j-1]+1,p+(x!=y))
    return d[-1]
def hear(f):
    y=librosa.load(f,sr=16000)[0]
    with torch.no_grad():ids=m(**fe(y,sampling_rate=16000,return_tensors='pt')).logits[0].argmax(-1).tolist()
    s='';last=None
    for k in ids:
        if k!=last and not names[k].startswith('<'):s+=names[k]
        last=k
    return flat(s)
SEC={}
def give(name,f):
    y=librosa.load(f,sr=16000)[0];SEC[name]=len(librosa.effects.trim(y,top_db=40)[0])/16000
    o=f'{name}.mp3';subprocess.run(['ffmpeg','-loglevel','error','-y','-i',f,'-af','silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,atempo='+str(max(1,min(1.15,SEC[name]/5)))+',loudnorm=I=-19:TP=-2,apad=pad_dur=0.25','-ar','44100','-ac','1','-b:a','64k',o],check=True)
    sec=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',o],capture_output=True,text=True).stdout)
    print('FILE',name,f'{sec:.2f}',base64.b64encode(open(o,'rb').read()).decode(),flush=True)
for k,x in [(k,x) for k,x in AR.items() if k[-1]==sys.argv[1]]:
    x=re.sub('[\u064c-\u0650\u0652]+(?=[.،!؟])','',x);ref=flat(subprocess.run(['espeak-ng','-v','ar','-q','--ipa',x],capture_output=True,text=True).stdout);c=[]
    for s in '12':
        f=f'out/ar-{k}-{s}.wav';h=hear(f);c.append((lev(ref,h)/len(ref),f,''.join(h)))
    c.sort();print('PICK',k,[(round(a,2),f[-5]) for a,f,_ in c],''.join(ref),c[0][2]);give('ar-'+k,c[0][1])

