"""The two cars of the bump, cut out of their photos: body, tyres and turning rims apart. 400 pixels are one metre."""
import cv2, numpy as np, json
def cut(p, length, wheels, rim, tyre, thr):
    im = cv2.imread(p); g = (im.min(2) < thr).astype('uint8'); g = cv2.morphologyEx(g, cv2.MORPH_CLOSE, np.ones((9, 9))); c = max(cv2.findContours(g, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea); a = np.zeros(g.shape, 'uint8'); cv2.drawContours(a, [c], -1, 255, -1); a = cv2.erode(a, np.ones((5, 5)))
    x, y, w, h = cv2.boundingRect(a); k = length * 400 / w; P = 60; M = np.float32([[k, 0, P - x * k], [0, k, P - y * k]]); S = (int(w * k) + 2 * P, int(h * k) + 2 * P); im = cv2.warpAffine(cv2.GaussianBlur(im, (0, 0), max(.01, .45 / k)), M, S, borderValue=(255,) * 3); a = cv2.warpAffine(cv2.GaussianBlur(a, (0, 0), max(.01, .5 / k)), M, S).astype('float32') / 255
    W = [((cx - x) * k + P, (cy - y) * k + P) for cx, cy in wheels]; return im.astype('float32') / 255, a, W, rim * k, tyre * k
def refine(p, wheels, r):
    g = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2GRAY).astype('float32'); o = []
    for cx, cy in wheels:  # The dark ring of the tyre gives the middle.
        best = None
        for q in np.arange(r[0], r[1], 6):
            t = np.linspace(0, 2 * np.pi, 180); 
            for dx in range(-60, 61, 6):
                for dy in range(-60, 61, 6):
                    f = lambda R: g[(cy + dy + R * np.sin(t)).astype(int).clip(0, g.shape[0] - 1), (cx + dx + R * np.cos(t)).astype(int)]
                    s = np.median(abs(f(q - 8) - f(q + 8)));
                    if best is None or s > best[0]: best = (s, cx + dx, cy + dy, q)
        o.append(best)
    return o
if __name__ == '__main__':
    print(refine('work/clips/873704293.jpg', [(1453, 1600), (5053, 1600)], (300, 390))); print(refine('work/clips/732616061.jpg', [(1040, 1400), (2598, 1382)], (110, 190)))
