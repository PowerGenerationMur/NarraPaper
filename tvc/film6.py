"""The sixth film (Arabic, long): as the fifth, but every hand, phone and look is filmed, and the old car is the photograph itself. The fifth: (Arabic, long): "The present generation", a clear face, a phone in the hand at the wheel, the same modern car in the accident, only real pictures; "The former generation", an old blue car and its radio; then the app.
film6.py still T,T,... OUT.jpg | film6.py part FROM TO OUT.mp4"""
import sys; ARG5 = sys.argv[1:]; sys.argv = ['film4.py', 'x']
import cut3, cut4, cut6 as cut5; cut4.cut = cut5.cut; cut3.cut = cut5.cut
_g = dict.setdefault
class _T(dict):  # the older scenes ask for clocks that this film has no more
    def __missing__(self, k): return 0.
_c5 = cut5.cut
def _cut():
    o = _c5(); o['T'] = _T(o['T']); o['V'] = _T(o['V']); o['D'] = _T(o['D']); return o
cut4.cut = cut3.cut = _cut
from film4 import *; import film3 as F3, film4 as F4, inspect
K = _cut(); T, V, D = K['T'], K['V'], K['D']
for m_ in (F3, F4, F2): m_.T, m_.V, m_.D = T, V, D
FM.N.update({k: len(os.listdir(f'work/f/{k}/t')) for k in ('face', 'wheelh', 'hand2', 'classic', 'classicb', 'hway', 'hwayd', 'bump', 'text2', 'facedn', 'hand')})
F2.HQ = F2.HQ
def s_card(s, d, t, name): f = ease(ramp(s, .30, .95)) * (1 - ease(ramp(s, d - .40, d - .08))); return over(np.zeros((H, W, 3), 'float32'), f'e/{name}', f, .97 + .05 * s / d)
def cool(im, up=1.): return bloom(grade(im, sat=.98, con=1.06, gain=(.98 * up, 1.0 * up, 1.03 * up), lift=(.006, .004, .004), gamma=.96), .28, .8, 34, (.75, .92, 1.05))
def s_ext(s, d, t):  # His car, modern, silver, in the queue: the light at its mirror blinks.
    k = ease(s / d); im = shoot('bump', 6 + s * 25, mix(.80, .775, k), .5, mix(1.06, 1.0, k)); return drift(cool(im, 1.10), s, .003) * ease(s / .35)
def s_jam5(s, d, t): return s_jam(s, d, t)
def s_face5(s, d, t):  # His face, near and clear.
    k = ease(s / d); im = shoot('face', FACE['jam'] + s * 24, mix(.525, .52, k), .5, mix(1.0, 1.05, k)); return drift(facelook(im, s), s, .0025)
FACE = dict(jam=146, look=828, dazed=634)
def facelook(im, s, k=1.):  # Day comes in from his window.
    im = grade(im, sat=1.10, con=1.02, gain=(1.06, 1.12, 1.20), lift=(.012, .010, .012), gamma=.86); g = np.exp(-(((xx / W + .05) / .55) ** 2 + ((yy / H - .30) / .55) ** 2))[..., None]; return bloom(im * (1 + .22 * g * k) + g * np.float32([.05, .045, .04]) * k, .28, .78, 36, (.75, .92, 1.05))
