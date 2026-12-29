"""Music, sounds and voices of the advert, all played by this script. score.py LANG OUT.wav  (the instruments are the app's own: tools/break-music.py)"""
import ast, sys, os, json, subprocess
import numpy as np, soundfile as sf
from scipy.signal import butter, lfilter, sosfiltfilt, iirpeak
from cut import cut
lang, out = sys.argv[1:3]; K = cut(lang); T, V, D = K['T'], K['V'], K['D']; R = 44100; N = int(R * T['total']); rng = np.random.default_rng(5)
want = {'string', 'click', 'put', 'note_', 'lay', 'swell', 'bowed', 'ney', 'qanun', 'drum'}
G = dict(np=np, butter=butter, lfilter=lfilter, iirpeak=iirpeak, R=R, rng=rng, C=130.81, beat=.43, B=.43, mode=[0, 2, 3.5, 5, 7, 9, 10.5, 12, 14, 15.5, 17, 19], dry=np.zeros(N + 3 * R), soft=np.zeros(N + 3 * R), bright=np.zeros(N + 3 * R))
G['hz_'] = lambda s: 130.81 * 2 ** (G['mode'][s] / 12)
for n in ast.parse(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tools/break-music.py')).read()).body:
    if isinstance(n, ast.FunctionDef) and n.name in want: exec(compile(ast.Module([n], []), 'm', 'exec'), G)
bowed, ney, qanun, drum, note_, hz_ = (G[k] for k in ('bowed', 'ney', 'qanun', 'drum', 'note_', 'hz_')); C = 130.81; B = .43
buses = {k: np.zeros((N + 3 * R, 2)) for k in ('music', 'fx', 'room', 'voice')}
def add(bus, a, t, g=1, pan=0):
    i = int(R * t); j = max(0, -i); i = max(0, i); a = a[j:]; m = min(len(a), len(buses[bus]) - i)
    if m <= 0: return
    if a.ndim == 1: a = np.stack([a * np.cos((pan + 1) * np.pi / 4), a * np.sin((pan + 1) * np.pi / 4)], 1) * 1.414
    buses[bus][i:i + m] += a[:m] * g
def bp(a, lo, hi, o=2): return sosfiltfilt(butter(o, [lo, min(hi, R * .49)], 'band', fs=R, output='sos'), a)
def lp(a, hi, o=2): return sosfiltfilt(butter(o, hi, 'low', fs=R, output='sos'), a)
def nz(sec): return rng.normal(0, 1, int(R * sec))
def ax(sec): return np.arange(int(R * sec)) / R
def fade(a, i, o): n = len(a); x = np.arange(n) / R; return a * np.minimum(1, x / max(i, 1e-3)) * np.minimum(1, (n / R - x) / max(o, 1e-3))
def sweep(a, f0, f1, q=.35):  # A band of noise that climbs.
    n = len(a); h = 2048; w = np.hanning(h); o = np.zeros(n + h); hz = np.fft.rfftfreq(h, 1 / R)
    for i in range(0, n - h, h // 2): f = f0 * (f1 / f0) ** (i / n); o[i:i + h] += np.fft.irfft(np.fft.rfft(a[i:i + h] * w) * np.exp(-(np.log(hz / f + 1e-9) / q) ** 2), h)
    return o[:n]
# ---------- The music
def clear():
    for k in ('dry', 'soft', 'bright'): G[k] = np.zeros(N + 3 * R)
def bank(gain, oud=1, soft=1, bright=1, spread=True):
    d = G['dry'] * .55
    for f, q, g in ((98, 5, .9), (176, 5, .8), (262, 6, .55), (410, 6, .45), (640, 5, .35), (1150, 3, .28), (2100, 2.5, .2)): b, a = iirpeak(f / (R / 2), q); d += lfilter(b, a, G['dry']) * g
    s, h = G['soft'] * 1.45 * soft, G['bright'] * bright; w = int(R * .011)
    buses['music'][:, 0] += gain * (d * oud + s * .8 + np.roll(s, w) * .45 + h * .7 + np.roll(h, w * 2) * .2); buses['music'][:, 1] += gain * (d * oud + np.roll(s, w * 2) * .8 + s * .3 + h + np.roll(h, w) * .1); clear()
hij = lambda s: C * 2 ** ([0, 1, 4, 5, 7, 8, 10, 12, 13, 16][s] / 12)
clear(); fc, al, hd, it, hit, af, cl, nw, ps, bl, rd, cla, ap, en, end = (T[k] for k in ('face', 'alert', 'hand', 'inter', 'hit', 'after', 'call', 'news', 'push', 'black', 'radio', 'classic', 'app', 'end', 'total')); app = rd; x = 0
def kick(t, g): x = ax(.42); add('music', np.sin(2 * np.pi * (46 * x - 1.7 * np.exp(-x * 34))) * np.exp(-x * 8), t, g)
# A young man's road: an oud that runs, a drum that pushes, a low line of strings.
Q = .30; riff = (0, 0, 4, 3, 2, 3, 1, 0, 0, 0, 4, 5, 4, 3, 2, 1); t = .35; i = 0
while t < al - .05:
    note_(hij(riff[i % 16]), t, .95 if i % 4 == 0 else .66, .9, hard=.95); (i % 2 == 0) and bowed(C / 2 if riff[i % 16] < 4 else C * .749, t, Q * 1.5, .20, 800, .02, .14)
    (i % 4 == 0) and kick(t, .60); drum(t, ('dum', 'zil', 'tak', 'zil', 'dum', 'tak', 'tak', 'zil')[i % 8], 1.25); (i % 4 == 3) and drum(t + Q / 2, 'tak', .8); t += Q; i += 1
for k in (0, 3, 4): bowed(hij(k), .1, al, .05, 1800, 1.2, .3)
bank(.80, oud=1.15, bright=1.5)
# Danger: the drum becomes a heart, the strings climb.
L = hit - al
for i, k in enumerate((0, 1, 2, 3)): bowed(hij(k) * .5, al + .2 + i * L / 4, L / 4 + .7, .16 + .04 * i, 700 + 350 * i, .3, .4); bowed(hij(k), al + .2 + i * L / 4, L / 4 + .7, .05 + .035 * i, 1000 + 700 * i, .3, .4)
for k in range(5): bowed(C * 2 * 2 ** ((k * 1.03 + .3) / 12), it + k * .35, hit - it - k * .35 + .05, .035, 3800, 1.4, .06)
bank(.95); t = al + .5; gap = .8
while t < hit - .2:
    p = (t - al) / L
    for d, g in ((0, 1), (.17, .7)): x = ax(.35); add('fx', np.sin(2 * np.pi * (52 * x - .5 * np.exp(-x * 30))) * np.exp(-x * 13), t + d * (1 - .35 * p), g * (.34 + .4 * p))
    t += gap; gap = max(.33, gap * .87)
t = it
while t < hit - .1: note_(hij(1 if int((t - it) / .15) % 2 else 0) * 2, t, .35 + .5 * (t - it) / (hit - it), .5, hard=1); t += .15
bank(.6)
# After the crash: one low note, and over the black words a ney that mourns.
bowed(C / 2, af - .3, nw - af + .6, .14, 380, 1.0, .5); bank(.7)
bowed(C / 2, bl - .1, rd - bl + .5, .2, 500, .5, .5); bowed(C * 1.189, bl + .2, rd - bl, .07, 900, 1.0, .5); q = (rd - bl) / 5
for i, (k, n) in enumerate(((7, 1.1), (6, .9), (5, .9), (4, 2.0))): ney(hij(k) * 2, bl + .15 + sum((1.1, .9, .9)[:i]) * q, n * q + .12, .08)
kick(bl + .3 + 1.59, .8); bank(.95)
# The news: a tense pulse, its own tune and nobody else's.
for i in range(int((bl - nw) / .25)):
    at = nw + .55 + i * .25
    if at < bl - .2: bowed(C * (1 if i % 8 < 6 else 1.0595), at, .2, .10, 1900, .015, .12); (i % 4 == 0) and bowed(C / 2, at, .3, .16, 700, .02, .2)
bank(.5)
for d, k in ((0, 7), (.14, 4), (.28, 8)):
    x = ax(1.6); add('music', sum(np.sin(2 * np.pi * hij(k) * 2 * m * x) * g * np.exp(-x * (2.4 + m)) for m, g in ((1, 1), (2, .4), (3, .3), (4.1, .12))), nw + d, .16, (d - .14) * 2)
x = ax(1.2); add('fx', np.sin(2 * np.pi * (50 * x - 1.2 * np.exp(-x * 12))) * np.exp(-x * 4), nw, .55)
# The answer: the tune the owner chose, at its pace.
tune = [(0, 0, .6), (.5, 2, .62), (1, 3, .55), (1.5, 4, .8), (2, 5, .62), (2.5, 6, .68), (3, 7, 1), (4.5, 6, .62), (5, 5, .66), (5.5, 4, .82), (7, 5, .6), (7.5, 4, .64), (8, 3, .7), (8.5, 2, .85), (10, 3, .6), (10.5, 2, .64), (11, 1, .7), (11.5, 2, .58), (12, 0, 1)]
def theme(t0, level, last):
    if level > 0:
        for i, k in enumerate((0, 2, 4, 7, 9, 11)): qanun(hz_(k) * 2, t0 + .03 + i * .076 - .43, .3 + .04 * i)
    for at, s, v in tune:
        note_(hz_(s), t0 + at * B, v * .9, 2.2 if not (last and at == 12) else 4.2, slide=1.2 if s in (7, 2) and v > .8 else None)
        if v >= .62 and level: qanun(hz_(s) * 2, t0 + at * B + .008, .34 * v)
    for a, b, ch in ((0, 3.4, (0, 4, 7)), (2.7, 7.4, (0, 2, 4, 7)), (6.6, 10.4, (3, 5, 7)), (9.7, 12.7, (1, 4, 6)), (11.7, 19 if last else 16.6, (0, 2, 4, 7))):
        for k in ch: bowed(hz_(k) * (2 if k < 3 else 1), t0 + a * B, (b - a) * B, .085 + .02 * level, 1500 + 500 * level)
    for a, b, f in ((0, 6.8, C / 2), (6.3, 10.3, C * 2 ** (5 / 12) / 2), (9.7, 12.4, C * .75), (11.8, 19 if last else 16.4, C / 2)): bowed(f, t0 + a * B, (b - a) * B, .15 + .02 * level, 520, .5, 1.3); bowed(f * 2, t0 + a * B, (b - a) * B, .06, 700, .6, 1.3)
    if level:
        for a, b, k in ((3.2, 4.7, 7), (5.7, 7.2, 4), (8.7, 10.2, 2), (12.4, 14.6, 4)): ney(hz_(k) * 2, t0 + a * B, (b - a) * B, .05)
    for bar in range(3 if last else 4):
        for k, kind, v in ((0, 'dum', 1), (.5, 'tak', .8), (1, 'zil', .7), (1.5, 'tak', .9), (2, 'dum', .9), (2.5, 'zil', .6), (3, 'tak', 1), (3.5, 'zil', .7), (3.75, 'tak', .4)):
            if level or k in (0, 2): drum(t0 + (bar * 4 + k) * B, kind, v * (.6 + .2 * level))
    if last: drum(t0 + 12 * B, 'dum', 1.15); drum(t0 + 12 * B + .01, 'zil', 1.3)
loop = 16 * B; last = end - 12 * B - 1.9; starts = [last]
while starts[0] - loop > app + .1: starts.insert(0, starts[0] - loop)
lead = starts[0] - app
for i, s in enumerate(starts): theme(s, min(2, i + (len(starts) < 3)), i == len(starts) - 1)
if lead > .8:  # The oud tunes in before the first bar.
    bowed(C / 2, app + .1, lead + 1, .15, 520, .8, 1); [bowed(hz_(k), app + .2, lead + .8, .08, 1500, 1, 1) for k in (0, 4, 7)]
    for i, (k, v) in enumerate(((0, .7), (4, .6), (7, .8), (6, .5), (4, .6), (2, .6), (3, .5), (4, .7))):
        if app + .35 + i * B * 1 < starts[0] - .3: note_(hz_(k), starts[0] - (int((lead - .35) / B) - i) * B, v * .8, 2.4)
bank(.95)
# ---------- The sounds
car = nz(hit + .2); x = np.arange(len(car)) / R; sp = 1 + .12 * np.clip((x - al) / L, 0, 1); ph = 2 * np.pi * np.cumsum(38 * sp) / R
eng = sum(np.sin(ph * m + m) / m for m in (1, 2, 3, 4, 6)) * .10 * (1 + .15 * lp(nz(hit + .2), 6) * 60); inside = (lp(car, 210) * 3.2 + bp(car, 300, 1500) * .22) * .22 + eng * .35; inside = fade(inside, 1.2, .02); add('fx', inside, 0, .5); add('fx', np.roll(inside, 700)[::1], 0, .18, .8)
def bumpy(t, g): x = ax(.25); add('fx', lp(nz(.25), 130) * np.exp(-x * 20) * 6, t, g); add('fx', lp(nz(.25), 130) * np.exp(-x * 20) * 6, t + .13, g * .7)
for t in (2.2, 5.6): bumpy(t, .12)
st = bp(nz(.9), 500, 3400) * (.4 + .6 * np.abs(np.sin(2 * np.pi * 3.1 * ax(.9)))); w = np.sin(2 * np.pi * np.cumsum(900 + 700 * np.sin(2 * np.pi * 1.7 * ax(.9))) / R) * .22; add('fx', fade(st + w, .05, .3), .0, .16)  # a radio finds its station
def ding(t, g=.5, notes=(1318.5, 1975.5)):
    for i, f in enumerate(notes): x = ax(1.3); a = (np.sin(2 * np.pi * f * x) + .35 * np.sin(2 * np.pi * f * 2.76 * x) * np.exp(-x * 9)) * np.exp(-x * 5.5) * np.minimum(1, x / .002); add('fx', a, t + i * .11, g * .42, .25); add('room', a, t + i * .11, g * .2)
def buzz(t, sec, g): x = ax(sec); a = np.sign(np.sin(2 * np.pi * 158 * x)) * .5 + np.sin(2 * np.pi * 79 * x); add('fx', fade(lp(a, 1300), .02, .04), t, g, .2)
ding(al + .16, .8); buzz(al + .14, .32, .18); buzz(al + .55, .22, .14)
def whoosh(t, sec, f0, f1, g, pan=0): a = sweep(nz(sec), f0, f1); n = len(a); add('fx', a * np.sin(np.pi * np.arange(n) / n) ** 1.5, t, g, pan)
whoosh(1.65, .75, 300, 3200, 1.1, .5); whoosh(fc - .25, .5, 500, 4500, .7); whoosh(hd - .42, .62, 400, 6500, 1.1); ding(hd + .05, .35, (1975.5,)); [whoosh(it + d - .15, .3, 700, 5000, .55, p) for d, p in ((.0, -.4), (.72, .4), (1.22, -.4), (1.66, .4), (2.0, 0))]
ris = sweep(nz(hit - it), 180, 6500) * np.linspace(0, 1, int(R * (hit - it))) ** 2.2; add('fx', ris, it, .85, -.3); add('fx', np.roll(ris, 900), it, .7, .4)
def horn(t, sec, g, up=1):
    x = ax(sec); bend = 1 + .03 * x / sec * up; a = 0
    for f in (349, 440): p = 2 * np.pi * np.cumsum(f * bend) / R; a = a + sum(np.sin(p * m) / m ** .8 for m in range(1, 14))
    a = np.tanh(bp(a, 300, 5200) * .5) * np.linspace(.25, 1, len(a)) ** 1.6; add('fx', fade(a, .02, .03), t, g); add('room', fade(a, .02, .03), t, g * .7)
horn(hit - .80, .80, .36)
x = ax(.6); sk = bp(nz(.6), 700, 2600) * .7 + sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .04 * lp(nz(.6), 30) * 20)) / R) for f in (860, 1130, 1710)) * .16; add('fx', fade(sk, .05, .03), hit - .6, .5, -.2)
# The crash.
x = ax(2.6); boom = np.sin(2 * np.pi * (34 * x - 2.6 * np.exp(-x * 9))) * np.exp(-x * 2.4); add('fx', boom, hit, 1.5)
x = ax(1.1); a = nz(1.1); cr = np.tanh((lp(a, 900) * 4 * np.exp(-x * 11) + bp(a, 900, 7000) * 2.2 * np.exp(-x * 16)) * 1.6); add('fx', cr, hit, .95); add('room', cr, hit, .9)
for k in range(46):  # bent metal
    f = rng.uniform(140, 2300); t = hit + rng.exponential(.12); s = rng.uniform(.15, .7); x = ax(s); a = np.sin(2 * np.pi * f * x * (1 - .04 * x)) * np.exp(-x * rng.uniform(7, 22)); add('fx', a, t, rng.uniform(.03, .12), rng.uniform(-.9, .9)); add('room', a, t, .05)
