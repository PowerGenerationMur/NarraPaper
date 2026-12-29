"""The third film (Arabic, long): a jam, a phone, a cartoon bump; an empty road, a radio; and only then the app that is both.
film3.py still T,T,... OUT.jpg | film3.py part FROM TO OUT.mp4"""
import sys; MODE3 = sys.argv[1:]; sys.argv = ['film2.py', 'x']
from film2 import *; import film as FM, film2 as F2, bump3 as BP
from cut3 import cut as cut3
K = cut3(); T, V, D = K['T'], K['V'], K['D']
FM.N.update({k: len(os.listdir(f'work/f/{k}/t')) for k in ('drv', 'jam', 'cafe', 'app', 'shower', 'wood', 'chop')})
c3 = lambda n: f'c/{n}'
# ---------- The young man in the jam
DM = np.array(json.load(open('work/drv.json'))['m']).reshape(-1, 2, 3) * [1, 1, 4]; WIN = np.float32(json.load(open('work/drv-win.json')))
MIR = np.float32([(365, 95), (372, 92), (404, 92), (404, 146), (372, 146), (362, 143), (357, 133), (361, 108)]) * 3.875 + [850, 600]
@lru_cache(1)
def winmask():
    m = np.zeros((3840, 2500), 'uint8'); cv2.fillPoly(m, [(WIN * 16).astype(int)], 255, cv2.LINE_AA, 4); cv2.fillPoly(m, [(MIR * 16).astype(int)], 0, cv2.LINE_AA, 4); return cv2.GaussianBlur(m, (0, 0), 2.6)
@lru_cache(2)
def jamplate(i, z):  # The cars seen through the glass, with its blue strip on top.
    p = np.zeros((1300, 1500, 3), 'uint8'); j = raw('jam', i); k = .60 * z; M = np.float32([[k, 0, 780 - .30 * 3840 * k], [0, k, 720 - .52 * 2160 * k]]); p = cv2.warpAffine(j, M, (1500, 1300), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT_101).astype('float32') / 255; p = cv2.GaussianBlur(p, (0, 0), 3.4)
    y = np.arange(1300, dtype='float32')[:, None] - (170 - np.arange(1500, dtype='float32')[None] * .055); p = p ** .82 * 1.12 + .07; s = np.clip(1 - y / 210, 0, 1)[..., None] ** .7; return p * (1 - s) + (p * .55 + .30) * np.float32([1.05, .68, .20]) * s
def carwindow(i, jam, z=1.):
    im = raw('drv', i).astype('float32') / 255; M = np.float32(DM[min(i, len(DM) - 1)]); m = cv2.warpAffine(winmask(), M, (2160, 3840)).astype('float32')[..., None] / 255; A = M.copy(); A[:, 2] = M @ [900, 520, 1]; p = cv2.warpAffine(jamplate(jam, z), A, (2160, 3840), borderMode=cv2.BORDER_REPLICATE)
    q = M @ [1222, 1985, 1]; x, y = int(q[0]), int(q[1]); r = 120; a = im[y - r:y + r, x - r:x + r]; g = cv2.GaussianBlur(cv2.medianBlur(a, 5), (0, 0), 26); yy2, xx2 = np.mgrid[-r:r, -r:r]; w = np.clip((92 - np.hypot(xx2, yy2 * 1.25)) / 14, 0, 1)[..., None]; im[y - r:y + r, x - r:x + r] = a * (1 - w) + g * w; return im * (1 - m) + p * m
def daylight(im): return bloom(grade(im, sat=.95, con=1.07, gain=(.94, 1.0, 1.05), lift=(.004, .002, .004), gamma=1.0), .28, .78, 34, (.7, .9, 1.05))
def s_side(s, d, t):  # Close to his face; the camera steps back until the whole car is there.
    k = ease(s / 4.6); i = int(4 + s * 24 * 1.0); im = carwindow(i, int(s * 14), 1.0 + .02 * s); im = look(im, mix(.27, .5, k), mix(.215, .5, k), mix(2.35, 1.0, k ** .8), mix(-1.2, 0, k)); return drift(daylight(im), s, .0022) * ease(s / .5)
