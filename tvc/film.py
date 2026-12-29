"""The advert, frame by frame. film.py LANG wide|tall still T,T,... OUT.jpg | film.py LANG wide|tall part FROM TO OUT.mp4"""
import sys, os, json, math, subprocess
import cv2, numpy as np, OpenEXR
from functools import lru_cache
from cut import cut
cv2.setNumThreads(1)
lang, shape, mode = sys.argv[1:4]; K = cut(lang); T, V, D = K['T'], K['V'], K['D']; FPS = 24; TALL = shape == 'tall'; W, H = (1080, 1920) if TALL else (1920, 1080); rng = np.random.default_rng(3)
clamp = lambda x, a=0., b=1.: max(a, min(b, x)); ease = lambda x: (lambda x: x * x * (3 - 2 * x))(clamp(x)); out3 = lambda x: 1 - (1 - clamp(x)) ** 3; ramp = lambda x, a, b: clamp((x - a) / (b - a)); mix = lambda a, b, k: a + (b - a) * k
N = {k: len(os.listdir(f'work/f/{k}/w')) for k in os.listdir('work/f')}
@lru_cache(24)
def raw(clip, i): return cv2.imread(f'work/f/{clip}/{"t" if TALL else "w"}/{max(0, min(N[clip] - 1, int(i))):04d}.jpg')
def cam(clip, i, cx=.5, cy=.5, z=1., rot=0., blend=1, step=1, sx=1., pre=None, border=cv2.BORDER_REFLECT_101):
    """The picture of a clip that a camera sees: its middle, how near, how tilted. Several frames in one make the blur of speed."""
    im = raw(clip, i) if blend == 1 else np.mean([raw(clip, i + k * step).astype('float32') for k in range(blend)], 0)
    if pre: im = pre(im)
    return look(im, cx, cy, z, rot, sx, border)
def look(im, cx=.5, cy=.5, z=1., rot=0., sx=1., border=cv2.BORDER_REFLECT_101, size=None):
    w, h = size or (W, H); ih, iw = im.shape[:2]; s = max(w / (iw * sx), h / ih) * z; vw, vh = w / (iw * sx * s), h / (ih * s); cx, cy = clamp(cx, vw / 2, 1 - vw / 2) if vw < 1 else .5, clamp(cy, vh / 2, 1 - vh / 2) if vh < 1 else .5
    c, n = math.cos(math.radians(rot)), math.sin(math.radians(rot)); s2 = s * (1 + abs(n) * (1.2 if w > h else 2.0)); a = np.array([[c * s2 * sx, -n * s2, 0], [n * s2 * sx, c * s2, 0]]); a[:, 2] = np.array([w / 2, h / 2]) - a[:, :2] @ [cx * iw, cy * ih]
    return cv2.warpAffine(im, a, (w, h), flags=cv2.INTER_AREA if s2 < .6 else cv2.INTER_LINEAR, borderMode=border).astype('float32') / (255 if im.dtype == np.uint8 or im.max() > 4 else 1)
def rush(im, k, cx=.5, cy=.5, n=0):  # The blur of rushing forward.
    if k < .004: return im
    n = n or int(np.clip(k * W / 2 / 9, 7, 34)); o = im.copy()
    for j in range(1, n): s = 1 + k * j / n; o += cv2.warpAffine(im, np.array([[s, 0, cx * W * (1 - s)], [0, s, cy * H * (1 - s)]]), (W, H), borderMode=cv2.BORDER_REFLECT_101)
    return o / n
def smear(im, dx, dy):
    if abs(dx) + abs(dy) < 1: return im
    n = int(np.clip(math.hypot(dx, dy) / 7, 7, 36))
    return sum(cv2.warpAffine(im, np.float32([[1, 0, dx * (j / (n - 1) - .5)], [0, 1, dy * (j / (n - 1) - .5)]]), (W, H), borderMode=cv2.BORDER_REFLECT_101) for j in range(n)) / n
def wob(t, seed, f=1.): return sum(math.sin(t * f * w * 2 * math.pi + seed * p) * a for w, p, a in ((.31, 1.7, .5), (.83, 2.9, .3), (1.9, 5.1, .14), (3.7, 7.7, .06)))
def shake(im, t, amp, rot=1.):  # amp: a part of the height
    if amp < 1e-4: return im
    f = 6.5; dx, dy, r = wob(t, 3, f) * amp * H, wob(t, 8, f) * amp * H, wob(t, 13, f) * amp * 40 * rot; s = 1 + amp * 2.4; m = cv2.getRotationMatrix2D((W / 2, H / 2), r, s); m[:, 2] += (dx, dy); return cv2.warpAffine(im, m, (W, H), borderMode=cv2.BORDER_REFLECT_101)
