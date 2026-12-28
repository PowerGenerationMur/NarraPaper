"""Music, sounds and voices of the second look: warm, close, natural. score2.py OUT.wav  (instruments: score.py and the app's own)"""
import ast, sys, os, json, subprocess
import numpy as np, soundfile as sf
from scipy.signal import butter, lfilter, sosfiltfilt, iirpeak
from cut2 import cut
out = sys.argv[1]; K = cut(); T, V, D = K['T'], K['V'], K['D']; R = 44100; N = int(R * T['total']); rng = np.random.default_rng(5)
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
# ---------- The sounds
def bumpy(t, g): x = ax(.25); add('fx', lp(nz(.25), 130) * np.exp(-x * 20) * 6, t, g); add('fx', lp(nz(.25), 130) * np.exp(-x * 20) * 6, t + .13, g * .7)
def ding(t, g=.5, notes=(1318.5, 1975.5)):
    for i, f in enumerate(notes): x = ax(1.3); a = (np.sin(2 * np.pi * f * x) + .35 * np.sin(2 * np.pi * f * 2.76 * x) * np.exp(-x * 9)) * np.exp(-x * 5.5) * np.minimum(1, x / .002); add('fx', a, t + i * .11, g * .42, .25); add('room', a, t + i * .11, g * .2)
def buzz(t, sec, g): x = ax(sec); a = np.sign(np.sin(2 * np.pi * 158 * x)) * .5 + np.sin(2 * np.pi * 79 * x); add('fx', fade(lp(a, 1300), .02, .04), t, g, .2)
def whoosh(t, sec, f0, f1, g, pan=0): a = sweep(nz(sec), f0, f1); n = len(a); add('fx', a * np.sin(np.pi * np.arange(n) / n) ** 1.5, t, g, pan)
def clack(t, g=.5): x = ax(.09); add('fx', bp(nz(.09), 700, 5200) * np.exp(-x * 95) * 2.2 + np.sin(2 * np.pi * 190 * x) * np.exp(-x * 60), t, g); add('room', bp(nz(.09), 700, 5200) * np.exp(-x * 95), t, g * .4)
P = lambda *k: [T[x] for x in k]; wh, tx, hn, gl, nr, up, to, hit, ca, dz, cl, nw, d2, ch, wo, rd, cla, da, ap, en, end = P('wheel', 'text', 'hand', 'glance', 'near', 'up', 'touch', 'hit', 'cars', 'dazed', 'call', 'news', 'dent2', 'chat', 'words', 'radio', 'classic', 'dash', 'app', 'end', 'total')
clear(); bz = V['2'] - .42
# ---------- The music. Sunset: an oud that takes its time, over long strings; no drum.
for t, s, v, h in ((.35, 0, .8, 2.6), (1.05, 4, .6, 1.8), (1.4, 5, .55, 1.6), (1.75, 7, .85, 2.4), (2.9, 6, .5, 1.4), (3.2, 5, .5, 1.4), (3.5, 4, .75, 2.2), (4.4, 2, .5, 1.5), (4.7, 3, .5, 1.5), (5.0, 4, .7, 2.0), (5.75, 1, .5, 1.6), (6.05, 0, .7, 2.4)): note_(hz_(s), t, v, h, slide=1.1 if v > .82 else None)
for a, b, ks in ((.0, 3.4, (0, 4, 7)), (2.9, 5.2, (2, 4, 6)), (4.8, 8.4, (0, 4, 7))): [bowed(hz_(k) * (2 if k < 3 else 1), a, b - a, .085, 1700, .9, 1.0) for k in ks]; bowed(C / 2, a, b - a, .15, 500, .9, 1.0)
ney(hz_(7) * 2, 1.9, 1.5, .045); ney(hz_(4) * 2, 3.7, 1.5, .04); bank(.95)
# One look at the phone: the warmth stays behind, one note is left.
bowed(C / 2, 7.9, to - 7.7, .16, 420, 1.2, .15); bowed(C * 1.0595, gl - .4, to - gl + .5, .055, 900, 1.4, .12); bowed(C * 1.498, hn, to - hn, .05, 1100, 1.8, .12)
for i, t in enumerate(np.arange(hn + .3, up, .86)): note_(C * 2 ** ((12, 13)[i % 2] / 12), t, .35, 1.0)
bank(.9)
# After the bump he breathes: a few notes, then his mother, then the news.
bowed(C / 2, ca + .3, nw - ca + .3, .13, 420, 1.2, .7); [bowed(hz_(k), dz, nw - dz + .4, .055, 1200, 1.2, .8) for k in (2, 4, 6)]
for t, s, v in ((dz + .15, 4, .5), (dz + .95, 3, .42), (dz + 1.7, 1, .5), (cl + .75, 2, .45)): note_(hz_(s), t, v, 1.8)
bank(.95)
for i in range(int((ch - nw - .5) / .43)):  # the news: plucked, small, its own
    at = nw + .5 + i * .43; qanun(hz_((0, 4, 7, 4)[i % 4]) * 2, at, .32 if i % 4 == 0 else .2); (i % 4 == 0) and bowed(C / 2 if i % 8 < 4 else C * .75, at, 1.8, .13, 600, .1, .4)