def s_jam(s, d, t): im = shoot('jam', 20 + s * 25, mix(.30, .40, ease(s / d)), .5, mix(1.0, 1.08, s / d)); return drift(daylight(im * 1.12), s, .003)
def s_side2(s, d, t):
    k = ease(s / d); im = carwindow(int(108 + s * 24 * .8), int(60 + s * 14), 1.12); im = look(im, mix(.5, .42, k), mix(.5, .36, k), mix(1.02, 1.42, k), .5 * wob(s, 2, .5)); x = t - T['ding']
    if x > 0: im = im + np.exp(-(((xx / W - .75) / .5) ** 2 + ((yy / H - 1.0) / .25) ** 2))[..., None] * np.float32([.30, .22, .14]) * math.exp(-((x - .3) / .3) ** 2)
    return drift(daylight(im), s, .0025)
def s_hand3(s, d, t):  # The news on his phone; the camera goes in with his eyes.
    w = ease(ramp(s, .75, 1.0)); a, b = tone('ar/lock'), tone(c3('article')); u = max(0, s - 1.0); b = np.roll(b, 0, 0); tex = a if w <= 0 else b if w >= 1 else a * (1 - w) + b * w; im = handphone(190 + s * 20, tex, -.012, mix(.5, .42, ease(s / d)), 1.0 + .40 * ease(s / d), -4 + 3 * s / d); return soft(bloom(drift(im, s, .005), .25), 11 * (1 - ease(s / .28)))
def warmday(im): return grade(im, sat=.92, con=1.05, gain=(.86, .97, 1.05), lift=(.012, .006, .006), gamma=1.02)
FORE = np.clip((yy / H - .80) / .2, 0, 1)[..., None]
def s_bump(s, d, t):
    im, draw = BP.bump(s); im = im * (1 - .5 * FORE); x = s - BP.HIT; im = bloom(warmday(im), .3, .8, 30, (.7, .9, 1.05))
    if 0 <= x < .10: im = im + .5 * math.exp(-x * 30)
    im = draw(im)
    if x > 0: im = shake(im, s, .020 * math.exp(-x * 4.5))
    k = ramp(s, d - .55, d - .06)  # the old cartoon ending: a circle closes on the car
    if k > 0: r = mix(1500, 0, ease(k)) if k < 1 else 0; q = np.hypot(xx - W * .46, yy - 1090); im = im * np.clip(r - q, 0, 1)[..., None] + np.float32([.03, .02, .02]) * (1 - np.clip(r - q, 0, 1)[..., None])
    return im
# ---------- The other one, his road and his radio
def s_calm(s, d, t): return s_spider(s, d, t) * ease(s / .7)
OFF = dict(sun=np.float32([.95, .92, .88]) * .95, sky=1.05, screen=0.)
def needle(tex, x):
    X = int(x); a = tex.copy(); g = np.exp(-((np.arange(1700) - X - 10) / 9.) ** 2)[None, :, None] * .35; a = a * (1 - g); a[70:600, X - 6:X + 6] = np.float32([.10, .08, .80]); a[70:600, X - 6:X - 2] = np.float32([.25, .22, .98]); return a
STN = (330, 1370, 1010, 640, 640)
def dialtex(x):  # x: seconds since the click
    on = 0 if x < 0 else (.35 + .65 * ease((x - .12) / .5)) * (1 if x > .3 or int(x * 30) % 3 else .5); u = ramp(x, .15, 1.25); p = mix(330, 1090, ease(u)) + 26 * math.exp(-max(0, x - 1.2) * 5) * math.sin(max(0, x - 1.2) * 16); im = tone(c3('dial-off')) * (1 - on) * .55 + tone(c3('dial-on')) * on; return needle(im, p + 2.5 * math.sin(x * 1.7)), on
KN = ((916, 1311), (161, 1303))
def knobs(im, a, b):  # The right knob looks for a station, the left one gives the sound.
    for (x, y), an in zip(KN, (a, b)):
        if abs(an) > .01:
            R = 150; x0 = max(0, x - R); p = im[y - R:y + R, x0:x + R].copy(); c = (x - x0, R); q = cv2.warpAffine(p, cv2.getRotationMatrix2D(c, an % 9, 1), (p.shape[1], p.shape[0]), borderMode=cv2.BORDER_REPLICATE); yy2, xx2 = np.mgrid[0:p.shape[0], 0:p.shape[1]]; r = np.hypot(xx2 - c[0], yy2 - c[1]); w = (np.clip(r - 98, 0, 1) * np.clip(134 - r, 0, 1))[..., None]; im[y - R:y + R, x0:x + R] = p * (1 - w) + q * w
        c, n = math.cos(math.radians(an - 60)), math.sin(math.radians(an - 60)); m = np.zeros((H, W), 'uint8'); cv2.line(m, (int((x + c * 44) * 16), int((y + n * 44) * 16)), (int((x + c * 78) * 16), int((y + n * 78) * 16)), 255, 9, cv2.LINE_AA, 4); m = m[..., None] / 255.; im = im * (1 - m) + np.float32([.10, .10, .55]) * m
    return im
