"""shots.py NAME [frames 1,5-9] [percent] [samples] [outdir] : builds one shot of the film and renders its frames."""
import sys, time; from cast import *; from fx import *
LEN = dict(A1=62, A2=36, A3=46, B1=84, B2=112, B3=30, C1=18, C2=72, C3=46, D1=144, D2=84, E0=60, E1=84, E2=54, E4=50, E3=36, F1=158, F3=48, F2=86, G=104, NEWS=1, T1=72)
DAY = 'kloofendal_48d_partly_cloudy_puresky'; EVE = 'qwantani_late_afternoon_puresky'; SET = 'qwantani_sunset_puresky'
def look(exp=0., con='AgX - Medium High Contrast'): S = bpy.context.scene; S.view_settings.exposure = exp; S.view_settings.look = con
def dof(c, dist, f): c.data.dof.use_dof = True; c.data.dof.focus_distance = dist; c.data.dof.aperture_fstop = f; c.data.dof.aperture_blades = 9
def baghdad(az=2.1, sun=3.2, **kw):
    d = highway(**kw); daylight(DAY, az, .95, sun, el=.62); look(.35); mo = mosque(); mo.location = (-95, -330, 0); mo.rotation_euler = (0, 0, .5); d['x'] = -d['lane'](1); return d
def traffic(d, y0=0, n=7, seed=3, v=19, M=None):
    """other people's cars: two kinds, a few colours, some come, some go"""
    r = np.random.default_rng(seed); src = []; hid = coll('traffic', True)
    for i, c in enumerate(((.62, .60, .55), (.35, .36, .38))): k = classic(c, c, f't{i}', coupe=False); src.append(k)
    k = modern((.03, .035, .045), name='t2'); src.append(k); L = []
    for k in src: bpy.context.scene.collection.children.unlink(k['coll']); hid.children.link(k['coll'])
    for i in range(n):
        s = 1 if i % 3 else -1; e = bpy.data.objects.new(f'car{i}', None); e.instance_type = 'COLLECTION'; e.instance_collection = src[int(r.integers(0, 3)) if i else 0]['coll']; bpy.context.scene.collection.objects.link(e); ln = int(r.integers(0, 3)) if s > 0 else (0 if i % 2 else 2); y = y0 - 30 - 34 * i + r.uniform(-8, 8); e.location = (s * d['lane'](ln), y, 0); e.rotation_euler = (0, 0, math.pi if s > 0 else 0); L.append((e, y, v * (1 if s > 0 else -.8) * r.uniform(.9, 1.1)))
    return L
def flow(L, t):
    for e, y, v in L: e.location.y = y + v * t
def cabin(car, who, ph=True, tex='article.png', pw=1.5, hide=('BodyWindshield', 'InteriorCage', 'InteriorPillar'), hair=1.):
    if who == 'y':
        for n in hide: car['parts'][n].hide_render = True
    A = (young if who == 'y' else older)(car, hair=hair); A.kind = who; shirt(A, who); trousers(A, (.018, .022, .035) if who == 'y' else (.03, .024, .018)); watch(A, 'L', (.75, .75, .76) if who == 'y' else (.72, .52, .24)); A.ph = None
    if ph: A.ph = phone('ph', f'{H}/tx/{tex}', pw); in_hand(A, 'R', A.R, A.ph)
    return A
def keyman(M, A):
    for b in ('neck01', 'neck02', 'head', 'eye.L', 'eye.R', 'spine01', 'spine02', 'spine03'): M.key(A.P[b], 'rotation_quaternion')
    for t in (A.L, A.R): M.key(t, 'location', 'rotation_quaternion')
    for k in A.body.data.shape_keys.key_blocks[1:]: M.key(k, 'value')
def blink(A, f, *at): A.body.data.shape_keys.key_blocks['blink'].value = max([0.] + [math.exp(-((f - a) / 1.6) ** 2) for a in at])
FPS = 24.
# ---- the highway by day
def A1(n):  # he comes at us, low over the asphalt
    M = Move(n); d = baghdad(2.3); c = modern(); L = traffic(d, -20); k = camera(30); x = d['x']; [M.key(o, 'location') for o in [c['root'], k] + [e for e, _, _ in L]]; [M.key(w, 'rotation_euler') for w in c['wheels']]; M.key(k, 'rotation_quaternion'); M.key(k.data, 'lens')
    def f_(f):
        t = f / FPS; y = 40 - 27 * t; c['root'].location = (x, y, 0); wheels(c, -27 * t); flow(L, t); u = ss(0, n, f); p = Vector((x + 2.5 - 3.3 * u, y - 8.2 + 3.7 * u, .34 + .30 * u)) + shake(f, .02, 1, 2.); shot(k, M, f, p, Vector((x - .05, y + .2, .72 + .10 * u)) + shake(f, .015, 5, 2.), 47 - 6 * u, .03 * math.sin(f * .05))
    M.run(f_)