for k in range(260):  # glass
    f = rng.uniform(2300, 11500); t = hit + .02 + rng.exponential(.38); s = rng.uniform(.04, .28); x = ax(s); a = (np.sin(2 * np.pi * f * x) + .5 * np.sin(2 * np.pi * f * 1.51 * x)) * np.exp(-x * rng.uniform(18, 60)); g = rng.uniform(.01, .09) * np.exp(-(t - hit) * .9); add('fx', a, t, g, rng.uniform(-1, 1)); add('room', a, t, g * .8)
x = ax(af - hit + 2.4); tin = (np.sin(2 * np.pi * 5230 * x) + .5 * np.sin(2 * np.pi * 5237 * x)); add('fx', fade(tin, .7, 2.0), hit + .35, .028)
air = lp(nz(nw - hit), 420) * 2; add('fx', fade(air, 1.2, .4), hit + .4, .05)
x = ax(nw - af + .9); si = np.sin(2 * np.pi * np.cumsum(690 + 230 * np.sin(2 * np.pi * .62 * x)) / R); si = lp(si + .3 * np.sign(si), 1100); si = fade(si, 1.2, .8); add('fx', si, af - .5, .045, -.5); add('room', si, af - .5, .13)  # a siren far away
for t in (cl + .10, cl + 1.15): buzz(t, .6, .2); [ding(t + d, .36, (1046.5, 1318.5, 1568)) for d in (0, .33)]
x = ax(.5); add('fx', sweep(nz(.5), 400, 5000) * np.linspace(0, 1, int(R * .5)) ** 2, nw - .5, .7); ding(ps + .15, .55); buzz(ps + .14, .34, .2)
# The radio: a warm switch, the search for a station, then the music.
def clack(t, g=.5): x = ax(.09); add('fx', bp(nz(.09), 700, 5200) * np.exp(-x * 95) * 2.2 + np.sin(2 * np.pi * 190 * x) * np.exp(-x * 60), t, g); add('room', bp(nz(.09), 700, 5200) * np.exp(-x * 95), t, g * .4)
clack(app - .06, .55); a = bp(nz(.75), 400, 4200) * .8 + np.sin(2 * np.pi * np.cumsum(np.linspace(500, 1900, int(R * .75)) + 500 * np.sin(2 * np.pi * 4 * ax(.75))) / R) * .25; add('fx', fade(a, .05, .35), app, .13)
for t0, t1, g in ((V['5'] + D['5'] * .52, ap, .10),): q = bp(nz(t1 - t0), 70, 1100); add('fx', fade(q * .5, .6, .7), t0, g); m = ax(t1 - t0); add('fx', fade(sum(np.sin(2 * np.pi * 41 * h * m + h) / h for h in (1, 2, 3, 4)) * .12, .6, .7), t0, .35)  # wind and an old engine, at ease
cr = nz(ap - rd) * (rng.random(int(R * (ap - rd))) > .9993); add('fx', bp(cr, 800, 6000), rd, .5)  # the crackle of an old set
whoosh(ap - .3, .6, 300, 2500, .5); clack(ap + .02, .4); clack(en + .02, .3)
# ---------- The voices
def line(k):
    p = f'work/voice/{lang}/{k}.wav'
    if not os.path.exists(p): return None
    a, r = sf.read(p); a = a if a.ndim == 1 else a.mean(1); a = np.interp(np.arange(int(len(a) * R / r)) * r / R, np.arange(len(a)), a) if r != R else a; act = a[np.abs(a) > .02 * np.abs(a).max()]; return a * (.125 / np.sqrt((act ** 2).mean()))
