"""Music, sounds and voices of the film made in Blender. score7.py OUT.wav  (instruments: score2.py and score6.py)"""
import os, ast
here = os.path.dirname(os.path.abspath(__file__)); src = open(here + '/score2.py').read(); exec(src[:src.index('P = lambda *k')].replace('from cut2 import cut', 'from cut7 import cut'))
_lp, _bp = lp, bp
def lp(a, hi, o=2): return _lp(np.pad(a, 6000), hi, o)[6000:len(a) + 6000]  # quiet before and after: no thump at the edges
def bp(a, lo, hi, o=2): return _bp(np.pad(a, 6000), lo, hi, o)[6000:len(a) + 6000]
MO = np.zeros((N + 3 * R, 2)); KS = []; six = open(here + '/score6.py').read()
for n_ in ast.parse(six).body:
    if isinstance(n_, ast.FunctionDef) and n_.name in {'tone_', 'pit', 'put_', 'saw', 'pluck', 'sub', 'kick', 'clap', 'hat', 'pad', 'riser', 'oldset', 'fxin', 'passby', 'horn_', 'body', 'crunch', 'sheet', 'glass', 'birds'}: exec(compile(ast.Module([n_], []), 'six', 'exec'), globals())
for n_ in ast.parse(src).body:
    if isinstance(n_, ast.FunctionDef) and n_.name == 'leather': exec(compile(ast.Module([n_], []), 'two', 'exec'), globals())
hit, di, b1, b2, b3, c1, c3, d1, d2, e0, e1, e2, e3, f1, mo, f3, f2, g_, end = (T[k] for k in 'hit ding B1 B2 B3 C1 C3 D1 D2 E0 E1 E2 E3 F1 morph F3 F2 G total'.split()); clear(); bar16 = 16 * B
# ---------- 1. Speed: the owner's tune on the instruments of today
root = ((0, C / 2), (6.5, C * 2 ** (5 / 12) / 2), (10, C * .75), (12, C / 2)); CH_ = ((0, 6.5, (0, 4, 7)), (6.5, 10, (3, 5, 7)), (10, 12, (1, 4, 6)), (12, 16, (0, 4, 7)))
lvl = lambda t: 2 if t < b1 else (1 if t < di else (0 if t < b2 else (1.5 if t < c1 else 2)))
for l in range(3):
    t0 = .02 + l * bar16
    for at, q, v in tune:
        t = t0 + at * B
        if t < hit - .03: pluck(hz_(q) * 2, t, v * (1 if lvl(t) else .7)); (lvl(t) == 2) and pluck(hz_(q) * 4, t, v * .30, .3)
    for a, z, ks in CH_:
        t, e = t0 + a * B, t0 + z * B
        if t < hit: pad([hz_(k) for k in ks], t, min(e, hit) - t, .8, 1200 + 700 * lvl(t))
    for i in range(32):
        at = i / 2; t = t0 + at * B; L_ = lvl(t); f = [f for a, f in root if a <= at][-1]
        if t >= hit - .03: continue
        if L_ >= 1 and i % 4 == 0: kick(t, 1 if L_ > 1 else .7)
        if L_ == 2 and i % 8 == 3: kick(t, .7)
        if L_ >= 1 and i % 4 == 2: clap(t, 1 if L_ > 1 else .5)
        if L_ > 0: hat(t, .9 if i % 2 else .5, L_ == 2 and i % 4 == 1); L_ == 2 and hat(t + B / 4, .35)
        if L_ == 0 and i % 4 == 0: kick(t, .55)
        if i % 8 in ((0, 3, 6) if L_ > 1 else (0, 6)): sub(f, t, B * 1.4, 1 if L_ > 1 else .7)