def wet(amount=.5, base=.16):
    """a washed road: puddles by formula, where the grain of the asphalt drowns and the lights lie mirrored"""
    m = bpy.data.materials['tarmac']; n = N(m.node_tree); t = m.node_tree; b = next(q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'); src = lambda k: b.inputs[k].links[0].from_socket; P = n('ShaderNodeNewGeometry').outputs['Position']
    a = n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeMapping', {'Vector': P, 'Scale': (1., .38, 1.)}).outputs[0], 'Scale': .55, 'Detail': 5, 'Roughness': .55, 'Distortion': .4}).outputs[0]; pud = n.ramp(a, [(1 - amount - .06, 0.), (1 - amount + .03, 1.)]); damp = n.ramp(a, [(1 - amount - .28, 0.), (1 - amount, 1.)])
    crack = n('ShaderNodeTexVoronoi', {'Vector': n('ShaderNodeVectorMath', {0: P, 1: n('ShaderNodeVectorMath', {0: n('ShaderNodeTexNoise', {'Vector': P, 'Scale': 2.2, 'Detail': 6}).outputs['Color'], 1: (.55, .55, 0)}, operation='MULTIPLY').outputs[0]}, operation='ADD').outputs[0], 'Scale': .33}, feature='DISTANCE_TO_EDGE').outputs[0]; ck = n.ramp(crack, [(0., 1.), (.006, 0.)])
    c = n.mix(n.math('MULTIPLY', damp, .55), src('Base Color'), (.018, .018, .02)); c = n.mix(n.math('MULTIPLY', ck, .8), c, (.008, .008, .008)); r = n.mix(damp, src('Roughness'), (base,) * 3); r = n.mix(pud, r, (.012,) * 3); nm = src('Normal').node; nm.inputs['Strength'].default_value = 1.
    t.links.new(n.math('MULTIPLY', n.math('SUBTRACT', 1., pud), 1.), nm.inputs['Strength']); rip = n('ShaderNodeBump', {'Height': n('ShaderNodeTexNoise', {'Vector': P, 'Scale': 14, 'Detail': 2}).outputs[0], 'Strength': .03, 'Distance': .01, 'Normal': nm.outputs[0]}).outputs[0]
    for v, k in ((c, 'Base Color'), (r, 'Roughness'), (rip, 'Normal')): t.links.new(v, b.inputs[k])
def tunnel(d, y0, y1):
    """an underpass: tiled walls with a normal map, ribs and lamps planted along it, light lines on the walls"""
    c = coll('tunnel'); L = y1 - y0; ym = (y0 + y1) / 2; xl, xr, zt = -d['far'] + .2, -.62, 5.4
    m, n, o = material('tiles'); P = n('ShaderNodeNewGeometry').outputs['Position']; q = n('ShaderNodeSeparateXYZ', {'Vector': P}); uv = n('ShaderNodeCombineXYZ', {0: q.outputs[1], 1: q.outputs[2], 2: 0.}).outputs[0]; b = n('ShaderNodeTexBrick', {'Vector': uv, 'Color1': (.62, .56, .46, 1), 'Color2': (.50, .44, .35, 1), 'Mortar': (.12, .11, .10, 1), 'Scale': 1., 'Mortar Size': .008, 'Brick Width': .6, 'Row Height': .3, 'Bias': 0.}); dirt = n('ShaderNodeTexNoise', {'Vector': P, 'Scale': .8, 'Detail': 7}).outputs[0]; low = n.ramp(n.math('ADD', q.outputs[2], n.math('MULTIPLY', dirt, 1.2)), [(.5, 1.), (1.0, 0.)]); band = n.math('MULTIPLY', n.math('GREATER_THAN', q.outputs[2], 1.5), n.math('LESS_THAN', q.outputs[2], 1.8)); cc = n.mix(band, b.outputs['Color'], (.015, .20, .24)); cc = n.mix(n.math('MULTIPLY', low, .75), cc, (.05, .042, .034)); cc = n.mix(n.ramp(dirt, [(.5, 0.), (.8, .5)]), cc, (.16, .13, .10))
    n.t.links.new(n('ShaderNodeBsdfPrincipled', {'Base Color': cc, 'Roughness': n.math('ADD', .16, n.math('MULTIPLY', dirt, .28)), 'Normal': n('ShaderNodeBump', {'Height': n.math('MULTIPLY', b.outputs['Fac'], -1.), 'Strength': .7, 'Distance': .006}).outputs[0], 'Coat Weight': .4}).outputs[0], o.inputs[0])
    for x, s in ((xl - .15, 1), (xr + .15, -1)): move(box('wall', (.3, L, zt), (x, ym, zt / 2), m), c)
    move(box('roof', (xr - xl + .6, L, .5), ((xl + xr) / 2, ym, zt + .25), PM['conc']), c); wm = plain('warm', (1., .74, .44), emit=26.); bl = plain('line', (.10, .75, 1.), emit=7.)
    ys = np.arange(y0 + 2, y1, 4.); k = len(ys); W = xr - xl; rib = box('rib', (W, .35, .4), (0, 0, 0), PM['conc'], .02); scatter('ribs', [rib], [((xl + xr) / 2, a + 2, zt - .2) for a in ys], np.zeros((k, 3)), np.ones((k, 3)), [0] * k, c)
    hs = join([(*cube(-.16, .16, -1., 1., 0, .10), 0), (*cube(-.12, .12, -.94, .94, -.015, 0), 1)], 'tube', [PM['steel'], wm]); pts = [(x, a, zt - .30) for a in ys for x in (xl + W * .2, xl + W * .5, xl + W * .8)]; scatter('tubes', [hs], pts, np.zeros((len(pts), 3)), np.ones((len(pts), 3)), [0] * len(pts), c)
    for x in (xl + .03, xr - .03): move(box('ledline', (.05, L, .05), (x, ym, 2.5), bl), c)
    return c
def T1(n):  # the underpass: lamps run over the paint, the wet road doubles them
    M = Move(n); d = baghdad(1.45, sun=4.); c = modern(); x = d['x']; wet(.50); tunnel(d, -150, 66); haze(.015, (1., .9, .78), (14.4, 215, 5.3), (-8, -42, 2.66), .55); L = traffic(d, 120, 5); k = camera(30); [M.key(o, 'location') for o in [c['root'], k] + [e for e, _, _ in L]]; [M.key(w, 'rotation_euler') for w in c['wheels']]; M.key(k, 'rotation_quaternion'); M.key(k.data, 'lens'); dof(k, 6., 4.); M.key(k.data.dof, 'focus_distance'); look(.3)
    def f_(f):
        t = f / FPS; y = 44 - 27 * t; c['root'].location = (x, y, 0); wheels(c, -27 * t); flow(L, t); u = ss(-6, n + 6, f); p = Vector((x + 2.7 - 4.9 * u, y - 7.2 + 1.7 * math.sin(math.pi * u), .24 + .55 * u)) + shake(f, .014, 1, 2.); T_ = Vector((x + .1, y - .9, .66)); shot(k, M, f, p, T_ + shake(f, .01, 5, 2.), 34 + 7 * u, .035 * math.sin(f * .07)); k.data.dof.focus_distance = (p - Vector((x, y - 2., .6))).length
    M.run(f_)
def A2(n):  # beside the wheel, the road a river of speed
    M = Move(n); d = baghdad(2.6); c = modern(); k = camera(24); x = d['x']; [M.key(o, 'location') for o in (c['root'], k)]; [M.key(w, 'rotation_euler') for w in c['wheels']]; M.key(k, 'rotation_quaternion')
    def f_(f):
        t = f / FPS; y = 40 - 30 * t; c['root'].location = (x, y, 0); wheels(c, -30 * t); u = ss(0, n, f); shot(k, M, f, Vector((x - 1.95 - .5 * u, y + 2.6 - 1.2 * u, .42)) + shake(f, .014, 2, 2.5), (x - .7, y - 2.4, .62), roll=-.05)
    M.run(f_)
def A3(n):  # from the air: the city, the palms, the river of cars
    M = Move(n); d = baghdad(2.2); c = modern(); L = traffic(d, 10, 10); k = camera(37); x = d['x']; [M.key(o, 'location') for o in [c['root'], k] + [e for e, _, _ in L]]; [M.key(w, 'rotation_euler') for w in c['wheels']]; M.key(k, 'rotation_quaternion')
    def f_(f):
        t = f / FPS; y = 30 - 28 * t; c['root'].location = (x, y, 0); wheels(c, -28 * t); flow(L, t); u = ss(-10, n + 10, f); shot(k, M, f, Vector((x + 3 - 6 * u, y + 7.5 + 4.5 * u, 2.2 + 4.6 * u)) + shake(f, .03, 3), (x - .5 * u, y - 5 - 5 * u, .9 - .5 * u), roll=.05 * (1 - 2 * u))
    M.run(f_)
def ride(n, az=2.3, v=26, tr=6, **kw):
    M = Move(n); d = baghdad(az, **{k: q for k, q in kw.items() if k == 'sun'}); c = modern(inside=True); L = traffic(d, 0, tr) if tr else []; x = d['x']; [M.key(o, 'location') for o in [c['root']] + [e for e, _, _ in L]]; k = camera(28); k.parent = c['root']; M.key(k, 'location', 'rotation_quaternion'); M.key(k.data, 'lens')
    def go(f, y0=60, v=v): t = f / FPS; c['root'].location = (x, y0 - v * t, 0); flow(L, t)
    return M, d, c, k, go
def fill(c, at, e=5., loc=(-.62, -1.10, 1.20)):  # a white board beside the camera, as on a real set: his face out of the shadow
    o = area(loc, at, .5, e, (1, .95, .88), c['root'], 'fill'); o.visible_camera = False; return o
def B1(n):  # the camera sits beside him: he is young, elegant, one hand on the wheel; the phone calls
    M, d, c, k, go = ride(n); A = cabin(c, 'y'); keyman(M, A); M.key(A.root, 'location'); r0 = A.root.location.copy(); dof(k, .85, 4.5); k['foc'] = (0, -.60, 1.0); look(.45); fill(c, (0, -.62, 1.0))
    def f_(f):
        go(f); u = ss(16, 40, f); a = ss(44, 58, f) - ss(68, 78, f) * .85; g = ss(80, 88, f)  # the phone comes up; he looks at it, at the road, at it again
        s = shake(f, .004, 3, 1.6); A.root.location = r0 + s * .6; A.look(.05 - .20 * (a + g) + .03 * math.sin(f * .06), .20 + .30 * (a + g) + .01 * math.sin(f * .23)); A.eyes(-.10 * (a + g), .16 * (a + g)); A.face(smile=.35 - .2 * a, squint=.25, blink=0); blink(A, f, 12, 43, 69)
        A.hold('L', A.L, (.215, -.835 + .004 * math.sin(f * .1), .655), (-.10, -1, .35), (-1, .05, .1)); A.hold('R', A.R, mixv((-.27, -.62, .47), (-.20, -.70, .70), u), mixv((.15, -.9, .5), (.12, -.35, 1), u), (.25, 1, .30))
        q = ss(0, n, f); shot(k, M, f, Vector((-.72 + .10 * q, -1.12 - .05 * q, 1.00 + .03 * q)) + shake(f, .006, 7, 1.7), Vector((-.06, -.60, .925)) + shake(f, .004, 9), 45 + 11 * q)
    M.run(f_)
def B2(n):  # over his shoulder: into the phone, and a little back; behind it the road works come
    M, d, c, k, go = ride(n, tr=0); A = cabin(c, 'y', pw=2.2); keyman(M, A); works(d, c, 60 - 26 * (n + 13) / FPS - 3.2); dof(k, .3, 3.2); M.key(k.data.dof, 'focus_distance'); look(.35)
    def f_(f):
        go(f); u = ss(6, 40, f); b = ss(66, 96, f); s = shake(f, .004, 3, 1.6); A.look(-.18, .46); A.eyes(-.08, .12); A.face(blink=0); th = .0
        A.hold('L', A.L, (.192, -.842, .655), (-.10, -1, .35), (-1, .05, .1)); A.hold('R', A.R, Vector((-.17, -.78, .735)) + s, (.10, -.45, 1), (.25, 1, .30)); T = Vector((-.155, -.80, .845)) + s
        p0 = Vector((-.25, -.40, 1.03)); p1 = Vector((-.115, -.565, .945)); p2 = Vector((-.215, -.435, 1.01)); p = p0.lerp(p1, u).lerp(p2, b) + shake(f, .003, 7, 1.7) * (1 + b); tg = (T + Vector((.02, 0, .02)) * (1 - u)).lerp(T + Vector((.10, -.3, .10)), b); shot(k, M, f, p, tg, 26 + 10 * u - 11 * b); k.data.dof.focus_distance = (p - T).length + 1.6 * ss(84, 104, f)
    M.run(f_)
def B3(n):  # his face lit by the news
    M, d, c, k, go = ride(n); A = cabin(c, 'y'); keyman(M, A); dof(k, .5, 2.8); k['foc'] = (0, -.63, 1.0); look(.45); fill(c, (0, -.62, 1.0)); area((-.16, -.95, .80), (0, -.55, 1.), .10, .5, (.8, .9, 1), c['root'])
    def f_(f):
        go(f); s = shake(f, .004, 3, 1.6); A.look(-.16, .42 + .02 * math.sin(f * .2)); A.eyes(-.06 + .05 * math.sin(f * .33), .16); A.face(squint=.35, frown=.25 * ss(4, 20, f), open=.06, blink=0); blink(A, f, 17); A.hold('L', A.L, (.192, -.842, .655), (-.10, -1, .35), (-1, .05, .1)); A.hold('R', A.R, Vector((-.20, -.70, .66)) + s, (.12, -.35, 1), (.25, 1, .30)); q = f / n; shot(k, M, f, Vector((-.36 + .03 * q, -1.12 + .05 * q, .93)) + shake(f, .003, 7, 1.7), (-.05, -.58, .955), 50 + 7 * q)
    M.run(f_)
RED, WHITE, ORANGE = (.62, .015, .01), (.78, .77, .73), (.85, .20, .01)
def works(d, c, y, n=7, blinkers=True):
    """road works: a row of plastic barriers full of water, cones and lamps, across his lane"""
    B = []; x = d['x']
    for i in range(n): b = wbarrier(RED if i % 2 else WHITE, f'wb{i}'); b.rotation_mode = 'XYZ'; b.rotation_euler = (0, 0, math.pi / 2 + .05 * math.sin(i * 7)); b.location = (x + (i - (n - 1) / 2) * 1.29, y + .15 * math.sin(i * 5), .42); B.append(b)
    for i in range(6):
        q = lathe('cone', [(.0, .74), (.028, .74), (.05, .56), (.05, .56), (.085, .36), (.085, .36), (.155, .04), (.21, .035), (.21, 0)], plain('cone', ORANGE, .45), 24, None, (x - 4.2 + i * 1.7, y + 3.6 + .8 * (i % 2), 0)); lathe('band', [(.051, .56), (.087, .36)], plain('band', (.85, .85, .82), .3), 24, q); B.append(q)
    e = empty('sign', (x - 5.6, y + 2.6, 0)); m = plain('signy', (.85, .55, .02), .4); bd = box('bd', (1.5, .05, 1.5), (0, 0, 1.75), m, .02, e); bd.rotation_euler = (0, math.pi / 4, 0); [box('leg', (.05, .05, 1.2), (s * .4, 0, .55), PM['steel'], 0, e) for s in (-1, 1)]; box('man', (.9, .02, .12), (0, .035, 1.55), plain('ink', (.02, .02, .02), .5), 0, e); box('man2', (.12, .02, .6), (0, .035, 1.9), plain('ink', (.02, .02, .02), .5), 0, e); return B
def C1(n):  # he looks up, too late
    M, d, c, k, go = ride(n, tr=0); A = cabin(c, 'y'); keyman(M, A); works(d, c, 60 - 26 * (n + 2) / FPS - 3.); dof(k, .6, 2.8); k['foc'] = (0, -.62, 1.0); look(.45); fill(c, (0, -.62, 1.0))
    def f_(f):
        go(f); u = ss(1, 6, f); s = shake(f, .006 + .012 * u, 3, 2.6); A.look(-.16 * (1 - u) - .04, .44 - .40 * u); A.eyes(0, .16 * (1 - u)); A.face(wide=.7 * u, open=.20 * u, blink=0); A.hold('L', A.L, Vector((.192, -.842, .655)) + s, (-.10, -1, .35), (-1, .05, .1)); A.hold('R', A.R, mixv((-.20, -.70, .68), (-.27, -.76, .62), u) + s, (.12, -.35 - .4 * u, 1), (.25, 1, .30)); shot(k, M, f, Vector((-.30, -1.28 + .20 * u, .95)) + shake(f, .012 + .02 * u, 7, 3.), (-.01, -.55, .97), 34 + 13 * u, .06 * u)
    M.run(f_)
def slow(f, a, k, k2=.0): return min(f, a) / FPS + max(0, f - a) / FPS * k  # real time to frame a, then k times slower
def crash(M, d, c, y, tc, v=20., seed=2):
    """the car reaches the barriers at time tc: they fly, water bursts out, the nose gives way, he stops"""
    B = works(d, c, y); [M.key(b, 'location', 'rotation_euler') for b in B]; P0 = [b.location.copy() for b in B]; R0 = [b.rotation_euler.copy() for b in B]; r = np.random.default_rng(seed); x = d['x']; K = crumple(c); [M.key(q, 'value') for q in K]; M.key(c['root'], 'location', 'rotation_euler'); [M.key(w, 'rotation_euler') for w in c['wheels']]
    V = []
    for i, (b, p) in enumerate(zip(B, P0)):
        dx = p.x - x; hit = abs(dx) < 1.55; V.append((0 if hit else .05 + .03 * abs(dx), ((dx * 2.8 if dx < 0 else dx * .5) + r.normal(0, .3), -r.uniform(9, 14), r.uniform(2.0, 4.2)) if hit else (0, 0, 0), r.uniform(-5, 5, 3) if hit else (0, 0, 0), hit))
    w, nn, o = material('water'); nn.t.links.new(nn('ShaderNodeBsdfPrincipled', {'Base Color': (.93, .97, 1, 1), 'Roughness': .03, 'IOR': 1.33, 'Transmission Weight': .85, 'Specular IOR Level': .8}).outputs[0], o.inputs[0]); q = 11000; a = r.uniform(-1.5, 1.5, q); pos = np.stack([x + a, y + r.normal(0, .2, q), r.uniform(.05, .8, q)], 1); vel = np.stack([a * 2.2 + r.normal(0, 1.5, q), -r.gamma(2.2, 3.2, q) + 1.5, r.gamma(2., 1.75, q)], 1)
    D = [burst('drops', q, pos, vel, r.lognormal(-5.2, .5, q), w, np.full(q, tc) + r.uniform(0, .10, q), .004)]
    q = 900; pos = np.stack([x + r.uniform(-1, 1, q), y + 1. + r.normal(0, .3, q), r.uniform(.3, .9, q)], 1); D.append(burst('bits', q, pos, np.stack([r.normal(0, 3, q), -r.gamma(2, 3, q), r.gamma(2, 1.5, q)], 1), r.lognormal(-4.8, .5, q), plain('bits', (.05, .05, .05), .4), np.full(q, tc + .01), .004, flat=True, seed=5)); q = 260; D.append(burst('chips', q, pos[:q], np.stack([r.normal(0, 3, q), -r.gamma(2, 3, q), r.gamma(2, 1.8, q)], 1), r.lognormal(-4.2, .5, q), plain('chips', RED, .35), np.full(q, tc + .01), .004, flat=True, seed=6))
    C = [cloud('dust', (x, y - 1, 1.), (3, 3, 2), 1.3), cloud('dust2', (x - 1.6, y + 3.5, .6), (2, 3, 1.2), .9)]; [M.key(o, 'location', 'scale') for o in C]
    def go(t, f):
        s = t - tc; root = c['root']; sy = y + 2.42  # where the nose touches
        if s < 0: Y = sy - v * s; a = 0.
        else: e = 5.2 * (1 - math.exp(-2.9 * s)); Y = sy - e; a = ss(0, 1.1, s)
        root.location = (x + .25 * a, Y, .0 + (.05 * math.sin(min(s, .5) * 2 * math.pi) if s > 0 else 0)); root.rotation_euler = (-.035 * math.exp(-3 * s) * math.sin(9 * s) * (s > 0) + .02 * ss(-.5, 0, s) * (s < .1), 0, .17 * a); wheels(c, -(60 - Y))
        for q in K: q.value = 1 - math.exp(-14 * s) if s > 0 else 0.
        for b, p, r_, (dl, ve, sp, hit) in zip(B, P0, R0, V):
            if hit and s > dl: pp, e = throw(p, ve, s - dl, sp); b.location = pp; b.rotation_euler = Euler((r_.x + e.x, r_.y + e.y, r_.z + e.z))
            else: b.location = p; b.rotation_euler = r_
        for q in D: setT(q, t, f)
        g = max(0., s); z = 1 - math.exp(-1.6 * g); C[0].location = (x + .3, y - 1.5 - 3.5 * z, .6 + 1.3 * z); C[0].scale = [max(.001, q * (.15 + z) if s > 0 else .001) for q in (3.6, 4.2, 2.2)]; C[1].location = (x - 1.2, y + 4 - 2 * z, .5 + .5 * z); C[1].scale = [max(.001, q * (.1 + z) if s > 0 else .001) for q in (3., 4., 1.5)]
    return go
def C2(n):  # the blow: real time to the touch, then every drop can be seen
    M = Move(n); d = baghdad(2.75, sun=3.6); c = modern(); y = -20.; tc = 11 / FPS; go = crash(M, d, c, y, tc); k = camera(24); M.key(k, 'location', 'rotation_quaternion'); M.key(k.data, 'lens'); x = d['x']; look(.25)
    def f_(f):
        t = slow(f, 13, .30); go(t, f); s = t - tc; h = math.exp(-2.4 * max(0, f - 11) / FPS) if f >= 11 else 0; u = ss(0, n, f); shot(k, M, f, Vector((x + 5.3 - .9 * u, y - 5.6 + .5 * u, 1.50 - .60 * u)) + shake(f, .015 + .30 * h, 4, 3.2), Vector((x + .1, max(c['root'].location.y - 1.2, y - 2.9) if f > 11 else min(c['root'].location.y - 1.2, y + 2.8), .62)) + shake(f, .02 + .22 * h, 11, 3.2), 41 + 5 * u, .05 * h * math.sin(f * 2.2))
    M.run(f_)
def C3(n):  # inside, time almost stands: the phone leaves his hand
    M = Move(n); d = baghdad(2.4); c = modern(inside=True); x = d['x']; A = cabin(c, 'y'); keyman(M, A); works(d, c, -8); M.key(c['root'], 'location', 'rotation_euler'); k = camera(24); k.parent = c['root']; M.key(k, 'location', 'rotation_quaternion'); ph = A.ph; bpy.context.view_layer.update(); W = c['root'].matrix_world.inverted() @ ph.matrix_world; ph.parent = c['root']; ph.rotation_mode = 'XYZ'; p0 = Vector((-.17, -.80, .80)); e0 = Euler((1.15, .2, .15)); M.key(ph, 'location', 'rotation_euler'); r = np.random.default_rng(3); q = 700; g, nn, o = material('gl'); nn.t.links.new(nn('ShaderNodeBsdfPrincipled', {'Base Color': (.8, .95, .92, 1), 'Roughness': .02, 'Transmission Weight': .9, 'IOR': 1.45}).outputs[0], o.inputs[0]); D = burst('glass', q, np.stack([r.uniform(-.7, .7, q), r.uniform(-1.5, -1.2, q), r.uniform(.85, 1.1, q)], 1), np.stack([r.normal(0, .25, q), r.uniform(.6, 3.2, q), r.normal(.1, .35, q)], 1), r.lognormal(-5.7, .5, q), g, floor=.3, g=2.2, drag=.8, flat=True); D[0].parent = c['root']; dof(k, .8, 3.4); k['foc'] = (-.05, -.68, .98); look(.45); fill(c, (0, -.66, 1.0)); A.curl('R', [(.2, .25, .2)] * 4, (.05, .1, .1))
    def f_(f):
        t = f / FPS; a = 1 - math.exp(-2.2 * t); c['root'].location = (x, -14 - 1.6 * a, 0); c['root'].rotation_euler = (.03 * math.exp(-2 * t), 0, .10 * a); setT(D, .15 + t * .34, f); b = a * .8; A.rots('spine03', [((1, 0, 0), .16 * b)]); A.rots('spine02', [((1, 0, 0), .10 + .14 * b)]); A.rots('spine01', [((1, 0, 0), .10 + .10 * b)]); A.look(-.05 + .10 * a, .05 + .30 * b, .10 * a); A.eyes(-.10, .05); A.face(wide=.6, open=.18, blink=0, frown=.3)
        A.hold('L', A.L, (.192, -.842, .655), (-.10, -1, .35), (-1, .05, .1)); A.hold('R', A.R, mixv((-.20, -.72, .70), (-.26, -.86, .80), a), mixv((.12, -.35, 1), (.05, -1, .8), a), (.25, 1, .30)); ph.location = p0 + Vector((-.05 * t * .4, -.17 * a, .16 * t - .035 * t * t)); ph.rotation_euler = Euler((e0.x + 1.0 * t, e0.y + .8 * t, e0.z + .5 * t)); u = ss(0, n, f); shot(k, M, f, Vector((-.62 + .10 * u, -1.22, .98)) + shake(f, .010 * math.exp(-2 * t) + .002, 7, 2.5), (-.09, -.70, .93), 31)
    M.run(f_)
def aftermath(d, y=-20.):
    c = modern(); M = Move(3); go = crash(M, d, c, y, 0.); go(9., 1); return c
def spun(c, x, y): c['root'].location = (x + .3, y - 1.2, 0); c['root'].rotation_euler = (0, 0, math.pi - .62)
def wreck(M, d, c, y): go = crash(M, d, c, y, 0.); return go
def ledwall(x, y, tex, w=11.):
    """a great screen over the road"""
    e = empty('led', (x, y, 0)); h = w * 1000 / 1600; z = 8.2 + h / 2; st = PM['steel']; f = box('frame', (w + .5, .6, h + .5), (0, 0, z), plain('ledf', (.03, .03, .035), .4), .05, e); g = mesh('ledp', np.array([(-w / 2, .32, z - h / 2), (w / 2, .32, z - h / 2), (w / 2, .32, z + h / 2), (-w / 2, .32, z + h / 2)]), [(0, 1, 2, 3)], [(1, 0), (0, 0), (0, 1), (1, 1)], [[0, 1, 2, 3]]); g.parent = e
    m, n, o = material('led'); uv = n('ShaderNodeTexCoord').outputs['UV']; t = n('ShaderNodeTexImage', {'Vector': uv}, image=img(f'{H}/tx/{tex}')).outputs[0]; q = n('ShaderNodeSeparateXYZ', {'Vector': uv}); dx = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('MULTIPLY', q.outputs[0], 440)), .5)); dy = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('MULTIPLY', q.outputs[1], 275)), .5)); dot = n.math('LESS_THAN', n.math('MAXIMUM', dx, dy), .43); n.t.links.new(n('ShaderNodeEmission', {'Color': n.mix(dot, n.mix(.35, (0, 0, 0), t), t), 'Strength': 2.6}).outputs[0], o.inputs[0]); g.data.materials.append(m)
    for s in (-1, 1): lathe('leg', [(.28, 0), (.28, z + h / 2)], st, 20, e, (s * (w / 2 - .8), -.55, 0))
    for zz in (8., 8.2 + h): box('beam', (w + .5, .35, .3), (0, -.5, zz), st, .02, e)
    return e
