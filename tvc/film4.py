"""The fourth film (Arabic, long): the road opens while he reads, a bump with real glass and dust; an empty road, a radio that tells of it; and then the app that is both.
film4.py still T,T,... OUT.jpg | film4.py part FROM TO OUT.mp4"""
import sys; ARG = sys.argv[1:]; sys.argv = ['film3.py', 'x']
import cut3, cut4; cut3.cut = cut4.cut  # the older scenes run on the new clock
import bump4 as B4
from film3 import *; import film3 as F3
K = cut4.cut(); T, V, D = K['T'], K['V'], K['D']; F3.T, F3.V, F3.D = T, V, D
FM.N.update({k: len(os.listdir(f'work/f/{k}/t')) for k in ('green', 'go', 'text', 'bump', 'hway')})
def flash(im, x, k=.35): return im + k * math.exp(-max(0, x) * 14)
def s_side2b(s, d, t): return s_side2(s, d, t)
def s_hand4(s, d, t):  # Breaking news: what is it?
    k = ease(s / d); im = handphone(190 + s * 20, tone('ar/lock'), -.012, mix(.52, .45, k), 1.0 + .45 * k, -4 + 3 * k); return soft(bloom(drift(im, s, .005), .25), 11 * (1 - ease(s / .28)))
def street(im): return bloom(grade(im, sat=1.12, con=1.10, gain=(.88, .97, 1.03), lift=(.0, .0, .0), gamma=1.12), .25, .82, 34, (.8, .95, 1.05))
def s_green(s, d, t): k = ease(s / d); im = shoot('green', 3 + s * 24, mix(.835, .86, k), .5, mix(1.0, 1.22, k)); g = ramp(s, .38, .45); return drift(street(im) + np.exp(-(((xx / W - .72) / .5) ** 2 + ((yy / H - .45) / .3) ** 2))[..., None] * np.float32([.10, .16, .02]) * g * math.exp(-max(0, s - .4) * 3), s, .003)
def s_go(s, d, t):  # The brake lights go out, the queue is off.
    f = 14 + s * 34 + 20 * max(0, s - .4) ** 2; k = ease(ramp(s, .2, d)); im = shoot('go', min(82, f), mix(.33, .60, k), .5, 1.02); a = shoot('go', min(82, f), mix(.33, .60, k) + .012 * k * (1 - k) * 4, .5, 1.02); return drift(street((im + a) / 2), s, .004)
def zoomblur(im, k, cx=.5, cy=.5, n=7):
    if k < .004: return im
    o = 0
    for j in range(n): z = 1 + k * j / n; o = o + cv2.warpAffine(im, np.float32([[z, 0, W * cx * (1 - z)], [0, z, H * cy * (1 - z)]]), (W, H), borderMode=cv2.BORDER_REFLECT_101)
    return o / n
EDGE = np.clip(np.hypot((xx / W - .5) * .8, (yy / H - .47)) / .42 - .25, 0, 1)[..., None] ** 1.2
def s_rush(s, d, t):  # Fast now, the cars too.
    f = 60 + s * 24 * 3.2; im = sum(shoot('hway', f + j * .9, .485, .5, mix(1.06, 1.16, s / d)) for j in range(3)) / 3; b = zoomblur(im, .12, .5, .50); im = im * (1 - EDGE) + b * EDGE; return shake(drift(warmday(im * 1.02), s, .004), s, .0022)
def s_hand5(s, d, t):  # His eyes go down the news; behind the phone the road runs.
    w = ease(ramp(s, .05, .25)); a, b = tone('ar/lock'), tone(c3('article4')); tex = a * (1 - w) + b * w; k = ease(s / d); im = handphone(214 + s * 26, tex, -.030, mix(.44, .42, k), mix(1.02, 1.24, k), -2 - 2 * k); return shake(bloom(drift(im, s, .006), .25), s, .0025)
def s_text4(s, d, t): im = shoot('text', 10 + s * 26, mix(.48, .50, s / d), mix(.50, .54, s / d), mix(1.05, 1.20, s / d)); return shake(daylight(im * 1.02), s, .0032)
def s_bump4(s, d, t):
    im = B4.bump(s); im = look(im, mix(.52, .40, ease(ramp(s, .6, BP.HIT))), .555, mix(1.10, 1.34, ease(ramp(s, .6, BP.HIT))) - .10 * ease(ramp(s, BP.HIT + .5, d))); im = im * (1 - .45 * FORE); x = s - BP.HIT; im = bloom(grade(im, sat=.86, con=1.08, gain=(.88, .97, 1.04), lift=(.008, .004, .004), gamma=.98), .28, .82, 30, (.7, .9, 1.05))
    if x > 0: im = shake(im, s, .030 * math.exp(-x * 5) + .004 * math.exp(-x * 1.2)); c = .010 * math.exp(-x * 7); im = flash(im, x, .22) if x < .2 else im; im = np.stack([cv2.warpAffine(im[..., q], np.float32([[1 + e, 0, -W / 2 * e], [0, 1 + e, -H / 2 * e]]), (W, H), borderMode=cv2.BORDER_REFLECT_101) for q, e in ((0, c), (1, 0), (2, -c))], -1) if c > .0008 else im; im = zoomblur(im, .05 * math.exp(-x * 9), .5, .56)
    return im
def s_after(s, d, t):  # Two real cars that touched; the hazard light blinks.
    k = ease(s / d); im = shoot('bump', 286 + s * 25, mix(.47, .485, k), .52, mix(1.0, 1.08, k)); im = grade(im, sat=.80, con=1.06, gain=(1.10, 1.10, 1.14), lift=(.01, .008, .008), gamma=.90)
    for j in range(3): v = (s * .30 + j / 3) % 1; im = B4.smoke(im, 80 + 150 * v, W * (.30 + .10 * j + .05 * math.sin(s + j)), H * (.60 - .34 * v), W * (.8 + .9 * v), .34 * math.sin(math.pi * v), (.93, .94, .95), rot=-1.3 + .2 * j)
    return drift(bloom(im, .25), s, .003) * (1 - ease(ramp(s, d - .55, d - .05)))
O3 = {o[0]: o for o in F3.ORDER}
ORDER = [O3['side'], O3['jam'], O3['side2'], ('hand', s_hand4, {}, 0), ('green', s_green, {}, 0), ('go', s_go, {}, .12), ('rush', s_rush, {}, .10), ('hand2', s_hand5, {}, 0), ('text', s_text4, {}, 0), ('bump', s_bump4, {}, 0), ('after', s_after, {}, .30)] + F3.ORDER[5:]
F3.ORDER = ORDER
if __name__ == '__main__':
    if ARG[0] == 'still':
        ts = ARG[1].split(','); ims = [cv2.resize(frame(int(float(x) * FPS)), (W // 3, H // 3), interpolation=cv2.INTER_AREA) for x in ts]; [cv2.putText(a, x, (6, 20), 0, .6, (0, 255, 255), 2) for a, x in zip(ims, ts)]; cv2.imwrite(ARG[2], np.hstack(ims))
    else:
        a, b, o = int(ARG[1]), int(ARG[2]), ARG[3]; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '1', '-crf', '10', '-pix_fmt', 'yuv420p', o], stdin=subprocess.PIPE)
        for n in range(a, b): p.stdin.write(frame(n).tobytes())
        p.stdin.close(); p.wait()
