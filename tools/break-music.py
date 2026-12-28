"""The music of the app: it welcomes the listener when the radio is switched on, and plays in every break. A bright oud and qanun phrase in the Rast mode over
strings and a frame drum, played by this script. Usage: break-music.py OUT.mp3 [LIGHTS.txt]
LIGHTS: twenty times a second how strong eight bands of the sound are, 0 to 9 each. The lights of the radio follow it (MUSIC in index.html)."""
import subprocess, sys
import numpy as np
R = 44100; SEC = 7.2; out = np.zeros(int(R * SEC)); rng = np.random.default_rng(11)
def pluck(f, sec, loud, soft=9, fade=1.6):
    n = int(R / f); line = np.convolve(rng.uniform(-1, 1, n + soft - 1), np.ones(soft) / soft, 'valid'); a = np.empty(int(R * sec))
    for i in range(0, len(a), n):
        m = min(n, len(a) - i); a[i:i + m] = line[:m]; line = .4985 * (line + np.roll(line, 1))
    a -= a.mean(); return a / np.abs(a).max() * loud * np.minimum(1, np.arange(len(a)) / 90) * np.exp(-np.arange(len(a)) / R * fade)
def put(a, t):
    i = int(R * t); m = min(len(a), len(out) - i); out[i:i + m] += a[:m]
def strings(f, t, sec, loud):
    x = np.arange(int(R * sec)) / R; a = np.zeros(len(x))
    for d in (.9965, 1, 1.0038):
        for h in range(1, 7): a += np.sin(2 * np.pi * f * d * h * x + .012 * h * np.sin(2 * np.pi * 5.2 * x) * h + d * 90 * h) / h ** 1.9
    put(a / 5 * loud * np.minimum(1, x / .55) * np.minimum(1, (sec - x) / .9), t)
def bell(f, t, loud):
    x = np.arange(int(R * 2.2)) / R; put(sum(np.sin(2 * np.pi * f * k * x) * g * np.exp(-x * z) for k, g, z in ((1, 1, 2.4), (2.76, .35, 5), (5.4, .12, 9))) * loud, t)
def drum(t, kind, v=1):
    x = np.arange(int(R * .45)) / R
    if kind == 'dum': put(np.sin(2 * np.pi * (82 * x - .22 * np.exp(-x * 28))) * np.exp(-x * 10) * .62 * v, t)
    else: put((np.diff(rng.normal(0, 1, len(x) + 1)) * np.exp(-x * 60) * .055 + np.sin(2 * np.pi * 320 * x) * np.exp(-x * 45) * .12) * v, t)
C = 130.81; mode = [0, 2, 3.5, 5, 7, 9, 10.5, 12, 14, 15.5, 17, 19]  # Rast on C: its third and seventh lie between two piano keys.
note = lambda s: C * 2 ** (mode[s] / 12)
beat = .3
for i, s in enumerate((0, 2, 4, 7, 9, 11)): put(pluck(note(s) * 2, 1.7, .17 + .03 * i, 4, 2.2), i * .055)  # the radio lights up: a run of the qanun
tune = [(1.5, 4, .75), (2, 5, .6), (2.5, 6, .65), (3, 7, .9), (4.5, 6, .55), (5, 5, .6), (5.5, 4, .7), (7, 5, .55), (7.5, 4, .6), (8, 3, .65), (8.5, 2, .75), (10, 3, .55), (10.5, 2, .6), (11, 1, .65), (11.5, 2, .5), (12, 0, .95)]
for at, s, loud in tune:
    for d, g in ((1, .5), (1.003, .42), (.5, .16)): put(pluck(note(s) * d, 2.1, loud * g), at * beat + (.007 if d > 1 else 0))
    if loud >= .7: put(pluck(note(s) * 2, 1.4, loud * .17, 4, 2.6), at * beat + .01)
for at, s in ((0, 0), (4, 0), (8, 3), (12, 0)): put(pluck(note(s) / 2, 2.8, .5, 14, 1.2), at * beat + .33 * (at == 0))
for at, sec, chord in ((.3, 2.6, (0, 4, 7)), (2.3, 2.1, (3, 5, 7)), (3.5, 3.6, (0, 4, 7, 11))):
    for s in chord: strings(note(s), at, sec, .085)
for i, s in enumerate((4, 7, 9, 11)): put(pluck(note(s) * 2, 1.8, .2, 4, 2), 12 * beat + .06 + i * .07)
bell(note(7) * 4, 12 * beat + .34, .07); bell(note(4) * 4, .36, .05)
for bar in range(3):  # maqsum: dum tak - tak dum - tak -
    for k, kind in ((0, 'dum'), (.5, 'tak'), (1.5, 'tak'), (2, 'dum'), (3, 'tak'), (3.5, 'tak')): drum((bar * 4 + k) * beat, kind, .8 if bar == 0 and k < 1 else .6 if k == 3.5 else 1)
drum(12 * beat, 'dum', 1.1)
wet = out.copy()
for d, g in ((.029, .2), (.043, .16), (.071, .13), (.107, .1), (.163, .07), (.227, .05)): wet[int(R * d):] += out[:-int(R * d)] * g
end = int(R * 1.3); wet[-end:] *= np.linspace(1, 0, end) ** 1.4; wet = np.tanh(wet / np.percentile(np.abs(wet), 99.7) * .8) * .52
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '1', '-i', '-', '-b:a', '96k', sys.argv[1]], input=wet.astype('<f4').tobytes(), check=True)
if len(sys.argv) > 2:
    W = 4096; edge = np.geomspace(55, 7000, 9); hz = np.fft.rfftfreq(W, 1 / R); rows = []
    for t in np.arange(0, SEC - .001, .05):
        i = int(t * R); y = np.pad(wet, (W // 2, W))[i:i + W] * np.hanning(W); p = np.abs(np.fft.rfft(y)); rows.append([np.sqrt((p[(hz >= a) & (hz < b)] ** 2).sum()) for a, b in zip(edge, edge[1:])])
    m = np.array(rows); m = np.log(m + 1e-3); low, high = np.percentile(m, 22, axis=0), np.percentile(m, 98, axis=0); m = np.clip((m - low) / (high - low), 0, 1); m = (m ** 1.35 * 9).round().astype(int)
    for k in range(1, len(m)): m[k] = np.maximum(m[k], m[k - 1] - 2)  # A light goes out slowly.
    open(sys.argv[2], 'w').write(''.join(map(str, m.flatten())))