GLASS = np.zeros((2160, 1000), 'uint8'); [cv2.rectangle(GLASS, p, q, 255, -1) for p, q in (((120, 0), (879, 2160)), ((0, 120), (1000, 2039)))]; [cv2.circle(GLASS, (x, y), 120, 255, -1) for x in (120, 879) for y in (120, 2039)]
hp_ = inspect.getsource(F2.handphone); assert 'sat=.8, con=.98, gain=(1.05, 1.28, 1.62)' in hp_; ns_ = dict(F2.__dict__, GLASS=GLASS); exec(hp_.replace('sat=.8, con=.98, gain=(1.05, 1.28, 1.62), lift=(.022, .018, .020)', 'sat=.42, con=1.0, gain=(1.10, 1.20, 1.34), lift=(.020, .016, .014)').replace("cv2.fillPoly(m, [(q * (w, h) * 16).astype(int)], 255, shift=4)", "m[:] = cv2.warpPerspective(GLASS, cv2.getPerspectiveTransform(np.float32([[0, 0], [1000, 0], [1000, 2160], [0, 2160]]), np.float32(q * (w, h))), (w, h))"), ns_); assert 'GLASS' in ns_['handphone'].__code__.co_names; handphone6 = ns_['handphone']  # both hands and the thumb are filmed; the room behind them is as grey as his car
def lapim(i, cx, cy, z, x=-1, moving=0):  # One hand on the wheel, the phone low in the other one, the thumb plays on it. All of it is filmed.
    im = shoot('text2', i, cx, cy, z); im = grade(im, sat=.92, con=1.04, gain=(.93, 1.0, 1.05), lift=(.008, .006, .006), gamma=.94); im = bloom(im, .24, .82, 34, (.8, .94, 1.05))
    if x > 0: q = (W / 2 + (.475 - cx) * 1920 * H / 1080 * z, H / 2 + (.60 - cy) * H * z); g = np.exp(-(((xx - q[0]) / (.34 * W * z)) ** 2 + ((yy - q[1]) / (.17 * H * z)) ** 2))[..., None]; im = im + g * im * np.float32([.52, .40, .30]) * ease(x / .10) * (.75 + .25 * math.exp(-x * 3))
    return im
def lap6(s, d, t): k = ease(ramp(s, .1, d)); x = t - T['ding']; bz = math.sin(s * 170) * .0012 if 0 < x < .45 else 0; return drift(lapim(16 + s * 24, mix(.47, .478, k) + bz, mix(.5, .60, k), mix(1.0, 1.55, k), x), s, .004)
def s_lap6(s, d, t): return lap6(s + .34, d + .34, t)
def s_down6(s, d, t):  # He speaks, his head comes down, his eyes go to his hand, and the camera goes down with them.
    k = ease(s / d); im = shoot('facedn', 10 + 38 * (s / d), mix(.50, .515, k), .5, mix(1.0, 1.04, k)); im = drift(facelook(im, s), s, .003); q = d - .34
    if s <= q: return im
    u = ease((s - q) / .34); o = lap6(s - q, T['wheel'] - T['lap'] + .34, t); y = int(round(u * H)); c = np.concatenate([im, o], 0)[y:y + H]; b = int(4 * u * (1 - u) * 190) | 1; return cv2.blur(c, (1, b)) if b > 2 else c
def s_look6(s, d, t):  # He reads: the eyes are down, the head moves with them, the light of the screen on his face.
    k = ease(s / d); im = shoot('facedn', 61 + 21 * (s / d), .525, .5, mix(1.0, 1.06, k)); im = facelook(im, s + 1); g = np.exp(-(((xx / W - .55) / .5) ** 2 + ((yy / H - 1.0) / .34) ** 2))[..., None]; return drift(im + g * np.float32([.13, .09, .06]) * (.85 + .15 * wob(s, 6, 3)), s, .004)
def s_eyes6(s, d, t): k = ease(s / d); im = facelook(shoot('facedn', 41 + 11 * (s / d), .50, .5, mix(1.06, 1.13, k)), s + 2); g = np.exp(-(((xx / W - .55) / .5) ** 2 + ((yy / H - 1.0) / .34) ** 2))[..., None]; return shake(drift(im + g * np.float32([.13, .09, .06]), s, .004), s, .0022)
def s_ding6(s, d, t):  # Over his shoulder: what has come?
    k = ease(s / d); w = ease(ramp(s, d - .50, d - .28)); tex = tone('ar/lock') * (1 - w) + tone(c3('article4')) * w; return drift(bloom(handphone6(2 + s * 26, tex, -.004, mix(.52, .47, k), mix(1.0, 1.16, k), mix(-5, -3, k), .95), .22), s, .005)
