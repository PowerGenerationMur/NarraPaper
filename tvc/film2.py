"""The second look of the advert (Arabic, long): sunset for the young man, morning for the classic car, a floating camera, a light bump.
film2.py still T,T,... OUT.jpg | film2.py part FROM TO OUT.mp4"""
import sys; MODE = sys.argv[1:]; sys.argv = ['film.py', 'ar', 'tall', 'x']
from film import *; import film as FM
from cut2 import cut as cut2, TURN
K = cut2(); T, V, D = K['T'], K['V'], K['D']
FM.N.update({k: len(os.listdir(f'work/f/{k}/t')) for k in ('bump', 'ambul', 'side', 'wheelsun', 'face', 'roadster', 'spider', 'dial')})
_dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
@lru_cache(6)
def between(clip, i):
    a, b = (cv2.cvtColor(cv2.resize(raw(clip, i + k), None, fx=.2, fy=.2, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY) for k in (0, 1)); return _dis.calc(a, b, None)
def slow(clip, f):  # Slow motion: the picture between two pictures.
    i = int(f); u = f - i
    if u < .04 or i + 1 >= FM.N[clip]: return raw(clip, i)
    if u > .96: return raw(clip, i + 1)
    a, b = raw(clip, i), raw(clip, i + 1); h, w = a.shape[:2]; fl = cv2.resize(between(clip, i), (w, h)) * 5; gx, gy = np.meshgrid(np.arange(w, dtype='float32'), np.arange(h, dtype='float32'))
    A = cv2.remap(a, gx - fl[..., 0] * u, gy - fl[..., 1] * u, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); B = cv2.remap(b, gx + fl[..., 0] * (1 - u), gy + fl[..., 1] * (1 - u), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); return cv2.addWeighted(A, 1 - u, B, u, 0)
def drift(im, t, amp=.0035):  # A camera on a gimbal: it floats, it never trembles.
    dx, dy, r = wob(t, 3, .8) * amp * H, wob(t, 8, .8) * amp * H, wob(t, 13, .6) * amp * 60; m = cv2.getRotationMatrix2D((W / 2, H / 2), r, 1 + amp * 4); m[:, 2] += (dx, dy); return cv2.warpAffine(im, m, (W, H), borderMode=cv2.BORDER_REFLECT_101)
def shoot(clip, f, cx, cy, z, rot=0., sx=1., pre=None): im = slow(clip, max(0, f)); im = pre(im) if pre else im; return look(im, cx, cy, z, rot, sx)
def soft(im, k): return im if k < .4 else cv2.GaussianBlur(im, (0, 0), k)
def sun(im, x, y, k=1., r=.16, c=(.22, .58, 1.)):  # A low sun, its glow and its light in the lens.
    d = ((xx / W - x) * W / H) ** 2 + (yy / H - y) ** 2; g = np.exp(-d / (r * .28) ** 2) * 1.1 + np.exp(-np.sqrt(d) / r) * .75; im = 1 - (1 - np.clip(im, 0, 1.4) * .72) * (1 - np.clip(g[..., None] * k * np.float32(c), 0, .97)) if False else im + g[..., None] * k * np.float32(c)
    for p, q, a in ((.45, .045, .07), (.8, .028, .09), (1.35, .075, .045), (1.7, .035, .06)): X, Y = x + (.5 - x) * p, y + (.5 - y) * p; e = ((xx / W - X) * W / H) ** 2 + (yy / H - Y) ** 2; im = im + (np.clip((q * q - e) / (q * q) * 5, 0, 1) * a * k)[..., None] * np.float32([.25, .6, 1.])
    return im
def shoulder(im): return np.where(im > .72, .72 + .28 * (1 - np.exp(-(np.maximum(im, .72) - .72) / .28)), im)
def dusk(im, sat=1.0, con=1.06, w=1., gamma=1.): return grade(im, sat=sat, con=con, gamma=gamma, gain=(1 - .36 * w, 1 - .07 * w, 1 + .13 * w), lift=(.030 * w, .014 * w, .016 * w))
def morning(im, sat=1.04, con=1.0, up=1.10): im = grade(im, sat=sat, con=con, gain=(.955 * up, 1.0 * up, 1.02 * up), lift=(.030, .026, .024), gamma=.92); return bloom(im, .30, .74, 40, (.92, .98, 1.05))
def leak(im, k, x=1.):  # Light that enters the film between two shots.
    if k < .01: return im
    g = np.exp(-(((xx / W - x) / .75) ** 2 + ((yy / H - .4) / .9) ** 2))[..., None]; return im + g * np.float32([.30, .72, 1.1]) * k
# ---------- The young man, at sunset
def s_side(s, d, t): im = shoot('side', 6 + s * 15, mix(.17, .235, ease(s / d)), .5, mix(1.0, 1.06, ease(s / d))); im = grade(im, sat=1.0, con=1.0, gain=(1.02, 1.03, 1.05), lift=(.016, .010, .010), gamma=.86); return bloom(drift(im, s), .35, .7, 40, (.4, .75, 1.1)) * (.3 + .7 * ease(s / .5))
def eveningroad(f, z, cx, cy, rot, sign=None, sunk=1.):
    im = highway(f, z, cx, cy, rot, .012, sign=sign, blend=2, g=dict(sat=.75, con=1.0)); u = H * 16 / 9; hx, hy = .5 + (VP[0] - cx) * u / W * z, .5 + (VP[1] - cy) * z
    y = im @ LUM; sky = np.clip((im[..., 0] - im[..., 2] + .03) * 7, 0, 1) * np.clip((y - .42) * 5, 0, 1) * np.clip((hy + .01 - yy / H) * 28, 0, 1); sky = cv2.GaussianBlur(sky, (0, 0), 3)[..., None]; v = np.clip((hy - yy / H) / .62, 0, 1)[..., None]
    grad = np.float32([.34, .62, .98]) * (1 - v) ** 1.6 + np.float32([.56, .44, .50]) * (1 - (1 - v) ** 1.6); w = grade(im, sat=.8, con=1.06, gain=(.60, .74, .98), lift=(.02, .008, .012), gamma=1.12); im = w * (1 - sky) + (grad * (.72 + .3 * y[..., None])) * sky
    sx, sy = hx + .16 * z, hy - .055 * z; road = np.exp(-((xx / W - sx) / (.10 + .5 * np.clip(yy / H - hy, 0, 1))) ** 2) * np.clip((yy / H - hy) * 9, 0, 1) * np.clip(1.25 - (yy / H - hy) * 2.2, 0, 1); im = im + road[..., None] * np.float32([.10, .28, .52]) * .5 * sunk * (.4 + y[..., None]); return sun(im, sx, sy, .95 * sunk, .15 * z ** .5)
def s_road(s, d, t): s2 = s + .2; im = eveningroad(4 + s2 * 24 * 1.5, 1.02 + .03 * s, .535, .56, .35 * wob(s, 2, .5), sign=118 * (1 - s2 / 2.7) + 14); return bloom(drift(im, s, .002), .3, .75, 30, (.5, .8, 1.1))
def warmface(im, s, side=1.):  # The sun comes from his side and passes behind trees.
    im = dusk(im, sat=.92, con=1.05, w=.85, gamma=.96); f = .62 + .38 * wob(s, 5, 1.3) - .3 * np.clip(math.sin(s * 5.1 + 1) - .55, 0, 1); g = np.exp(-(((xx / W - 1.05) / .60) ** 2 + ((yy / H - .30) / .55) ** 2))[..., None]; y = (im @ LUM)[..., None]; im = im * (1 + g * np.float32([.10, .34, .62]) * f * side); return bloom(im + g * np.float32([.02, .07, .14]) * f * side, .35, .72, 34, (.45, .78, 1.1))
def s_face(s, d, t): im = shoot('face', 728 + s * 24 * .72, mix(.405, .425, ease(s / d)), .5, mix(1.02, 1.07, s / d)); return drift(warmface(im, s), s)
def s_wheel(s, d, t): im = shoot('wheelsun', 44 + s * 24 * 1.7, mix(.60, .66, ease(s / d)), .5, 1.03); im = grade(im, sat=1.0, con=1.0, gain=(1.0, 1.02, 1.05), lift=(.016, .010, .010), gamma=.84); return bloom(drift(im, s), .35, .7, 40, (.4, .75, 1.1))
def s_text(s, d, t): im = shoot('text', s * 24 * .7, mix(.485, .50, s / d), mix(.5, .53, ease(s / d)), mix(1.03, 1.16, ease(s / d)), pre=shirt); im = dusk(im * .84, sat=.85, con=1.0, w=.8, gamma=1.1); g = max(0, math.sin(min(1, s / .9) * math.pi)) ** 2; im = im + np.exp(-(((xx / W - .52) / .16) ** 2 + ((yy / H - .56) / .14) ** 2))[..., None] * np.float32([.24, .20, .16]) * g; return soft(bloom(drift(im, s), .3), 13 * ease(ramp(s, d - .3, d + .1)))
@lru_cache(8)
def tone(name): return pic(name)[..., :3]
def handphone(i, tex, cx0, cy0, z, rot, amb=1.):  # The real hand, with a screen of ours.
    q = HQ[min(int(i), 359)] / (2048, 1152); im = raw('hand', int(i)).astype('float32'); b, g, r = im[..., 0], im[..., 1], im[..., 2]; key = np.clip((g - np.maximum(b, r) * 1.18) / 46, 0, 1); lim = (r + b) * .5 * 1.08 + 4; im[..., 1] = np.minimum(g, np.maximum(lim, 0)); im = im / 255; h, w = im.shape[:2]
    m = np.zeros((h, w), 'uint8'); cv2.fillPoly(m, [(q * (w, h) * 16).astype(int)], 255, shift=4); hole = cv2.morphologyEx((key * 255).astype('uint8'), cv2.MORPH_CLOSE, np.ones((int(w * .024) | 1,) * 2, 'uint8')); isl = np.zeros_like(m); u = lambda a, c: (q[0] + (q[1] - q[0]) * a + (q[3] - q[0]) * c) * (w, h); cv2.fillPoly(isl, [np.array([u(.27, .012), u(.73, .012), u(.73, .075), u(.27, .075)]).astype(int)], 255)
    hole = np.maximum(np.maximum(hole, isl), cv2.dilate(((np.stack([b, g, r]).min(0) > 135) & (cv2.erode(m, np.ones((3, 3))) > 0)).astype('uint8') * 255, np.ones((int(w * .004) | 1,) * 2))); A = (cv2.GaussianBlur(np.minimum(hole, m), (0, 0), w / 2048 * .9).astype('float32') / 255)[..., None]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [1000, 0], [1000, 2160], [0, 2160]]), np.float32(q * (w, h))); scr = cv2.warpPerspective(tex, M, (w, h), flags=cv2.INTER_LINEAR); im = grade(im, sat=.8, con=.98, gain=(1.05, 1.28, 1.62), lift=(.022, .018, .020)) * amb; im = im * (1 - A) + scr * A; c = q.mean(0); return look(im, c[0] + cx0, cy0, z, rot)
