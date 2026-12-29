"""The light bump seen from the side: two real cars on a road that passes, a camera that follows, and cartoon stars. bump(s) gives one picture."""
import cv2, numpy as np, math
from functools import lru_cache
from cars import cut
W, H = 1080, 1920; PPM = 400; HIT = 1.55; END = 6.0
ease = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, x))); mix = lambda a, b, k: a + (b - a) * k
def out_elastic(x): return 0 if x <= 0 else 1 + 2 ** (-9 * x) * math.sin((x * 9 - .75) * 2 * math.pi / 3)
class Car:
    def __init__(o, p, length, wheels, rim, tyre, turn=0., thr=250):
        im, a, w, rim, tyre = cut(p, length, wheels, rim, tyre, thr); o.P = 60; h, wd = a.shape
        if turn: M = cv2.getRotationMatrix2D(w[0], turn, 1); im = cv2.warpAffine(im, M, (wd, h), borderValue=(1, 1, 1)); a = cv2.warpAffine(a, M, (wd, h)); w = [tuple(M @ [*q, 1]) for q in w]
        o.w, o.rim, o.tyre, o.h, o.wd = w, rim, tyre, h, wd; yy, xx = np.mgrid[0:h, 0:wd]; o.gy = max(np.flatnonzero(a[:, int(q[0])] > .5).max() for q in w)
        T = np.zeros((h, wd), 'float32')
        for x, y in w: T = np.maximum(T, np.clip(tyre + .5 - np.hypot(xx - x, yy - y), 0, 1)); T = np.maximum(T, ((abs(xx - x) < tyre * 1.05) & (yy > y + tyre * .45)).astype('float32'))
        o.R = [im[int(y - rim - 2):int(y + rim + 3), int(x - rim - 2):int(x + rim + 3)].copy() for x, y in w]
        o.ty = np.dstack([im, T * a]); b = np.dstack([im, a * (1 - T)]); well = np.zeros((h, wd), 'float32')
        for x, y in w: well = np.maximum(well, np.clip(tyre * 1.12 - np.hypot(xx - x, yy - y), 0, 1) * (yy < y + tyre * .35))
        o.well = np.dstack([np.full((h, wd, 3), .03, 'float32'), well * cv2.erode(a, np.ones((9, 9)))]); o.body = b
        for q in (o.ty, o.body, o.well): q[..., :3] *= q[..., 3:]
A = Car('work/clips/873704293.jpg', 4.35, [(1432, 1572), (5103, 1607)], 352, 432)
B = Car('work/clips/732616061.jpg', 4.75, [(1034, 1427), (2600, 1409)], 136, 212, .66)
# The driver behind the glass, lit by his phone.
def driver(c):
    b = c.body; k = 4.35 * 400 / 5720; f = lambda x, y: (int((x - 145) * k + 60), int((y - 165) * k + 60)); g = np.zeros(b.shape[:2], 'float32'); cv2.ellipse(g, f(3230, 560), (int(150 * k), int(185 * k)), 8, 0, 360, 1, -1); cv2.ellipse(g, f(3130, 960), (int(330 * k), int(260 * k)), 0, 0, 360, 1, -1); g = cv2.GaussianBlur(g, (0, 0), 2.5); y = b[..., :3].mean(2); glass = ((y > .20) & (y < .42) & (np.ptp(b[..., :3], 2) < .06)).astype('uint8'); glass = cv2.morphologyEx(glass, cv2.MORPH_OPEN, np.ones((9, 9))); glass = cv2.GaussianBlur(glass.astype('float32'), (0, 0), 1); h, w = y.shape; yy, xx = np.mgrid[0:h, 0:w]
    sky = np.clip(1.1 - (yy - 60) / 190 + .25 * np.sin(xx / 90.), 0, 1)[..., None] * np.float32([.42, .36, .32]) * .8; px, py = f(3560, 830); glow = np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / 60 ** 2)[..., None]; n = np.float32([.17, .16, .16]) * (1 - g[..., None] * .75) + sky * .55 + glow * np.float32([.75, .55, .35]); b[..., :3] = b[..., :3] * (1 - glass[..., None]) + n * glass[..., None]