bank(.6)
for d, k in ((0, 5), (.16, 7), (.32, 11)): x = ax(1.6); add('music', sum(np.sin(2 * np.pi * hz_(k) * 2 * m * x) * g * np.exp(-x * (2.6 + m)) for m, g in ((1, 1), (2, .35), (3, .2))), nw + d, .11, (d - .16) * 2)
# He is well: the light comes back, and the ney says the sentence before the voice does.
for a, b, ks in ((ch, wo + .4, (3, 5, 7)), (wo, rd + .3, (0, 4, 7))): [bowed(hz_(k) * (2 if k < 3 else 1), a, b - a, .085, 1700, .7, .8) for k in ks]; bowed(C / 2 * (2 ** (5 / 12) if a == ch else 1), a, b - a, .15, 520, .6, .8)
for t, s, v in ((ch + .75, 5, .6), (ch + 1.2, 7, .7), (ch + 1.9, 6, .5), (wo + .1, 4, .7)): note_(hz_(s), t, v, 2.0)
ney(hz_(7) * 2, wo + .3, 1.0, .05); ney(hz_(6) * 2, wo + 1.25, .6, .05); ney(hz_(4) * 2, wo + 1.8, 1.7, .055); bank(.95)
# The answer: the owner's own tune, at its pace.
loop = 16 * B; last = en - 12 * B - 1.9; starts = [last]
while starts[0] - loop > rd + .1: starts.insert(0, starts[0] - loop)
lead = starts[0] - rd
for i, s in enumerate(starts): theme(s, min(2, i + (len(starts) < 3)), i == len(starts) - 1)
if lead > .8:
    bowed(C / 2, rd + .1, lead + 1, .15, 520, .8, 1); [bowed(hz_(k), rd + .2, lead + .8, .08, 1500, 1, 1) for k in (0, 4, 7)]
    for i, (k, v) in enumerate(((0, .7), (4, .6), (7, .8), (6, .5), (4, .6), (2, .6), (3, .5), (4, .7))):
        at = starts[0] - (int((lead - .35) / B) - i) * B
        if rd + .3 < at < starts[0] - .3: note_(hz_(k), at, v * .8, 2.4)