def s_hand(s, d, t):  # Slowly nearer to the news, then a little back.
    n = 1.0 + .42 * ease(s / (d * .62)) - .20 * ease(ramp(s, d * .66, d)); im = handphone(190 + s * 20, tone('ar/lock'), -.012, mix(.5, .43, ease(s / (d * .62))) + .03 * ease(ramp(s, d * .66, d)), n, -4 + 2.5 * s / d); g = np.exp(-(((xx / W - 1.1) / .5) ** 2 + ((yy / H - .2) / .6) ** 2))[..., None]; im = im + g * np.float32([.08, .22, .38]) * (.8 + .2 * wob(s, 4, .8)); return soft(bloom(drift(im, s), .25), 12 * (1 - ease(s / .35)))
def s_glance(s, d, t): im = shoot('face', 684 + s * 24 * .62, .435, .49, mix(1.06, 1.12, s / d)); im = warmface(im, s, .9); y = np.exp(-((xx / W - .5) ** 2 / .16 + (yy / H - 1.05) ** 2 / .10))[..., None]; return drift(im + y * np.float32([.16, .12, .09]), s)
def lights(im, cx, cy, z, rot, k):
    u = z * H * 16 / 9; r = math.radians(rot); ox, oy = (.4865 - cx) * u, (.583 - cy) * u * 9 / 16; g = 0
    for sg in (-1, 1): x0, y0 = W / 2 + ox + sg * .0212 * u * math.cos(r), H / 2 + oy - .002 * u + sg * .0212 * u * math.sin(r); q = (xx - x0) ** 2 + (yy - y0) ** 2; g = g + np.exp(-q / (.0042 * u) ** 2) * 1.1 + .28 * np.exp(-q / (.012 * u) ** 2)
    return im + g[..., None] * np.float32([.10, .12, 1.0]) * k