LUM = np.float32([.114, .587, .299])
def grade(im, sat=1., con=1., gain=(1, 1, 1), lift=(0, 0, 0), gamma=1., mid=.42):  # gain and lift are blue, green, red
    y = (im @ LUM)[..., None]; im = y + (im - y) * sat; im = np.maximum(0, im) ** gamma; im = (im - mid) * con + mid; return im * np.float32(gain) + np.float32(lift)
TODAY = dict(sat=.92, con=1.16, gain=(1.05, 1.0, .97), lift=(.012, .004, -.008)); GOLD = dict(sat=1.02, con=1.06, gain=(.80, .97, 1.10), lift=(.022, .022, .035), gamma=.97)
yy, xx = np.mgrid[0:H, 0:W].astype('float32'); R2 = ((xx - W / 2) / W) ** 2 * (1 if not TALL else .8) + ((yy - H / 2) / H) ** 2; VIG = (1 - 1.15 * np.clip(R2 - .10, 0, 1))[..., None]
GR = [cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype('float32'), (0, 0), .7)[..., None] * 1.6 for _ in range(7)]
def bloom(im, k=.35, th=.72, s=26, tint=(.75, .88, 1.1)):
    q = cv2.resize(np.maximum(0, im - th), (W // 4, H // 4), interpolation=cv2.INTER_AREA); q = cv2.GaussianBlur(q, (0, 0), s / 4) + .6 * cv2.GaussianBlur(q, (0, 0), s); return im + cv2.resize(q, (W, H)) * k * np.float32(tint)
def pic(name): return _pic(name)
@lru_cache(40)
def _pic(name): a = cv2.imread(f'work/a/{name}.png', -1).astype('float32') / 255; a = a if a.shape[2] == 4 else np.dstack([a, np.ones(a.shape[:2], 'float32')]); a[..., :3] *= a[..., 3:]; return a
def over(im, name, k=1., z=1., dx=0, dy=0, blur=0., cy=.5):
    if k <= .002: return im
    a = pic(name)
    if z != 1 or dx or dy: m = np.float32([[z, 0, W / 2 * (1 - z) + dx], [0, z, H * cy * (1 - z) + dy]]); a = cv2.warpAffine(a, m, (W, H))
    if blur > .3: a = cv2.GaussianBlur(a, (0, 0), blur)
    return im * (1 - a[..., 3:] * k) + a[..., :3] * k
def flash(im, k, c=(1, 1, 1)): return im + np.float32(c) * k
# ---------- Screens
def quadmask(q, r, tw, th):  # A screen with round corners, seen at an angle.
    s = 2; m = np.zeros((th // s, tw // s), 'float32'); R = r // s; cv2.rectangle(m, (R, 0), (tw // s - R, th // s), 1, -1); cv2.rectangle(m, (0, R), (tw // s, th // s - R), 1, -1)
    for x in (R, tw // s - R):
        for y in (R, th // s - R): cv2.circle(m, (x, y), R, 1, -1)
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [tw / s, 0], [tw / s, th / s], [0, th / s]]), np.float32(q)); return cv2.warpPerspective(m, M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
def place(tex, q, size=None):
    h, w = tex.shape[:2]; area = cv2.contourArea(np.float32(q)); k = math.sqrt(area / (w * h))
    if k < .5: tex = cv2.resize(tex, None, fx=min(1, k * 1.5), fy=min(1, k * 1.5), interpolation=cv2.INTER_AREA); h, w = tex.shape[:2]
    return cv2.warpPerspective(tex, cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(q)), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
AT = json.load(open(f'work/app-{lang}/times.json'))
@lru_cache(8)
def app(i): return cv2.imread(f'work/app-{lang}/{i:05d}.jpg').astype('float32') / 255
def appat(s): t = AT['press'] + s; return app(int(np.searchsorted(AT['times'], min(t, AT['times'][-1]))) - 1 if t > 0 else 0)
@lru_cache(12)
def exr(scene, light):
    p = f'work/b/{scene}-{shape}-{light}.exr'
    if not os.path.exists(p): p = p.replace('work/b/', 'work/b/draft/')
    c = OpenEXR.File(p).channels(); k = 'RGBA' if 'RGBA' in c else 'RGB'; a = np.nan_to_num(np.array(c[k].pixels)).astype('float32'); a[..., :3] = np.clip(a[..., 2::-1], 0, 60); return cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC) if a.shape[1] != W else a
def film(x): x = np.maximum(0, x); return np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2)
def quad(scene):
    p = f'work/b/{scene}-{shape}.json'; p = p if os.path.exists(p) else p.replace('work/b/', 'work/b/draft/'); q = np.float32(json.load(open(p))); d = 1 if q.max() > 700 else W / (1920 * .3 if not TALL else 1080 * .3); return q * d
@lru_cache(1)
def cracks():  # Real broken glass, only its lines.
    c = cv2.VideoCapture('work/clips/363475684.mov'); im = c.read()[1]; im = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype('float32') / 255; im = im[:, :3700]; bg = cv2.GaussianBlur(im, (0, 0), 28); hp = im - bg; return np.clip(np.maximum(hp * 3.2, -hp * 2.0) - .05, 0, 1)
def scene3d(scene, lights, tex, crack=False, glow=1., bg=None):
    im = film(sum(exr(scene, k)[..., :3] * np.float32(np.array([1, 1, 1]) * v if np.isscalar(v) else v) for k, v in lights.items())); q = quad(scene)
    if bg is not None: a = exr(scene, next(iter(lights)))[..., 3:]; im = im * a + bg * (1 - a)
    m = quadmask(q, 118 if scene != 'x' else 0, 1000, 2000); t = place(tex, q)
    if crack:
        c = cracks(); c = c[:, 300:300 + c.shape[0] // 2] if False else cv2.resize(c[:, 700:3000], (1000, 2000)); cc = place(np.repeat(c[..., None], 3, 2), q); t = t * (1 - .55 * cc) + cc * .5
    return im * (1 - m * .97) + t * glow * m + im * m * .25
# ---------- The shots; s: seconds since its start, d: its length
def lightbars(s, sp=2.2, k=.10):  # The shadows of poles and trees that pass over the car.
    x = xx / W + yy / H * .35; v = 0
    for i, w in ((0, .07), (1, .16), (2, .05)): p = ((s * sp * (.7 + .2 * i) + i * .43) % 1.9) - .3; v = v + np.exp(-((x - 1.3 + p) / w) ** 2)
    return (1 - k * np.clip(v, 0, 1.4))[..., None]
VP = (.528, .600)
def highway(i, z=1., cx=.53, cy=.55, rot=0., speed=.05, sign=None, blend=3, g=TODAY):
    im = cam('hway', i, cx, cy, z, rot, blend=blend + 1, step=1)
    if sign is not None and 3.5 < sign < 160:  # a gantry that comes nearer
        f = 1.05 * (H if not TALL else H); s = f / sign; px, py = W * .5 + (VP[0] - cx) * (W if not TALL else H * 16 / 9) * z, H * .5 + (VP[1] - cy) * H * z; X0, X1, Y0, Y1 = -9.5, 6.5, 6.6, -1.3; q = [[px + X0 * s, py - Y0 * s], [px + X1 * s, py - Y0 * s], [px + X1 * s, py - Y1 * s], [px + X0 * s, py - Y1 * s]]; a = place_a(pic('sign'), q); hz = clamp(sign / 170) * .75
        if sign < 26: a = cv2.blur(a, (1, max(1, int(700 / sign ** 1.35) | 1)))
        c = a[..., :3] * .80 * (1 - hz) + a[..., 3:] * np.float32([.86, .78, .72]) * hz; im = im * (1 - a[..., 3:]) + c
    p = (.5 + (VP[0] - cx) * (1 if not TALL else 16 / 9 * H / W) * z, .5 + (VP[1] - cy) * z); return grade(rush(im, speed, *p), **g)
def place_a(tex, q):
    h, w = tex.shape[:2]; k = min(1, math.sqrt(max(1, cv2.contourArea(np.float32(q)))) / math.sqrt(w * h) * 1.6)
    if k < .9: tex = cv2.resize(tex, None, fx=max(k, .02), fy=max(k, .02), interpolation=cv2.INTER_AREA); h, w = tex.shape[:2]
    return cv2.warpPerspective(tex, cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(q)), (W, H))
def s_road(s, d, t):
    f = 6 + s * 24 * 2.6 + 6 * s * s; k = clamp(s / d); im = highway(f, 1.02 + .16 * k * k, .535, .56, .5 * wob(s, 2, .8), .03 + .10 * k * k, sign=150 * (1 - s / 2.05) ** 1.0 + 3 if s < 2.05 else None); im = shake(im, s, .0025 + .003 * k); im = bloom(im, .4); return im * ease(s / .5) + (1 - ease(s / .5)) * 0
def s_face(s, d, t):
    k = s / d; im = cam('face', 612 + s * 24 * .9, mix(*((.44, .47) if not TALL else (.398, .488)), k) + .004 * wob(s, 4), .47, 1.02 + .10 * ease(k), .6 * wob(s, 6, .7)); im = grade(im, sat=1.0, con=1.12, gain=(.97, 1.0, 1.05), lift=(.0, .0, .006)); return bloom(shake(im * lightbars(s) * 1.05, s, .0022), .3)
@lru_cache(1)
def sleeves():  # His shirt is light: the two arms at the wheel are made lighter.
    m = np.zeros((1080, 1920), 'float32'); cv2.fillPoly(m, [np.array([[0, 700], [300, 640], [560, 540], [790, 400], [900, 500], [640, 700], [420, 800], [0, 870]]), np.array([[640, 1080], [660, 980], [690, 930], [860, 960], [1010, 1000], [1030, 1080]])], 1); return cv2.GaussianBlur(m, (0, 0), 9)
def shirt(im):
    h, w = im.shape[:2]; m = cv2.resize(sleeves(), (w, h)); a = im.astype('float32') / 255; y = a @ LUM; skin = np.clip((a[..., 2] - a[..., 0] - .06) * 9, 0, 1); m = (m * (1 - skin))[..., None]; b = np.clip((y[..., None] * 2.25 + .10), 0, .95) * np.float32([1.10, 1.0, .92]); return ((a * (1 - m) + b * m) * 255).astype('float32')
def s_text(s, d, t, whip=.26, start=0):
    z0 = 1.05 + .10 * ease(s / d); w = ease(ramp(s, d - whip, d)) if whip else 0; w = w * w; z = mix(z0, 3.4, w); px, py = (.53, .60) if not TALL else (.50, .60); im = cam('text', start + s * 24, mix(.5 if not TALL else .47, px, max(w, .0)), mix(.5, py, w), z, .7 * wob(s, 5, .8) + 5 * w, pre=shirt)
    im = grade(im, sat=.95, con=1.08, gain=(1.02, 1.0, .98)); g = math.exp(-((s - .28) / .22) ** 2); im = im + np.exp(-(((xx / W - .5) / .16) ** 2 + ((yy / H - .56) / .16) ** 2))[..., None] * np.float32([.30, .22, .16]) * g * (1 - w); return bloom(rush(shake(im, s, .003), .30 * w * (1 - w * .3)), .3)
HQ = np.array(json.load(open('work/hand.json')))
def s_hand(s, d, t, start=196, z0=2.7, z1=1.12, push=0., dim=1.):
    i = int(start + s * 24); q = HQ[min(i, 359)] / (2048, 1152); im = raw('hand', i).astype('float32'); b, g, r = im[..., 0], im[..., 1], im[..., 2]; key = np.clip((g - np.maximum(b, r) * 1.18) / 46, 0, 1); lim = (r + b) * .5 * 1.08 + 4; im[..., 1] = np.minimum(g, np.maximum(lim, 0)); im = im / 255
    h, w = im.shape[:2]; m = np.zeros((h, w), 'uint8'); cv2.fillPoly(m, [(q * (w, h) * 16).astype(int)], 255, shift=4); hole = cv2.morphologyEx((key * 255).astype('uint8'), cv2.MORPH_CLOSE, np.ones((int(w * .024) | 1,) * 2, 'uint8')); isl = np.zeros_like(m); u = lambda a, b: (q[0] + (q[1] - q[0]) * a + (q[3] - q[0]) * b) * (w, h); cv2.fillPoly(isl, [np.array([u(.27, .012), u(.73, .012), u(.73, .075), u(.27, .075)]).astype(int)], 255); hole = np.maximum(np.maximum(hole, isl), cv2.dilate(((np.stack([b, g, r]).min(0) > 135) & (cv2.erode(m, np.ones((3, 3))) > 0)).astype('uint8') * 255, np.ones((int(w * .004) | 1,) * 2))); A = (cv2.GaussianBlur(np.minimum(hole, m), (0, 0), w / 2048 * .9).astype('float32') / 255)[..., None]
    tex = pic(f'{lang}/lock')[..., :3]
    if push: tex = np.roll(tex, 0, 0)
    pop = out3(s / .35) if start != 20 else 1; M = cv2.getPerspectiveTransform(np.float32([[0, 0], [1000, 0], [1000, 2160], [0, 2160]]), np.float32(q * (w, h))); scr = cv2.warpPerspective(tex, M, (w, h), flags=cv2.INTER_LINEAR); im = grade(im, sat=.55, con=1.02, gain=(1.35, 1.1, .92), lift=(.02, .012, .008)) * dim; im = im * (1 - A) + scr * (.6 + .4 * pop) * A
    k = out3(s / 1.25); z0, z1 = (z0, z1) if not TALL else (1 + (z0 - 1) * .38, 1.0); z = mix(z0, z1, k); c = q.mean(0); n = q[0] + (q[3] - q[0]) * .43 + (q[1] - q[0]) * .5; cx, cy = mix(n[0], c[0] + (.10 if not TALL else -.010), k), mix(n[1], .5, k); o = look(im, cx, cy, z, mix(-7, -3, k) + .8 * wob(s, 9, .8)); return bloom(rush(shake(o, s, .004), .16 * (1 - ramp(s, 0, .3))), .3)
def s_glance(s, d, t, start=338, z=1.35, tx=.59):
    im = cam('face', start + s * 24 * 1.2, (.50 if not TALL else tx) + .01 * s, .42, (z if not TALL else z * .9) + .15 * s, 1.5 * wob(s, 6)); im = grade(im, con=1.2, sat=.9, gain=(1.0, 1.0, 1.02)); y = np.exp(-((xx / W - .62) ** 2 / .10 + (yy / H - 1.0) ** 2 / .22))[..., None]; return bloom(shake(im * lightbars(s, 4, .22) + y * np.float32([.24, .15, .08]) * (.75 + .25 * math.sin(s * 40)), s, .007), .3)
def s_fast(s, d, t, i0=120, rot0=2, z=1.3): return bloom(shake(highway(i0 + s * 24 * 4.4, z + .3 * s, .53, .57, rot0 + 7 * s, .20 + .12 * s), s, .010), .4)
def s_brake(s, d, t):  # The car in front is suddenly near.
    k = clamp(s / d); z = 1.5 / (1 - k * .84); cx, cy = mix(.53, .4865, k ** .45), mix(.58, .583, k ** .5); im = cam('hway', 96 + s * 10, cx, cy, z, -3 - 5 * k); im = grade(im, **{**TODAY, 'con': 1.25})
    u = z * W * (1 if not TALL else H * 16 / 9 / W); g = 0; r = math.radians(-3 - 5 * k)
    ox, oy = (.4865 - cx) * u, (.583 - cy) * u * 9 / 16
    for sg in (-1, 1): x0, y0 = W / 2 + ox + sg * .0212 * u * math.cos(r), H / 2 + oy - .002 * u + sg * .0212 * u * math.sin(r); q = (xx - x0) ** 2 + (yy - y0) ** 2; g = g + np.exp(-q / (.0042 * u) ** 2) * 1.4 + .40 * np.exp(-q / (.013 * u) ** 2)
    im = im + g[..., None] * np.float32([.10, .08, 1.0]) * ramp(k, .18, .3); return bloom(rush(shake(im, s, .010 + .02 * k), .08 + .20 * k), .5)
def s_shock(s, d, t): k = s / d; im = cam('face', 524 + s * 20, .455 if not TALL else .435, .30, 1.35 + .7 * k, 4 * k); im = grade(im, sat=.7, con=1.3); return flash(rush(shake(im, s, .02), .08 + .16 * k, .47, .3), .55 * k * k)
def s_crash(s, d, t):
    tum = cam('hway', 150 + s * 14, .53, .6, 1.7 + .5 * math.exp(-s * 3), -14 - 75 * (1 - math.exp(-s * 1.6)), blend=2, step=3); tum = grade(tum, sat=.55, con=1.25, gamma=1.15); a = math.exp(-s * 2.3); tum = smear(rush(tum, .10 + .3 * a), 90 * a * wob(s, 2, 7) * 2, 160 * a)
    fade = 1 - ease(ramp(s, .55, 1.35)); im = tum * (.75 * fade)
    gl = cam('glass', 26 + s * 24 * 1.25, .5, .5, 1.25 if not TALL else 1.05); im = 1 - (1 - np.clip(im, 0, 1)) * (1 - np.clip(gl * 1.35, 0, 1))
    if s < .95: c = look((cracks()[..., None] * 255).repeat(3, 2), .53, .42, 1.1 + .25 * s, 9); im = im + c * .85 * (1 - ramp(s, .3, .95))
    im = shake(im, s * 1.0, .055 * math.exp(-s * 2.6) + .004); im = flash(im, 1.25 * math.exp(-s * 17) + .22 * math.exp(-s * 4), (1.05, 1, .95)); return bloom(im, .5, tint=(1, 1, 1)) * (1 - ease(ramp(s, d - .35, d)))
def s_bag(s, d, t):
    im = cam('bag', 8 + s * 14, .30 if not TALL else .285, .5, 1.55 if not TALL else 1.05, -8 + 1.5 * wob(s, 3)); im = grade(im, sat=.06, con=1.15, gamma=1.45, gain=(1.08, 1.0, .94)); hz = cv2.resize(cv2.GaussianBlur(np.float32(np.random.default_rng(1).normal(0, 1, (18, 32))), (0, 0), 2), (W, H), interpolation=cv2.INTER_CUBIC); im = im + (.10 + .16 * np.roll(hz, int(s * 60), 1))[..., None]; b = blink(t); return bloom(shake(im, s, .004) * ease(s / .18) + b * np.float32([.13, .03, .0]) * (1.1 - yy / H)[..., None], .3)
def blink(t): p = (t * 1.9) % 1; return max(math.exp(-((p - .12) / .05) ** 2), math.exp(-((p - .30) / .05) ** 2))
def rblink(t): p = (t * 1.9 + .5) % 1; return max(math.exp(-((p - .12) / .06) ** 2), math.exp(-((p - .32) / .06) ** 2))
def s_call(s, d, t, name='call', z0=1.42, z1=1.26):
    v = (.88 + .12 * math.sin(s * 9)) * (1 if s > .12 else .15); lum = dict(sun=.80, sky=.36, blue=.75 * blink(t), red=.8 * rblink(t), screen=.9 * v); tex = pic(f'{lang}/{name}')[..., :3]; im = scene3d('road', lum, tex, True, v); buzz = (math.sin(s * 160) * .0009 if name == 'call' and (s % 1.1) < .7 else 0); q = quad('road').mean(0) / (W, H); im = look(im, q[0] * .8 + .1 + buzz, q[1] * .8 + .1, mix(z0, z1, ease(s / d)), .6 - 1.2 * s / d); im = grade(im, sat=.80, con=1.22, gamma=1.12, gain=(1.03, 1.0, .98)); return bloom(im, .4, .75)
def s_news(s, d, t):
    c = s < d * .52; k = s / d
    im = cam('wreck', 6 + s * 24, .36 if not TALL else .47, .56, 1.42 - .10 * k if not TALL else 1.10, 0) if c else cam('suv', 30 + (s - d * .52) * 24, .40 if not TALL else .375, .56, 1.22 + .10 * k if not TALL else 1.0)
    im = grade(im, sat=.72, con=1.08, gamma=1.28, gain=(1.08, 1.0, .95)); im = im + (blink(t) * np.float32([.30, .08, .01]) * np.exp(-((xx / W) ** 2 / .5 + (yy / H) ** 2 / .5))[..., None] + rblink(t) * np.float32([.01, .01, .12]) * np.exp(-((1 - xx / W) ** 2 / .5 + (yy / H) ** 2 / .5))[..., None]); im = shake(im, s, .002)
    sd = 1 if lang == 'ar' else -1; a = out3(s / .45); im = over(im, f'{lang}/{shape}-news', ramp(s, 0, .15), dx=sd * (1 - a) * W * .9); tk = pic(f'{lang}/{shape}-tick'); h = tk.shape[0]; y = H - h - (330 if TALL else 26); off = int(s * 170); x = (4200 - W - 40 - off) if lang == 'ar' else off + 20; im[y:y + h] = tk[:, x:x + W, :3]
    if s < .22: w = 1 - s / .22; im = flash(smear(im, 300 * w, 0), .7 * w * w)
    j = (yy.astype(int) % 3 == 0)[..., None]; return im * (1 - .06 * j)
def s_push(s, d, t): return s_call(s, d, t, 'push', 1.12, 1.5)
def s_black(s, d, t):
    im = np.zeros((H, W, 3), 'float32') + .012; im += np.exp(-(((xx / W - .5) / .5) ** 2 + ((yy / H - .5) / .4) ** 2))[..., None] * np.float32([.02, .022, .05]) * ramp(s, D['4'] * .45, D['4'] * .7); a, b = ramp(s, .2, .75), ramp(s, .3 + __import__('cut').TURN[lang]['4'][0], .3 + __import__('cut').TURN[lang]['4'][0] + .22); o = 1 - ease(ramp(s, d - .4, d)); im = over(im, f'{lang}/{shape}-h0', ease(a) * o, 1 + .035 * s / d, blur=8 * (1 - a)); im = over(im, f'{lang}/{shape}-h1', b * o, 1 + .25 * (1 - out3(b)) + .03 * s / d, blur=5 * (1 - b)); return bloom(im, .5, .5, tint=(.8, .8, 1.2))
def gold(im, t, leak=.5):  # Warm film of another time.
    im = grade(im, **GOLD); im = bloom(im, .55, .66, 34, (.45, .78, 1.2)); p = .5 + .5 * wob(t, 4, .35); l = np.exp(-(((xx / W - 1.02 + .1 * p) / .34) ** 2 + ((yy / H - .25 - .3 * p) / .75) ** 2))[..., None]; return im + l * np.float32([.03, .13, .34]) * leak * (.7 + .3 * wob(t, 7, .9))
def s_dial(s, d, t):
    k = s / d; im = cam('dial', s * 24 * (218 / 24 / max(d, 1)), mix(.46, .38, ease(k)), .42, mix(1.25, 1.55, ease(k)) if not TALL else mix(1.0, 1.25, ease(k)), -1.5 + 2 * k); lit = ease(s / .9); fl = .94 + .06 * math.sin(s * 23) * (s < 1.2); c = np.exp(-(((xx / W - .5) / .75) ** 2 + ((yy / H - .45) / .6) ** 2))[..., None]; im = grade(im, sat=1.1, con=1.12, gain=(.86, .98, 1.08)) * (.25 + .9 * c) * lit * fl; return bloom(im, .5, .62, 34, (.4, .75, 1.2))
def green(im):  # The red car becomes the dark green one of the other shot.
    a = im.astype('float32'); h, w = a.shape[:2]; m = np.clip((a[..., 2] - a[..., 1] - 10) / 22, 0, 1) * np.clip((a[..., 2] - a[..., 0] + 22) / 24, 0, 1); m = np.maximum(m, np.clip((np.minimum(a[..., 0], a[..., 2]) - a[..., 1] - 3) / 10, 0, 1)); f = np.zeros((h, w), 'float32'); cv2.ellipse(f, (int(w * .5), int(h * .74)), (int(w * .52), int(h * .52)), 0, 0, 360, 1, -1); f = cv2.GaussianBlur(f, (0, 0), w / 160); m = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3))) * f, (0, 0), w / 2048 * 1.2)[..., None]
    r = a[..., 2:3] / 255; lo = a[..., :2].min(2, keepdims=True) / 255; g = (r ** 1.7) * np.float32([.15, .20, .075]) + np.maximum(0, lo - .10) * np.float32([.92, 1.0, .88]); return a * (1 - m) + g * 255 * m