bank(.95)
[bowed(hz_(k) * (2 if k < 3 else 1), en + .3, end - en + .3, .07, 1500, 1.4, 1.2) for k in (0, 4, 7)]; bowed(C / 2, en + .3, end - en + .3, .13, 500, 1.4, 1.2); se = V['8'] + D['8'] + .12
for i, k in enumerate((0, 2, 4, 7, 9)): qanun(hz_(k) * 2, se + i * .09, .22)
note_(hz_(4), se, .6, 2.0); note_(hz_(0), se + .5, .9, 3); bank(.9)
# ---------- The sounds: the inside of a quiet car, the evening outside.
c = nz(hit + .5); x = np.arange(len(c)) / R; ph = 2 * np.pi * 33 * x; sp = np.interp(x, [0, up, hit + .3, 9e9], [1, 1, .25, 0]); hum = (lp(c, 170) * 3.4 + bp(c, 250, 1100) * .16 * (1 + .4 * lp(nz(hit + .5), .7) * 60)) * .2 + sum(np.sin(ph * m + m) / m for m in (1, 2, 3)) * .03; add('fx', fade(hum * sp, 1.0, .3), 0, .42, -.2); add('fx', np.roll(fade(hum * sp, 1.0, .3), 900), 0, .22, .7)
for t in (1.6, 3.3, 5.2): w = bp(nz(1.1), 250, 1700); add('fx', w * np.sin(np.pi * np.arange(len(w)) / len(w)) ** 3, t, .10, rng.uniform(-.8, .8))  # a car passes
for t in (2.4, 6.0): bumpy(t, .08)
buzz(bz, .34, .22); ding(bz + .03, .5, (1318.5, 1760)); ding(hn + .1, .2, (1760,))
def leather(t, g): x = ax(.3); add('fx', bp(nz(.3), 500, 2600) * np.sin(np.pi * x / .3) ** 2, t, g, .3)
leather(tx + .1, .10); leather(gl + .1, .07)
def brush(t, g): x = ax(.24); a = bp(nz(.24), 900, 2600) * .5 + sum(np.sin(2 * np.pi * f * (1 - .03 * x) * x) for f in (980, 1290)) * .12; add('fx', fade(a, .03, .06), t, g, -.1)
brush(hit - .30, .34)
x = ax(.6); add('fx', np.sin(2 * np.pi * (58 * x - .9 * np.exp(-x * 26))) * np.exp(-x * 9), hit, .85)  # a light bump: body, plastic, belts
x = ax(.35); a = nz(.35); add('fx', lp(a, 700) * 2.6 * np.exp(-x * 20) + bp(a, 1200, 3800) * .9 * np.exp(-x * 34), hit, .55); add('room', lp(a, 1400) * np.exp(-x * 20), hit, .3)
for k in range(9): f = rng.uniform(500, 2100); s = .08; x = ax(s); add('fx', (np.sin(2 * np.pi * f * x) + bp(nz(s), 800, 4000) * .5) * np.exp(-x * 60), hit + .03 + rng.exponential(.07), rng.uniform(.04, .12), rng.uniform(-.6, .6))
leather(hit + .22, .12)
for i in range(3): x = ax(.1); add('fx', bp(nz(.1), 1500, 5000) * np.exp(-x * 45), hit + .55 + i * .16, .05)  # keys that swing
n = 0; t = ca - .25
while t < nw + .3:  # The hazard lights: tick, tock.
    for d, f, g in ((.05, 1500, .30), (.38, 1050, .24)): x = ax(.05); add('fx', bp(nz(.05), f * .6, f * 3) * np.exp(-x * 130) * 1.6 + np.sin(2 * np.pi * f * x) * np.exp(-x * 150) * .5, t + d, g * (1 if t < cl else .7), .15)
    t += 1 / 1.45
air = lp(nz(nw - hit + .3), 500) * 2 + bp(nz(nw - hit + .3), 1500, 4000) * .06; add('fx', fade(air, 1.0, .5), hit + .3, .06)
for q in (0, 1):  # crickets of the evening
    x = ax(nw - ca + .3); add('fx', fade(np.sin(2 * np.pi * (4150 + 260 * q) * x) * (np.sin(2 * np.pi * (17 + q) * x) > .2) * (np.sin(2 * np.pi * (.9 + .17 * q) * x + q) > .1), .8, .5), ca, .006, q * 1.4 - .7)