def ahead(p, s, k):  # p: 0 far, 1 touching
    z = 1.35 / (1 - p * .72); cx, cy = mix(.515, .4865, min(1, p * 1.6)), mix(.575, .583, p) - .030 * ease(ramp(p, .3, 1)); im = eveningroad(96 + s * 8, z, cx, cy, 0., sunk=.8 * (1 - .5 * p)); return lights(im, cx, cy, z, 0, k)
def s_near(s, d, t): p = .30 * (s / d) ** 1.3; return bloom(drift(ahead(p, s, ease(ramp(s, .35, .5))), s, .003), .35)
def s_up(s, d, t): im = shoot('face', 704 + s * 24 * 1.3, .425, .45, 1.10 + .10 * ease(s / d)); return shake(warmface(im, s, .9), s, .004)
JOLT = lambda x: math.exp(-x * 6.5) * math.sin(x * 21) if x > 0 else 0
def s_touch(s, d, t):  # A light bump: the car dips forward, swings once, stops.
    h = T['hit'] - T['touch']; p = .30 + .70 * ease(min(1, s / h)) ** .9; x = s - h; j = JOLT(x); im = ahead(p, .85 + min(s, h), 1); m = cv2.getRotationMatrix2D((W / 2, H / 2), 1.1 * j, 1.05 + .035 * j); m[:, 2] += (10 * j, -.040 * H * j); e = cv2.GaussianBlur(np.clip((yy / H - .80 - .05 * (xx / W - .4) ** 2 * 4) * 60, 0, 1).astype('float32'), (0, 0), 14)[..., None] * ease(s / h * 1.5); im = im * (1 - e) + np.float32([.030, .030, .040]) * e; im = cv2.warpAffine(im, m, (W, H), borderMode=cv2.BORDER_REFLECT_101); im = smear(im, 0, 60 * abs(j) if x > 0 else 0); return bloom(rush(im, .05 * ease(s / h) * (x < 0)), .35) * (1 - .9 * ease(ramp(s, d - .22, d)))