def D1(n):  # the dust settles; above him the whole city reads his name
    M = Move(n); d = baghdad(2.75, sun=3.); c = modern(); y = -20.; go = wreck(M, d, c, y); x = d['x']; ledwall(x, y - 21, 'news-wide.png'); k = camera(22); M.key(k, 'location', 'rotation_quaternion'); M.key(k.data, 'lens'); look(.2); haze(.010, (1, .90, .76), (70, 90, 22), (x, y - 20, 10.8)); sg = [m for m in bpy.data.materials if m.name.startswith('Signallight')]
    def f_(f):
        go(1.4 + f / FPS * .5, f); spun(c, x, y); u = ss(12, 84, f); shot(k, M, f, Vector((x + 2.6 - 2.2 * u, y + 5.4 + .8 * u, .8 + 1.1 * u)) + shake(f, .012, 3) * (1 - .6 * u), mixv((x + .15, y - .6, .62), (x + .1, y - 21, 10.6), u), 34 + 40 * u ** 1.6 + 7 * ss(70, 150, f))
    M.run(f_)
def D2(n):  # his phone on the asphalt, still lit: he is the news
    M = Move(n); d = baghdad(2.75, sun=3.); x = d['x']; c = modern(); go = wreck(M, d, c, -20.); ph = phone('ph', f'{H}/news-tall2.png', 1.9); P = Vector((x + 2.9, -15.2, .0045)); ph.location = P; ph.rotation_euler = (0, 0, .45); r = np.random.default_rng(8); q = 420; g, nn, o = material('gl'); nn.t.links.new(nn('ShaderNodeBsdfPrincipled', {'Base Color': (.8, .95, .92, 1), 'Roughness': .02, 'Transmission Weight': .9, 'IOR': 1.45}).outputs[0], o.inputs[0]); a = np.stack([P.x + r.normal(0, .3, q), P.y + r.normal(0, .3, q), np.full(q, .002)], 1); k_ = np.hypot(a[:, 0] - P.x, a[:, 1] - P.y) > .10; burst('glass', int(k_.sum()), a[k_], np.zeros((int(k_.sum()), 3)), r.lognormal(-5.9, .5, int(k_.sum())), g, floor=.002, flat=True); k = camera(35); M.key(k, 'location', 'rotation_quaternion'); dof(k, 1., 7.); M.key(k.data.dof, 'focus_distance'); look(.25)
    def f_(f):
        go(4. + f / FPS * .5, f); spun(c, x, -20.); u = ss(0, n + 4, f); q = Euler((0, 0, .45)).to_matrix() @ Vector((0, -1, 0)); p = mixv(P + q * .30 + Vector((0, 0, .085)), P + q * .055 + Vector((0, 0, .185)), u) + shake(f, .003, 3); shot(k, M, f, p, mixv(P + Vector((0, 0, .03)) - q * .12, P + q * .018, u)); k.data.dof.focus_distance = (p - P - q * .035).length
    M.run(f_)