def s_spider(s, d, t): im = cam('spider', 11 + s * 24, .5 + .01 * wob(s, 2), .47, 1.03 + .05 * s, .8 * wob(s, 3, .7), pre=green); return shake(gold(rush(im, .015, .5, .45), t), s, .002)
def dark(im):  # Black hair, as in the story: the same actor and the same light. No green sparks from the zip.
    a = im.astype('float32'); h, w = a.shape[:2]; m = cv2.imread(f'work/hair/{ROAD[0]:04d}.png', 0); m[int(m.shape[0] * .62):] = 0; m = cv2.GaussianBlur(cv2.resize(m, (w, h)), (0, 0), w / 700).astype('float32')[..., None] / 255; m = np.clip(m * 1.25 - .08, 0, 1); y = (a @ LUM)[..., None] / 255; b = (np.clip(y, 0, 1) ** 1.75) * np.float32([.50, .53, .60]) + .012; a = a * (1 - m) + b * 255 * m; a[..., 1] = np.minimum(a[..., 1], np.maximum(a[..., 0], a[..., 2]) + 6); return a
ROAD = [0]
def s_man(s, d, t, i=20, z0=1.04, z1=1.14, cx=.52, cy=.5):
    k = s / d; ROAD[0] = min(399, int(i + s * 24)); return gold(cam('roadster', i + s * 24, cx, cy, mix(z0, z1, ease(k)), .4 * wob(s, 2, .6), sx=1.0667, pre=dark) * lightbars(s, .9, .16), t, .8)
