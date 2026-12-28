"""The accident of the fourth film: the same two cars, with what a real bump throws up: glass, splinters, dust, bent metal, steam."""
from bump3 import *
import bump3 as M3
def bend(c, im, k, side):
    """The front gives way: the nose is pushed back, the bonnet rises in a fold."""
    if k <= 0: return im
    h, w = im.shape[:2]; x = np.arange(w, dtype='float32')[None]; y = np.arange(h, dtype='float32')[:, None]; e = w - c.P if side > 0 else c.P; q = (e - x) * side / PPM  # metres from the bumper
    L = .95; u = np.clip(1 - q / L, 0, 1.3) * (q > -.4); low = .55 + .45 * np.exp(-((y - h * .60) / (h * .25)) ** 2); dx = k * PPM * u ** 1.35 * low * side; top = np.clip((h * .60 - y) / (h * .10), 0, 1); f = k / .24 * (side > 0); fold = np.exp(-((q - .62) / .20) ** 2) * .115 - np.exp(-((q - .16) / .13) ** 2) * .035; dy = fold * f * PPM * top + f * 5 * np.sin(q * 34 + y / 37) * u * .8
    o = cv2.remap(im, (x + dx).astype('float32'), (y + dy).astype('float32') + 0 * x.astype('float32'), cv2.INTER_LINEAR); crease = (np.exp(-((q - .40 - .03 * np.sin(y / 23)) / .022) ** 2) + .8 * np.exp(-((q - .80 + .04 * np.sin(y / 31)) / .025) ** 2) + .7 * np.exp(-((q - .20 + .05 * np.sin(y / 17)) / .018) ** 2)) * f * np.clip((h * .74 - y) / (h * .05), 0, 1) * (u > 0); lite = np.exp(-((q - .46) / .03) ** 2) * f * .25 * top; o[..., :3] = o[..., :3] * np.clip(1 - .30 * crease, 0, 1)[..., None] + (lite * o[..., 3])[..., None] * .4; return o