def radio(x, t):
    bg = cv2.GaussianBlur(cam('hway', 20 + (t % 9) * 26, .55, .52, 1.5, blend=2, step=2), (0, 0), 12) * np.float32([1.10, 1.08, 1.06]) + .04; tex, on = dialtex(x); im = film(sum(exr('radio', k)[..., :3] * (v + (on * .85 if k == 'screen' else 0)) for k, v in OFF.items())); a = exr('radio', 'sun')[..., 3:]; im = im * a + bg * (1 - a)
    q = quad('radio'); m = quadmask(q, 60, 1700, 660); tt = place(tex, q); pulse = 1 + .05 * on * wob(t, 3, 3.1); sh = np.exp(-(((xx / W * .9 + yy / H * .8) - .62) / .05) ** 2)[..., None] * .10; im = im * (1 - m) + (tt * pulse + sh) * m; g = np.exp(-(((xx / W - .5) / .55) ** 2 + ((yy / H - .36) / .20) ** 2))[..., None]; im = im + g * np.float32([.04, .13, .24]) * on * .7 * (1 - m)
    turn = 210 * ease(ramp(x, .15, 1.25)) - 210 * 0; return knobs(im, turn, 130 * ease(ramp(x, -.55, 0)))
def light(im, s): sh = np.exp(-((((xx / W + yy / H * .5) * 1.6 - .5 * s) % 1.6 - .8) / .20) ** 2)[..., None]; return im * (1 - .16 * sh)  # shadows of trees pass
def walnut(im): return grade(im, sat=.93, con=1.10, gamma=1.10, gain=(1., .99, 1.))
def s_radio(s, d, t): k = ease(s / d); im = walnut(light(radio(t - T['click'], t), s)); im = look(im, .5, mix(.47, .43, k), mix(1.02, 1.13, k), .3 * wob(s, 5, .4)); return drift(bloom(im, .28, .85, 30, (.75, .9, 1.05)), s, .002)
RQ = (123, 521, 971, 857); AQ = (46, 737, 1034, 1424)  # the glass of the car's radio, and the dial of the app on the full screen
def s_radio2(s, d, t):  # Nearer and nearer, until the glass lies where the app has its own.
    k = ease(ramp(s, 0, d + .5)); im = walnut(light(radio(t - T['click'], t), s + 1)); z = mix(1.05, 988 / 848, k); im = look(im, mix(.5, (547 + (540 - 540) / z) / W, k), mix(.45, (689 - (1080 - 960) / z) / H, k), z); return bloom(im, .28, .85, 30, (.75, .9, 1.05))