t = b3
while t < hit - .05: clap(t, .2 + .5 * (t - b3) / (hit - b3)); t += B / (2 if t < c1 else 4)
riser(0, .9, .22); riser(b3 - .3, hit - b3 + .3, .34)
x = np.arange(len(MO)) / R; pump = np.ones(len(MO))
for t in KS: i = int(R * t); q = 1 - .38 * np.exp(-ax(.35) * 11); pump[i:i + len(q)] = np.minimum(pump[i:i + len(q)], q)
MO *= pump[:, None]; dk = np.stack([lp(MO[:, c], 750) for c in (0, 1)], 1); w = (np.clip((x - di) / .3, 0, 1) * np.clip((b2 + 2.2 - x) / 1.6, 0, 1))[:, None]; MO = MO * (1 - w) + dk * w * 1.25; MO *= np.clip((hit - x) / .012, 0, 1)[:, None]
# ---------- 2. The blow: time stands; a heart, a low note, water in the air
def heart(t, g):
    for d_, v in ((0, 1), (.19, .7)): y = ax(.32); add('fx', np.sin(2 * np.pi * (44 * y - 1.0 * np.exp(-y * 30))) * np.exp(-y * 12), t + d_, g * v)
for i in range(5): heart(hit + .95 + i * .84, .46)
bowed(C / 2 * 2 ** (1 / 12) / 1, hit + .7, d1 - hit - .5, .11, 380, 1.2, .5); bowed(C / 2, hit + .7, d1 - hit - .5, .12, 420, 1.2, .5); [bowed(hz_(k), c3 - .6, d1 - c3 + .7, .035, 1100, 1.2, .5) for k in (4, 6)]
note_(hz_(4), c3 + .15, .45, 2.0); note_(hz_(1), c3 + 1.05, .45, 2.0); bank(.95)
# ---------- 3. Breaking news: a pulse of its own, then the bare sentence
for d_, k in ((0, 0), (.16, 4), (.32, 7), (.52, 11)): y = ax(1.5); add('music', sum(np.sin(2 * np.pi * hz_(k) * 2 * m * y) * a * np.exp(-y * (2.6 + m)) for m, a in ((1, 1), (2, .35), (3, .2))), d1 - .12 + d_, .15, (d_ - .2) * 1.5)
for i in range(int((d2 - d1 - .5) / (B / 1))):
    t = d1 + .45 + i * B; q = i % 8; sub(C / 2 if q < 4 else C / 2 * 2 ** (1 / 12), t, B * .9, .5) if False else None
    y = ax(.5); add('music', np.tanh(np.sin(2 * np.pi * ((65.4 if q < 4 else 69.3) * y - .5 * np.exp(-y * 30))) * 1.6) * np.exp(-y * 7), t, .42 if i % 2 == 0 else .26); qanun(hz_((0, 4, 7, 4)[i % 4]) * 2, t, .22 if i % 4 else .34); qanun(hz_((0, 4, 7, 4)[i % 4]) * 2, t + B / 2, .13)
[bowed(hz_(k) * (2 if k < 3 else 1), d1 + .1, d2 - d1 + .1, .055, 1300, .5, .6) for k in (0, 2, 4)]; bowed(C / 2, d1, d2 - d1 + .2, .13, 480, .4, .5); bank(.75)
bowed(C / 2, d2, e0 - d2 + .2, .14, 420, .5, .8); bowed(hz_(1), d2 + .2, e0 - d2, .05, 900, 1., .8); [note_(hz_(s), d2 + t, v, 2.6) for t, s, v in ((.05, 4, .75), (1.05, 3, .5), (2.05, 1, .55))]; bank(.95)
# ---------- 4. The radio wakes: the same tune, small in the old set; then the road opens and it is whole
keep = buses['music'].copy(); buses['music'][:] = 0; last = V['k9'] + D['k9'] + .35 - 12 * B; starts = [last]
while starts[0] - bar16 > e1 - .2: starts.insert(0, starts[0] - bar16)
s0 = starts[0] - bar16; print('tune', [round(s, 2) for s in [s0] + starts], 'e1', round(e1, 2))
full = dict(note_=note_, qanun=qanun, bowed=bowed, ney=ney, drum=drum); at_ = dict(note_=1, qanun=1, bowed=1, ney=1, drum=0)
def between(a0, a1, f):  # only what begins between two moments
    for k_, f_ in full.items(): globals()[k_] = (lambda f_, p_: lambda *a, **q: f_(*a, **q) if a0 <= a[p_] < a1 else (f_(a[0], a0, a[1] + a[2] - a0, *a[3:], **q) if f_ is full['bowed'] and a[1] < a0 and a[1] + a[2] - a0 > .5 else None))(f_, at_[k_])
    f(); globals().update(full)