def s_read6(s, d, t): k = ease(s / d); return shake(drift(bloom(handphone6(232 + s * 20, tone(c3('article4')), -.004, mix(.47, .42, k), mix(1.22, 1.46, k), mix(-3, -1, k), .95), .22), s, .005), s, .0024)
def s_play6(s, d, t): k = ease(s / d); return shake(drift(lapim(68 + s * 24, mix(.468, .476, k), mix(.52, .58, k), mix(1.12, 1.42, k), 1.), s, .005), s, .0026)
def s_near5(s, d, t):  # The car in front is suddenly near: its brake lights fill the glass.
    u = (s / d) ** 2.2; z = mix(1.25, 5.6, u); i = 104 + s * 40; x, y, q = AH[int(i)]; c = (x + 98 * q, y + 88 * q); im = shoot('hwayd', i, c[0] / 3840, mix(.5, (c[1] - 10 * q) / 2160, min(1, u * 3)), z); k = z * H / 2160; br = ease(ramp(s, .10, .18)); g = 0
    cy = min(1 - .5 / z, max(.5 / z, mix(.5, (c[1] - 10 * q) / 2160, min(1, u * 3))))
    for sg in (-1, 1): x0, y0 = W / 2 + sg * 76 * q * k, H / 2 + ((y + 73 * q) / 2160 - cy) * H * z; e = (xx - x0) ** 2 + (yy - y0) ** 2; g = g + np.exp(-e / (9 * q * k) ** 2) * 1.0 + .34 * np.exp(-e / (34 * q * k) ** 2)
    c_ = im.max(-1, keepdims=True) - im.min(-1, keepdims=True); w_ = np.clip((.16 - c_) / .06, 0, 1) * np.clip((yy / H - .55) / .08, 0, 1)[..., None]; im = im * (1 - w_) + im.mean(-1, keepdims=True) * w_  # the asphalt is grey
    im = daylight(im * 1.04) + g[..., None] * np.float32([.08, .10, 1.0]) * br; im = zoomblur(im, .02 + .13 * u, .5, .5); return shake(im, s, .005 + .014 * u)
AH = {int(k): v for k, v in json.load(open('work/ahead.json')).items()}
def s_rush5(s, d, t):  # Fast now, the cars too.
    f = min(60 + s * 24 * 1.8, 104); im = sum(shoot('hwayd', f + j * .5, .485, .5, mix(1.06, 1.20, s / d)) for j in range(3)) / 3; b = zoomblur(im, .12, .5, .50); im = im * (1 - EDGE) + b * EDGE; return shake(drift(warmday(im * 1.02), s, .004), s, .0022)
def s_crash5(s, d, t):  # The touch, and there it stands: the same silver car, its bonnet bent against the other one. All of it is real.
    k = ease(s / d); im = shoot('bump', 318 + s * 25, mix(.375, .40, k), .60, 1.14 - .10 * ease(s / .9) + .03 * k); im = grade(im, sat=.80, con=1.08, gain=(1.0, .97, .97), lift=(.01, .008, .008), gamma=.98); p = math.exp(-s * 5.5)
    im = B4.smoke(im, 4 + int(s * 60), W * .46, H * .62, W * (.9 + 1.3 * (1 - math.exp(-s * 3))), .75 * min(1, s / .04) * math.exp(-s * 1.5), (.84, .87, .90))
    for j in range(3): v = (s * .30 + j / 3) % 1; im = B4.smoke(im, 80 + 150 * v, W * (.46 + .08 * j + .05 * math.sin(s + j)), H * (.55 - .32 * v), W * (.7 + .8 * v), .36 * ease(s / .8) * math.sin(math.pi * v), (.93, .94, .95), rot=-1.3 + .2 * j)
    if s < 1.1: g = B4.glassim(int(27 + s * 75)); z = 2.0; M = np.float32([[z, 0, W * .44 - 640 * z], [0, z, H * .55 - 330 * z]]); im = im + cv2.warpAffine(g, M, (W, H)) * .85 * (1 - ease((s - .4) / .6))
    im = shake(im, s, .034 * p + .003 * math.exp(-s)); im = zoomblur(im, .16 * math.exp(-s * 14), .45, .55); c = .012 * math.exp(-s * 8)
    if c > .0008: im = np.stack([cv2.warpAffine(im[..., q], np.float32([[1 + e, 0, -W / 2 * e], [0, 1 + e, -H / 2 * e]]), (W, H), borderMode=cv2.BORDER_REFLECT_101) for q, e in ((0, c), (1, 0), (2, -c))], -1)
    return bloom(flash(im, s, .55), .26) * (0. if .09 < s < .16 else 1)
