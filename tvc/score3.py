"""Music, sounds and voices of the third film. score3.py OUT.wav  (instruments and tools: the first half of score2.py)"""
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'score2.py')).read(); exec(src[:src.index('P = lambda *k')].replace('from cut2 import cut', 'from cut3 import cut'))
ja, s2, di, hn, bu, hit, calm, man, op, ra, cl, m2, r2, ap, ph, rd, cf, he, sh, wo, ri, en, end = (T[k] for k in 'jam side2 ding hand bump hit calm man open radio click man2 radio2 app phone read cafe hear shower wood ride end total'.split())
def tone_(f, sec, g=1): x = ax(sec); return np.sin(2 * np.pi * f * x) * g
def pit(f0, f1, sec): return np.sin(2 * np.pi * np.cumsum(np.geomspace(f0, f1, int(R * sec))) / R)
clear()
# ---------- 1. The jam: a lazy, slightly comic walk of the oud, that stops to yawn.
b = .60; walk = ((0, 0, .7), (1, 4, .45), (2, 2, .6), (3, 4, .4), (4, 1, .6), (5, 3, .42), (6, 0, .7)); t0 = .5; k = 0
while t0 + k * b * 8 < hn - .6:
    for at, s, v in walk:
        t = t0 + (k * 8 + at) * b
        if t < hn - .2: note_(hz_(s) * (.5 if s in (0, 1, 2) else 1), t, v, .55); qanun(hz_(s) * 2, t + .3, .09 if at % 2 else .04)
    if t0 + (k * 8 + 6.5) * b < hn - .8: ney(hz_(4), t0 + (k * 8 + 5.2) * b, 1.5, .055)
    k += 1
for a, z in ((.2, hn),): bowed(C / 2, a, z - a, .09, 420, .9, .5)
bank(.80)
# He looks at the phone: small steps on tiptoe, faster and higher, and the car in front is nearer.
n = 14; ts = hn + (hit - .30 - hn) * (1 - (1 - np.arange(n) / n) ** 1.45)
for i, t in enumerate(ts): f = C * 2 ** ((0, 1, 4, 1, 5, 4, 7, 5, 8, 7, 10, 8, 12, 13)[i] / 12); note_(f, t, .45 + .03 * i, .35); qanun(f * 2, t, .10 + .015 * i)
bowed(C * 1.0595, bu, hit - bu, .07, 1500, .9, .03); bowed(C * 1.498, bu + .5, hit - bu - .5, .07, 1700, .6, .03); bank(.85)
# The cartoon's ending: a muted horn that is sorry for him.
def horn(t, f, sec, bend=0., g=.2):
    x = ax(sec); vib = 1 + .012 * np.sin(2 * np.pi * 5.6 * x) * np.clip(x * 3, 0, 1); fr = f * vib * (1 + bend * np.clip(x / sec, 0, 1) ** 2); p = 2 * np.pi * np.cumsum(fr) / R; a = sum(np.sin(p * h) / h ** .8 for h in range(1, 12)); w = .5 + .5 * np.sin(2 * np.pi * (1 / sec) * x - np.pi / 2); a = lp(a, 750) * (1 - w) + bp(a, 500, 2400) * w; add('music', fade(a, .03, .09), t, g, -.1); add('room', fade(a, .03, .09), t, g * .3)
for i, (s, d_) in enumerate(((7, .33), (6, .33), (5, .33), (4, .95))): horn(hit + 1.55 + i * .36, C * 2 ** (s / 12), d_, -.05 if i == 3 else -.01, .30)
# ---------- 2. The empty road: almost nothing. A ney far away, two strings, much air.
ney(hz_(7), calm + .5, 2.2, .05); ney(hz_(6), calm + 3.0, 1.2, .04); ney(hz_(4), calm + 4.3, 2.4, .05)
for a, z, ks in ((calm + .2, cl - .1, (0, 4)),): [bowed(hz_(q), a, z - a, .035, 900, 1.5, .5) for q in ks]
for t, s, v in ((calm + 1.4, 0, .4), (calm + 3.9, 4, .32), (calm + 6.6, 2, .32)): note_(hz_(s), t, v, 2.6)
bank(.70)
# In the radio: the owner's tune, small and old.
def oldset(a, g, sat=2.2): return np.tanh(bp(a, 330, 3300, 3) * sat) / sat * g
keep = buses['music'].copy(); buses['music'][:] = 0; r1e = V['r1'] + D['r1']
for i in range(5):
    t = cl + 1.25 + i * 16 * B
    if t < ap - .5: theme(t, 1, False)