def tick(t): p = ((t - T['cars'] + .25) * 1.45) % 1; return ease(p / .1) * ease((.55 - p) / .12)
def s_cars(s, d, t): im = shoot('bump', 40 + s * 30, mix(.60, .66, ease(s / d)), .5, 1.05, .4 * wob(s, 2, .5)); im = dusk(im, sat=1.05, con=1.04, w=.55, gamma=.95); g = np.exp(-(((xx / W - .25) / .5) ** 2 + ((yy / H - .30) / .3) ** 2))[..., None]; return bloom(drift(im, s), .4, .7, 34, (.4, .75, 1.1)) * ease(s / .3) + tick(t) * np.float32([.0, .035, .10]) * g
def s_dazed(s, d, t): im = shoot('face', 613 + s * 24 * .7, mix(.375, .42, ease(ramp(s, .4, 1.6))), .5, 1.0); im = warmface(im, s * .3 + 2, .75); k = tick(t); g = np.exp(-(((xx / W + .1) / .7) ** 2 + ((yy / H - .75) / .6) ** 2))[..., None]; return soft(drift(im * .96 + g * k * np.float32([.0, .09, .24]), s, .005), 9 * (1 - ease(s / .55)))
def s_call(s, d, t): k = tick(t); v = 1 if s > .15 else .12; im = scene3d('floor', dict(sun=.9, sky=.85, hazard=1.1 * k, screen=.8 * v), tone('b/call'), False, .95 * v); bz = math.sin(s * 160) * .0007 if (s % 1.05) < .65 else 0; im = look(im, .5 + bz, .5, mix(1.16, 1.03, ease(s / d)), 1.2 - 1.6 * s / d); return bloom(grade(im, sat=.95, con=1.04, gain=(.93, .98, 1.06), lift=(.012, .008, .008)), .35, .75)
def s_news(s, d, t, first=True):
    im = shoot('bump', 215 + s * 30, mix(.29, .25, ease(s / d)), .5, mix(1.04, 1.0, s / d)) if first else shoot('ambul', 20 + s * 26, .5, mix(.47, .53, s / d), mix(1.12, 1.02, ease(s / d)))
    im = dusk(soft(im, 2.5 if first else 0), sat=.85, con=1.02, w=.42, gamma=1.0 if first else 1.05); b = .5 + .5 * math.sin(t * 7.5); im = im + b ** 4 * np.float32([.16, .05, .01]) * np.exp(-(((xx / W - (1.0 if first else .1)) / .6) ** 2 + ((yy / H - .25) / .4) ** 2))[..., None]; a = out3(s / .7) if first else 1; return over(drift(im, s, .002), 'b/news', ease(s / .4) if first else 1, dy=(1 - a) * 90)
