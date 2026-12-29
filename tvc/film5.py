"""The fifth film (Arabic, long): "The present generation", a clear face, a phone in the hand at the wheel, the same modern car in the accident, only real pictures; "The former generation", an old blue car and its radio; then the app.
film5.py still T,T,... OUT.jpg | film5.py part FROM TO OUT.mp4"""
import sys; ARG5 = sys.argv[1:]; sys.argv = ['film4.py', 'x']
import cut3, cut4, cut5; cut4.cut = cut5.cut; cut3.cut = cut5.cut
_g = dict.setdefault
class _T(dict):  # the older scenes ask for clocks that this film has no more
    def __missing__(self, k): return 0.
_c5 = cut5.cut
def _cut():
    o = _c5(); o['T'] = _T(o['T']); o['V'] = _T(o['V']); o['D'] = _T(o['D']); return o
cut4.cut = cut3.cut = _cut
from film4 import *; import film3 as F3, film4 as F4, chev as CH
K = _cut(); T, V, D = K['T'], K['V'], K['D']
for m_ in (F3, F4, F2): m_.T, m_.V, m_.D = T, V, D
FM.N.update({k: len(os.listdir(f'work/f/{k}/t')) for k in ('face', 'wheelh', 'hand2', 'classic', 'classicb', 'hway', 'hwayd', 'bump')})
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
HQ2 = np.array(json.load(open('work/hq2.json')))
def phone2(i, tex):  # The hand with the phone, cut out of its green wall; the screen is ours. Returns the picture and where it is.
    i = max(0, min(len(HQ2) - 1, int(i))); q = HQ2[i]; a = raw('hand2', i).astype('float32') / 255; h, w = a.shape[:2]; b, g, r = a[..., 0], a[..., 1], a[..., 2]; e = g - np.maximum(b, r); A = 1 - np.clip((e - .035) / .075, 0, 1); m = np.zeros((h, w), 'uint8'); cv2.fillPoly(m, [((q.mean(0) + (q - q.mean(0)) * 1.012) * 16).astype(int)], 255, cv2.LINE_AA, 4); m = m / 255.; S = np.clip((e - .10) / .15, 0, 1) * m; body = cv2.morphologyEx((np.maximum(A, m) * 255).astype('uint8'), cv2.MORPH_CLOSE, np.ones((9, 9))); body = cv2.erode(body, np.ones((3, 3))); A = cv2.GaussianBlur(np.minimum(np.maximum(A, m), body / 255.).astype('float32'), (0, 0), 1.3)
    a[..., 1] = np.minimum(g, np.maximum(b, r) * .5 + (b + r) * .25 + .004); im = grade(a, sat=.92, con=1.04, gain=(1.02, 1.0, 1.02), gamma=.92); scr = cv2.warpPerspective(tex, cv2.getPerspectiveTransform(np.float32([[0, 0], [1000, 0], [1000, 2160], [0, 2160]]), np.float32(q)), (w, h), flags=cv2.INTER_AREA); S = cv2.GaussianBlur(S.astype('float32'), (0, 0), 1.2)[..., None]; return im * (1 - S) + scr * S, A[..., None], q