bank(.9); inside = buses['music'].mean(1); buses['music'][:] = keep; x = np.arange(len(inside)) / R; e = np.clip((x - cl - 1.0) / .25, 0, 1) * np.clip((ap + .25 - x) / .5, 0, 1); duck = 1 - .72 * np.clip((x - V['r1'] + .15) / .25, 0, 1) * np.clip((r1e + .1 - x) / .3, 0, 1); add('fx', oldset(inside * e * duck * 1.6, 1.0), 0, .34, .08); add('room', oldset(inside * e * duck * 1.6, 1.0), 0, .10)
for i, f in enumerate((784, 988, 1175)): a = tone_(f, .5) * np.exp(-ax(.5) * 6); add('fx', oldset(a, 1), V['r1'] - .55 + i * .13, .16)
# ---------- 3. The app: the same tune comes out of the radio, whole.
loop = 16 * B; last = en + (V['n2'] + D['n2'] + .25 - en) - 12 * B; starts = [last]
while starts[0] - loop > ap + .2: starts.insert(0, starts[0] - loop)
for i, s in enumerate(starts): theme(s, 2, i == len(starts) - 1)
if starts[0] - ap > .5:  # the tune is already under way when the radio opens
    full = dict(note_=note_, qanun=qanun, bowed=bowed, ney=ney, drum=drum); at_ = dict(note_=1, qanun=1, bowed=1, ney=1, drum=0)
    for k_, f_ in full.items(): globals()[k_] = (lambda f_, p_: lambda *a, **q: f_(*a, **q) if a[p_] >= ap - .1 else (f_(a[0], ap - .05, a[1] + a[2] - ap, *a[3:], **q) if f_ is full['bowed'] and a[1] + a[2] - ap > .6 else None))(f_, at_[k_])
    theme(starts[0] - loop, 2, False); globals().update(full)
for i, q in enumerate((0, 2, 4, 7, 9, 11)): qanun(hz_(q) * 2, ap + .05 + i * .06, .34)
bank(.95)
# ---------- The sounds of the jam: his engine turns slowly, rain of horns, a door of heat
def fxin(a, t, g, pan=0): add('fx', a, t, g, pan); add('room', a, t, g * .18)
c = nz(hit + .05); x = np.arange(len(c)) / R; rev = np.interp(x, [0, hn, bu, bu + .7, hit - .32, hit], [24, 24, 30, 52, 60, 40]); p = 2 * np.pi * np.cumsum(rev) / R; idle = sum(np.sin(p * h + h) / h * (1 if h < 5 else .6) for h in (1, 2, 3, 4, 6)) * .06; hum = lp(c, 180) * 1.6 * np.interp(x, [0, hn, bu, hit], [.35, .4, 1, 1.2]) + bp(c, 250, 1100) * .06 * np.interp(x, [0, bu, hit], [.3, .6, 1.6]); a = fade(hum * .3 + idle, .5, .02); add('fx', a, 0, .46, -.2); add('fx', np.roll(a, 900), 0, .26, .7)
def horn_(t, f, sec, g, pan, far_=1):  # the horn of a car
    x = ax(sec); a = sum(np.sign(np.sin(2 * np.pi * q * x)) for q in (f, f * 1.26)) * .3; a = lp(bp(a, 280, 3200), 2600 / far_); add('fx', fade(a, .012, .05), t, g, pan); add('room', fade(a, .012, .05), t, g * .7)