# ---- the older generation: a road by the river, late sun
def corniche(L=420, y0=-330, az=.55, dens=.0045, seed=5):
    """the river road: palms, a low balustrade, the Tigris with the sun on it, a dome on the far bank"""
    mats(); r = np.random.default_rng(seed); c = coll('corniche'); y1 = y0 + L; cy = (y0 + y1) / 2; W = 4.6
    m, n, o = material('oldroad'); P = n('ShaderNodeNewGeometry').outputs['Position']; mp = n('ShaderNodeMapping', {'Vector': P, 'Scale': (.3,) * 3}).outputs[0]; t = lambda k, nn=True: n('ShaderNodeTexImage', {'Vector': mp}, image=img(T + f'asphalt_02_{k}.jpg', nn)).outputs[0]; X = n('ShaderNodeSeparateXYZ', {'Vector': P}); ln = n.math('MULTIPLY', n.math('LESS_THAN', n.math('ABSOLUTE', X.outputs[0]), .07), n.math('LESS_THAN', n.math('FRACT', n.math('DIVIDE', X.outputs[1], 8.)), .5)); wr = n('ShaderNodeTexNoise', {'Vector': P, 'Scale': 7, 'Detail': 6}).outputs[0]; ln = n.math('MULTIPLY', ln, n.ramp(wr, [(.4, .1), (.6, .9)])); co = n.mix(ln, n.mix(1., t('diff', False), (.95, .88, .78), 'MULTIPLY'), (.70, .66, .55)); n.t.links.new(n('ShaderNodeBsdfPrincipled', {'Base Color': co, 'Roughness': n.math('MULTIPLY', t('rough'), .85), 'Normal': n('ShaderNodeNormalMap', {'Color': t('nor')}).outputs[0]}).outputs[0], o.inputs[0])
    pl = lambda nm, x0, x1, z, mt, a=y0, b=y1: (lambda g: (g.data.materials.append(mt), move(g, c), g)[2])(mesh(nm, np.array([(x0, a, z), (x1, a, z), (x1, b, z), (x0, b, z)], float), [(0, 1, 2, 3)])); pl('road', -W, W, 0, m)
    for s in (-1, 1): move(box('kerb', (.3, L, .32), (s * (W + .15), cy, 0), PM['conc']), c); move(box('walk', (4.4, L, .24), (s * (W + 2.5), cy, 0), pbr('pave', 'concrete_pavers', .5, (1, .92, .8), coord='World')), c)
    pl('soil', -900, -W - 4.6, -.02, pbr('soil', 'dirt', .3, (1., .9, .70), coord='World', var=.6), y0 - 600, y1 + 400); g = plain('bank', (.10, .085, .05), .9, grain=.5, scale=.6)
    wa, n, o = material('river'); P = n('ShaderNodeNewGeometry').outputs['Position']; w1 = n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeMapping', {'Vector': P, 'Scale': (1., .5, 1)}).outputs[0], 'Scale': .9, 'Detail': 7, 'Roughness': .6}).outputs[0]; n.t.links.new(n('ShaderNodeBsdfPrincipled', {'Base Color': (.035, .05, .04, 1), 'Roughness': .07, 'Specular IOR Level': .7, 'Normal': n('ShaderNodeBump', {'Height': w1, 'Strength': .5, 'Distance': .25}).outputs[0]}).outputs[0], o.inputs[0]); pl('river', W + 4.7, 260, -3.2, wa, y0 - 600, y1 + 400); pl('far', 255, 900, -2.2, g, y0 - 600, y1 + 400)
    ys = np.arange(y0, y1, 1.2); k = len(ys); post = lathe('post', [(.07, 0), (.10, .06), (.05, .12), (.095, .38), (.05, .66), (.09, .74), (.09, .8)], PM['white'], 14); scatter('posts', [post], [(W + 4.55, a, .12) for a in ys], np.zeros((k, 3)), np.ones((k, 3)), [0] * k, c); move(box('rail', (.24, L, .10), (W + 4.55, cy, .96), PM['white'], .02), c); move(box('rail2', (.26, L, .12), (W + 4.55, cy, .16), PM['white'], .02), c)
    A = [palm(f'palm{i}', i + 21, h) for i, h in enumerate((8.5, 10.5, 7.2, 12.))]; pts = [(s * (W + 3.1), a + r.normal(0, .5), 0.) for s in (-1, 1) for a in np.arange(y0, y1, 11.)] + [(-r.uniform(W + 9, W + 60), r.uniform(y0 - 100, y1), 0.) for _ in range(150)] + [(r.uniform(258, 330), r.uniform(y0 - 200, y1 + 200), -2.2) for _ in range(420)]; k = len(pts); sc = r.uniform(.85, 1.15, k); scatter('palms', A, pts, np.stack([r.normal(0, .04, k), r.normal(0, .04, k), r.uniform(0, 6.28, k)], 1), np.stack([sc] * 3, 1), r.integers(0, 4, k), c)
    B = [house(f'house{i}', 60 + i, *q) for i, q in enumerate(((14, 18, 2), (12, 14, 2), (16, 20, 3)))]; pts, pk = [], []
    for a in np.arange(y0 - 60, y1 + 60, 25.): pts.append((-W - 26 - r.uniform(0, 10), a + r.uniform(-3, 3), -.05)); pk.append(int(r.integers(0, 3)))
    for a in np.arange(y0 - 150, y1 + 150, 24.): pts.append((300 + r.uniform(0, 30), a, -2.2)); pk.append(int(r.integers(0, 3)))
    k = len(pts); scatter('houses', B, pts, np.zeros((k, 3)), np.ones((k, 3)), pk, c); mo = mosque(); mo.location = (285, -300, -2.2); mo.rotation_euler = (0, 0, 1.2); mo.scale = (1.5,) * 3
    daylight(EVE, az, .9, 5.5, (1, .66, .34), (1.12, .93, .72), el=.24)
    if dens: haze(dens, (1, .86, .66), (60, 260, 16), (8, -110, 7.6), .7)
    look(.0); return dict(x=-2.3)
