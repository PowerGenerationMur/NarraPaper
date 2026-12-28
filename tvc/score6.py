"""Music, sounds and voices of the sixth film. score6.py OUT.wav  (instruments and tools: the first half of score2.py)"""
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'score2.py')).read(); exec(src[:src.index('P = lambda *k')].replace('from cut2 import cut', 'from cut6 import cut'))
ja, s2, di, hn, bu, hit, calm, man, ra, cl, m2, r2, ap, ph, rd, cf, he, sh, wo, ri, en, end = (T[k] for k in 'jam wheel ding look near hit calm man radio click man2 radio2 app phone read cafe hear shower wood ride end total'.split())
gr, ru, h5, af, si, c2 = (T[k] for k in 'green rush hand2 dazed side card2'.split()); go = gr + .35; tx = bu - .45; op = V['e2']
def tone_(f, sec, g=1): x = ax(sec); return np.sin(2 * np.pi * f * x) * g
def pit(f0, f1, sec): return np.sin(2 * np.pi * np.cumsum(np.geomspace(f0, f1, int(R * sec))) / R)
clear()
# ---------- 1. The present generation: the owner's tune, the same beat, on the instruments of today.
MO = np.zeros((N + 3 * R, 2))
def put_(a, t, g=1, pan=0, b=None):
    b = MO if b is None else b; i = int(R * t)
    if i < 0: a = a[-i:]; i = 0
    m = min(len(a), len(b) - i); b[i:i + m] += np.stack([a * np.cos((pan + 1) * np.pi / 4), a * np.sin((pan + 1) * np.pi / 4)], 1)[:m] * g * 1.414
def saw(f, x, h=24): return sum(np.sin(2 * np.pi * f * k * x + k) / k for k in range(1, h) if f * k < 15000)
def pluck(f, t, v, sec=.55):  # a synthesizer key: bright at the touch, then round, with an echo on the beat
    x = ax(sec); a = sum(sum(np.sin(2 * np.pi * f * d * k * x + k) / k * np.exp(-x * (3.5 + 2.6 * k)) for k in range(1, 16) if f * k < 14000) for d in (.9965, 1.0035)) + np.sin(2 * np.pi * f / 2 * x) * np.exp(-x * 6) * .5; a = fade(a, .002, .05)
    for j, g, p in ((0, 1, 0), (1.5, .30, -.7), (3, .14, .7)): put_(a, t + j * B / 1, v * g * .30, p)
def sub(f, t, sec, v): x = ax(sec); a = np.tanh(np.sin(2 * np.pi * (f * x - .5 * np.exp(-x * 30))) * 2.0) * np.exp(-x * 1.6); put_(fade(a, .004, .05), t, v * .42)
def kick(t, v=1): x = ax(.34); put_(np.tanh(np.sin(2 * np.pi * (49 * x - 2.4 * np.exp(-x * 38))) * np.exp(-x * 10) * 1.8) + bp(nz(.34), 1500, 6000) * np.exp(-x * 300) * .4, t, v * .85); KS.append(t)
def clap(t, v=1): x = ax(.24); a = bp(nz(.24), 900, 7500) * (np.exp(-x * 26) + sum(np.exp(-np.abs(x - d) * 420) for d in (.0, .011, .022)) * .7); put_(a, t, v * .42, .1); add('room', a, t, v * .10)
def hat(t, v=1, op_=0): x = ax(.22 if op_ else .05); put_(bp(nz(len(x) / R + 1e-5)[:len(x)], 7000, 16000) * np.exp(-x * (16 if op_ else 90)), t, v * .20, .35)
def pad(fs, t, sec, v, hi=1600):
    x = ax(sec); 
    for p, d in ((-.7, .996), (.7, 1.004)): a = lp(sum(saw(f * d, x, 12) for f in fs) / len(fs), hi); put_(fade(a, .12, .18), t, v * .16, p)