for t, f, s, g, q in ((.55, 390, .16, .10, -.8), (.80, 390, .42, .10, -.8), (ja + .02, 430, .5, .13, .7), (ja + .85, 330, .18, .10, -.6), (ja + 1.1, 330, .5, .10, -.6), (s2 + 1.1, 470, .3, .06, .9), (hn + 1.2, 370, .5, .035, -.9)): horn_(t, f, s, g, q)
w = nz(s2 - ja); y = np.arange(len(w)) / R; street = fade(lp(w, 300) * 1.4 + bp(w, 400, 2500) * .13, .03, .03) + 0; fxin(street, ja, .15); p = 2 * np.pi * 21 * y; fxin(fade(np.sign(np.sin(p)) * .06 + np.sin(p * 2) * .1, .04, .04), ja, .30, -.5)  # an old diesel beside him
for t in (.35, ja + .3): a = lp(nz(1.2), 900) * np.sin(np.pi * ax(1.2) / 1.2) ** 2; fxin(a, t, .06, .5)
def leather(t, g): x = ax(.3); add('fx', bp(nz(.3), 500, 2600) * np.sin(np.pi * x / .3) ** 2, t, g, .3)
leather(2.2, .08); leather(s2 + .4, .07); a = lp(nz(.75), 1100) * np.sin(np.pi * np.linspace(0, 1, int(R * .75)) ** .6) ** 2; add('fx', a, .35, .16)  # he sighs
buzz(di, .30, .26); ding(di + .04, .62, (1318.5, 1760, 2093)); leather(di + .35, .14); clack(hn + .88, .26); [add('fx', bp(nz(.03), 1500, 6000) * np.exp(-ax(.03) * 160), hn + .88, .25)]
# ---------- The bump
sk = nz(.62); x = ax(.62); a = sum(np.sin(2 * np.pi * np.cumsum(f * (1 - .16 * x / .62 + .012 * lp(nz(.62), 60) * 8)) / R) for f in (860, 1190, 1730)) * .16 + bp(sk, 700, 2600) * .55; fxin(fade(a, .05, .04), hit - .50, .42, -.1)  # tyres
x = ax(.8); fxin(np.sin(2 * np.pi * (52 * x - 1.3 * np.exp(-x * 22))) * np.exp(-x * 7), hit, 1.0); x = ax(.45); a = nz(.45); fxin(lp(a, 800) * 2.4 * np.exp(-x * 17) + bp(a, 1200, 4200) * 1.0 * np.exp(-x * 26), hit, .6)
for q, f in enumerate((523, 659, 784, 1046, 1318)): x = ax(1.1); fxin(np.sin(2 * np.pi * f * 1.5 * x) * np.exp(-x * 5), hit + .012 * q, .07, .1 * q - .2)  # the star
x = ax(1.25); f = 190 * (1 + .55 * np.exp(-x * 1.2) * np.sin(2 * np.pi * (15 - 5 * x) * x)); a = np.sin(2 * np.pi * np.cumsum(f) / R); a = np.tanh(a * 1.7) * np.exp(-x * 2.5); fxin(fade(a, .004, .1), hit + .12, .34, .15)  # boing
for i in range(8): t = hit + .30 + i * .10 + rng.uniform(0, .05); f = 1500 * 1.09 ** (i % 5) + rng.uniform(0, 200); x = ax(.5); fxin(np.sin(2 * np.pi * f * x) * np.exp(-x * 11), t, .06, rng.uniform(-.7, .7))  # nuts and stars that fall
t = hit + .85; dt = .20
while dt > .022: x = ax(.12); fxin((np.sin(2 * np.pi * 640 * x) + .6 * np.sin(2 * np.pi * 1530 * x) + .4 * np.sin(2 * np.pi * 2480 * x)) * np.exp(-x * 34), t, .10 * (dt / .2) ** .3, .45); t += dt; dt *= .84  # a wheel cover that comes to rest
for i in range(9):  # little birds around the roof
    t = hit + 1.05 + i * .235; x = ax(.13); f = 2500 + 420 * (i % 3); fxin(np.sin(2 * np.pi * np.cumsum(f * (1 + .35 * np.sin(np.pi * x / .13) * (1 if i % 2 else -.6))) / R) * np.sin(np.pi * x / .13) ** 2, t, .10, math.sin(i * 1.6) * .8 if False else np.sin(i * 1.6) * .8)