for k, t in V.items():
    a = line(k)
    if a is None: continue
    if k == '3': b = bp(np.pad(a, 2000), 170, 7200)[2000:-2000]; a = np.tanh(b * 1.5) / 1.35
    add('voice', a, t); add('room', a, t, .05 if k == '3' else .09)
# ---------- The mix
n = int(R * 2.0); ir = np.stack([bp(rng.normal(0, 1, n) * np.exp(-np.arange(n) / R * 3.3), 220, 5200) for _ in (0, 1)], 1); ir[:int(R * .014)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); send = buses['room'] + buses['music'] * .22; M = len(send) + n; wet = np.stack([np.fft.irfft(np.fft.rfft(send[:, c], M) * np.fft.rfft(ir[:, c], M), M)[:len(send)] for c in (0, 1)], 1)
v = np.abs(buses['voice']).max(1); e = np.convolve(v, np.ones(4410) / 4410, 'same'); e = np.clip(e / .05, 0, 1); e = lp(e, 4, 1); duck = 1 - .52 * np.clip(e, 0, 1)
mus = buses['music'] * .42
mix = (mus * duck[:, None] + np.tanh(buses['fx'] * .9) / .9 * (1 - .3 * np.clip(e, 0, 1))[:, None] * .8 + wet * .55 * (1 - .3 * np.clip(e, 0, 1))[:, None]) + buses['voice'] * 1.25
mix = mix[:N]; k = int(R * .012); i = int(R * bl); mix[i - int(R * .04):i] *= 1  # keep the joins as they are
o = int(R * 1.5); mix[-o:] *= np.linspace(1, 0, o)[:, None] ** 1.4; 
sf.write(out + '.raw.wav', mix, R, 'FLOAT'); import subprocess; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out + '.raw.wav', '-af', 'volume=2.3dB,aresample=192000,alimiter=limit=0.82:attack=4:release=90:level=0,aresample=48000', '-c:a', 'pcm_s24le', out], check=True); print({k: round(20 * np.log10(np.abs(b).max() + 1e-9), 1) for k, b in buses.items()}, 'starts', [round(s, 2) for s in starts], 'radio', round(rd, 2), 'total', round(end, 2))
if '--stems' in sys.argv: [sf.write(out.replace('.wav', f'-{k}.wav'), b[:N], R) for k, b in buses.items()]
