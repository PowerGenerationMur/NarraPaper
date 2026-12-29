"""Music, sounds and voices of the fourth film. score4.py OUT.wav  (instruments and tools: the first half of score2.py)"""
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'score2.py')).read(); exec(src[:src.index('P = lambda *k')].replace('from cut2 import cut', 'from cut4 import cut'))
ja, s2, di, hn, bu, hit, calm, man, op, ra, cl, m2, r2, ap, ph, rd, cf, he, sh, wo, ri, en, end = (T[k] for k in 'jam side2 ding hand bump hit calm man open radio click man2 radio2 app phone read cafe hear shower wood ride end total'.split())
def tone_(f, sec, g=1): x = ax(sec); return np.sin(2 * np.pi * f * x) * g
def pit(f0, f1, sec): return np.sin(2 * np.pi * np.cumsum(np.geomspace(f0, f1, int(R * sec))) / R)
gr, go, ru, h5, tx, af = (T[k] for k in 'green go rush hand2 text after'.split())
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
# He looks at the phone: one low note is left, a question in the strings; when the road opens a pulse begins and gets faster.
bowed(C / 2, hn - .2, hit - hn + .15, .12, 420, .9, .03); bowed(C * 1.0595, hn + .4, gr - hn - .2, .05, 900, 1.2, .6); bowed(C * 1.498, gr, hit - gr, .055, 1300, 1.2, .03); bowed(C * 2.119, h5, hit - h5, .055, 1900, 1.5, .02)
note_(C, hn + .1, .5, 2.2); note_(C * 2 ** (1 / 12), V['d3'] + D['d3'] * .55, .42, 1.8)
t = go; i = 0
while t < hit - .12:
    u = (t - go) / (hit - go); drum(t, 'dum' if i % 2 == 0 else 'tak', .45 + .5 * u); note_(C * 2 ** ((0, 0, 1, 0, 4, 1, 5, 4)[i % 8] / 12) * (1 if u < .6 else 2), t, .35 + .35 * u, .3); t += .43 * (1 - .52 * u); i += 1
bank(.80); m_ = buses['music']; i0 = int(R * (hit - .02)); m_[i0:] *= 0  # at the impact there is no music
# After it: one string, far away, and two notes that are sorry.
bowed(C / 2, af - .3, calm - af + .3, .10, 380, .8, .7); note_(hz_(1), af + .15, .42, 1.8); note_(hz_(0), af + .85, .5, 2.2); bank(.7)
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
c = nz(hit + .05); x = np.arange(len(c)) / R; K1 = [0, go + .1, go + .9, go + 1.0, h5 + .2, h5 + .32, hit - .34, hit]
rev = np.interp(x, K1, [24, 25, 74, 52, 88, 66, 92, 58]); load = np.interp(x, K1, [.0, .0, 1, .35, 1, .5, .9, .2]); spd = np.interp(x, [0, go + .1, ru, h5, hit - .4, hit], [0, 0, .45, .8, 1, .7])
p = 2 * np.pi * np.cumsum(rev) / R; eng = sum(np.sin(p * h + h * h) / h ** .85 for h in (1, 2, 3, 4, 6, 8)) * .06; grr = np.tanh(eng * (3 + 9 * load)) * .10; grr = lp(grr * (1 + .5 * lp(c, 90)), 1500); road = lp(c, 230) * 1.9 * spd + bp(c, 300, 1500) * .20 * spd ** 2; wind = bp(np.roll(c, 9000), 700, 3800) * .05 * spd ** 2
inside_ = fade((eng * .9 + grr * (.25 + load)) * 1.0 + road * .30 + wind, .5, .015); add('fx', inside_, 0, .52, -.2); add('fx', np.roll(inside_, 900), 0, .30, .7)
def passby(t, sec, g, d=1):  # a car goes by: near, and lower when it has gone
    n_ = int(R * sec); y = np.linspace(-1, 1, n_); e = 1 / (1 + (y * 5) ** 2); a = lp(nz(sec)[:n_], 1500) * .9 + np.sin(2 * np.pi * np.cumsum(118 - 26 * np.tanh(y * 5)) / R) * .5 + bp(nz(sec)[:n_], 900, 5000) * .22; a = fade(a * e, .05, .05); q = np.clip(d * y * 2.4, -1, 1); add('fx', np.stack([a * np.cos((q + 1) * np.pi / 4), a * np.sin((q + 1) * np.pi / 4)], 1) * 1.4, t - sec / 2, g); add('room', a, t, g * .15)
