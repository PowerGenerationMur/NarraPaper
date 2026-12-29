"""The car in front (clip hway) becomes dark, as the one of the accident is. Makes work/f/hwayd (frames 50 to 160) and work/ahead.json."""
import cv2, numpy as np, json, os
from multiprocessing import Pool
B = (1794, 1177, 1996, 1354); I0 = 88; P = np.float32([(25, 12), (40, 2), (150, 2), (168, 14), (188, 62), (196, 96), (194, 150), (180, 150), (180, 176), (165, 176), (163, 150), (26, 150), (26, 177), (4, 177), (2, 150), (0, 100), (8, 62)])
g = lambda i: cv2.imread(f'work/f/hway/t/{i:04d}.jpg')
def track():
    o = {I0: (float(B[0]), float(B[1]), 1.)}
    for rg in (range(I0 + 1, 161), range(I0 - 1, 49, -1)):
        x, y, s = o[I0]; T0 = g(I0)[B[1] - 8:B[3] + 4, B[0] - 8:B[2] + 8]
        for i in rg:
            a = g(i)[1050:1500, 1500:2300]; best = None
            for ds in (.985, 1., 1.015):
                z = np.clip(s * ds, .6, 1.6); t = cv2.resize(T0, None, fx=z, fy=z); r = cv2.matchTemplate(a, t, cv2.TM_CCOEFF_NORMED); _, v, _, p = cv2.minMaxLoc(r)
                if best is None or v > best[0] + .002: best = (v, p[0] + 1500 + 8 * z, p[1] + 1050 + 8 * z, z)
            v, x, y, s = best; o[i] = (x, y, float(s))
            if i % 20 == 0: print(i, [round(float(q), 2) for q in best])
    k = sorted(o); q = np.array([o[i] for i in k]); w = np.exp(-np.arange(-4, 5) ** 2 / 6.); w /= w.sum(); pd = np.pad(q, ((4, 4), (0, 0)), 'edge'); q = np.stack([(pd[j:j + 9] * w[:, None]).sum(0) for j in range(len(q))]); return {i: q[j].tolist() for j, i in enumerate(k)}
def one(a):
    i, (x, y, s) = a; im = g(i).astype('float32') / 255; m = np.zeros(im.shape[:2], 'uint8'); cv2.fillPoly(m, [((P * s + (x, y)) * 16).astype(int)], 255, cv2.LINE_AA, 4); m = cv2.GaussianBlur(m, (0, 0), 1.6).astype('float32')[..., None] / 255; Y = im.mean(2, keepdims=True); sat = im.max(2, keepdims=True) - im.min(2, keepdims=True); k = m * (1 - np.clip((sat - .30) / .15, 0, 1)); d = (Y ** 1.25) * .42 * np.float32([1.10, 1.0, .94]); cv2.imwrite(f'work/f/hwayd/t/{i:04d}.jpg', (np.clip(im * (1 - k) + d * k, 0, 1) * 255).astype('uint8'), [1, 95])
if __name__ == '__main__':
    os.makedirs('work/f/hwayd/t', exist_ok=True); os.path.lexists('work/f/hwayd/w') or os.symlink('t', 'work/f/hwayd/w'); t = track(); json.dump(t, open('work/ahead.json', 'w')); Pool(4).map(one, t.items())