between(e0 + .7, e1 - .05, lambda: (theme(s0 - bar16, 1, False), theme(s0, 1, False))); bank(.95); y = np.arange(len(buses['music'])) / R; inside = buses['music'].mean(1) * np.clip((e1 + .3 - y) / .5, 0, 1); add('fx', oldset(inside * 1.7, 1.0), 0, .40, .05); add('room', oldset(inside * 1.7, 1.0), 0, .14); buses['music'][:] = 0
between(e1 - .05, 99, lambda: theme(s0, 1, False))
for i, s in enumerate(starts): theme(s, 1 if s < f1 - 3 else 2, i == len(starts) - 1)
for i, q in enumerate((0, 2, 4, 7, 9, 11)): qanun(hz_(q) * 2, mo + 1.0 + i * .06, .36); qanun(hz_(q) * 2, e1 - .3 + i * .05, .30)
bank(.92); m_ = buses['music']; q_ = lambda b, a, z: np.sqrt((b[int(R * a):int(R * z)] ** 2).mean()); MO *= 1.15 * q_(m_, e1 + 1, e1 + 6) / q_(MO, .2, b1); m_ += MO + keep
# ---------- The sounds. The fast car: outside, inside, outside
c = nz(hit + .05); x = np.arange(len(c)) / R; rev = np.interp(x, [0, 2.4, 2.6, 4.0, 4.1, 6, b2, c1, hit], [62, 88, 66, 92, 74, 84, 70, 72, 60]); out_ = np.clip((b1 - x) / .06, 0, 1)
p = 2 * np.pi * np.cumsum(rev) / R; eng = sum(np.sin(p * h + h * h) / h ** .8 for h in (1, 1.5, 2, 3, 4, 6, 8)) * .06; grr = lp(np.tanh(eng * 9) * .10 * (1 + .5 * lp(c, 90)), 2200); road = lp(c, 260) * 1.9 + bp(c, 300, 1700) * .22; wind = bp(np.roll(c, 9000), 700, 4200) * .07
drive = fade((eng * .9 + grr * 1.3) * (.45 + .55 * out_) + road * (.30 + .25 * out_) + wind * (.5 + out_), .25, .012); add('fx', drive, 0, .36, -.2); add('fx', np.roll(drive, 900), 0, .22, .7)
for t, z, g, d_ in ((.95, .9, .42, 1), (2.0, .8, .40, -1), (3.0, .7, .30, 1), (4.7, 1.0, .30, -1), (5.5, .9, .34, 1), (8.2, 1.1, .16, 1), (10.6, 1.1, .16, -1), (12.8, 1.0, .18, 1)): passby(t, z, g, d_)
for t, g in ((T['A2'], .32), (T['A3'], .30), (b1, .26)): whoosh(t - .22, .5, 400, 3800, g)
whoosh(b2 + .25, .9, 300, 2600, .20); whoosh(b2 + 2.7, .8, 2400, 500, .14); leather(b1 + .5, .10); buzz(di, .32, .20); ding(di + .03, .50, (1318.5, 1760, 2093)); leather(di + .5, .12)
for t in (b2 + .2, b2 + 1.6, b2 + 3.1): bumpy(t, .10)
for t, g in ((b2 + 1.9, .12), (b2 + 2.6, .10)): fxin(bp(nz(.05), 900, 4200) * np.exp(-ax(.05) * 150), t, g, .2)
horn_(c1 + .02, 410, .50, .20, .6)
L = hit - c1 - .22; sk = nz(L); y = ax(L); a = sum(np.sin(2 * np.pi * np.cumsum(f * (1 - .10 * y / L + .010 * lp(nz(L), 45) * 10 + .004 * np.sin(2 * np.pi * 63 * y))) / R) * g for f, g in ((742, 1), (1015, .8), (1490, .55), (2230, .3))) * .15; a = np.tanh(a * 2.2) * .5 * (.75 + .25 * np.sin(2 * np.pi * 47 * y)) + bp(sk, 600, 2400) * .5 + bp(sk, 2400, 6500) * .12; fxin(fade(a, .05, .03), c1 + .22, .52, -.1)
body(hit, 1.0); crunch(hit, .80, .42, 200, 180, 2600); crunch(hit + .015, .42, .30, 150, 1400, 7000, .2); sheet(hit, .20, .6, 152, -.2); glass(hit + .04, 1.7, 60, .26); body(hit + .16, .45, 60)
for f, t, g in ((92, 0, .8), (118, .07, .6), (80, .15, .5)): y = ax(.5); fxin((np.sin(2 * np.pi * f * y) + bp(nz(.5), 200, 900) * .5) * np.exp(-y * 13), hit + t, g, .3)  # hollow plastic
y = ax(3.6); a = nz(3.6); wa = (bp(a, 300, 2200) * 1.0 + bp(a, 2200, 9000) * .5) * (np.exp(-y * 2.6) * np.minimum(1, y / .05)); fxin(wa, hit + .03, .50, .1)  # the water bursts
for _ in range(90): u = .3 + rng.exponential(.9); f = rng.uniform(700, 2600); y = ax(.09); (hit + u < d1 + .6) and fxin(np.sin(2 * np.pi * np.cumsum(f * (1 + 2.2 * y / .09)) / R) * np.exp(-y * 55), hit + u, rng.uniform(.02, .10) * np.exp(-u * .35), rng.uniform(-.9, .9))
a = lp(nz(2.2), 420) * np.exp(-ax(2.2) * 1.7) * 4; fxin(a, hit + .05, .42)  # the deep end of it, slow
y = ax(2.6); add('fx', np.sin(2 * np.pi * 3150 * y) * np.exp(-y * 1.6) * np.clip(y * 6, 0, 1), hit + .15, .022); whoosh(c3 - .35, 1.1, 1800, 260, .22); glass(c3 + .1, 1.4, 34, .07)
for t0_, z_, g0 in ((d1, e0, 1.),):
    fxin(fade(bp(nz(z_ - t0_), 2400, 8000) * .8, .6, .8), t0_, .022, .3); t = t0_ + .1
    while t < z_ - .3:
        for d_, f, g in ((0, 1500, .13), (.34, 1050, .10)): y = ax(.05); add('fx', bp(nz(.05), f * .6, f * 3) * np.exp(-y * 130) * 1.6, t + d_, g * (1 if t > d2 else .6), .3)
        t += .72