def old_ride(n, v=11., dens=.0, **kw):
    M = Move(n); d = corniche(dens=dens, **kw); c = classic(); k = camera(30); M.key(c['root'], 'location'); [M.key(w, 'rotation_euler') for w in c['wheels']]; M.key(k, 'location', 'rotation_quaternion'); M.key(k.data, 'lens')
    def go(f, y0=20): t = f / FPS; c['root'].location = (d['x'], y0 - v * t, .004 * math.sin(f * .5)); wheels(c, -v * t)
    return M, d, c, k, go
def E0(n):  # the wooden radio wakes: the dial glows, the needle travels
    M = Move(n); mats(); R = radio(w=.42, power=.05); k = camera(50); M.key(k, 'location', 'rotation_quaternion'); M.key(R['needle'], 'location'); [M.key(q, 'rotation_euler') for q in R['knobs']]; t = box('table', (3, 2, .05), (0, .2, -.025), pbr('table', 'natural_walnut_veneer', (2.2, 2.2, 2.2), (.55, .36, .25), (.1, .6), .6, coord='Object', coat=.4, proj='BOX'), .005); e = bpy.data.materials[R['dial'].name].node_tree.nodes[R['dial']['emi']].inputs['Strength']; w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.012, .008, .006, 1); area((1.1, -.5, 1.0), (0, 0, .1), .35, 16, (1, .70, .42)); area((-1.2, .7, .8), (0, 0, .15), .3, 12, (1, .82, .62)); dof(k, .6, 2.); M.key(k.data.dof, 'focus_distance'); look(.2)
    m, nn, o = material('mote'); nn.t.links.new(nn('ShaderNodeEmission', {'Color': (1, .72, .38, 1), 'Strength': 2.2}).outputs[0], o.inputs[0]); r = np.random.default_rng(2); q = 260; D = burst('motes', q, np.stack([r.uniform(-.5, .5, q), r.uniform(-.65, -.10, q), r.uniform(.0, .4, q)], 1), np.stack([r.normal(0, .012, q), r.normal(0, .012, q), r.uniform(0, .02, q)], 1), r.uniform(.0003, .0009, q), m, np.full(q, -1.), -1, g=0., drag=.05); haze(.10, (1, .85, .65), (3, 2.2, 1.6), (0, 0, .75), .5)
    def f_(f):
        u = ss(0, n, f); g = ss(6, 26, f); e.default_value = .03 + 1.35 * g * (1 - .25 * math.exp(-((f - 14) / 2.) ** 2)); e.keyframe_insert('default_value', frame=f); s = ss(20, 58, f); R['needle'].location.x = R['span'] * (-.8 + 1.15 * s); R['knobs'][1].rotation_euler.y = -3.2 * s; R['knobs'][0].rotation_euler.y = -1.5 * ss(3, 14, f); setT(D, f / FPS, f)
        p = mixv((.20, -.34, .13), (-.05, -.86, .25), u); shot(k, M, f, p, mixv((.07, 0, .088), (0, 0, .115), u)); k.data.dof.focus_distance = (p - Vector((.05 * (1 - u), -.09, .09))).length
    M.run(f_)