def s_dash(s, d, t):
    bg = cv2.GaussianBlur(cam('hway', 20 + s * 40, .55, .52, 1.5, blend=2, step=2), (0, 0), 13); bg = bg * np.float32([.92, 1.0, 1.12]); im = scene3d('dash', dict(sun=2.6 + .5 * wob(s, 3, .8), sky=2.4, screen=1.2), appat(s + 1.5), False, 1.0, bg); k = ease(s / d); im = look(im, .5, mix(.46, .42, k) if not TALL else .60, mix(1.12, 1.42, k) if not TALL else mix(1.08, 1.15, k), .5 * wob(s, 5, .6)); im = im * (1 - .68 * np.clip((yy / H - .70) / .16, 0, 1))[..., None]; im = grade(im, sat=1.04, con=1.04, gain=(.90, .985, 1.05), lift=(.008, .008, .014)); return shake(bloom(im, .35, .75, 30, (.5, .8, 1.15)), s, .0018)
def s_table(s, d, t):
    im = scene3d('table', dict(lamp=1.15, fill=.9, screen=1.0), appat(s + 4.2), False, 1.0); k = out3(s / 2.0); q = quad('table'); c = q.mean(0) / (W, H); a = (q[0] + (q[3] - q[0]) * .42 + (q[1] - q[0]) * .5) / (W, H); im = look(im, mix(a[0], .5, k), mix(a[1], .5, k), mix(3.0 if not TALL else 2.0, 1.03, k) - .02 * s / d, mix(-9, 0, k)); im = grade(im, sat=1.0, con=1.04, gain=(.95, 1.0, 1.04)); im = bloom(rush(im, .12 * (1 - ramp(s, 0, .3))), .4, .75, 30, (.5, .8, 1.15)); f = ramp(s, .9, 1.4); g = np.clip((yy / H - .55) / .45, 0, 1)[..., None]; im = im * (1 - .72 * g * f); return over(im, f'{lang}/{shape}-name', ease(f), dy=30 * (1 - out3(f)))
