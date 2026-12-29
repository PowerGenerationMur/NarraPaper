"""Puts the rendered shots together. film7.py open KEY.pem | film7.py film SOUND.wav OUT.mp4
open: unseals tvc/film3d/frames/*.p7 into work/d7/<shot>-<frame>.png; shots rendered here lie there already."""
import sys, os, glob, json, subprocess, tarfile, io, tempfile
from concurrent.futures import ThreadPoolExecutor
from cut7 import cut
here = os.path.dirname(os.path.abspath(__file__)); D7 = here + '/work/d7'; os.makedirs(D7, exist_ok=True); K = cut(); T, LEN = K['T'], K['LEN']
def sh(*a, **k): return subprocess.run(a, check=True, **k)
def unseal(p, key):
    ok = D7 + '/.' + os.path.basename(p)
    if os.path.exists(ok): return
    raw = sh('openssl', 'smime', '-decrypt', '-binary', '-inform', 'DER', '-in', p, '-inkey', key, capture_output=True).stdout
    with tempfile.TemporaryDirectory() as d:
        t = tarfile.open(fileobj=io.BytesIO(raw)); [open(f'{d}/{n}', 'wb').write(t.extractfile(n).read()) for n in ('f.mp4', 'names.txt')]; names = open(d + '/names.txt').read().split(); sh('ffmpeg', '-v', 'error', '-i', d + '/f.mp4', '-pix_fmt', 'rgb48be', d + '/%04d.png'); g = sorted(glob.glob(d + '/[0-9]*.png')); assert len(g) == len(names), (p, len(g), len(names)); [os.replace(a, f'{D7}/{os.path.basename(b)}') if os.stat(d).st_dev == os.stat(D7).st_dev else sh('cp', a, f'{D7}/{os.path.basename(b)}') for a, b in zip(g, names)]
    open(ok, 'w').write(''); print(os.path.basename(p), len(names), flush=True)
OLD = ('C2_1-36.p7', 'C2_37-72.p7', 'F2_1-43.p7', 'F2_44-86.p7', 'F2_1-29.p7', 'F2_30-58.p7', 'F2_59-86.p7', 'B1_1-42.p7', 'B1_43-84.p7', 'C1_1-18.p7', 'C3_1-46.p7', 'B3_1-30.p7', 'D2_1-42.p7', 'D2_43-84.p7', 'F1_1-40.p7', 'F1_41-79.p7', 'F1_80-118.p7', 'F1_119-158.p7', 'G_1-35.p7', 'G_36-69.p7', 'G_70-104.p7')  # drawn again with finer water and light on his face
def missing(): return [f'{k}-{f:04d}' for k, n in LEN.items() for f in range(1, n + 1) if not os.path.exists(f'{D7}/{k}-{f:04d}.png')]
if sys.argv[1] == 'open':
    with ThreadPoolExecutor(3) as ex: list(ex.map(lambda p: unseal(p, sys.argv[2]), sorted(p for p in glob.glob(here + '/film3d/frames/*.p7') if os.path.basename(p) not in OLD)))
    m = missing(); print('missing', len(m), m[:6])
elif sys.argv[1] == 'film':
    assert not missing(), missing()[:9]; q = tempfile.mkdtemp(); n = 0
    for k, c in LEN.items():
        for f in range(1, c + 1): n += 1; os.symlink(f'{D7}/{k}-{f:04d}.png', f'{q}/{n:05d}.png')
    h = T['hit']; g = T['G']; e = T['total']; a = lambda s, d=.5: f'fade=in:st={g + s}:d={d}:alpha=1'
    # larger with Lanczos, a little crisper, a breath of light around bright things, fine grain; a flash at the blow; black between the news and the old days
    fc = f"""[0]scale=1080:1920:flags=lanczos+accurate_rnd,format=gbrp10le,cas=.42,split[a][b];[b]scale=270:480,lutrgb=r='clip((val-700)*2.2,0,1023)':g='clip((val-700)*2.2,0,1023)':b='clip((val-700)*2.2,0,1023)',gblur=11,scale=1080:1920:flags=bicubic[c];[a][c]blend=all_mode=screen:all_opacity=.30,vignette=PI/9:eval=init,format=yuv444p10le,noise=c0s=5:c0f=t+u,
eq=brightness='.34*between(t,{h - .005},{h + .035})+.12*between(t,{h + .036},{h + .08})':eval=frame,fade=in:st=0:d=0.35,fade=out:st={T['E0'] - .30}:d=0.28:enable='between(t,{T['E0'] - .31},{T['E0'] - .001})',fade=out:st={e - .55}:d=0.5:enable='gte(t,{e - .56})'[v];
[1]format=yuva444p,{a(.15)}[c1];[2]format=yuva444p,{a(1.0)}[c2];[3]format=yuva444p,{a(1.7)}[c3];[v][c1]overlay=y='-26*pow(max(0,1-(t-{g + .15})/.7),3)':enable='gte(t,{g + .1})'[x];[x][c2]overlay=y='20*pow(max(0,1-(t-{g + 1.0})/.7),3)':enable='gte(t,{g + .9})'[y];[y][c3]overlay=enable='gte(t,{g + 1.6})',fade=out:st={e - .42}:d=0.38,format=yuv420p[o]"""
    W = here + '/work/c7'; sh('ffmpeg', '-v', 'error', '-stats', '-y', '-framerate', '24', '-i', q + '/%05d.png', *sum((['-loop', '1', '-framerate', '24', '-i', f'{W}/c{i}.png'] for i in (1, 2, 3)), []), '-i', sys.argv[2], '-filter_complex', fc.replace('\n', ''), '-map', '[o]', '-map', '4:a', '-t', f'{e:.4f}', '-af', 'alimiter=limit=0.80:level=0', '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '14M', '-bufsize', '28M', '-tune', 'film', '-movflags', '+faststart', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '320k', sys.argv[3])