x = ax(1.7); a = bp(nz(1.7), 2200, 7000) * np.exp(-x * 1.1) * .5; fxin(fade(a, .2, .4), hit + .9, .05, .3)  # steam
t = hit + .9
while t < calm - .4:
    for d_, f, g in ((0, 1500, .16), (.33, 1050, .13)): x = ax(.05); add('fx', bp(nz(.05), f * .6, f * 3) * np.exp(-x * 130) * 1.6, t + d_, g, .4)
    t += .9
whoosh(calm - .55, .5, 1400, 160, .22); x = ax(.25); add('fx', np.sin(2 * np.pi * np.cumsum(420 * np.exp(-x * 5) + 60) / R) * np.exp(-x * 14), calm - .08, .5)  # the circle closes: pop
# ---------- The morning
a = nz(ap - calm + .4); q = bp(a, 70, 900); add('fx', fade(q * .5, .9, .5), calm, .055); x = ax(ap - calm + .4); add('fx', fade(sum(np.sin(2 * np.pi * 37 * h * x + h) / h for h in (1, 2, 3, 4)) * .12, .9, .5), calm, .23)
def birds(t, z, g0=1.):
    while t < z:
        f = rng.uniform(2600, 4300); p = rng.uniform(-.9, .9); g = rng.uniform(.012, .028) * g0
        for k in range(rng.integers(2, 6)): s = rng.uniform(.05, .11); x = ax(s); a = np.sin(2 * np.pi * np.cumsum(f * (1 + .16 * np.sin(np.pi * x / s) * (1 if k % 2 else -1))) / R) * np.sin(np.pi * x / s) ** 2; add('fx', a, t + k * .13, g, p); add('room', a, t + k * .13, g)
        t += rng.uniform(.7, 1.7)
birds(calm + .3, cl); birds(cl + 1, ap, .5)
for t in (calm + 2.2, op + .4): a = lp(nz(1.6), 650) * np.sin(np.pi * ax(1.6) / 1.6) ** 2; add('fx', a, t, .07, rng.uniform(-.6, .6))
# The radio: the knob, the lamp, the stations that go by.
clack(cl, .62); x = ax(.5); add('fx', lp(np.sign(np.sin(2 * np.pi * 50 * x)), 300) * np.exp(-x * 6), cl + .02, .06)
L = 1.15; x = ax(L); s = bp(nz(L), 500, 3600) * (.55 + .45 * np.sin(2 * np.pi * 2.3 * x + 1) * np.sin(2 * np.pi * 5.1 * x)); wh = np.sin(2 * np.pi * np.cumsum(np.interp(x, [0, .3, .55, .8, L], [500, 2100, 700, 1700, 220])) / R) * .28 * np.interp(x, [0, .1, L - .1, L], [0, 1, .7, 0]); bab = bp(np.sign(np.sin(2 * np.pi * (150 + 40 * np.sin(2 * np.pi * 3.7 * x)) * x)), 450, 1900) * (np.sin(2 * np.pi * 6.3 * x) > 0) * ((x > .38) & (x < .62)) * .5; fxin(fade(s * .8 + wh + bab, .06, .12), cl + .10, .20)
for t in np.linspace(cl + .2, cl + 1.2, 9): x = ax(.02); add('fx', bp(nz(.02), 1800, 6000) * np.exp(-x * 260), t, .12, .3)
hs = bp(nz(ap - cl - 1), 900, 4200); add('fx', fade(hs, .1, .5), cl + 1.1, .010)
# ---------- Where people read, where people listen
pg = lambda t, g=.12: add('fx', bp(nz(.28), 1500, 7000) * np.sin(np.pi * ax(.28) / .28) ** 2, t, g, .3)
def cup(t, g): [fxin(np.sin(2 * np.pi * f * ax(.7)) * np.exp(-ax(.7) * 9), t, g, .5) for f in (2310, 3720, 5480)]
clack(ap + .75, .2); mur = nz(he - rd + .3); y = ax(he - rd + .3); m = sum(bp(mur, lo, hi) * (.6 + .4 * np.sin(2 * np.pi * r * y + r)) for lo, hi, r in ((180, 420, 3.1), (420, 900, 4.3), (900, 1700, 5.2))); fxin(fade(m, .3, .15), rd, .10); cup(rd + .25, .035); cup(rd + .43, .02); pg(rd + .62); cup(cf + .5, .03)
for i in range(5): t = he + .10 + i * .21; x = ax(.09); fxin(bp(nz(.09), 600, 4500) * np.exp(-x * 70) * 1.5 + np.sin(2 * np.pi * 240 * x) * np.exp(-x * 55), t, .20, .1)
a = nz(wo - sh + .1); fxin(fade(bp(a, 900, 9000) * .7 + bp(a, 200, 900) * .35, .05, .08), sh, .16)
for t in (wo + .14, wo + .66): x = ax(.22); fxin(np.sin(2 * np.pi * 310 * x) * np.exp(-x * 30) + bp(nz(.22), 700, 5000) * np.exp(-x * 48) * 1.2, t, .42, -.1)
a = nz(en - ri + .3); y = ax(en - ri + .3); add('fx', fade(lp(a, 200) * .5 + sum(np.sin(2 * np.pi * 41 * h * y + h) / h for h in (1, 2, 3)) * .13, .05, .3), ri, .34); birds(ri + .1, en, .8); clack(en + .02, .25)
# ---------- The voices
def line(k):
    p = f'work/voice/c/{k}.wav'
    if not os.path.exists(p): return None
    a, r = sf.read(p); a = a if a.ndim == 1 else a.mean(1); a = np.interp(np.arange(int(len(a) * R / r)) * r / R, np.arange(len(a)), a) if r != R else a; act = a[np.abs(a) > .02 * np.abs(a).max()]; return a * (.125 / np.sqrt((act ** 2).mean()))