driver(A)
def crumple(c, im, k, side):  # The bumper gives way a little.
    if k <= 0: return im
    h, w = im.shape[:2]; x = np.arange(w, dtype='float32'); L = .55 * PPM; e = (w - c.P if side > 0 else c.P); u = np.clip(1 - np.abs(e - x) / L, 0, 1.2) * ((x > e - L) if side > 0 else (x < e + L)); yy = np.arange(h, dtype='float32')[:, None]; low = np.exp(-((yy - h * .62) / (h * .22)) ** 2); d = k * PPM * u[None] ** 1.5 * (.35 + .65 * low); return cv2.remap(im, x[None] + d * side * 1.0 + np.zeros((h, 1), 'float32'), yy + 5 * k * 10 * np.sin(x[None] / 13) * u[None], cv2.INTER_LINEAR)
@lru_cache(8)
def bent(n, k): c, s = ((A, 1), (B, -1))[n]; return [cv2.resize(q, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else q for f in (1, .5) for q in (crumple(c, c.body, k, s),)]
def put(im, sp, M, light=1.):  # M: pixels of the sprite to the picture
    a = cv2.warpAffine(sp, M, (W, H), flags=cv2.INTER_LINEAR); return im * (1 - a[..., 3:]) + a[..., :3] * light
# ---------- How they move: metres, seconds
def simulate():
    dt = 1 / 480; N = int(END / dt); xa, xb = 0., 4.35 + 6.2; va, vb = 8.6, 8.6; pa = pb = wa = wb = ha = wh = 0.; o = []; hit = None
    for i in range(N):
        t = i * dt; ab = -7.5 if t > .35 and vb > 0 else 0; aa = -8.5 if hit is None and xb - xa - 4.35 < 1.1 else 0
        if hit is not None: aa = -6.0 if va > 0 else 0; ab = -5.0 if vb > 0 else 0
        va = max(0, va + aa * dt); vb = max(0, vb + ab * dt)
        if hit is None and xb - xa <= 4.35: hit = t; m = (va * 1.1 + vb * 1.9) / 3; va, vb = m * .55, m * 1.12; wa -= 1.15; wb += .55; wh = 1.3
        ta = aa * .0045 if hit is None else (aa * .002); wa += (-(pa - ta) * 210 - wa * 7.5) * dt; pa += wa * dt; tb = ab * .003; wb += (-(pb - tb) * 170 - wb * 7) * dt; pb += wb * dt; wh -= 12 * dt; ha = max(0, ha + wh * dt); wh = 0 if ha <= 0 and wh < 0 else wh
        xa += va * dt; xb += vb * dt; o.append((xa, xb, pa, pb, ha, va, vb, aa, ab))
    return np.array(o), hit
S, H0 = simulate()
def warp(s):  # Slow motion around the touch; the touch falls at HIT.
    a = HIT - .22; b = HIT + .55; k = .38; t0 = H0 - .22 * k
    if s < a: return max(0, t0 - (a - s))
    if s < b: return t0 + (s - a) * k
    r = min(1, (s - b) / .35); return t0 + (b - a) * k + (s - b) * k + (1 - k) * (r * r / 2 * .35 if r < 1 else .175 + (s - b - .35))
def state(s): f = min(max(warp(s), 0) * 480, len(S) - 2); i = int(f); return S[i] * (1 - f + i) + S[i + 1] * (f - i)
BG = cv2.imread('work/clips/203336444.jpg'); BG = cv2.resize(BG, None, fx=.42, fy=.42, interpolation=cv2.INTER_AREA).astype('float32') / 255; BH, BW = BG.shape[:2]; BG2 = np.hstack([BG, BG[:, ::-1]]); YR, YG = 3000 * .42, 2520 * .42  # where the road and the wall begin
def back(cx, ppm, gy, v, cam_v):
    """The road, the rail and the town, each passing at its own speed."""
    z = ppm / 230; y = np.arange(H, dtype='float32'); hor = gy - 285 * z; rail = gy - 175 * z  # hor: top of the wall; rail: start of the road
    sy = np.where(y > rail, YR + (y - rail) / z * 1.02, np.where(y > hor, YG + (y - hor) / (rail - hor) * (YR - YG), YG - (hor - y) / z ** .5 * .98)); sy = np.abs(sy); L = 230 * .42; o = np.maximum(0, sy - (BH - 2)); o = L - np.abs(o % (2 * L) - L); sy = BH - 2 - o * (sy > BH - 2) - np.maximum(0, BH - 2 - sy) * (sy <= BH - 2)
    sp = np.where(y > rail, .62 + .48 * np.clip((y - rail) / (gy - rail), 0, 2), np.where(y > hor, .55, .035)); sc = np.where(y > rail, 1.02, np.where(y > hor, (YR - YG) / (rail - hor) * z, .98 * z ** .5)); sc2 = sc / z
    x = np.arange(W, dtype='float32') - W / 2; mx = (x[None] * sc2[:, None] + (cx * 230 * sp * sc)[:, None] + 900) % (2 * BW - 2); my = np.repeat(sy[:, None], W, 1); im = cv2.remap(BG2, mx.astype('float32'), my.astype('float32'), cv2.INTER_LINEAR)
    n = abs(cam_v) / 24 * .55 * ppm
    if n > 2:
        r0, h0 = int(max(0, min(H, rail))), int(max(0, min(H, hor)))
        if h0 < H: im[h0:r0] = cv2.blur(im[h0:r0], (max(1, int(n * .55)) | 1, 1)); im[r0:] = cv2.blur(im[r0:], (max(1, int(n)) | 1, 1))
    return im
YEL, RED, WHI, INK = (.25, .83, 1.), (.20, .24, .93), (.97, .99, 1.), (.10, .07, .07)
class Ink:  # Cartoon drawings with a dark outline
    def __init__(o): o.c = np.zeros((H, W, 4), 'float32')
    def poly(o, p, c, line=5, a=1.):
        q = (np.float32(p) * 16).astype(np.int32); x0, y0 = np.floor(np.min(p, 0) - line - 3).astype(int); x1, y1 = np.ceil(np.max(p, 0) + line + 3).astype(int); x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 <= x0 or y1 <= y0: return
        q = q - np.int32([x0 * 16, y0 * 16]); 
        for col, w in ((INK, line), (c, 0)):
            if col is INK and not line: continue
            m = np.zeros((y1 - y0, x1 - x0), 'uint8'); cv2.fillPoly(m, [q], 255, cv2.LINE_AA, 4)
            if w: cv2.polylines(m, [q], True, 255, int(w * 2), cv2.LINE_AA, 4)
            m = m.astype('float32')[..., None] / 255 * a; r = o.c[y0:y1, x0:x1]; r[..., :3] = r[..., :3] * (1 - m) + np.float32(col) * m; r[..., 3:] = r[..., 3:] * (1 - m) + m
    def on(o, im, dx=9, dy=12): sh = cv2.GaussianBlur(np.roll(o.c[..., 3], (dy, dx), (0, 1)), (0, 0), 7)[..., None] * .28; im = im * (1 - sh); return im * (1 - o.c[..., 3:]) + o.c[..., :3]
def star(x, y, r, a, n=5, k=.45, sx=1.): t = np.arange(2 * n) * math.pi / n + a - math.pi / 2; R = np.where(np.arange(2 * n) % 2 == 0, r, r * k); return np.stack([x + R * np.cos(t) * sx, y + R * np.sin(t)], 1)
def burst(x, y, r, a, n, seed, k=.62): g = np.random.default_rng(seed); t = np.arange(2 * n) * math.pi / n + a; R = np.where(np.arange(2 * n) % 2 == 0, r * g.uniform(.82, 1.18, 2 * n), r * k * g.uniform(.9, 1.1, 2 * n)); return np.stack([x + R * np.cos(t), y + R * np.sin(t)], 1)
def cloud(x, y, r, seed): t = np.linspace(0, 2 * math.pi, 72, endpoint=False); g = np.random.default_rng(seed); n = 6 + seed % 3; R = r * (.80 + .22 * np.abs(np.sin(t * n / 2 + g.uniform(0, 6)))); return np.stack([x + R * np.cos(t), y + R * np.sin(t) * .86], 1)
def ring(k, seed, *u): g = np.random.default_rng(seed); return [g.uniform(a, b, k) for a, b in u]
def cartoon(im, s, P, ppm):  # P: metres to pixels
    x = s - HIT; k = Ink(); xa, xb = state(s)[:2]; X = state(HIT)[1] + .02; z = ppm / 230; cx, cy = P(state(s)[1], .78)
    if x < 0: return im
    for i, (a, v, r, d) in enumerate(zip(*ring(9, 5, (-3.0, -.15), (1.2, 3.2), (.10, .19), (0, .10)))):  # dust
        u = x - d
        if 0 < u < 1.5: px, py = P(X + math.cos(a) * v * (1 - math.exp(-u * 2.2)) * .85, .28 + abs(math.sin(a)) * v * .28 * (1 - math.exp(-u * 2)) + .10 * u); k.poly(cloud(px, py, r * ppm * 1.5 * out_elastic(min(1, u * 2.2)) * (1 - ease((u - .8) / .7)), i), (.86, .93, .97), 4 * z)
    if x < .85:
        e = out_elastic(x / .42) * (1 - ease((x - .55) / .30)); a = .05 * math.sin(x * 40) * math.exp(-x * 6)
        if e > .01: k.poly(burst(cx, cy, 1.22 * ppm * e, a, 13, 3), WHI, 7 * z); k.poly(burst(cx, cy, .98 * ppm * e, a + .12, 12, 4), YEL, 5 * z); k.poly(burst(cx, cy, .62 * ppm * e, a - .1, 10, 7), (.15, .52, 1.), 5 * z); k.poly(burst(cx, cy, .30 * ppm * e, a, 8, 9), WHI, 0)
        for j in range(16):  # rays
            t = j * math.pi / 8 + .17; r0 = (1.15 + 2.2 * ease(x / .5)) * ppm; r1 = r0 + .75 * ppm * (1 - ease(x / .55)); w = .035 * ppm * (1 - ease(x / .55))
            if w > .5: c, n = math.cos(t), math.sin(t); k.poly([(cx + c * r0 - n * w, cy + n * r0 + c * w), (cx + c * r0 + n * w, cy + n * r0 - c * w), (cx + c * r1, cy + n * r1)], WHI, 3 * z)
    for i, (a, v, r, w) in enumerate(zip(*ring(11, 8, (-2.75, -.4), (2.4, 5.4), (.10, .20), (-7, 7)))):  # stars that fly
        u = x * .85; px, py = X + math.cos(a) * v * u * .62, .8 - math.sin(a) * v * u - 3.6 * u * u
        if py > -.1 and u > .02: k.poly(star(*P(px, py), r * ppm, w * u), (YEL, WHI, RED)[i % 3], 4 * z)
    for i, (a, v, w) in enumerate(zip(*ring(5, 21, (-2.6, -.6), (2.6, 4.4), (-14, 14)))):  # nuts
        u = x * .9; px, py = X + math.cos(a) * v * u * .7, .7 - math.sin(a) * v * u - 4.2 * u * u
        if py > -.05: q = P(px, py); t = np.arange(6) * math.pi / 3 + w * u; k.poly(np.stack([q[0] + .075 * ppm * np.cos(t), q[1] + .075 * ppm * np.sin(t)], 1), (.72, .70, .66), 3 * z); k.poly(np.stack([q[0] + .032 * ppm * np.cos(t), q[1] + .032 * ppm * np.sin(t)], 1), INK, 0)
    n = ease((x - .75) / .4) * (1 - ease((x - END + HIT) / .3))
    if n > 0:  # stars that turn above the roof
        o = [(x * 3.1 + i * 2 * math.pi / 5, i) for i in range(5)]; hx, hy = xa + 2.35, 1.62
        for t, i in sorted(o, key=lambda q: math.sin(q[0])): d = 1 + .28 * math.sin(t); k.poly(star(*P(hx + 1.0 * math.cos(t), hy - .17 * math.sin(t) + .05 * math.sin(x * 5 + i)), .17 * ppm * d * n, .3 * math.sin(x * 6 + i)), YEL if i % 2 == 0 else WHI, 4 * z * d)
        for i in range(4):  # steam from the bonnet
            u = ((x * .62 + i / 4) % 1); k.poly(cloud(*P(xa + 3.75 + .16 * math.sin(u * 7 + i), 1.05 + .95 * u), (.07 + .15 * u) * ppm * n * (1 - ease((u - .72) / .28)), i + 11), (.95, .97, .98), 3.5 * z)
    return k.on(im)
def bump(s, tight=1.):
    xa, xb, pa, pb, ha, va, vb, aa, ab = state(s); x = s - HIT; follow = ease((s - .15) / 1.2); c0 = mix(xa + 2.9, xa + 4.55, follow); vc = va
    ppm = mix(mix(350, 262, ease(s / HIT)), 158, ease((x - .25) / 1.5)); cx = mix(c0, xa + 3.45, ease((x - .1) / 1.4)); gy = mix(1300, 1250, ease((x - .2) / 1.5))
    if x > 0: j = math.exp(-x * 5); cx += .10 * j * math.sin(x * 47); gy += 34 * j * math.sin(x * 58 + 1); 
    global CAM; CAM = (ppm, cx, gy)
    im = back(cx, ppm, gy, 0, va if x < 0 else va * .5); P = lambda X, Y: (W / 2 + (X - cx) * ppm, gy - Y * ppm)
    for q, L in ((xa, 4.35), (xb, 4.75)):  # shadows
        px, py = P(q + L / 2, -.03); m = np.zeros((H // 4, W // 4), 'float32'); cv2.ellipse(m, (int(px / 4), int(py / 4)), (int(L * .50 * ppm / 4), max(1, int(.11 * ppm / 4))), 0, 0, 360, 1, -1); m = cv2.GaussianBlur(m, (0, 0), 3 * ppm / 230); im = im * (1 - .74 * cv2.resize(m, (W, H))[..., None])
    for n, (c, q, p, h, v) in enumerate(((B, xb, pb, 0, vb), (A, xa, pa, ha, va))):
        k = ppm / PPM; o = P(q, 0); base = np.array([[k, 0, o[0] - c.P * k], [0, k, o[1] - c.gy * k]]); f = np.float32
        def tilt(p, h, pivot): px, py = pivot; R = np.array([[math.cos(p), math.sin(p)], [-math.sin(p), math.cos(p)]]); T = R @ [-px, -py] + [px, py] + [0, -h * PPM]; return base @ np.vstack([np.column_stack([R, T]), [0, 0, 1]])
        mid = ((c.w[0][0] + c.w[1][0]) / 2, c.w[0][1]); back_up = tilt(-h * .30, 0, c.w[1]) if h else base; full = tilt(p - h * .30, 0, mid if not h else c.w[1]); im = put(im, c.well, f(full)); im = put(im, c.ty, f(back_up))
        for (wx, wy), r in zip(c.w, c.R):  # turning rims
            ang = -(q / (c.tyre / PPM)); d = v / 24 * .5 / (c.tyre / PPM); rr = c.rim; sz = r.shape[0]; acc = 0; m = 5 if d > .05 else 1
            for j in range(m): acc = acc + cv2.warpAffine(r, cv2.getRotationMatrix2D((sz / 2, sz / 2), math.degrees(ang - d * (j / max(1, m - 1) - .5)), 1), (r.shape[1], sz), borderMode=cv2.BORDER_REPLICATE)
            yy, xx = np.mgrid[0:sz, 0:r.shape[1]]; al = np.clip(rr - np.hypot(xx - sz / 2, yy - sz / 2), 0, 1).astype('float32')[..., None]; im = put(im, np.dstack([acc / m * al, al]), f(back_up @ np.array([[1, 0, wx - sz / 2], [0, 1, wy - sz / 2], [0, 0, 1]])))
        bk = CRUSH(n, s) if CRUSH else round(min(.11 if n else .06, max(0, x) * 2.5), 3) if x > 0 else 0; sp = bent(1 - n, bk); im = put(im, sp[0], f(full)) if k > .5 else put(im, sp[1], f(full @ np.diag([2, 2, 1])))
    tail = P(xb + .10, 1.06); br = 1. if (ab < 0 or x > 0) and x < .9 else 0
    if x >= .9: br = .9 * (ease(math.sin(x * 7.5) * 3 + .5))
    if br: g = np.exp(-((XX - tail[0]) ** 2 + (YY - tail[1]) ** 2) / (.17 * ppm) ** 2) + .30 * np.exp(-((XX - tail[0]) ** 2 + (YY - tail[1]) ** 2) / (.55 * ppm) ** 2); im = im + g[..., None] * np.float32([.06, .10, .95] if x < .9 else [.02, .42, 1.]) * br
    return im, lambda q: cartoon(q, s, P, ppm)
CRUSH = None
YY, XX = np.mgrid[0:H, 0:W].astype('float32')
if __name__ == '__main__':
    print('touch', H0, S[-1][:2]); r = []
    for s in (0, .8, 1.3, 1.55, 1.62, 1.75, 1.95, 2.3, 2.8, 3.4, 4.2, 5.2): im, f = bump(s); im = f(im); im = cv2.resize((np.clip(im, 0, 1) * 255).astype('uint8'), (360, 640), interpolation=3); cv2.putText(im, str(s), (6, 20), 0, .6, (0, 0, 255), 2); r.append(im)
    cv2.imwrite('work/z.jpg', np.vstack([np.hstack(r[:6]), np.hstack(r[6:])]))