def inhand(bg, i, tex, cx, cy, z, rot, mb=0.):  # z: how wide its screen is, as a part of the picture
    im, A, q = phone2(i, tex); c = q.mean(0); sc = z * W / np.linalg.norm(q[1] - q[0]); M = cv2.getRotationMatrix2D((float(c[0]), float(c[1])), rot, sc); M[:, 2] += (cx * W - c[0], cy * H - c[1]); M[1, 2] += max(0, H + 6 - min(M[1] @ (300, 2158, 1), M[1] @ (1700, 2158, 1)))  # below its picture there is no arm: the end stays outside
    im = cv2.warpAffine(im * A, M, (W, H), flags=cv2.INTER_AREA); A = cv2.warpAffine(A, M, (W, H), flags=cv2.INTER_AREA)[..., None]
    if mb > 1: k_ = np.zeros((int(mb) | 1,) * 2, 'float32'); k_[:, k_.shape[1] // 2] = 1 / k_.shape[0]; im, A = cv2.filter2D(im, -1, k_), cv2.filter2D(A, -1, k_)[..., None]
    sh = cv2.GaussianBlur(np.roll(A[..., 0], (26, 20), (0, 1)), (0, 0), 34)[..., None]; bg = bg * (1 - .42 * sh); return bg * (1 - A) + im
def wheelbg(i, s, d, blur, z=1.):
    im = shoot('wheelh', i, mix(.50, .52, s / d), .5, z); im = cool(im, 1.0); return cv2.GaussianBlur(im, (0, 0), blur) if blur > .4 else im
def s_wheel5(s, d, t):  # One hand steers, the other one lifts the phone; it lights up.
    u = ease(ramp(s, .15, .80)); x = t - T['ding']; on = ease(x / .10) if x > 0 else 0; k = ease(ramp(s, .9, d)); lock = tone('ar/lock'); tex = lock * on + np.float32([.035, .03, .03]) * (1 - on); bz = math.sin(s * 170) * .0012 if 0 < x < .45 else 0
    bg = wheelbg(4 + s * 22, s, d, 7 * u, 1.04); im = inhand(bg, 20 + s * 22, tex, mix(.72, mix(.60, .55, k), u) + bz, mix(1.42, mix(.615, .60, k), u), mix(.36, mix(.40, .50, k), u), mix(-16, mix(-5, -2, k), u), 46 * math.sin(math.pi * ramp(s, .15, .80)))
    if on: im = im + np.exp(-(((xx / W - .58) / .5) ** 2 + ((yy / H - .6) / .4) ** 2))[..., None] * np.float32([.05, .035, .025]) * on
    return drift(im, s, .004)
def s_look5(s, d, t):  # What is it? His eyes go down to it.
    k = ease(s / d); im = shoot('face', FACE['look'] + s * 24,   .545, .5, mix(1.0, 1.06, k)); im = facelook(im, s + 1); g = np.exp(-(((xx / W - .7) / .5) ** 2 + ((yy / H - 1.02) / .28) ** 2))[..., None]; return drift(im + g * np.float32([.16, .11, .07]), s, .003)
def s_read5(s, d, t):  # The road runs behind the phone, and his eyes are on the phone.
    w = ease(ramp(s, .05, .28)); tex = tone('ar/lock') * (1 - w) + tone(c3('article4')) * w; k = ease(s / d); bg = wheelbg(56 + s * 34, s, d, 8, 1.10); im = inhand(bg, 70 + s * 24, tex, mix(.56, .52, k), mix(.60, .57, k), mix(.50, .66, k), mix(-4, -1, k)); return shake(drift(im, s, .005), s, .0028)
def s_near5(s, d, t):  # The car in front is suddenly near: its brake lights fill the glass.
    u = (s / d) ** 2.2; z = mix(1.25, 5.6, u); i = 104 + s * 40; x, y, q = AH[int(i)]; c = (x + 98 * q, y + 88 * q); im = shoot('hwayd', i, c[0] / 3840, mix(.5, (c[1] - 10 * q) / 2160, min(1, u * 3)), z); k = z * H / 2160; br = ease(ramp(s, .10, .18)); g = 0
    cy = min(1 - .5 / z, max(.5 / z, mix(.5, (c[1] - 10 * q) / 2160, min(1, u * 3))))
    for sg in (-1, 1): x0, y0 = W / 2 + sg * 76 * q * k, H / 2 + ((y + 73 * q) / 2160 - cy) * H * z; e = (xx - x0) ** 2 + (yy - y0) ** 2; g = g + np.exp(-e / (9 * q * k) ** 2) * 1.0 + .34 * np.exp(-e / (34 * q * k) ** 2)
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
def s_chev(s, d, t, x0=-150, z0=1.0, z1=1.035):  # An old blue car on an empty road.
    k = s / d; im = np.clip(CH.frame(s, x0=x0), 0, 1); im = look((im * 255).astype('uint8'), mix(.549, .546, k), .60, mix(z0, z1, ease(k)), .25 * wob(s, 4, .5)); return shake(drift(summer(im), s, .003), s, .0012) * (ease(s / .5) if T['calm'] <= t < T['man'] else 1)
def s_inside(s, d, t, clip='classic', i=30, z0=1.0, z1=1.05, cx=.335):  # He drives, we sit behind him.
    k = ease(s / d); im = shoot(clip, i + s * 30, mix(cx, cx + .04, k), .5, mix(z0, z1, k)); im = grade(im, sat=.98, con=1.0, gain=(.98, 1.05, 1.10), lift=(.012, .012, .014), gamma=.88); return drift(bloom(im, .30, .78, 36, (.80, .94, 1.05)), s, .002)
def s_ride5(s, d, t): return busy(s_inside(s, d, t, 'classicb', 60, 1.10, 1.16), s, 'p3')
O4 = {o[0]: o for o in F4.ORDER}; app5 = F4.ORDER[[o[0] for o in F4.ORDER].index('app'):]
app5 = [('ride', s_ride5, {}, 0) if o[0] == 'ride' else o for o in app5]
ORDER = [('card1', s_card, dict(name='card1'), 0), ('side', s_ext, {}, 0), ('jam', s_jam5, {}, 0), ('face', s_face5, {}, 0), ('wheel', s_wheel5, {}, 0), ('look', s_look5, {}, 0), ('green', s_green, {}, 0), ('rush', s_rush5, {}, .10), ('hand2', s_read5, {}, 0), ('near', s_near5, {}, 0), ('hit', s_crash5, {}, 0), ('dazed', s_dazed5, {}, .25), ('card2', s_card, dict(name='card2'), 0),
         ('calm', s_chev, {}, 0), ('man', s_inside, {}, .4), ('radio', s_radio, {}, .4), ('man2', s_inside, dict(clip='classicb', i=4, cx=.35), .4), ('radio2', s_radio2, {}, .4)] + app5
F3.ORDER = ORDER
if __name__ == '__main__':
    if ARG5[0] == 'still':
        ts = ARG5[1].split(','); ims = [cv2.resize(frame(int(float(x) * FPS)), (W // 3, H // 3), interpolation=cv2.INTER_AREA) for x in ts]; [cv2.putText(a, x, (6, 20), 0, .6, (0, 255, 255), 2) for a, x in zip(ims, ts)]; cv2.imwrite(ARG5[2], np.hstack(ims))
    else:
        a, b, o = int(ARG5[1]), int(ARG5[2]), ARG5[3]; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '1', '-crf', '10', '-pix_fmt', 'yuv420p', o], stdin=subprocess.PIPE)
        for n in range(a, b): p.stdin.write(frame(n).tobytes())
        p.stdin.close(); p.wait()