# ---------- The app
def appscr(s): a = appat(s + .9); return a
@lru_cache(1)
def phonemask(): m = np.zeros((2060, 1060), 'uint8'); [cv2.rectangle(m, a, b, 255, -1) for a, b in (((130, 0), (930, 2060)), ((0, 130), (1060, 1930)))]; [cv2.circle(m, (x, y), 130, 255, -1, cv2.LINE_AA) for x in (130, 929) for y in (130, 1929)]; return m.astype('float32') / 255
def s_app(s, d, t):  # The whole screen is the radio; then it is a phone.
    k = ease(ramp(s, .75, 1.75)); scr = appscr(s); h, w = scr.shape[:2]; bg = cam('cafe', 4 + s * 12, .30, .5, 1.25); bg = cv2.resize(cv2.GaussianBlur(cv2.resize(bg, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 7), (W, H)); bg = morning(bg, sat=1.1) * (.80 - .52 * ease(ramp(s, 1.0, 1.7)) * np.clip((yy / H - .52) / .22, 0, 1))[..., None]
    z = mix(1.08, .60, k); cy = mix(960, 700, k); x0, y0 = W / 2 - 500 * z, cy - 1000 * z * (h / w / 2); M = np.float32([[z * 1000 / w, 0, x0], [0, z * 1000 / w, y0]]); e = 30 * z; Mb = np.float32([[z, 0, x0 - e], [0, z, y0 - e]]); b = cv2.warpAffine(phonemask(), Mb, (W, H))[..., None]; sh = cv2.GaussianBlur(np.roll(b[..., 0], 26, 0), (0, 0), 30)[..., None]; im = bg * (1 - .55 * sh); im = im * (1 - b) + np.float32([.06, .055, .05]) * b
    im2 = cv2.resize(scr, None, fx=.7, fy=.7, interpolation=cv2.INTER_AREA) if z < .8 else scr; f = w / im2.shape[1]; a = cv2.warpAffine(im2, M @ np.diag([f, f, 1]).astype('float32'), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); r = 100 * z * k; m = np.clip(np.minimum(1, r + .5 - (np.hypot(np.maximum(0, abs(xx - W / 2) - (500 * z - r)), np.maximum(0, abs(yy - cy) - (1000 * z * h / w / 2 - r))))), 0, 1)[..., None]; im = im * (1 - m) + a * m
    f = ramp(s, 1.45, 1.95); return over(im, c3('name'), ease(f), dy=26 * (1 - out3(f)))
AP = np.array(json.load(open('work/app.json'))); RT = json.load(open('work/read-ar/times.json'))['times']
@lru_cache(6)
def rd(i): return cv2.imread(f'work/read-ar/{i:05d}.jpg').astype('float32') / 255
def coffee(i, tex):
    q = AP[min(i, 236)]; im = raw('app', i).astype('float32'); im = cv2.resize(im, (2560, 1440), interpolation=cv2.INTER_AREA); h, w = im.shape[:2]; b, g, r = im[..., 0], im[..., 1], im[..., 2]; key = np.clip((g - np.maximum(b, r) * 1.15) / 40, 0, 1); im[..., 1] = np.minimum(g, (r + b) * .5 * 1.04 + 3); im = im / 255
    c = q.mean(0); q2 = c + (q - c) * 1.006; m = np.zeros((h, w), 'uint8'); cv2.fillPoly(m, [(q2 * (w, h) * 16).astype(int)], 255, cv2.LINE_AA, 4); A = cv2.GaussianBlur(np.minimum(key, m / 255.).astype('float32'), (0, 0), .9)[..., None]; th, tw = tex.shape[:2]; s = cv2.warpPerspective(tex, cv2.getPerspectiveTransform(np.float32([[0, 0], [tw, 0], [tw, th], [0, th]]), np.float32(q * (w, h))), (w, h), flags=cv2.INTER_AREA); return grade(im, sat=.92, con=1.05, gain=(1.10, 1.24, 1.27), lift=(.02, .02, .02)) * (1 - A) + s * 1.02 * A
def s_read(s, d, t): k = ease(s / d); u = .9 + s; im = coffee(int(90 + s * 24), rd(int(np.searchsorted(RT, u)))); im = look(im, mix(.33, .43, k), .5, mix(1.0, 1.12, k), mix(-2, -7, k)); f = ramp(s, .1, .5); return over(drift(bloom(im, .3, .8, 34, (.8, .92, 1.05)), s, .002) * (1 - .55 * np.clip((yy / H - .60) / .25, 0, 1))[..., None], c3('read'), ease(f), dy=24 * (1 - out3(f)))
def s_cafe(s, d, t): im = shoot('cafe', 26 + s * 20, mix(.60, .63, s / d), .5, 1.0); im = morning(im, sat=1.05, up=1.04); return over(drift(im, s, .002) * (1 - .55 * np.clip((yy / H - .60) / .25, 0, 1))[..., None], c3('read'), 1)
def busy(im, s, n, first=False): f = ramp(s, .06, .30); im = im * (1 - .60 * np.clip((yy / H - .60) / .25, 0, 1))[..., None]; im = over(im, c3('hear'), ease(s / .3) if first else 1, dy=24 * (1 - out3(s / .4)) if first else 0); return over(im, c3(n), ease(f), .9 + .1 * out_back(f), cy=.17)
def out_back(x): x = clamp(x) - 1; return 1 + 2.7 * x ** 3 + 1.7 * x * x
def s_chop(s, d, t): return busy(morning(drift(shoot('chop', 60 + s * 30, .5, .5, mix(1.0, 1.06, s / d)), s, .002), up=.98), s, 'p0', True)
def s_shower(s, d, t): return busy(bloom(grade(shoot('shower', 26 + s * 24, .50, .5, mix(1.04, 1.0, s / d)), sat=.9, con=1.03, gain=(1.22, 1.15, 1.10), lift=(.02, .015, .01)), .3), s, 'p1')
def s_wood(s, d, t): return busy(morning(drift(shoot('wood', 58 + s * 25, .47, .5, mix(1.0, 1.08, s / d)), s, .002), up=1.0), s, 'p2')
def s_ride(s, d, t): return busy(s_man(s, d, t, i=250, z0=1.08, z1=1.14), s, 'p3')
def s_end3(s, d, t):
    im = np.float32([.80, .895, .955]) - (np.clip(((xx / W - .5) / .9) ** 2 + ((yy / H - .33) / .85) ** 2, 0, 1) ** 1.2)[..., None] * np.float32([.26, .19, .12]); u = xx / W * .8 + yy / H; im = im - (.035 * (1 + np.sin((u + .012 * s) * 21)) * np.clip(u - .2, 0, 1))[..., None] * np.float32([.9, .8, .6]) * .5
    im = over(im, c3('logo'), ease(s / .7), .95 + .05 * out3(s / 1.1), cy=.3); b = ramp(s, .45, 1.05); im = over(im, c3('tag'), ease(b), dy=20 * (1 - out3(b))); b = ramp(s, 1.6, 2.2); im = over(im, c3('foot'), ease(b), dy=16 * (1 - out3(b))); return im * (1 - ease(ramp(s, d - .4, d)))
ORDER = [('side', s_side, {}, 0), ('jam', s_jam, {}, 0), ('side2', s_side2, {}, 0), ('hand', s_hand3, {}, 0), ('bump', s_bump, {}, 0), ('calm', s_calm, {}, 0), ('man', s_man, {}, .5), ('open', s_spider, dict(i=30), .5), ('think', s_man, dict(i=110, z0=1.10, z1=1.18, cx=.49, cy=.42), .4), ('radio', s_radio, {}, .4), ('man2', s_man, dict(i=200, z0=1.12, z1=1.17, cy=.42, cx=.495), .4), ('radio2', s_radio2, {}, .4), ('app', s_app, {}, .7), ('read', s_read, {}, .4), ('cafe', s_cafe, {}, .35), ('chop', s_chop, {}, 0), ('shower', s_shower, {}, 0), ('wood', s_wood, {}, 0), ('ride', s_ride, {}, 0), ('end', s_end3, {}, .5), ('total', None, {}, 0)]
def frame(n):
    t = (n + .5) / FPS; im = np.zeros((H, W, 3), 'float32')
    for j, (a, f, k, x) in enumerate(ORDER[:-1]):
        a, b = T[a], T[ORDER[j + 1][0]]
        if a <= t < b:
            im = f(t - a, b - a, t, **k)
            if t - a < x: q = ORDER[j - 1]; w = ease((t - a) / x); a0 = T[q[0]]; im = im * w + q[1](t - a0, a - a0, t, **q[2]) * (1 - w)
            break
    v = 1 - .5 * (1 - VIG) if t < T['app'] else 1; im = shoulder(np.maximum(0, im * v)); y = np.clip(im @ LUM, 0, 1)[..., None]; im = im + GR[n % 7] * .008 * (1.2 - y); return (np.clip(im, 0, 1) * 255 + .5).astype('uint8')
if __name__ == '__main__':
    if MODE3[0] == 'still':
        ts = MODE3[1].split(','); ims = [cv2.resize(frame(int(float(x) * FPS)), (W // 3, H // 3), interpolation=cv2.INTER_AREA) for x in ts]; [cv2.putText(a, x, (6, 20), 0, .6, (0, 255, 255), 2) for a, x in zip(ims, ts)]; cv2.imwrite(MODE3[2], np.hstack(ims))
    else:
        a, b, o = int(MODE3[1]), int(MODE3[2]), MODE3[3]; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '1', '-crf', '10', '-pix_fmt', 'yuv420p', o], stdin=subprocess.PIPE)
        for n in range(a, b): p.stdin.write(frame(n).tobytes())
        p.stdin.close(); p.wait()
