"""The chosen takes of the two young men, split at their pauses. pick6.py (reads work/v6, writes work/voice/f)"""
import soundfile as sf, numpy as np, glob, json
def load(v): a, r = sf.read(glob.glob(f'work/v6/*/out/{v}.flac')[0]); return (a if a.ndim == 1 else a.mean(1)), r
def parts(a, r, least):  # where the voice is, between pauses
    h = int(r * .01); e = np.array([np.sqrt((a[i:i + h] ** 2).mean()) for i in range(0, len(a) - h, h)]); q = e > e.max() * .025; o = []; s = None; c = 0
    for j, x in enumerate(np.r_[q, np.zeros(int(least * 100) + 1, bool)]):
        if x: s = j if s is None else s; c = 0; z = j
        elif s is not None:
            c += 1
            if c > least * 100: o.append((max(0, s - 3) * .01, (z + 9) * .01)); s = None
    return [p for p in o if p[1] - p[0] > .25]
def cut(a, r, ps, gap):
    o = []
    for i, (s, z) in enumerate(ps):
        q = a[int(s * r):int(z * r)].copy(); n = int(.012 * r); m = int(.06 * r); q[:n] *= np.linspace(0, 1, n); q[-m:] *= np.linspace(1, 0, m); o.append(q); i < len(ps) - 1 and o.append(np.zeros(int(gap[i] * r)))
    return np.concatenate(o)
if __name__ == '__main__':
    J = json.load(open('voice6.json')); a, r = load(J['a']); p = parts(a, r, .16); print('a', [(round(x, 2), round(y, 2)) for x, y in p]); i = J['a_parts']
    for k, (x, y) in i.items(): sf.write(f'work/voice/f/{k}.wav', cut(a, r, p[x:y], [.16] * 9), r); print(k, sf.info(f'work/voice/f/{k}.wav').duration)
    a, r = load(J['b']); p = parts(a, r, .16); print('b', [(round(x, 2), round(y, 2)) for x, y in p])
    for k, (x, y) in J['b_parts'].items(): sf.write(f'work/voice/f/{k}.wav', cut(a, r, p[x:y], J['b_gaps']), r); print(k, sf.info(f'work/voice/f/{k}.wav').duration)