for t, z, g, d in ((go + .5, 1.3, .16, 1), (ru + .22, 1.0, .30, -1), (ru + .75, .9, .32, 1), (h5 + .55, .9, .20, -1), (tx + .35, .9, .26, 1), (bu + .35, .9, .18, -1)): passby(t, z, g, d)
def horn_(t, f, sec, g, pan, far_=1):  # the horn of a car
    x = ax(sec); a = sum(np.sign(np.sin(2 * np.pi * q * x)) for q in (f, f * 1.26)) * .3; a = lp(bp(a, 280, 3200), 2600 / far_); add('fx', fade(a, .012, .05), t, g, pan); add('room', fade(a, .012, .05), t, g * .7)
for t, f, s, g, q in ((.45, 390, .16, .09, -.8), (.70, 390, .35, .09, -.8), (ja + .75, 430, .4, .10, .7), (ja + 1.3, 330, .5, .08, -.6), (s2 + 2.0, 470, .25, .05, .9), (gr + .55, 330, .14, .10, -.7), (gr + .75, 330, .30, .10, -.7)): horn_(t, f, s, g, q)
horn_(hit - .62, 410, .55, .16, .6)  # someone warns him, too late
w = nz(s2 - ja); y = np.arange(len(w)) / R; street = fade(lp(w, 300) * 1.4 + bp(w, 400, 2500) * .13, .03, .03) + 0; fxin(street, ja, .15); p = 2 * np.pi * 21 * y; fxin(fade(np.sign(np.sin(p)) * .06 + np.sin(p * 2) * .1, .04, .04), ja, .30, -.5)  # an old diesel beside him
for t in (.35, ja + .3): a = lp(nz(1.2), 900) * np.sin(np.pi * ax(1.2) / 1.2) ** 2; fxin(a, t, .06, .5)
def leather(t, g): x = ax(.3); add('fx', bp(nz(.3), 500, 2600) * np.sin(np.pi * x / .3) ** 2, t, g, .3)
leather(2.2, .08); leather(s2 + .4, .07); a = lp(nz(.75), 1100) * np.sin(np.pi * np.linspace(0, 1, int(R * .75)) ** .6) ** 2; add('fx', a, .35, .16)  # he sighs
x = ax(.5); add('fx', np.sin(2 * np.pi * 2100 * x) * np.exp(-x * 60), gr + .40, .05)
buzz(di, .30, .15); ding(di + .04, .36, (1318.5, 1760, 2093)); leather(di + .35, .14); [add('fx', bp(nz(.03), 1500, 6000) * np.exp(-ax(.03) * 160), h5 + .06, .3)]; clack(h5 + .06, .22)
# ---------- The accident, as it sounds: rubber, metal, plastic, glass, and then the quiet
L = .62; sk = nz(L); x = ax(L); wob_ = lp(nz(L), 45) * 10; a = sum(np.sin(2 * np.pi * np.cumsum(f * (1 - .10 * x / L + .010 * wob_ + .004 * np.sin(2 * np.pi * 63 * x))) / R) * g for f, g in ((742, 1), (1015, .8), (1490, .55), (2230, .3))) * .15; a = np.tanh(a * 2.2) * .5 * (.75 + .25 * np.sin(2 * np.pi * 47 * x)) + bp(sk, 600, 2400) * .5 + bp(sk, 2400, 6500) * .12; fxin(fade(a, .05, .03), hit - .52, .50, -.1)
def body(t, g, lo=46): x = ax(1.1); fxin(np.sin(2 * np.pi * (lo * x - 1.6 * np.exp(-x * 24))) * np.exp(-x * 5.5) + lp(nz(1.1), 160) * 5 * np.exp(-x * 11), t, g)
def crunch(t, g, sec, dens, lo, hi, pan=0):  # sheet metal that gives way: many small breaks, close together
    a = np.zeros(int(R * (sec + .25)))
    for _ in range(int(dens * sec)):
        u = rng.beta(1.0, 2.6) * sec; n_ = int(R * rng.uniform(.012, .07)); y = np.arange(n_) / R; i_ = int(R * u); f = np.exp(rng.uniform(np.log(lo), np.log(hi))); z = rng.normal(0, 1, n_) * .7 + np.sin(2 * np.pi * f * y + rng.uniform(0, 6)) * .8; a[i_:i_ + n_] += z * np.exp(-y * rng.uniform(60, 190)) * rng.uniform(.2, 1) * (1 - .6 * u / sec)
    a = bp(a, lo * .7, min(hi * 1.6, 15000)); fxin(np.tanh(a * 1.6) * .8, t, g, pan)