def s_chat(s, d, t): w = ease(ramp(s, .55, .85)); tex = tone('b/chat0') * (1 - w) + tone('b/chat1') * w; im = handphone(40 + s * 20, tex, .0, mix(.44, .42, ease(s / d)), mix(1.06, 1.26, ease(s / d)), -3 + 1.5 * s / d, 1.15); return soft(bloom(drift(im, s), .25, .85), 10 * (1 - ease(s / .3)))
def s_words(s, d, t):
    im = cam('onehand', 20 + s * 20, .60, .30, 1.7); im = cv2.resize(cv2.GaussianBlur(cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 9), (W, H)); im = dusk(im, sat=.95, con=1.0, w=.5) * .62; a, b = ramp(s, .15, .7), ramp(s, .25 + TURN['4'][0], .25 + TURN['4'][0] + .4); o = 1 - ease(ramp(s, d - .35, d)); im = over(im, 'b/h0', ease(a) * o, 1 + .03 * s / d, blur=9 * (1 - a)); return leak(over(im, 'b/h1', ease(b) * o, 1 + .03 * s / d, blur=9 * (1 - b)), ease(ramp(s, d - .5, d + .1)))
# ---------- The answer, in the morning
def s_dial(s, d, t): k = s / d; im = shoot('dial', s * 24 * (212 / 24 / max(d, 1)), mix(.44, .36, ease(k)), .42, mix(1.0, 1.12, ease(k)), -1 + 1.5 * k); im = grade(im, sat=.62, con=1.05, gain=(1.16, 1.07, 1.02), gamma=.92); c = np.exp(-(((xx / W - .5) / .9) ** 2 + ((yy / H - .40) / .7) ** 2))[..., None]; sh = np.exp(-((((xx / W + yy / H * .5) * 2.2 - .9 - .22 * s) % 1.0 - .5) / .22) ** 2)[..., None]; return leak(bloom(im * (.62 + .5 * c) * (1 - .13 * sh), .3, .8, 30, (.85, .95, 1.05)), 1 - ease(s / .8))
@lru_cache(8)
def lit(i): return raw('spider', i).astype('float32')
LIT = None
def ride(f):  # The clip skips along its road: several pictures together let it flow, without those in shadow.
    global LIT
    if LIT is None: m = [float(cv2.resize(raw('spider', i), (64, 36), interpolation=cv2.INTER_AREA).mean()) for i in range(66)]; LIT = [i for i in range(66) if m[i] > .88 * np.median(m)]
    f = min(max(f, 0), len(LIT) - 1); k = [j for j in range(int(f) - 3, int(f) + 5) if 0 <= j < len(LIT)]; w = np.exp(-((np.float32(k) - f) / 1.5) ** 2); w /= w.sum(); return sum(lit(LIT[j]) * float(q) for j, q in zip(k, w)).astype('uint8')