def s_dazed5(s, d, t):  # He is all right; his hand goes to his head.
    k = ease(s / d); im = shoot('face', FACE['dazed'] + s * 20, mix(.49, .47, k), .5, mix(1.0, 1.04, k)); im = grade(facelook(im, s, .6), sat=.72, con=1.05, gain=(.96, .93, .90)); h = max(0, math.sin((t - T['hit']) * 2 * math.pi / .72)) ** 2; g = np.exp(-(((xx / W - 1.1) / .7) ** 2 + ((yy / H - .75) / .6) ** 2))[..., None]; im = im + g * h * np.float32([.0, .06, .15]); return soft(drift(im, s, .006), 10 * (1 - ease(s / .5))) * (1 - ease(ramp(s, d - .55, d - .05)))
# ---------- The former generation
def summer(im): return bloom(grade(im, sat=1.02, con=1.02, gain=(.90, 1.0, 1.05), lift=(.020, .020, .022), gamma=.94), .30, .78, 36, (.80, .94, 1.05))
CAR = cv2.imread('work/chev/real.png')
def s_chev(s, d, t):  # An old car on an empty road: the photograph, and a camera that comes nearer. Nothing moves in it that did not move there.
    k = s / d; im = look(CAR, mix(.552, .548, k), mix(.575, .585, k), mix(1.0, 1.075, ease(k))); im = grade(im, sat=.86, con=.97, gain=(.98, 1.0, 1.02), lift=(.014, .014, .016), gamma=.98); return drift(im, s, .0022) * (ease(s / .5) if T['calm'] <= t < T['man'] else 1)
def s_inside(s, d, t, clip='classic', i=30, z0=1.0, z1=1.05, cx=.335):  # He drives, we sit behind him.
    k = ease(s / d); im = shoot(clip, i + s * 30, mix(cx, cx + .04, k), .5, mix(z0, z1, k)); im = grade(im, sat=.98, con=1.0, gain=(.98, 1.05, 1.10), lift=(.012, .012, .014), gamma=.88); return drift(bloom(im, .30, .78, 36, (.80, .94, 1.05)), s, .002)
def s_ride5(s, d, t): return busy(s_inside(s, d, t, 'classicb', 60, 1.10, 1.16), s, 'p3')
O4 = {o[0]: o for o in F4.ORDER}; app5 = F4.ORDER[[o[0] for o in F4.ORDER].index('app'):]
app5 = [('ride', s_ride5, {}, 0) if o[0] == 'ride' else o for o in app5]
ORDER = [('card1', s_card, dict(name='card1'), 0), ('side', s_ext, {}, 0), ('jam', s_jam5, {}, 0), ('face', s_face5, {}, 0), ('down', s_down6, {}, 0), ('lap', s_lap6, {}, 0), ('wheel', s_ding6, {}, 0), ('look', s_look6, {}, 0), ('green', s_green, {}, 0), ('rush', s_rush5, {}, .10), ('play', s_play6, {}, 0), ('hand2', s_read6, {}, 0), ('eyes', s_eyes6, {}, 0), ('near', s_near5, {}, 0), ('hit', s_crash5, {}, 0), ('dazed', s_dazed5, {}, .25), ('card2', s_card, dict(name='card2'), 0),
         ('calm', s_chev, {}, 0), ('man', s_inside, {}, .4), ('radio', s_radio, {}, .4), ('man2', s_inside, dict(clip='classicb', i=4, cx=.35), .4), ('radio2', s_radio2, {}, .4)] + app5
F3.ORDER = ORDER
if __name__ == '__main__':
    if ARG5[0] == 'still':
        ts = ARG5[1].split(','); ims = [cv2.resize(frame(int(float(x) * FPS)), (W // 3, H // 3), interpolation=cv2.INTER_AREA) for x in ts]; [cv2.putText(a, x, (6, 20), 0, .6, (0, 255, 255), 2) for a, x in zip(ims, ts)]; cv2.imwrite(ARG5[2], np.hstack(ims))
    else:
        a, b, o = int(ARG5[1]), int(ARG5[2]), ARG5[3]; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '1', '-crf', '10', '-pix_fmt', 'yuv420p', o], stdin=subprocess.PIPE)
        for n in range(a, b): p.stdin.write(frame(n).tobytes())
        p.stdin.close(); p.wait()