y = ax(4.5); si = np.sin(2 * np.pi * np.cumsum(640 + 170 * np.sin(2 * np.pi * .45 * y)) / R); add('room', fade(lp(si, 900), 1.4, 1.4), d1 + 1.0, .05); whoosh(d1 + .6, 1.8, 250, 1700, .16); y = ax(5); add('fx', fade(np.sin(2 * np.pi * 100 * y) * .5 + np.sin(2 * np.pi * 200 * y) * .3, .8, .5), d1 + 1, .022)
# The radio: the knob, the lamp, the stations that go by
clack(e0 + .10, .60); y = ax(.5); add('fx', lp(np.sign(np.sin(2 * np.pi * 50 * y)), 300) * np.exp(-y * 6), e0 + .12, .07)
L = 1.0; y = ax(L); s_ = bp(nz(L), 500, 3600) * (.55 + .45 * np.sin(2 * np.pi * 2.3 * y + 1) * np.sin(2 * np.pi * 5.1 * y)); wh = np.sin(2 * np.pi * np.cumsum(np.interp(y, [0, .3, .55, .8, L], [500, 2100, 700, 1700, 220])) / R) * .28 * np.interp(y, [0, .1, L - .1, L], [0, 1, .7, 0]); fxin(fade(s_ * .8 + wh, .06, .15), e0 + .18, .20); add('fx', fade(bp(nz(e1 - e0), 900, 4200), .1, .4), e0 + .5, .010)
# The river road: an old engine that is in no hurry, birds
a = nz(f1 - e1 + .6); y = ax(f1 - e1 + .6); th_ = sum(np.sin(2 * np.pi * 34 * h * y + h) / h for h in (1, 2, 3, 4)) * .13 * (1 + .25 * np.sin(2 * np.pi * 8.5 * y)); add('fx', fade(bp(a, 70, 900) * .16 + th_, .4, .6), e1 - .1, .34); birds(e1 + .2, f1 - .3, 1.1); leather(e2 + 1.5, .07); clack(e3 + .1, .16)
# The app: the radio turns to dust of light and comes together as a phone
whoosh(mo - .1, 1.1, 500, 6500, .26); whoosh(mo + .8, .9, 6500, 900, .18)
for _ in range(70): u = rng.beta(2, 2) * 1.9; f = rng.choice([1, 1.25, 1.5, 2, 2.5, 3]) * 1046.5; y = ax(.35); fxin(np.sin(2 * np.pi * f * y) * np.exp(-y * rng.uniform(12, 26)), mo - .05 + u, rng.uniform(.008, .035), rng.uniform(-.9, .9))
clack(mo + 1.75, .45); y = ax(.8); fxin(np.sin(2 * np.pi * (58 * y - .7 * np.exp(-y * 26))) * np.exp(-y * 7), mo + 1.75, .45); clack(f1 + 5.0, .22)
fxin(bp(nz(.28), 1500, 7000) * np.sin(np.pi * ax(.28) / .28) ** 2, f3 + .5, .10, .3)
a = nz(g_ - f2 + .3); y = ax(g_ - f2 + .3); whoosh(f2 - .2, .45, 500, 3500, .16); add('fx', fade(lp(a, 240) * .6 + bp(a, 300, 1500) * .05 + sum(np.sin(2 * np.pi * 58 * h * y + h) / h for h in (1, 2, 3)) * .10, .08, .3), f2, .34); clack(g_ + .05, .30)
# ---------- The voices
def line(k):
    a, r = sf.read(f'work/voice/g/{k}.wav'); a = np.interp(np.arange(int(len(a) * R / r)) * r / R, np.arange(len(a)), a); act = a[np.abs(a) > .02 * np.abs(a).max()]; return a * (.125 / np.sqrt((act ** 2).mean()))