def s_spider(s, d, t, i=2): im = look(green(ride(i + s * 11)), .5 + .008 * wob(s, 2, .5), .47, 1.02 + .02 * s, .4 * wob(s, 3, .4)); return drift(morning(im, sat=1.0, up=1.02), s, .002) * (1 - .52 * np.exp(-((yy / H - .772) / .055) ** 2))[..., None]
def s_man(s, d, t, i=20, z0=1.0, z1=1.05, cx=.50, cy=.5): FM.ROAD[0] = min(399, int(round(i + s * 17))); im = look(FM.dark(raw('roadster', FM.ROAD[0])), mix(cx, cx + .02, s / d), cy, mix(z0, z1, ease(s / d)), 0, 1.0667); g = np.exp(-(((xx / W + .05) / .6) ** 2 + ((yy / H - .1) / .6) ** 2))[..., None]; return drift(morning(im, sat=1.0) + g * np.float32([.05, .08, .10]), s, .002) * (1 - .50 * np.exp(-((yy / H - .772) / .06) ** 2))[..., None]
def s_dash(s, d, t):
    bg = cv2.GaussianBlur(cam('hway', 20 + s * 26, .55, .52, 1.5, blend=2, step=2), (0, 0), 12) * np.float32([1.10, 1.08, 1.06]) + .04; im = scene3d('dash', dict(sun=np.float32([1.35, 1.12, .95]) * 2.3, sky=4.2, screen=.9), appat(s + 1.5), False, .94, bg); k = ease(s / d); im = look(im, .5, .60, mix(1.16, 1.08, k), .3 * wob(s, 5, .4)); im = im * (1 - .45 * np.clip((yy / H - .72) / .18, 0, 1))[..., None]; return drift(bloom(grade(im, sat=1.0, con=1.0, gain=(1.0, 1.0, 1.0), lift=(.012, .010, .010)), .25, .85, 30, (.9, .95, 1.0)), s, .0015)
def s_table(s, d, t): k = ease(s / (d * .9)); im = scene3d('table', dict(lamp=np.float32([1.95, 1.25, .85]) * 1.25, fill=np.float32([.85, 1.0, 1.25]) * 2.6, screen=.8), appat(s + 4.2), False, .95); im = look(im, .5, .5, mix(1.0, 1.10, k), mix(2.2, -.5, k)); im = grade(im, sat=.95, con=1.0, gain=(1.0, 1.0, 1.0), lift=(.012, .010, .010)); f = ramp(s, .75, 1.4); g = np.clip((yy / H - .55) / .45, 0, 1)[..., None]; return over(im * (1 - .62 * g * f), 'b/name', ease(f), dy=24 * (1 - out3(f)))
def s_end(s, d, t):
    im = np.float32([.80, .895, .955]) - (np.clip(((xx / W - .5) / .9) ** 2 + ((yy / H - .33) / .85) ** 2, 0, 1) ** 1.2)[..., None] * np.float32([.26, .19, .12]); u = xx / W * .8 + yy / H; im = im - (.035 * (1 + np.sin((u + .012 * s) * 21)) * np.clip(u - .2, 0, 1))[..., None] * np.float32([.9, .8, .6]) * .5
    a = out3(s / 1.1); im = over(im, 'b/logo', ease(s / .7), .95 + .05 * a, cy=.3); b = ramp(s, .5, 1.1); im = over(im, 'b/tag', ease(b), dy=20 * (1 - out3(b))); b = ramp(s, d - 3.6, d - 3.0); im = over(im, 'b/foot', ease(b), dy=16 * (1 - out3(b))); return im * (1 - ease(ramp(s, d - .4, d)))