def sheet(t, g, sec, base, pan=0):  # the body rings, dull
    x = ax(sec); a = sum(np.sin(2 * np.pi * base * r_ * (1 + .002 * h) * x + h) * np.exp(-x * (7 + 2.2 * h)) / (1 + .25 * h) for h, r_ in enumerate((1, 1.47, 2.09, 2.56, 3.39, 4.08, 5.23, 6.71))); fxin(np.tanh(a * .8), t, g, pan)
def glass(t, sec, n_, g):  # splinters: a burst, and then they rain and hop on the asphalt
    x = ax(.35); fxin(bp(nz(.35), 3200, 13000) * np.exp(-x * 17), t, g * 1.7)
    for _ in range(n_): u = rng.exponential(sec * .33); f = rng.uniform(2600, 9800); y = ax(.16); fxin((np.sin(2 * np.pi * f * y) + .5 * np.sin(2 * np.pi * f * 1.61 * y)) * np.exp(-y * rng.uniform(35, 110)), t + .02 + min(u, sec), g * rng.uniform(.08, .42) * np.exp(-u / sec), rng.uniform(-.9, .9))
body(hit, 1.15); crunch(hit, .95, .42, 210, 180, 2600); crunch(hit + .015, .55, .30, 160, 1400, 7000, .2); sheet(hit, .30, .7, 173, -.2); sheet(hit + .05, .16, .6, 262, .3); glass(hit + .03, 1.7, 70, .34)
body(hit + .13, .40, 60); crunch(hit + .20, .30, .55, 60, 300, 3400, -.3)
x = ax(.9); a = (bp(nz(.9), 900, 3600) * .6 + np.sin(2 * np.pi * np.cumsum(520 + 60 * lp(nz(.9), 30) * 8) / R) * .12) * np.exp(-x * 3.2); fxin(fade(a, .03, .2), hit + .25, .16, -.2)  # plastic scrapes along the road
for i in range(16): t = hit + .55 + rng.exponential(.38); x = ax(.10); f = rng.uniform(420, 2300); fxin((np.sin(2 * np.pi * f * x) * .7 + bp(nz(.10), 800, 5000) * .5) * np.exp(-x * rng.uniform(45, 110)), t, rng.uniform(.04, .13), rng.uniform(-.8, .8))  # the last pieces fall
x = ax(1.6); add('fx', np.sin(2 * np.pi * 3150 * x) * np.exp(-x * 2.4) * np.clip(x * 6, 0, 1), hit + .12, .018)  # the ear rings a little
L = calm - hit - .7; x = ax(L); fxin(fade(bp(nz(L), 2400, 8000) * (.6 + .4 * lp(nz(L), 4) * 12), .5, .6), hit + .7, .035, .3)  # steam
for i in range(6): fxin(np.sin(2 * np.pi * (2900 - 130 * i) * ax(.06)) * np.exp(-ax(.06) * 90), af + .1 + i * .19 + .03 * (i % 2), .035, .4)  # hot metal ticks as it cools
t = hit + 1.15
while t < calm - .35:
    for d_, f, g in ((0, 1500, .20), (.34, 1050, .16)): x = ax(.05); add('fx', bp(nz(.05), f * .6, f * 3) * np.exp(-x * 130) * 1.6 + np.sin(2 * np.pi * f * x) * np.exp(-x * 150) * .4, t + d_, g * (1.25 if t > af - .2 else .8), .3)
    t += .72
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
    p = f'work/voice/d/{k}.wav'
    if not os.path.exists(p): return None
    a, r = sf.read(p); a = a if a.ndim == 1 else a.mean(1); a = np.interp(np.arange(int(len(a) * R / r)) * r / R, np.arange(len(a)), a) if r != R else a; act = a[np.abs(a) > .02 * np.abs(a).max()]; return a * (.125 / np.sqrt((act ** 2).mean()))