def E1(n):  # the road by the river, sun rays through the palms, nobody in a hurry
    M, d, c, k, go = old_ride(n, dens=.0035); A = cabin(c, 'o', False, hair=.5); dof(k, 7, 5.6)
    def f_(f):
        go(f, 0); y = c['root'].location.y; u = ss(-10, n + 10, f); shot(k, M, f, Vector((d['x'] - 2.6 + .5 * u, y - 5.6 + 1.6 * u, .75 + .45 * u)) + shake(f, .01, 3), (d['x'] + .55, y + .3, 1.0 + .05 * u), 28 + 2 * u)
    M.run(f_)
def E4(n): E2(n, 54)  # what he sees
def E2(n, o=0):  # beside him: both hands on the wheel, eyes on the road, the news in the air
    M, d, c, k, go = old_ride(n); A = cabin(c, 'o', False); keyman(M, A); M.key(A.root, 'location'); r0 = A.root.location.copy(); k.parent = c['root']; R = radio('rd', .27, 2.); R['root'].parent = c['root']; R['root'].location = (-.10, -.90, 1.185); R['root'].rotation_euler = (0, 0, math.pi + .35); area((-.5, -.5, 1.42), (.3, -.35, 1.1), .3, 6., (1, .82, .6), c['root']); area((-.1, -.72, 1.25), (.3, -.3, 1.3), .15, 1.2, (1, .7, .35), c['root']); dof(k, .95, 4.); k['foc'] = (.36, -.40, 1.28); M.key(R['needle'], 'location'); wx = c['wheel'].x
    def f_(f):
        f0 = f; f += o; go(f); s = shake(f, .003, 3, .8); A.root.location = r0 + s; tn = .22 * (ss(26, 44, f) - ss(62, 78, f)); A.look(.02 * math.sin(f * .07) - tn * .55, .08 + .04 * math.sin(f * .13) ** 2); A.eyes(-tn * .3 + .06 * math.sin(f * .05), 0); A.face(smile=.55 + .25 * ss(40, 70, f), squint=.35, blink=0); blink(A, f, 20, 60, 90); a = .10 * math.sin(f * .05); ca, sa = math.cos(a), math.sin(a)
        for S_, g in (('L', 1), ('R', -1)): A.hold(S_, A.L if g > 0 else A.R, (wx + g * .215 * ca, -.655, 1.08 + g * .215 * sa), (-g * .12, -1, .35), (-g, .05, .1))
        R['needle'].location.x = R['span'] * (.35 + .002 * math.sin(f)); h = 54
        if not o: q = ss(-6, h + 8, f); k['foc'] = (.34, -.42, 1.28); shot(k, M, f0, Vector((-.34 + .05 * q, -.80 + .01 * q, 1.29)) + shake(f, .003, 7, .8), (.235, -.52, 1.215), 39 + 5 * q)  # his face, the hands on the wheel
        else: q = ss(h - 8, h + n + 6, f); k['foc'] = (-.10, -.95, 1.20); shot(k, M, f0, Vector((.10 - .05 * q, -.20 - .05 * q, 1.36)) + shake(f, .003, 7, .8), (-.05 - .02 * q, -.95, 1.225), 34 + 5 * q)  # what he sees: the radio, the river, the dome
    M.run(f_)