E = T['end']; ORDER = [('side', s_side, {}, 0), ('road', s_road, {}, .5), ('face', s_face, {}, .4), ('wheel', s_wheel, {}, .4), ('text', s_text, {}, .3), ('hand', s_hand, {}, 0), ('glance', s_glance, {}, .35), ('near', s_near, {}, .25), ('up', s_up, {}, 0), ('touch', s_touch, {}, 0), ('cars', s_cars, {}, 0), ('dazed', s_dazed, {}, .45), ('call', s_call, {}, .4), ('news', s_news, {}, .35), ('dent2', s_news, dict(first=False), .5), ('chat', s_chat, {}, 0), ('words', s_words, {}, .5), ('radio', s_dial, {}, 0),
    ('spider', s_spider, {}, .5), ('classic', s_man, {}, .5), ('spider2', s_spider, dict(i=34), .4), ('man2', s_man, dict(i=200, z0=1.12, z1=1.17, cy=.42, cx=.495), .4), ('dash', s_dash, {}, .4), ('app', s_table, {}, .5), ('end', s_end, {}, .6), ('total', None, {}, 0)]
SUB = [('1', ('1a', '1b')), ('2', ('2a', '2b')), ('5', ('5a', '5b')), ('6', ('6a', '6b', '6c'))]
def frame(n):
    t = (n + .5) / FPS; im = np.zeros((H, W, 3), 'float32')
    for j, (a, f, k, x) in enumerate(ORDER[:-1]):
        a, b = T[a], T[ORDER[j + 1][0]]
        if a <= t < b:
            im = f(t - a, b - a, t, **k)
            if t - a < x: q = ORDER[j - 1]; w = ease((t - a) / x); a0 = T[q[0]]; im = im * w + q[1](t - a0, a - a0, t, **q[2]) * (1 - w)
            break
    for k, ids in SUB:
        cuts = [0, *(x / D[k] for x in TURN[k]), 1]
        for i, x in enumerate(ids):
            a, b = V[k] + D[k] * cuts[i], V[k] + D[k] * cuts[i + 1] + (.25 if i == len(ids) - 1 else -.04)
            if a <= t < b: im = over(im, f'b/s{x}', ease((t - a) / .22) * ease((b - t) / .2))
    v = 1 - .55 * (1 - VIG) if t < E - .3 else 1; im = shoulder(np.maximum(0, im * v)); y = np.clip(im @ LUM, 0, 1)[..., None]; im = im + GR[n % 7] * .009 * (1.2 - y); return (np.clip(im, 0, 1) * 255 + .5).astype('uint8')
if __name__ == '__main__':
    if MODE[0] == 'still':
        ts = MODE[1].split(','); ims = [cv2.resize(frame(int(float(x) * FPS)), (W // 3, H // 3), interpolation=cv2.INTER_AREA) for x in ts]; [cv2.putText(a, x, (6, 20), 0, .6, (0, 255, 255), 2) for a, x in zip(ims, ts)]; ims += [ims[0] * 0] * (-len(ims) % 6); cv2.imwrite(MODE[2], np.vstack([np.hstack(ims[i:i + 6]) for i in range(0, len(ims), 6)]))
    else:
        a, b, o = int(MODE[1]), int(MODE[2]), MODE[3]; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '1', '-crf', '10', '-pix_fmt', 'yuv420p', o], stdin=subprocess.PIPE)
        for n in range(a, b): p.stdin.write(frame(n).tobytes())
        p.stdin.close(); p.wait()