def s_end(s, d, t):
    c = np.exp(-(((xx / W - .5) / .62) ** 2 + ((yy / H - (.33 if not TALL else .30)) / (.62 if not TALL else .42)) ** 2))[..., None]; im = np.float32([.026, .055, .135]) + c * np.float32([.10, .22, .46]) * (.92 + .05 * wob(s, 3, .6)); g = np.random.default_rng(8).normal(0, 1, (H // 6, 8)).astype('float32'); im = im * (1 + .035 * cv2.resize(cv2.GaussianBlur(g, (0, 0), 1.2), (W, H), interpolation=cv2.INTER_CUBIC)[..., None]); im = im * ease(s / .4)
    a = out3(s / .7); L = pic(f'{lang}/{shape}-logo'); gl = cv2.resize(cv2.GaussianBlur(cv2.resize(L[..., 3], (W // 8, H // 8)), (0, 0), 14), (W, H))[..., None]; im = im + gl * np.float32([.10, .28, .55]) * .7 * a; im = over(im, f'{lang}/{shape}-logo', ease(s / .4), .90 + .10 * a + .008 * s, cy=.3); b = ramp(s, .55, 1.0); im = over(im, f'{lang}/{shape}-tag', ease(b), dy=26 * (1 - out3(b))); b = ramp(s, d - 3.7, d - 3.2); im = over(im, f'{lang}/{shape}-foot', ease(b), dy=20 * (1 - out3(b))); return bloom(im, .22, .8, tint=(.6, .85, 1.1)) * (1 - ease(ramp(s, d - .35, d)))
# ---------- The order of the shots
def order():
    i, h = T['inter'], T['hit']; c = T['classic']; v6 = V['6']; L = D['6']; return [(T['road'], s_road, {}), (T['face'], s_face, {}), (T['alert'], s_text, {}), (T['hand'], s_hand, {}),
        (i, s_glance, {}), (i + .72, s_fast, {}), (i + 1.22, s_hand, dict(start=20, z0=1.55, z1=1.35)), (i + 1.66, s_glance, dict(start=440, z=1.55, tx=.545)), (i + 2.0, s_fast, dict(i0=30, rot0=-6, z=1.5)), (h - .80, s_brake, {}), (h - .14, s_shock, {}),
        (h, s_crash, {}), (T['after'], s_bag, {}), (T['call'], s_call, {}), (T['news'], s_news, {}), (T['push'], s_push, {}), (T['black'], s_black, {}), (T['radio'], s_dial, {}), (V['5'] + __import__('cut').TURN[lang]['5'][0] + .1, s_spider, {}), (c, s_man, {}), (v6 + L * .37, s_spider, {}), (v6 + L * .53, s_man, dict(i=200, z0=1.50 if not TALL else 1.32, z1=1.36 if not TALL else 1.22, cy=.36, cx=.515 if not TALL else .485)), (v6 + __import__('cut').TURN[lang]['6'][1] - .12, s_dash, {}), (T['app'], s_table, {}), (T['end'], s_end, {}), (T['total'], None, {})]
SH = order()
TURN = __import__('cut').TURN[lang]
SUB = [('1', ('1a', '1b'), .58), ('2', ('2a', '2b'), .46), ('5', ('5a', '5b'), .36), ('6', ('6a', '6b', '6c'), None)]
def frame(n):
    t = (n + .5) / FPS
    for (a, f, k), (b, _, _) in zip(SH, SH[1:]):
        if a <= t < b: im = f(t - a, b - a, t, **k); break
    else: im = np.zeros((H, W, 3), 'float32')
    for k, ids, p in SUB:
        cuts = [0, *(x / D[k] for x in TURN[k]), 1]
        for i, x in enumerate(ids):
            a, b = V[k] + D[k] * cuts[i], V[k] + D[k] * cuts[i + 1] + (.2 if i == len(ids) - 1 else -.04)
            if a <= t < b: im = over(im, f'{lang}/{shape}-s{x}', ease((t - a) / .14) * ease((b - t) / .12))
    im = im * VIG; y = np.clip(im @ LUM, 0, 1)[..., None]; im = im + GR[n % 7] * .017 * (1.25 - y); return (np.clip(im, 0, 1) * 255 + .5).astype('uint8')
if __name__ == '__main__':
    if mode == 'still':
        ims = [cv2.resize(frame(int(float(x) * FPS)), (W // 3, H // 3), interpolation=cv2.INTER_AREA) for x in sys.argv[4].split(',')]; [cv2.putText(a, x, (6, 20), 0, .6, (0, 255, 255), 2) for a, x in zip(ims, sys.argv[4].split(','))]; c = 3 if not TALL else 6; ims += [ims[0] * 0] * (-len(ims) % c); cv2.imwrite(sys.argv[5], np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)]))
    else:
        a, b, o = int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '1', '-crf', '10', '-pix_fmt', 'yuv420p', o], stdin=subprocess.PIPE)
        for n in range(a, b): p.stdin.write(frame(n).tobytes())
        p.stdin.close(); p.wait()