def E3(n):  # chrome, and the sun running over the paint
    M, d, c, k, go = old_ride(n, dens=.0)
    def f_(f): go(f); y = c['root'].location.y; u = ss(-6, n + 6, f); shot(k, M, f, Vector((d['x'] + 2.1 - .5 * u, y - 3.9 + .5 * u, .62 + .15 * u)) + shake(f, .006, 3), (d['x'] + .35, y - 1.6, .86), 34)
    dof(k, 2.7, 3.2); M.run(f_)
# ---- the answer: the radio becomes an app
def stage(warm=1.):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.035, .020, .011, 1); fl = mesh('floor', np.array([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], float), [(0, 1, 2, 3)]); fl.data.materials.append(pbr('fl', 'natural_walnut_veneer', (.9, .9, .9), (.50, .32, .22), (-.05, .5), .5, coord='World', coat=.6)); area((1.2, -.9, 1.5), (0, 0, .15), .5, 30, (1, .78, .52)); area((-1.4, .6, 1.1), (0, 0, .15), .4, 34, (1, .62, .30)); area((0, 2.2, 1.6), (0, 0, .2), 2.6, 46, (1, .55, .22)).visible_glossy = False; [setattr(o, 'visible_camera', False) for o in bpy.data.objects if o.type == 'LIGHT']; haze(.05, (1, .80, .55), (6, 5, 2.4), (0, .5, 1.21), .5)
def appfilm(m, n, start=1):
    """the app's own screen, frame by frame"""
    t = bpy.data.materials[m].node_tree.nodes[bpy.data.materials[m]['tex']]; i = bpy.data.images.load(f'{H}/tx/app/0001.jpg'); i.source = 'SEQUENCE'; t.image = i; t.image_user.frame_duration = n; t.image_user.frame_start = 1; t.image_user.frame_offset = start - 1; t.image_user.use_auto_refresh = True
def F1(n):  # the radio turns to golden dust, and the dust to a phone with the app
    M = Move(n); stage(); R = radio(w=.40, power=2.4); ph = phone('ph', f'{H}/tx/app/0001.jpg', 1.5); appfilm(ph['screen'], n + 2); ph.scale = (2.1,) * 3; ph.rotation_mode = 'XYZ'; k = camera(50); M.key(k, 'location', 'rotation_quaternion'); M.key(ph, 'location', 'rotation_euler', 'scale'); M.key(R['root'], 'scale', 'location', 'rotation_euler'); dof(k, 1., 4.5); k['foc'] = (0, -.04, .22); r = np.random.default_rng(5); q = 5200
    side = r.integers(0, 3, q); a = np.stack([r.uniform(-.2, .2, q), np.where(side == 0, r.uniform(-.07, .07, q), -.075), np.where(side == 0, .235, r.uniform(.01, .235, q))], 1); u_, v_ = r.uniform(-.106, .106, q), r.uniform(-.224, .224, q); b = np.stack([u_, np.full(q, -.02), v_ + .25], 1); m, nn, o = material('gold'); nn.t.links.new(nn('ShaderNodeEmission', {'Color': (1, .62, .22, 1), 'Strength': 5.}).outputs[0], o.inputs[0]); ME = bpy.data.meshes.new('dust'); ME.from_pydata(a.tolist(), [], []); ob = bpy.data.objects.new('dust', ME); bpy.context.scene.collection.objects.link(ob); ob.shape_key_add(name='Basis'); dl = r.uniform(0, 1, q); sw = r.normal(0, 1, (q, 3)); ph_ = r.uniform(0, 6.28, q); rad = r.uniform(.05, .38, q); ks = []
    ME.attributes.new('s', 'FLOAT', 'POINT').data.foreach_set('value', r.lognormal(-7.0, .45, q).astype('f')); keys = list(range(0, n + 9, 4)); 
    def P(f):
        t = np.clip((f / 24. - .85 - dl * .55) / 1.25, 0, 1); e = t * t * (3 - 2 * t); bow = np.sin(np.pi * e)[:, None]; ang = ph_ + e * 5.; ring = np.stack([rad * np.cos(ang), rad * np.sin(ang) * .6 - .05, .20 + .16 * sw[:, 2] * .8], 1); base = a * (1 - e[:, None]) + b * e[:, None]; p = base * (1 - .85 * bow) + ring * .85 * bow + sw * .01 * bow; away = np.clip((f / 24. - 2.9 - dl * .4) / 1.6, 0, 1)[:, None]; hal = (dl > .30)[:, None]; ex = np.stack([np.cos(ph_) * (.16 + rad), .0 * rad - .1 + sw[:, 1] * .12, .2 + np.sin(ph_) * (.16 + rad)], 1); p = np.where(hal, p * (1 - away) + ex * away, p); return p
    for j, f in enumerate(keys): kb = ob.shape_key_add(name=f'k{j}', from_mix=False); kb.data.foreach_set('co', P(f).astype('f').ravel()); kb.value = 0; ks.append(kb)
    for j, f in enumerate(keys):
        for g, v in ((f - 4, 0.), (f, 1.), (f + 4, 0.)): ks[j].value = v; ks[j].keyframe_insert('value', frame=g)
    t = bpy.data.node_groups.new('dust', 'GeometryNodeTree'); t.interface.new_socket('g', in_out='INPUT', socket_type='NodeSocketGeometry'); T_ = t.interface.new_socket('T', in_out='INPUT', socket_type='NodeSocketFloat'); t.interface.new_socket('g', in_out='OUTPUT', socket_type='NodeSocketGeometry'); kk = N(t); i, uu = kk('NodeGroupInput'), kk('NodeGroupOutput'); ic = kk('GeometryNodeMeshIcoSphere', {'Radius': 1., 'Subdivisions': 1}); mt = kk('GeometryNodeSetMaterial', {'Geometry': ic.outputs[0]}); mt.inputs['Material'].default_value = m; sz = kk.math('MULTIPLY', kk('GeometryNodeInputNamedAttribute', {'Name': 's'}, data_type='FLOAT').outputs[0], i.outputs['T']); ins = kk('GeometryNodeInstanceOnPoints', {'Points': i.outputs[0], 'Instance': mt.outputs[0]}); t.links.new(sz, ins.inputs['Scale']); t.links.new(ins.outputs[0], uu.inputs[0]); md = ob.modifiers.new('p', 'NODES'); md.node_group = t; D = (ob, md, T_.identifier)
    def f_(f):
        s = f / 24.; g = ss(.85, 1.7, s); h = ss(1.75, 2.6, s); R['root'].scale = (max(.001, 1 - g),) * 3; R['root'].location = (0, 0, .11 * g); R['root'].rotation_euler = (0, 0, .5 * g * g); ph.scale = (max(.001, 2.8 * h),) * 3; ph.location = (0, 0, .25); ph.rotation_euler = (math.pi / 2 - .04, 0, .9 * (1 - ss(1.75, 3.2, s)) + .10 * math.sin(s * .7)); setT(D, (.0 + 1.0 * ss(.7, 1.0, s)) * (1 - .75 * ss(2.4, 3.2, s)), f); u = ss(0, n, f); w = ss(58, n + 6, f); shot(k, M, f, (.24 - .28 * u, -.92 + .06 * u + .30 * w, .25 + .02 * u), (0, 0, .13 + .115 * u))
    M.run(f_)