for k, t in V.items():
    a = line(k)
    if a is None: continue
    if k[0] in 'de':  # a thought: inside the head, close, with a soft halo
        a = lp(np.pad(a, 3000), 8200)[3000:-3000]; add('voice', a, t, .92 if k[0] == 'd' else .78); g = lp(np.pad(a, 3000), 3600)[3000:-3000]; add('fx', g, t + .021, .24, -.95); add('fx', g, t + .033, .24, .95); add('room', a, t, .20 if k[0] == 'd' else .26)
    elif k == 'r1':  # from the old loudspeaker; it opens as we go into it
        n = len(a); q = np.pad(a, 3000); o = np.tanh(bp(q, 300, 3400, 3) * 5) / 4.2; o = o[3000:-3000]; y = np.arange(n) / R + t; w = np.clip((y - r2) / (ap - r2), 0, 1) ** 2 * .6; add('voice', o * 1.25 * (1 - w) + a * w, t, .92); add('room', o, t, .10)
    else: add('voice', a, t); add('room', a, t, .035)
# ---------- The mix
x = np.arange(len(buses['fx'])) / R; w = 1 + 1.7 * (np.clip((x - hit - .25) / .5, 0, 1) * np.clip((calm - x) / 1.2, 0, 1))[:, None]; buses['fx'] *= w; buses['room'] *= w  # the last pieces stay in the ear
exec(src[src.index('n = int(R * 2.0); ir'):src.index('def far(')])
def far(b, a0, a1): x = np.arange(len(b)) / R; w = (np.clip((x - a0) / .4, 0, 1) * np.clip((a1 - x) / .06, 0, 1))[:, None]; m = np.stack([lp(b[:, c], 520) for c in (0, 1)], 1); return b * (1 - w) + m * w * 1.1
v = np.abs(buses['voice']).max(1); e = np.convolve(v, np.ones(4410) / 4410, 'same'); e = lp(np.clip(e / .05, 0, 1), 3, 1); e = np.clip(e, 0, 1)[:, None]; fx = np.tanh(buses['fx'] * .9) / .9; x = np.arange(len(fx)) / R; w = (np.clip((x - V['d3'] + .1) / .4, 0, 1) * np.clip((gr + .1 - x) / .2, 0, 1) + .75 * np.clip((x - h5) / .08, 0, 1) * np.clip((tx + .02 - x) / .06, 0, 1))[:, None]; fx = fx * (1 - w) + np.stack([lp(fx[:, c], 700) for c in (0, 1)], 1) * w * 1.1  # the street is far while he reads
mix = buses['music'] * .46 * (1 - .42 * e) + fx * (1 - .28 * e) * .85 + wet * .5 * (1 - .3 * e) + buses['voice'] * 1.25
mix = mix[:N]; o = int(R * 1.3); mix[-o:] *= np.linspace(1, 0, o)[:, None] ** 1.4
exec(src[src.index("sf.write(out + '.raw.wav'"):])