KS = []; bar16 = 16 * B; n_l = int(np.ceil(c2 / bar16)) + 1; root = ((0, C / 2), (6.5, C * 2 ** (5 / 12) / 2), (10, C * .75 / 1), (12, C / 2)); CH_ = ((0, 6.5, (0, 4, 7)), (6.5, 10, (3, 5, 7)), (10, 12, (1, 4, 6)), (12, 16, (0, 4, 7)))
lvl = lambda t: 2 if t < si else (1 if t < di else (0 if t < gr else (1.5 if t < ru else (2 if t < hit else -1))))
for l in range(n_l):
    t0 = .02 + l * bar16
    for at, q, v in tune:
        t = t0 + at * B
        if t < hit - .03: pluck(hz_(q) * 2, t, v * (1 if lvl(t) else .75)); (lvl(t) == 2) and pluck(hz_(q) * 4, t, v * .30, .3)
        elif hit + .75 < t < c2 - .75: pluck(hz_(q), t, v * .9, .9)
    for a, z, ks in CH_:
        t, e = t0 + a * B, t0 + z * B
        if t < hit: pad([hz_(k) for k in ks], t, min(e, hit) - t, .8, 1200 + 700 * max(0, lvl(t)))
        if e > hit + .6 and t < c2 - .5: u = max(t, hit + .6); pad([hz_(k) for k in ks], u, min(e, c2 - .1) - u, .7, 700)
    for i in range(32):  # eighths
        at = i / 2; t = t0 + at * B; L_ = lvl(t); f = [f for a, f in root if a <= at][-1]
        if t >= hit - .03 or L_ < 0: continue
        if L_ >= 1 and i % 4 == 0: kick(t, 1 if L_ > 1 else .7)
        if L_ == 2 and i % 8 == 3: kick(t, .7)
        if L_ >= 1 and i % 4 == 2: clap(t, 1 if L_ > 1 else .5)
        if L_ > 0: hat(t, .9 if i % 2 else .5, L_ == 2 and i % 4 == 1); L_ == 2 and hat(t + B / 4, .35)
        if L_ == 0 and i % 4 == 0: kick(t, .55)
        if i % 8 in ((0, 3, 6) if L_ > 1 else (0, 6)): sub(f, t, B * 1.4, 1 if L_ > 1 else .7)
t = gr; i = 0
while t < ru - .02: clap(t, .16 + .5 * (t - gr) / (ru - gr)); t += B / (2 if t < gr + (ru - gr) / 2 else 4)
def riser(t, sec, g): a = sweep(nz(sec), 500, 7000); n_ = len(a); put_(a * (np.arange(n_) / n_) ** 2, t, g)
riser(gr, ru - gr, .30); riser(tx, hit - tx, .30)
pluck(C, c2 - .62, 1.0, 1.4); pad([C, C * 1.5], c2 - .62, .6, .6, 600)
x = np.arange(len(MO)) / R; pump = np.ones(len(MO))
for t in KS: i = int(R * t); q = 1 - .38 * np.exp(-ax(.35) * 11); pump[i:i + len(q)] = np.minimum(pump[i:i + len(q)], q)
MO *= pump[:, None]; dk = np.stack([lp(MO[:, c], 850) for c in (0, 1)], 1); w = np.clip((x - di + .1) / .3, 0, 1) * np.clip((gr + .1 - x) / .4, 0, 1); w = np.maximum(w, .45 * np.clip((x - si) / .3, 0, 1) * np.clip((ru - x) / .5, 0, 1)); w = np.maximum(w, np.clip((x - hit) / .01, 0, 1))[:, None]
MO = MO * (1 - w) + dk * w * 1.25; g_ = np.where((x > hit - .02) & (x < hit + .55), 0, 1.) * np.clip((c2 + .02 - x) / .12, 0, 1); g_ = np.where(x > hit, g_ * np.clip((x - hit - .55) / .5, 0, 1) * .8, g_); MO *= g_[:, None]
# ---------- 2. The former generation: the same tune and beat, on its own instruments, from the black card until the radio takes it over.
t0 = c2 + .47; i = 0
while t0 + i * bar16 < cl: theme(t0 + i * bar16, 1, False); i += 1
bank(.85); m_ = buses['music']; m_ *= (np.clip((cl + .15 - x) / 1.0, 0, 1) * (1 - .25 * np.clip((x - calm) / .8, 0, 1)))[:, None]
q = lambda b, a, z: np.sqrt((b[int(R * a):int(R * z)] ** 2).mean()); print('music now/then', q(MO, .1, si), q(m_, c2 + .4, c2 + 3)); MO *= 1.12 * q(m_, c2 + .4, c2 + 3) / q(MO, .1, si); m_ += MO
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
inside_ = np.clip((x - si) / .12, 0, 1) * fade((eng * .9 + grr * (.25 + load)) * 1.0 + road * .30 + wind, .5, .015); add('fx', inside_, 0, .52, -.2); add('fx', np.roll(inside_, 900), 0, .30, .7)
def passby(t, sec, g, d=1):  # a car goes by: near, and lower when it has gone
    n_ = int(R * sec); y = np.linspace(-1, 1, n_); e = 1 / (1 + (y * 5) ** 2); a = lp(nz(sec)[:n_], 1500) * .9 + np.sin(2 * np.pi * np.cumsum(118 - 26 * np.tanh(y * 5)) / R) * .5 + bp(nz(sec)[:n_], 900, 5000) * .22; a = fade(a * e, .05, .05); q = np.clip(d * y * 2.4, -1, 1); add('fx', np.stack([a * np.cos((q + 1) * np.pi / 4), a * np.sin((q + 1) * np.pi / 4)], 1) * 1.4, t - sec / 2, g); add('room', a, t, g * .15)
