"""The music of the app, in the Rast mode. An oud leads a qanun, strings, a ney, a cello and a frame drum; the owner chose it. It welcomes the listener when the radio is switched on, and plays in every break. Played by this script.
Needs numpy, scipy and ffmpeg. Usage: break-music.py OUT.mp3 [LIGHTS.txt]
LIGHTS: twenty times a second how strong eight bands of the sound are, 0 to 9 each. The lights of the radio follow it (MUSIC in index.html)."""
import subprocess, sys
import numpy as np
from scipy.signal import iirpeak, lfilter, butter
R = 44100; SEC = 8.2; dry = np.zeros(int(R * SEC) + R); rng = np.random.default_rng(5)
def string(f, sec, loud, where=.17, hard=.6, ring=1.0, back=False):
    """One gut string struck by the risha, a long quill: its place on the string takes some overtones away, and the wooden top drinks the high ones first."""
    n = int(R * sec); T = R / f - .5; N = int(T - .3); d = T - N; d1 = (1 - d) / (1 + d)
    x = np.zeros(n); p = int(R / f); noise = rng.normal(0, 1, p) ; tri = np.interp(np.arange(p), [0, p * where, p], [0, 1, 0]); ex = np.diff(np.r_[0, tri]) * p * .12 + noise * .55 * hard
    b, a = butter(1, min(.95, (1500 + 5200 * hard * loud ** .5) / (R / 2))); ex = lfilter(b, a, ex); x[:p] = ex; q = int(p * where); y = x.copy(); y[q:] -= .75 * x[:n - q]
    g = 10 ** (-3 / (f * 4.2 * ring * (110 / f) ** .35)) ; s = .5 - .06 * min(1, 200 / f); s = .42  # how fast it fades, and how fast it gets darker
    # y[n] = x[n] + g * allpass(lowpass(y[n - N]))
    lp = np.array([1 - s, s]); num = np.convolve(lp, [d1, 1]) * g; den = np.zeros(N + 4); den[0] = 1; den[1] = d1; den[N:N + 3] -= num
    out = lfilter([1, d1], den, y); out -= lfilter(*butter(1, 55 / (R / 2)), out); m = np.abs(out[:R // 4]).max(); e = np.minimum(1, np.arange(n) / 40) * np.minimum(1, (n - np.arange(n)) / 1500)
    return out / m * e
def click(loud):  # the quill on the string and on the wood
    n = int(R * .03); a = rng.normal(0, 1, n) * np.exp(-np.arange(n) / R * 260); b, c = butter(2, [900 / (R / 2), 4200 / (R / 2)], 'band'); return lfilter(b, c, a) * loud * .13
def put(a, t):
    i = int(R * max(0, t)); m = min(len(a), len(dry) - i); dry[i:i + m] += a[:m]
def note_(f, t, loud, sec=2.6, hard=None, slide=None):
    hard = .35 + .5 * loud if hard is None else hard; t += rng.normal(0, .004); where = rng.uniform(.13, .2)
    for k, (d, g) in enumerate(((1, 1), (1.0022, .85))):  # every course is a pair of strings
        a = string(f * d, sec, loud, where, hard) * loud * g * .5
        if slide: # the finger comes up to the note, as on a neck without frets
            x = np.arange(len(a)) / R; back = np.cumsum(2 ** (-slide / 12 * np.exp(-x * 38))); a = np.interp(back, np.arange(len(a)), a, right=0)
        put(a, t + k * .0045)
    put(click(loud), t)
C = 130.81; mode = [0, 2, 3.5, 5, 7, 9, 10.5, 12, 14, 15.5, 17, 19]  # Rast on C: its third and seventh lie between two piano keys.
hz_ = lambda s: C * 2 ** (mode[s] / 12)
beat = .43  # The owner chose this pace: the last note falls after 5.2 seconds and rings out.
# One line and nothing behind it: every note ends the one before, as on a single string.
tune = [(0, 0, .6), (.5, 2, .62), (1, 3, .55), (1.5, 4, .8), (2, 5, .62), (2.5, 6, .68), (3, 7, 1), (4.5, 6, .62), (5, 5, .66), (5.5, 4, .82), (7, 5, .6), (7.5, 4, .64), (8, 3, .7), (8.5, 2, .85), (10, 3, .6), (10.5, 2, .64), (11, 1, .7), (11.5, 2, .58), (12, 0, 1)]
line = []
for at, s, loud in tune: line.append((at * beat, hz_(s), loud, 1.2 if s in (7, 2) and loud > .8 else None))
for at, s, v in ((4.1, 8, .36), (6.6, 5, .36), (9.6, 3, .34)): line.append((at * beat, hz_(s), v, None))  # small turns on the long notes
line.sort()
for k, (t, f, v, sl) in enumerate(line):
    whole = dry; dry = np.zeros_like(whole); note_(f, t, v * .9, 4.2, slide=sl)
    if k + 1 < len(line): c = int(R * (line[k + 1][0] + .004)); w = int(R * .03); dry[c:c + w] *= np.linspace(1, 0, w); dry[c + w:] = 0
    dry += whole
# The bowl of the oud: a deep, round body.
wood = dry * .55
SOFT = 1.45
for f, q, g in ((98, 5, .9), (176, 5, .8), (262, 6, .55), (410, 6, .45), (640, 5, .35), (1150, 3, .28), (2100, 2.5, .2)): b, a = iirpeak(f / (R / 2), q); wood += lfilter(b, a, dry) * g
# Under it, slowly swelling: strings, a cello on the low notes, and a ney that answers on the long ones.
soft = np.zeros_like(dry)
def lay(a, t):
    i = int(R * max(0, t)); m = min(len(a), len(soft) - i); soft[i:i + m] += a[:m]
def swell(n, up, down): x = np.arange(n) / R; return np.sin(np.pi / 2 * np.minimum(1, x / up)) ** 2 * np.sin(np.pi / 2 * np.minimum(1, (n / R - x) / down)) ** 2
def bowed(f, t, sec, loud, top, up=.9, down=1.1):
    n = int(R * sec); x = np.arange(n) / R; a = np.zeros(n)
    for v in range(6):
        d = 2 ** (rng.normal(0, 4.5) / 1200); wob = np.cumsum(1 + .0022 * np.sin(2 * np.pi * rng.uniform(4.6, 5.6) * x + rng.uniform(0, 6)) * np.minimum(1, x / .8)) / R; ph = rng.uniform(0, 1)
        for h in range(1, int(min(14, top * 2.2 / f)) + 1): a += np.sin(2 * np.pi * h * (f * d * wob + ph)) / h ** 1.15 / (1 + (h * f / top) ** 4) ** .5
    lay(a / 9 * loud * swell(n, up, down), t)
def ney(f, t, sec, loud):
    n = int(R * sec); x = np.arange(n) / R; vib = np.minimum(1, np.maximum(0, x - .35) / .5); ph = 2 * np.pi * np.cumsum(f * (1 - .018 * np.exp(-x * 14) + .0055 * vib * np.sin(2 * np.pi * 4.8 * x))) / R
    a = sum(np.sin(k * ph) * g for k, g in ((1, 1), (2, .32), (3, .2), (4, .05), (5, .04))) * (1 + .08 * vib * np.sin(2 * np.pi * 4.8 * x)); b, c = butter(2, [f * .9 / (R / 2), f * 4 / (R / 2)], 'band'); a += lfilter(b, c, rng.normal(0, 1, n)) * .22
    lay(a * loud * swell(n, .22, .45), t)
B = beat
for a, b, chord in ((0, 3.4, (0, 4, 7)), (2.7, 7.4, (0, 2, 4, 7)), (6.6, 10.4, (3, 5, 7)), (9.7, 12.7, (1, 4, 6)), (11.7, 23.5, (0, 2, 4, 7))):
    for k in chord: bowed(hz_(k) * (2 if k < 3 else 1), a * B, (b - a) * B, .085, 1500)
for a, b, f in ((0, 6.8, C / 2), (6.3, 10.3, C * 2 ** (5 / 12) / 2), (9.7, 12.4, C * .75), (11.8, 23.4, C / 2)): bowed(f * 1.0, a * B, (b - a) * B, .15, 520, .5, 1.3); bowed(f * 2, a * B, (b - a) * B, .06, 700, .6, 1.3)
for a, b, k in ((3.2, 4.7, 7), (5.7, 7.2, 4), (8.7, 10.2, 2), (12.4, 14.6, 4), (14.4, 19, 7)): ney(hz_(k) * 2, a * B, (b - a) * B, .05)
# The qanun: it runs up as the radio lights, doubles the strong notes an octave higher, and shimmers on the long ones.
bright = np.zeros_like(dry)
def qanun(f, t, loud, sec=1.6):
    for k, d in enumerate((1, 1.0012, .9989)): a = string(f * d, sec, .9, .09, .95) * loud * .33; i = int(R * max(0, t + k * .002)); m = min(len(a), len(bright) - i); bright[i:i + m] += a[:m]
for i, k in enumerate((0, 2, 4, 7, 9, 11)): qanun(hz_(k) * 2, .03 + i * .076, .3 + .04 * i)
for at, k, v in tune:
    if v >= .62 and at > 0: qanun(hz_(k) * 2, at * B + .008, .34 * v)
for a, b, k, k2 in ((3.5, 4.5, 7, 9), (6, 7, 4, 7), (9, 10, 2, 4)):
    for i, t in enumerate(np.arange(a * B, b * B - .03, B / 4)): qanun(hz_(k if i % 2 == 0 else k2) * 2, t, .17 + .02 * i, .7)
for i, k in enumerate((4, 7, 9, 11, 9, 7)): qanun(hz_(k) * 2, 12 * B + .13 + i * .127, .32 - .025 * i, 2.4)
# The frame drum with its cymbals, in the maqsum: dum tak - tak dum - tak -
def drum(t, kind, v):
    n = int(R * .6); x = np.arange(n) / R; ns = rng.normal(0, 1, n); hp = lfilter(*butter(2, 5200 / (R / 2), 'high'), ns); md = lfilter(*butter(2, [500 / (R / 2), 2600 / (R / 2)], 'band'), ns)
    if kind == 'dum': a = np.sin(2 * np.pi * (78 * x - .3 * np.exp(-x * 26))) * np.exp(-x * 8.5) * .8 + np.sin(2 * np.pi * 163 * x) * np.exp(-x * 17) * .2 + md * np.exp(-x * 130) * .12
    elif kind == 'tak': a = md * np.exp(-x * 62) * .3 + np.sin(2 * np.pi * 345 * x) * np.exp(-x * 40) * .18 + hp * np.exp(-x * 24) * .05
    else: a = hp * np.exp(-x * 34) * .07 + sum(np.sin(2 * np.pi * f * x) for f in (6100, 7430, 8890)) * np.exp(-x * 26) * .008
    a *= np.minimum(1, x / .0015); i = int(R * max(0, t + rng.normal(0, .003))); m = min(n, len(bright) - i); bright[i:i + m] += a[:m] * v * .62
for bar in range(3):
    for k, kind, v in ((0, 'dum', 1), (.5, 'tak', .8), (1, 'zil', .7), (1.5, 'tak', .9), (2, 'dum', .9), (2.5, 'zil', .6), (3, 'tak', 1), (3.5, 'zil', .7), (3.75, 'tak', .4)): drum((bar * 4 + k) * B, kind, v * (.75 if bar == 0 else 1))
drum(12 * B, 'dum', 1.15); drum(12 * B + .01, 'zil', 1.3)
# A room with stone walls.
print('oud/soft dB', 20*np.log10(wood[:R*5].std()/soft[:R*5].std())); wood = wood + soft * SOFT + bright;  n = int(R * 2); ir = rng.normal(0, 1, n) * np.exp(-np.arange(n) / R * 4.6); b, a = butter(1, [250 / (R / 2), 3800 / (R / 2)], 'band'); ir = lfilter(b, a, ir); ir[:int(R * .012)] = 0; ir /= np.sqrt((ir ** 2).sum())
L = len(wood) + n; room = np.fft.irfft(np.fft.rfft(wood, L) * np.fft.rfft(ir, L), L)[:len(wood)]
wet = (wood + room * .2)[:int(R * SEC)]; end = int(R * 1.7); wet[-end:] *= np.linspace(1, 0, end) ** 1.3
wet = np.tanh(wet / np.percentile(np.abs(wet), 99.8) * .85) * .24  # Quiet, about 10 dB under the announcer: the owner found it too loud.
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '1', '-i', '-', '-b:a', '96k', sys.argv[1]], input=wet.astype('<f4').tobytes(), check=True)
if len(sys.argv) > 2:
    W = 4096; edge = np.geomspace(55, 7000, 9); hz = np.fft.rfftfreq(W, 1 / R); rows = []
    for t in np.arange(0, SEC - .001, .05):
        i = int(t * R); y = np.pad(wet, (W // 2, W))[i:i + W] * np.hanning(W); p = np.abs(np.fft.rfft(y)); rows.append([np.sqrt((p[(hz >= a) & (hz < b)] ** 2).sum()) for a, b in zip(edge, edge[1:])])
    m = np.array(rows); m = np.log(m + 1e-3); low, high = np.percentile(m, 22, axis=0), np.percentile(m, 98, axis=0); m = np.clip((m - low) / (high - low), 0, 1); m = (m ** 1.35 * 9).round().astype(int)
    for k in range(1, len(m)): m[k] = np.maximum(m[k], m[k - 1] - 2)  # A light goes out slowly.
    open(sys.argv[2], 'w').write(''.join(map(str, m.flatten())))
