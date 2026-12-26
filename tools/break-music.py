"""The five seconds of music in a break: a small oud phrase in the Bayati mode over a frame drum, played by this script. Usage: break-music.py OUT.wav"""
import sys, wave
import numpy as np
R = 44100; out = np.zeros(int(R * 5.4)); rng = np.random.default_rng(7)
def pluck(f, sec, loud):
    n = int(R / f); line = np.convolve(rng.uniform(-1, 1, n + 8), np.ones(9) / 9, 'valid'); a = np.empty(int(R * sec))
    for i in range(0, len(a), n):
        m = min(n, len(a) - i); a[i:i + m] = line[:m]; line = .497 * (line + np.roll(line, 1))
    return a / np.abs(a).max() * loud * np.minimum(1, np.arange(len(a)) / 90) * np.exp(-np.arange(len(a)) / R * 1.6)
def put(a, t):
    i = int(R * t); m = min(len(a), len(out) - i); out[i:i + m] += a[:m]
def drum(t, low):
    x = np.arange(int(R * .4)) / R
    put(np.sin(2 * np.pi * (95 * x - 6 * np.exp(-x * 30) / 6)) * np.exp(-x * 13) * .55 if low else rng.normal(0, 1, len(x)) * np.exp(-x * 55) * .10, t)
D = 146.83; mode = [0, 1.5, 3, 5, 7, 8, 10, 12]  # Bayati on D: its second degree lies between two piano keys.
beat = .3125
for at, step, loud in [(0, 0, .8), (1, 3, .6), (1.5, 2, .5), (2, 3, .7), (3, 4, .7), (4, 5, .7), (4.5, 4, .5), (5, 3, .65), (6, 2, .6), (6.5, 3, .5), (7, 1, .7), (8, 2, .65), (9, 1, .6), (9.5, 2, .45), (10, 1, .55), (11, 0, .9)]:
    f = D * 2 ** (mode[step] / 12)
    for detune in (1, 1.003): put(pluck(f * detune, 1.9, loud * .5), at * beat + (.008 if detune > 1 else 0))
for at in (0, 4, 11): put(pluck(D / 2, 2.4, .55), at * beat)
for bar in range(3):  # maqsum: dum tak - tak dum - tak -
    for k, low in ((0, 1), (.5, 0), (1.5, 0), (2, 1), (3, 0)):
        if bar * 4 + k <= 11: drum((bar * 4 + k) * beat, low)
wet = out.copy()
for d, g in ((.031, .22), (.047, .17), (.079, .12), (.113, .08)): wet[int(R * d):] += out[:-int(R * d)] * g
wet[-int(R * .9):] *= np.linspace(1, 0, int(R * .9)) ** 1.5; wet = wet / np.abs(wet).max() * .6
with wave.open(sys.argv[1], 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((wet * 32767).astype('<i2').tobytes())