bk = lp(rng.normal(0, 1, int(R * .5)), 900) * np.sin(np.pi * ax(.5) / .5) ** 2; add('fx', bk, dz + .5, .16); add('fx', bk[::-1], dz + 1.1, .12)  # he breathes
for t in (cl + .10, cl + 1.10): buzz(t, .6, .18); [ding(t + d, .26, (1046.5, 1318.5, 1568)) for d in (0, .33)]
x = ax(2.6); si = np.sin(2 * np.pi * np.cumsum(620 + 170 * np.sin(2 * np.pi * .5 * x)) / R); add('room', fade(lp(si, 900), 1.0, 1.0), d2 - .8, .05)
def pop(t, f, g): x = ax(.16); add('fx', np.sin(2 * np.pi * np.cumsum(f * (1 + .5 * np.exp(-x * 40))) / R) * np.exp(-x * 26), t, g)
pop(ch + .12, 620, .28); pop(ch + .72, 840, .30)
clack(rd - .06, .5); a = bp(nz(.75), 400, 4200) * .8 + np.sin(2 * np.pi * np.cumsum(np.linspace(500, 1900, int(R * .75)) + 500 * np.sin(2 * np.pi * 4 * ax(.75))) / R) * .25; add('fx', fade(a, .05, .35), rd, .11)
q = bp(nz(ap - T['spider'] + .3), 70, 1000); add('fx', fade(q * .5, .6, .7), T['spider'] - .2, .07); m = ax(ap - T['spider'] + .3); add('fx', fade(sum(np.sin(2 * np.pi * 39 * h * m + h) / h for h in (1, 2, 3, 4)) * .12, .6, .7), T['spider'] - .2, .26)
t = rd + 1.2
while t < ap + 2:  # Birds of the morning.
    f = rng.uniform(2600, 4300); p = rng.uniform(-.9, .9); g = rng.uniform(.010, .024)
    for k in range(rng.integers(2, 6)): s = rng.uniform(.05, .11); x = ax(s); a = np.sin(2 * np.pi * np.cumsum(f * (1 + .16 * np.sin(np.pi * x / s) * (1 if k % 2 else -1))) / R) * np.sin(np.pi * x / s) ** 2; add('fx', a, t + k * .13, g, p); add('room', a, t + k * .13, g)
    t += rng.uniform(.8, 1.9)
clack(ap + .05, .3); x = ax(1.2); [add('fx', np.sin(2 * np.pi * f * x) * np.exp(-x * 7), ap + .35, .02, .4) for f in (2950, 4710, 7300)]; clack(en + .02, .25)  # a spoon and a glass of tea
# ---------- The voice, close
def line(k):
    p = f'work/voice/b/{k}.wav'
    if not os.path.exists(p): return None
    a, r = sf.read(p); a = a if a.ndim == 1 else a.mean(1); a = np.interp(np.arange(int(len(a) * R / r)) * r / R, np.arange(len(a)), a) if r != R else a; act = a[np.abs(a) > .02 * np.abs(a).max()]; return a * (.125 / np.sqrt((act ** 2).mean()))
for k, t in V.items():
    a = line(k)
    if k == '3': a = bp(np.pad(a, 2000), 120, 9500)[2000:-2000]
    add('voice', a, t); add('room', a, t, .035)
# ---------- The mix
n = int(R * 2.0); ir = np.stack([bp(rng.normal(0, 1, n) * np.exp(-np.arange(n) / R * 3.3), 220, 5200) for _ in (0, 1)], 1); ir[:int(R * .014)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); send = buses['room'] + buses['music'] * .22; M = len(send) + n; wet = np.stack([np.fft.irfft(np.fft.rfft(send[:, c], M) * np.fft.rfft(ir[:, c], M), M)[:len(send)] for c in (0, 1)], 1)
def far(b, a0, a1):  # While he looks at the phone, the world is far away.
    x = np.arange(len(b)) / R; w = (np.clip((x - a0) / .5, 0, 1) * np.clip((a1 - x) / .06, 0, 1))[:, None]; m = np.stack([lp(b[:, c], 420) for c in (0, 1)], 1); return b * (1 - w) + m * w * 1.15
v = np.abs(buses['voice']).max(1); e = np.convolve(v, np.ones(4410) / 4410, 'same'); e = lp(np.clip(e / .05, 0, 1), 3, 1); e = np.clip(e, 0, 1)[:, None]
mix = far(buses['music'] * .46, gl - .2, hit) * (1 - .45 * e) + far(np.tanh(buses['fx'] * .9) / .9, gl - .2, hit - .32) * (1 - .3 * e) * .85 + wet * .5 * (1 - .3 * e) + buses['voice'] * 1.25
mix = mix[:N]; o = int(R * 1.5); mix[-o:] *= np.linspace(1, 0, o)[:, None] ** 1.4
sf.write(out + '.raw.wav', mix, R, 'FLOAT'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out + '.raw.wav', '-af', 'volume=4.1dB,aresample=192000,alimiter=limit=0.74:attack=4:release=90:level=0,aresample=48000', '-c:a', 'pcm_s24le', out], check=True); print({k: round(20 * np.log10(np.abs(b).max() + 1e-9), 1) for k, b in buses.items()}, [round(s, 2) for s in starts], round(end, 2))