for k, t in V.items():
    a = line(k)
    if k == 'k10': q = np.pad(a, 3000); o = (np.tanh(bp(q, 300, 3400, 3) * 5) / 4.2)[3000:-3000]; add('voice', o, t, 1.0); add('room', o, t, .10)
    else: add('voice', a, t, 1.1 if k == 'k3' else 1); add('room', a, t, .035 if k != 'k4' else .08)
# ---------- The mix
exec(src[src.index('n = int(R * 2.0); ir'):src.index('def far(')])
v = np.abs(buses['voice']).max(1); e = np.convolve(v, np.ones(4410) / 4410, 'same'); e = lp(np.clip(e / .05, 0, 1), 3, 1); e = np.clip(e, 0, 1)[:, None]; fx = np.tanh(buses['fx'] * .9) / .9; x = np.arange(len(fx)) / R; w = .7 * (np.clip((x - b2 - .4) / .5, 0, 1) * np.clip((c1 - x) / .05, 0, 1))[:, None]; fx = fx * (1 - w) + np.stack([lp(fx[:, c], 600) for c in (0, 1)], 1) * w * 1.1  # while he reads, the road is far
mix = buses['music'] * .50 * (1 - .55 * e) + fx * (1 - .50 * e) * .80 + wet * .5 * (1 - .35 * e) + buses['voice'] * 1.38
mix = mix[:N]; o = int(R * 1.0); mix[-o:] *= np.linspace(1, 0, o)[:, None] ** 1.4
exec(src[src.index("sf.write(out + '.raw.wav'"):].replace('volume=4.1dB', 'volume=2.6dB').replace("[round(s, 2) for s in starts], ", ''))
for k, b in dict(music=buses['music'] * .5, fx=fx * .85, voice=buses['voice'] * 1.3).items(): print(k, [round(float(20 * np.log10(np.sqrt((b[int(R * i):int(R * (i + 3))] ** 2).mean()) + 1e-9))) for i in range(0, 57, 3)])