def F3(n):  # at rest you read: along the lit screen
    M = Move(n); stage(); ph = phone('ph', f'{H}/tx/app/0001.jpg', 1.35); appfilm(ph['screen'], n + 2, 84); ph.scale = (2.1,) * 3; ph.location = (0, 0, .20); ph.rotation_euler = (math.pi / 2 - .16, 0, .0); k = camera(60); M.key(k, 'location', 'rotation_quaternion'); dof(k, .4, 2.8); k['foc'] = (0, -.0, .22); R = radio(w=.40, power=1.4); R['root'].location = (.30, .55, 0); R['root'].rotation_euler = (0, 0, -.3)
    def f_(f): u = ss(-8, n + 8, f); shot(k, M, f, (.22 - .20 * u, -.52 - .05 * u, .30 - .06 * u), (.0, 0, .245 - .035 * u), roll=.05 * (1 - u))
    M.run(f_)
def F2(n):  # the young man again, a plaster on his brow: both hands on the wheel, the phone in its holder reads to him
    M, d, c, k, go = ride(n, v=19); A = cabin(c, 'y', False); keyman(M, A); M.key(A.root, 'location'); r0 = A.root.location.copy(); look(.45); ph = phone('ph', f'{H}/tx/app/0001.jpg', 1.7); appfilm(ph['screen'], n + 2, 60); ph.parent = c['root']; ph.location = (-.27, -1.10, .86); ph.rotation_euler = (math.pi / 2 - .25, 0, math.pi + .4); lathe('arm', [(.012, 0), (.009, .16)], plain('arm', (.02, .02, .02), .4), 16, c['root'], (-.265, -1.12, .69)); E = A.E; pl = plaster(A); A.curl('R', [(.9, 1.2, .8)] * 4, (.2, .35, .3)); dof(k, .75, 4.); k['foc'] = (-.1, -.75, 1.0); fill(c, (0, -.62, 1.0), 4.)
    def f_(f):
        go(f); s = shake(f, .003, 3, 1.4); A.root.location = r0 + s; A.look(-.04 + .03 * math.sin(f * .06), .16); A.eyes(.02 * math.sin(f * .1), 0); A.face(smile=.6 * ss(8, 40, f) + .15, squint=.3, blink=0); blink(A, f, 15, 52); [A.hold(S_, A.L if g > 0 else A.R, (g * .192, -.842, .665), (-g * .10, -1, .35), (-g, .05, .1)) for S_, g in (('L', 1), ('R', -1))]; q = ss(0, n, f); shot(k, M, f, Vector((-.76 + .03 * q, -.72 + .02 * q, 1.06)) + shake(f, .004, 7, 1.5), (.0, -.80, .90), 21.5 + 1.2 * q)
    M.run(f_)
def plaster(A):
    """a small plaster over the left brow"""
    b = A.body; bpy.context.view_layer.update(); E = A.E; me = b.data; co = np.empty(len(me.vertices) * 3); me.shape_keys.key_blocks['Basis'].data.foreach_get('co', co); co = co.reshape(-1, 3); from mathutils.bvhtree import BVHTree; tr = BVHTree.FromPolygons([Vector(q) for q in co], [p.vertices[:] for p in me.polygons]); U, V = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(-1, 1, 9)); a = .35; pts = []
    for u, v in zip(U.ravel(), V.ravel()): x, z = u * .021, v * .0072; p = E + Vector((.036 + x * math.cos(a) - z * math.sin(a), -.2, .046 + x * math.sin(a) + z * math.cos(a))); h, nn, _, _ = tr.ray_cast(p, Vector((0, 1, 0))); pts.append(h + nn * (.0013 if max(abs(u), abs(v)) < .95 else .0002))
    o = mesh('plaster', np.array(pts), [(j * 17 + i, j * 17 + i + 1, j * 17 + i + 18, j * 17 + i + 17) for j in range(8) for i in range(16)]); o.data.materials.append(plain('plaster', (.70, .50, .36), .75, bump=.3, scale=900)); g = o.vertex_groups.new(name='head'); g.add(list(range(len(pts))), 1, 'REPLACE'); o.parent = A.root; m = o.modifiers.new('r', 'ARMATURE'); m.object = A.rig; o.modifiers.new('s', 'SUBSURF').render_levels = 1; return o
def G(n):  # the last picture: the radio and the phone together, the words come over it
    M = Move(n); stage(); R = radio(w=.40, power=2.2); R['root'].location = (.0, .25, 0); k = camera(42); M.key(k, 'location', 'rotation_quaternion'); M.key(R['needle'], 'location'); dof(k, 1.3, 2.4); k['foc'] = (0, .17, .10)
    def f_(f): u = ss(-20, n + 20, f); R['needle'].location.x = R['span'] * (-.5 + .9 * u); shot(k, M, f, (.08 - .16 * u, -.70 + .07 * u, .33), (0, .25, .215))
    M.run(f_)
def NEWS(n):  # the photograph in the news
    M = Move(n); d = baghdad(2.75, sun=3.); c = modern(); go = wreck(M, d, c, -20.); x = d['x']; k = camera(34); go(1.7, 1); spun(c, x, -20.); [o.keyframe_insert('location', frame=1) or o.keyframe_insert('rotation_euler', frame=1) for o in [c['root']]]; aim(k, (x + 2.9, -14.6, 1.15), (x + .25, -20.6, .75)); S = bpy.context.scene; S.render.resolution_x = 1600; S.render.resolution_y = 1000; look(.35)
def frames(s, n):
    o = []
    for p in s.split(','): a, _, b = p.partition('-'); o += range(int(a), int(b or a) + 1)
    return [f for f in o if 1 <= f <= n]
if __name__ == '__main__':
    nm = sys.argv[1]; n = LEN[nm]; fr = frames(sys.argv[2] if len(sys.argv) > 2 else f'1-{n}', n); pct = int(sys.argv[3]) if len(sys.argv) > 3 else 100; spp = int(sys.argv[4]) if len(sys.argv) > 4 else 40; out = sys.argv[5] if len(sys.argv) > 5 else H + '/o/f'; t0 = time.time(); fresh(); S = setup(spp=spp, pct=pct); S.render.use_motion_blur = True; S.render.motion_blur_shutter = .5; globals()[nm](n); exec(__import__('os').environ.get('X', '')); print('BUILT', nm, round(time.time() - t0, 1), flush=True); import os; os.makedirs(out, exist_ok=True)
    for f in fr:
        t0 = time.time(); S.frame_set(f); S.render.filepath = f'{out}/{nm}-{f:04d}.png'; bpy.ops.render.render(write_still=True); print('FRAME', nm, f, round(time.time() - t0, 1), flush=True)