for t, z, g, d in ((go + .5, 1.3, .16, 1), (ru + .22, 1.0, .30, -1), (ru + .75, .9, .32, 1), (h5 + .55, .9, .20, -1), (tx + .35, .9, .26, 1), (bu + .35, .9, .18, -1)): passby(t, z, g, d)
def horn_(t, f, sec, g, pan, far_=1):  # the horn of a car
    x = ax(sec); a = sum(np.sign(np.sin(2 * np.pi * q * x)) for q in (f, f * 1.26)) * .3; a = lp(bp(a, 280, 3200), 2600 / far_); add('fx', fade(a, .012, .05), t, g, pan); add('room', fade(a, .012, .05), t, g * .7)
for t, f, s, g, q in ((si + .30, 390, .16, .08, -.8), (si + .55, 390, .35, .08, -.8), (ja + .75, 430, .4, .10, .7), (ja + 1.3, 330, .5, .08, -.6), (s2 + 2.0, 470, .25, .05, .9), (gr + .55, 330, .14, .10, -.7), (gr + .75, 330, .30, .10, -.7)): horn_(t, f, s, g, q)
horn_(hit - .62, 410, .55, .16, .6)  # someone warns him, too late
w = nz(s2 - si); y = np.arange(len(w)) / R; street = fade(lp(w, 300) * 1.4 + bp(w, 400, 2500) * .13, .03, .03) + 0; fxin(street, si, .15); p = 2 * np.pi * 21 * y; fxin(fade(np.sign(np.sin(p)) * .06 + np.sin(p * 2) * .1, .04, .04), si, .22, -.5)  # an old diesel beside him
for t in (si + .1, ja + .3): a = lp(nz(1.2), 900) * np.sin(np.pi * ax(1.2) / 1.2) ** 2; fxin(a, t, .06, .5)
def leather(t, g): x = ax(.3); add('fx', bp(nz(.3), 500, 2600) * np.sin(np.pi * x / .3) ** 2, t, g, .3)
leather(T['face'] + .3, .07); leather(s2 + .1, .16)
t = si + .1  # the light on his mirror blinks
while t < ja + 1.0:
    for d_, f, g in ((0, 1500, .10), (.34, 1050, .08)): x = ax(.05); add('fx', bp(nz(.05), f * .6, f * 3) * np.exp(-x * 130) * 1.6, t + d_, g, .3)
    t += .72
x = ax(.5); add('fx', np.sin(2 * np.pi * 2100 * x) * np.exp(-x * 60), gr + .40, .05)
def taps(t, z, g):  # his thumb on the glass
    while t < z: x = ax(.035); add('fx', bp(nz(.035), 900, 4200) * np.exp(-x * 190) + np.sin(2 * np.pi * 310 * x) * np.exp(-x * 150) * .5, t, g * rng.uniform(.6, 1), .25); t += rng.uniform(.13, .30)
x = ax(.34); add('fx', bp(nz(.34), 250, 1500) * np.sin(np.pi * x / .34) ** 2, T['lap'] - .34, .20)  # the camera goes down
taps(T['lap'] + .15, di - .1, .16); taps(T['play'] + .1, T['hand2'] - .1, .18); taps(T['hand2'] + .5, T['eyes'], .10); leather(T['down'] + .5, .10); clack(hn - .42, .16)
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
L = c2 - hit - .6; x = ax(L); fxin(fade(bp(nz(L), 2400, 8000) * (.6 + .4 * lp(nz(L), 4) * 12), .5, .6), hit + .7, .035, .3)  # steam
for i in range(6): fxin(np.sin(2 * np.pi * (2900 - 130 * i) * ax(.06)) * np.exp(-ax(.06) * 90), af + .1 + i * .19 + .03 * (i % 2), .035, .4)  # hot metal ticks as it cools
t = hit + 1.15
while t < c2 - .3:
    for d_, f, g in ((0, 1500, .20), (.34, 1050, .16)): x = ax(.05); add('fx', bp(nz(.05), f * .6, f * 3) * np.exp(-x * 130) * 1.6 + np.sin(2 * np.pi * f * x) * np.exp(-x * 150) * .4, t + d_, g * (1.25 if t > af - .2 else .8), .3)
    t += .72