def _bent(n, k): c, s = ((A, 1), (B, -1))[n]; return [cv2.resize(q, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else q for f in (1, .5) for q in (bend(c, c.body, k, s),)]
M3.bent = lru_cache(10)(_bent)
def crush(n, s):  # n 1: his car, 0: the one in front
    i = int(max(0, warp(s) - M3.H0) * 480); j = min(len(M3.S) - 1, int(M3.H0 * 480) + i); d = float(DEEP[j]); return round(min(.30, d * .72), 2) if n else round(min(.10, d * .26), 2)
M3.CRUSH = crush
def simulate():
    dt = 1 / 480; N = int(END / dt); xa, xb = 0., 4.35 + 6.9; va, vb = 12.5, 12.5; pa = pb = wa = wb = ha = wh = 0.; o = []; hit = None; deep = []; dm = 0.; J = .095
    for i in range(N):
        t = i * dt; ab = -8.0 if t > .35 and vb > 0 else 0; aa = -8.5 if hit is None and xb - xa - 4.35 < 1.9 else 0
        if hit is not None:
            if t - hit < J: aa, ab = (m * .97 - v0) / J, (m * 1.06 - v1) / J  # metal against metal
            else: aa = -7.0 if va > 0 else 0; ab = -5.8 if vb > 0 else 0
        va = max(0, va + aa * dt); vb = max(0, vb + ab * dt)
        if hit is None and xb - xa <= 4.35: hit = t; v0, v1 = va, vb; m = (va * 1.1 + vb * 1.9) / 3; wa -= 1.05; wb += .50; wh = 1.0; print('speeds', round(va, 1), round(vb, 1))
        ca = max(aa, -9); ta = ca * .0050 if hit is None else ca * .002; wa += (-(pa - ta) * 210 - wa * 7.5) * dt; pa += wa * dt; tb = min(9, ab) * .003; wb += (-(pb - tb) * 170 - wb * 7) * dt; pb += wb * dt; wh -= 12 * dt; ha = max(0, ha + wh * dt); wh = 0 if ha <= 0 and wh < 0 else wh
        xa += va * dt; xb += vb * dt; o.append((xa, xb, pa, pb, ha, va, vb, aa, ab)); dm = max(dm, xa + 4.35 - xb if hit is not None else 0); deep.append(dm)
    return np.array(o), hit, deep
M3.S, M3.H0, DEEP = simulate(); print('deep', round(DEEP[-1], 2))
H0 = M3.H0
g = np.random.default_rng(12); NP_ = 170
KIND = g.choice(4, NP_, p=[.25, .27, .11, .37])  # splinters: black plastic, white paint, orange and red glass, clear glass
ANG = g.uniform(-3.0, -.15, NP_); SPD = g.gamma(2.6, 1.05, NP_); SIZE = np.where(KIND == 3, g.uniform(.010, .032, NP_), g.gamma(2.0, .013, NP_).clip(.009, .058)); SPIN = g.uniform(-22, 22, NP_); Y0 = g.uniform(.35, .85, NP_); DEL = g.uniform(0, .05, NP_); SHAPE = [np.stack([np.cos(t), np.sin(t) * g.uniform(.3, .9)], 1) * g.uniform(.6, 1.1, (len(t), 1)) for t in (np.sort(g.uniform(0, 2 * math.pi, g.integers(3, 7))) for _ in range(NP_))]
COL = np.float32([[.13, .13, .14], [.86, .87, .88], [.10, .22, .85], [.95, .97, .98]]); DEPTH = g.uniform(-.25, .55, NP_)
def fly(i, u):  # where a splinter is, u seconds after the touch: it falls, jumps twice, lies still
    vx, vy = math.cos(ANG[i]) * SPD[i] + 2.6, -math.sin(ANG[i]) * SPD[i] * .95; x, y, sp = 0., Y0[i], 1.
    for j in range(4):
        T = (vy + math.sqrt(vy * vy + 2 * 9.8 * max(0, y))) / 9.8
        if u < T: return x + vx * u, y + vy * u - 4.9 * u * u, sp
        x += vx * T; u -= T; vy = (9.8 * T - vy) * .32 if j == 0 else (9.8 * T - vy) * .25; y = 0; vx *= .5; sp *= .4
        if vy < .25: break
    k = 1 - math.exp(-u * 6); return x + vx * .12 * k, 0., 0.
@lru_cache(6)
def puffim(i): a = cv2.imread(f'work/f/puff/t/{max(0, min(330, i)):04d}.jpg', 0).astype('float32') / 255; return np.clip(a[200:830, 230:1500] * 2.0, 0, 1)
@lru_cache(3)
def glassim(i): a = cv2.imread(f'work/f/glass/t/{max(0, min(269, i)):04d}.jpg').astype('float32') / 255; a = cv2.resize(a, (1280, 720), interpolation=cv2.INTER_AREA); yy, xx = np.mgrid[0:720, 0:1280].astype('float32'); return a * (np.clip(np.minimum(np.minimum(xx, 1279 - xx) / 260, np.minimum(yy, 719 - yy) / 160), 0, 1) ** 1.5)[..., None]
def smoke(im, i, cx, cy, wd, k, col=(.80, .82, .84), rot=0., asp=1.):
    if k <= .004: return im
    a = puffim(int(i)); h, w = a.shape; s = wd / w; c, n = math.cos(rot), math.sin(rot); M = np.float32([[c * s, -n * s * asp, 0], [n * s, c * s * asp, 0]]); M[:, 2] = [cx, cy] - M[:, :2] @ [w / 2, h / 2]; m = cv2.warpAffine(cv2.GaussianBlur(a, (0, 0), 1.2), M, (W, H))[..., None] * k; return im * (1 - m) + np.float32(col) * m
def real(im, s, P, ppm):
    u = warp(s) - H0; xa, xb, *_ = state(s); X = M3.S[int(H0 * 480)][1]
    xh = [M3.S[min(len(M3.S) - 1, max(0, int((H0 + u - d) * 480)))][0] for d in (0, .05, .10, .16, .23, .31, .40)]
    for j, x0 in enumerate(xh):  # tyres that smoke while he brakes
        age = (0, .05, .10, .16, .23, .31, .40)[j]; born = u - age
        if -.26 < born < .22:
            for wx in (.98, 3.72): px, py = P(x0 + wx - .15 - .5 * age, .10 + .35 * age); im = smoke(im, 25 + j * 14, px, py, (.55 + 2.0 * age) * ppm, .34 * (1 - age / .45), (.88, .88, .87))
    if u < 0: return im
    q = P(X + .9 * (1 - math.exp(-u * 2.5)), .62)
    im = smoke(im, 4 + u * 62, P(X + .7 * (1 - math.exp(-u * 3)), .30)[0], P(0, .33 + .10 * u)[1], (1.3 + 2.6 * (1 - math.exp(-u * 3.2))) * ppm, .80 * min(1, u / .03) * math.exp(-u * 1.05), (.76, .81, .85))
    if u < 1.0:  # the real glass
        a = glassim(int(27 + u * 75)); s2 = 3.6 * ppm / 1280; M = np.float32([[s2, 0, q[0] - 640 * s2], [0, s2, q[1] - 330 * s2]]); m = cv2.warpAffine(a, M, (W, H)); im = 1 - (1 - np.clip(im, 0, 1)) * (1 - np.clip(m * 1.5 * (1 - ease((u - .5) / .5)), 0, 1)) if False else im + m * .95 * (1 - ease((u - .5) / .5))
    c = np.zeros((H, W, 4), 'float32'); sh = np.zeros((H, W), 'float32'); e = .5 / 24 * (.38 if s < HIT + .55 else 1)
    for i in range(NP_):
        v = u - DEL[i]
        if v <= 0: continue
        (x1, y1, sp), (x0, y0, _) = fly(i, v), fly(i, max(0, v - e)); z = -DEPTH[i] * .25; a = SPIN[i] * min(v, .9) * max(sp, .2) if sp else SPIN[i]; px, py = P(X + x1, y1 + z); qx, qy = P(X + x0, y0 + z); r = SIZE[i] * ppm
        if not (-40 < px < W + 40 and -40 < py < H + 40): continue
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); p = SHAPE[i] @ R.T * max(r, 1.1); hull = cv2.convexHull(np.float32(np.vstack([p + [px, py], p + [qx, qy]])))[:, 0]; L = math.hypot(px - qx, py - qy); al = float(np.clip(1.6 * r / (r + L * .5 + .1), .18, 1)); gl = (.55 + .45 * abs(math.sin(a * 2.3 + i))) if KIND[i] == 3 else 1
        cv2.fillPoly(c, [(hull * 16).astype(int)], [*map(float, COL[KIND[i]] * gl * al), al], cv2.LINE_AA, 4); gx, gy = P(X + x1, z); cv2.ellipse(sh, (int(gx), int(gy)), (max(1, int(r * 1.1)), max(1, int(r * .3))), 0, 0, 360, float(.5 * math.exp(-y1 * 3)), -1)
    im = im * (1 - cv2.GaussianBlur(sh, (0, 0), 1.6)[..., None]); c = cv2.GaussianBlur(c, (0, 0), .7); im = im * (1 - c[..., 3:]) + c[..., :3]
    if u > .5:  # steam from the bent bonnet
        k = ease((u - .5) / .8)
        for j in range(3): v = (u * .36 + j / 3) % 1; im = smoke(im, 70 + 150 * v, *P(xa + 3.62 + .12 * v + .05 * math.sin(j * 4), .98 + .85 * v), (.45 + 1.1 * v) * ppm, .42 * k * math.sin(math.pi * v) ** .8, (.95, .95, .94), rot=-1.45 + .25 * j)
    return im
def bump(s): im, _ = M3.bump(s); xa, xb = state(s)[:2]; ppm, cx, gy = M3.CAM; return real(im, s, lambda X, Y: (W / 2 + (X - cx) * ppm, gy - Y * ppm), ppm)
if __name__ == '__main__':
    r = []
    for s in (1.45, 1.55, 1.6, 1.65, 1.7, 1.8, 1.95, 2.15, 2.4, 2.8, 3.3, 4.2): im = bump(s); im = cv2.resize((np.clip(im, 0, 1) * 255).astype('uint8'), (360, 640), interpolation=3); cv2.putText(im, str(s), (6, 20), 0, .6, (0, 0, 255), 2); r.append(im)
    cv2.imwrite('work/z.jpg', np.vstack([np.hstack(r[:6]), np.hstack(r[6:])]))
