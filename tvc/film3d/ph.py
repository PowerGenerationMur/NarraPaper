"""Download CC0 assets from Poly Haven. ph.py model:NAME@1k tex:NAME@2k hdri:NAME@2k ..."""
import json,os,sys,urllib.request as u
from concurrent.futures import ThreadPoolExecutor
H={'User-Agent':'Mozilla/5.0 asset-fetch'}
def get(x): return u.urlopen(u.Request(x,headers=H),timeout=90).read()
jobs=[]
for a in sys.argv[1:]:
    k,r=a.split(':'); n,res=r.split('@'); f=json.loads(get(f'https://api.polyhaven.com/files/{n}'))
    if k=='hdri': jobs.append((f['hdri'][res]['hdr']['url'],f'dl/hdri/{n}.hdr'))
    if k=='tex':
        for m,o in (('Diffuse','diff'),('nor_gl','nor'),('Rough','rough'),('Displacement','disp'),('Metal','metal')):
            if m in f: q=f[m].get(res) or list(f[m].values())[0]; q=q.get('jpg') or q.get('png'); jobs.append((q['url'],f'dl/tex/{n}_{o}.'+q['url'].rsplit('.',1)[1]))
    if k=='model':
        g=f['gltf'][res]['gltf']; jobs.append((g['url'],f'dl/model/{n}/{n}.gltf')); jobs+=[(v['url'],f'dl/model/{n}/{p}') for p,v in g['include'].items()]
def one(j):
    if os.path.exists(j[1]): return
    b=get(j[0]); os.makedirs(os.path.dirname(j[1]),exist_ok=True); open(j[1],'wb').write(b)
with ThreadPoolExecutor(8) as p: list(p.map(one,jobs))