# ---------- The morning
a = nz(ap - calm + .4); q = bp(a, 70, 900); add('fx', fade(q * .5, .9, .5), calm, .055); x = ax(ap - calm + .4); add('fx', fade(sum(np.sin(2 * np.pi * 37 * h * x + h) / h for h in (1, 2, 3, 4)) * .12, .9, .5), calm, .30)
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
    p = f'work/voice/f/{k}.wav'
    if not os.path.exists(p): return None
    a, r = sf.read(p); a = a if a.ndim == 1 else a.mean(1); a = np.interp(np.arange(int(len(a) * R / r)) * r / R, np.arange(len(a)), a) if r != R else a; act = a[np.abs(a) > .02 * np.abs(a).max()]; return a * (.125 / np.sqrt((act ** 2).mean()))
THINK = .74
for k, t in V.items():
    a = line(k)
    if a is None: continue
    if k[0] in 'hje':  # He thinks aloud: a young voice in a small closed car, near, never above the announcer.
        q = np.pad(a, 3000); q = q - lp(q, 110) * .5; q = q - bp(q, 3200, 7500, 1) * .16; q = lp(q, 11000, 1); a = q[3000:-3000]; add('voice', a, t, THINK)
        for d_, g, p in ((.0021, .16, -.7), (.0034, .13, .8), (.0058, .10, -.4), (.0092, .06, .5)): add('fx', lp(q, 4200)[3000:-3000], t + d_, g * THINK, p)
        add('room', a, t, .05)
    elif k[0] == 't': add('voice', a, t, .88); add('room', a, t, .16)
    elif k == 'r1':  # from the old loudspeaker; it opens as we go into it
        n = len(a); q = np.pad(a, 3000); o = np.tanh(bp(q, 300, 3400, 3) * 5) / 4.2; o = o[3000:-3000]; y = np.arange(n) / R + t; w = np.clip((y - r2) / (ap - r2), 0, 1) ** 2 * .6; add('voice', o * 1.25 * (1 - w) + a * w, t, .92); add('room', o, t, .10)
    else: add('voice', a, t); add('room', a, t, .035)
# ---------- The mix
x = np.arange(len(buses['fx'])) / R; w = 1 + 1.7 * (np.clip((x - hit - .25) / .5, 0, 1) * np.clip((c2 - x) / .8, 0, 1))[:, None] * (1 - np.clip((x - c2 + .25) / .25, 0, 1) * np.clip((calm - .05 - x) / .05, 0, 1))[:, None]; buses['fx'] *= w; buses['room'] *= w  # the last pieces stay in the ear
exec(src[src.index('n = int(R * 2.0); ir'):src.index('def far(')])
def far(b, a0, a1): x = np.arange(len(b)) / R; w = (np.clip((x - a0) / .4, 0, 1) * np.clip((a1 - x) / .06, 0, 1))[:, None]; m = np.stack([lp(b[:, c], 520) for c in (0, 1)], 1); return b * (1 - w) + m * w * 1.1
v = np.abs(buses['voice']).max(1); e = np.convolve(v, np.ones(4410) / 4410, 'same'); e = lp(np.clip(e / .05, 0, 1), 3, 1); e = np.clip(e, 0, 1)[:, None]; fx = np.tanh(buses['fx'] * .9) / .9; x = np.arange(len(fx)) / R; w = (np.clip((x - V['h2'] + .1) / .4, 0, 1) * np.clip((gr + .1 - x) / .2, 0, 1) + .75 * np.clip((x - h5) / .08, 0, 1) * np.clip((tx + .02 - x) / .06, 0, 1))[:, None]; fx = fx * (1 - w) + np.stack([lp(fx[:, c], 700) for c in (0, 1)], 1) * w * 1.1  # the street is far while he reads
th = np.zeros((len(x), 1))
for k in V:
    if k[0] in 'hjet': th = np.maximum(th, (1 if k[0] in 'hje' else .5) * (np.clip((x - V[k] + .2) / .2, 0, 1) * np.clip((V[k] + D[k] + .3 - x) / .3, 0, 1))[:, None])
mix = buses['music'] * .46 * (1 - .42 * e - .36 * e * th) + fx * (1 - .28 * e - .44 * e * th) * .85 + wet * .5 * (1 - .3 * e - .3 * e * th) + buses['voice'] * 1.25
mix = mix[:N]; o = int(R * 1.3); mix[-o:] *= np.linspace(1, 0, o)[:, None] ** 1.4
exec(src[src.index("sf.write(out + '.raw.wav'"):])