for k, t in V.items():
    a = line(k)
    if a is None: continue
    if k[0] in 'ac':  # a thought: inside the head, close, with a soft halo
        a = lp(np.pad(a, 3000), 8200)[3000:-3000]; add('voice', a, t, .92 if k[0] == 'a' else .78); g = lp(np.pad(a, 3000), 3600)[3000:-3000]; add('fx', g, t + .021, .24, -.95); add('fx', g, t + .033, .24, .95); add('room', a, t, .20 if k[0] == 'a' else .26)
    elif k == 'r1':  # from the old loudspeaker; it opens as we go into it
        n = len(a); q = np.pad(a, 3000); o = np.tanh(bp(q, 300, 3400, 3) * 5) / 4.2; o = o[3000:-3000]; y = np.arange(n) / R + t; w = np.clip((y - r2) / (ap - r2), 0, 1) ** 2 * .6; add('voice', o * 1.25 * (1 - w) + a * w, t, .92); add('room', o, t, .10)
    else: add('voice', a, t); add('room', a, t, .035)
# ---------- The mix
exec(src[src.index('n = int(R * 2.0); ir'):src.index('def far(')])
def far(b, a0, a1): x = np.arange(len(b)) / R; w = (np.clip((x - a0) / .4, 0, 1) * np.clip((a1 - x) / .06, 0, 1))[:, None]; m = np.stack([lp(b[:, c], 520) for c in (0, 1)], 1); return b * (1 - w) + m * w * 1.1
v = np.abs(buses['voice']).max(1); e = np.convolve(v, np.ones(4410) / 4410, 'same'); e = lp(np.clip(e / .05, 0, 1), 3, 1); e = np.clip(e, 0, 1)[:, None]; fx = np.tanh(buses['fx'] * .9) / .9; x = np.arange(len(fx)) / R; w = (np.clip((x - hn - .2) / .4, 0, 1) * np.clip((bu + .1 - x) / .2, 0, 1))[:, None]; fx = fx * (1 - w) + np.stack([lp(fx[:, c], 700) for c in (0, 1)], 1) * w * 1.1  # the street is far while he reads
mix = buses['music'] * .46 * (1 - .42 * e) + fx * (1 - .28 * e) * .85 + wet * .5 * (1 - .3 * e) + buses['voice'] * 1.25
mix = mix[:N]; o = int(R * 1.3); mix[-o:] *= np.linspace(1, 0, o)[:, None] ** 1.4
exec(src[src.index("sf.write(out + '.raw.wav'"):])
