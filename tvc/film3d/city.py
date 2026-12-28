"""Baghdad's expressway and the river road: one palm, one lamp, a few houses, planted a thousand times (instancing)."""
from kit import *
rng = np.random.default_rng(7)
def join(parts, name, mats):  # parts: (co, faces, material index)
    co, F, I, k = [], [], [], 0
    for v, f, m in parts: co.append(np.asarray(v, float)); F += [tuple(i + k for i in q) for q in f]; I += [m] * len(f); k += len(v)
    o = mesh(name, np.concatenate(co), F); [o.data.materials.append(m) for m in mats]; o.data.polygons.foreach_set('material_index', I); return o
def cube(x0, x1, y0, y1, z0, z1): return np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float), [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
def flat(o): o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons)); return o
def scatter(name, obs, pts, rot, scl, pick, c):
    """instancing: a cloud of points, each carries one of the objects (geometry nodes)"""
    src = coll(name + 'src', True); [move(o, src) for o in obs]; [setattr(o, 'location', (0, 0, 0)) for o in obs if o.parent is None]
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(p) for p in pts], [], []); k = len(pts); m.attributes.new('r', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array(rot, 'f').ravel()); m.attributes.new('s', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array(scl, 'f').ravel()); m.attributes.new('k', 'INT', 'POINT').data.foreach_set('value', np.array(pick, 'i'))
    o = bpy.data.objects.new(name, m); c.objects.link(o); t = bpy.data.node_groups.new(name, 'GeometryNodeTree'); t.interface.new_socket('g', in_out='INPUT', socket_type='NodeSocketGeometry'); t.interface.new_socket('g', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = N(t); i, u = n('NodeGroupInput'), n('NodeGroupOutput')
    ci = n('GeometryNodeCollectionInfo'); ci.inputs[0].default_value = src; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = False
    at = lambda a, d: n('GeometryNodeInputNamedAttribute', {'Name': a}, data_type=d).outputs[0]; e2r = n('FunctionNodeEulerToRotation', {'Euler': at('r', 'FLOAT_VECTOR')})
    q = n('GeometryNodeInstanceOnPoints', {'Points': i.outputs[0], 'Instance': ci.outputs[0], 'Pick Instance': True, 'Instance Index': at('k', 'INT'), 'Rotation': e2r.outputs[0], 'Scale': at('s', 'FLOAT_VECTOR')}); t.links.new(q.outputs[0], u.inputs[0]); o.modifiers.new('i', 'NODES').node_group = t; return o
def leafmat():
    m, n, o = material('frond'); r = n('ShaderNodeObjectInfo').outputs['Random']; g = n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeTexCoord').outputs['Object'], 'Scale': 3}).outputs[0]; c = n.mix(n.math('ADD', n.math('MULTIPLY', r, .4), n.math('MULTIPLY', g, .5)), (.085, .12, .045), (.16, .165, .075)); p = n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .45}); tr = n('ShaderNodeBsdfTranslucent', {'Color': n.mix(.5, c, (.20, .26, .06))}); n.t.links.new(n('ShaderNodeMixShader', {0: .28, 1: p.outputs[0], 2: tr.outputs[0]}).outputs[0], o.inputs[0]); return m
def palm(name, seed, h=8.5):
    """a date palm: a scarred trunk, some fifty arching fronds with folded leaflets, old dry ones hanging"""
    r = np.random.default_rng(seed); P = []; K = 26; a = np.linspace(0, 2 * np.pi, 14, endpoint=False); ln = r.normal(0, .35, 2)
    z = np.linspace(-.3, h, K); cx = ln[0] * (z / h) ** 2; cy = ln[1] * (z / h) ** 2; rad = np.interp(z / h, [0, .06, .2, .9, 1], [.34, .25, .20, .19, .26]); rad = rad * (1 + .10 * (np.arange(K) % 2))
    P.append((np.concatenate([np.stack([cx[i] + rad[i] * np.cos(a), cy[i] + rad[i] * np.sin(a), 0 * a + z[i]], 1) for i in range(K)]), [(i * 14 + j, i * 14 + (j + 1) % 14, i * 14 + 14 + (j + 1) % 14, i * 14 + 14 + j) for i in range(K - 1) for j in range(14)], 0)); top = np.array([cx[-1], cy[-1], h])
    for f in range(52):
        t = f / 52; el = 1.35 - 1.75 * t ** .9 + r.normal(0, .06); az = f * 2.39996 + r.normal(0, .1); L = r.uniform(2.6, 3.4) * (.8 if t < .15 else 1); dry = t > .86; n_ = 26; d = np.array([np.cos(az), np.sin(az)]); p = top + [.12 * d[0], .12 * d[1], -.15 * t]; pts = [p]; e = el
        for s in range(n_): e -= (.055 + .05 * t) * (1 + s / n_) * .75; p = p + L / n_ * np.array([np.cos(e) * d[0], np.cos(e) * d[1], np.sin(e)]); pts.append(p)
        pts = np.array(pts); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; sd = np.array([-d[1], d[0], 0.]); v, F = [], []
        up = np.cross(sd, tg) * -1
        for s in range(n_): b = len(v); w = .022 * (1 - s / n_) + .004; v += [pts[s] - sd * w, pts[s] + sd * w, pts[s + 1] + sd * w * .95, pts[s + 1] - sd * w * .95]; F.append((b, b + 1, b + 2, b + 3))
        for s in np.linspace(3, n_ - .05, 58):
            i = int(s); q = pts[i] + (pts[i + 1] - pts[i]) * (s - i); g = s / n_; l = .46 * np.sin(np.pi * min(1, .18 + g * .80)) ** .7 * r.uniform(.85, 1.1)
            for sg in (-1, 1): dr = sd * sg * .72 + tg[i] * .62 + up[i] * (.28 + r.normal(0, .12)); dr[2] -= .12 + .3 * dry; dr /= np.linalg.norm(dr); wd = tg[i] * .017; b = len(v); m = q + dr * l * .5; e_ = q + dr * l + [0, 0, -.05]; v += [q - wd * .6, q + wd * .6, m + wd, m - wd, e_]; F += [(b, b + 1, b + 2, b + 3), (b + 3, b + 2, b + 4)]
        P.append((v, F, 2 if dry else 1))
    dates = []
    o = join(P, name, [PM['bark'], PM['leaf'], PM['dry']]); return o
PM = {}
def mats():
    PM.update(bark=pbr('bark', 'palm_tree_bark', (1.2, 1.2, .6), (.85, .75, .62), coord='Object', proj='BOX'), leaf=leafmat(), dry=plain('dry', (.30, .21, .11), .8), wall=facade(), conc=pbr('conc', 'concrete_wall_008', .35, (.92, .87, .80), coord='World', proj='BOX', var=.5), win=plain('win', (.03, .045, .05), .06, 0., spec=.8), frame=plain('frame', (.42, .40, .36), .5), dark=plain('darkin', (.02, .018, .016), .8), steel=plain('steel', (.45, .46, .47), .35, .9), tank=plain('tank', (.55, .53, .48), .45, .3, grain=.3, scale=4), white=plain('wht', (.70, .69, .65), .6))
def facade():
    m, n, o = material('facade'); r = n('ShaderNodeObjectInfo').outputs['Random']; uv = n('ShaderNodeTexCoord').outputs['Object']; mp = n('ShaderNodeMapping', {'Vector': uv, 'Scale': (.5, .5, .5)}).outputs[0]; t = n('ShaderNodeTexImage', {'Vector': mp}, image=img(T + 'brick_wall_001_diff.jpg')); t.projection = 'BOX'; g = n('ShaderNodeRGBToBW', {'Color': t.outputs[0]}).outputs[0]
    base = n.mix(r, (.50, .38, .24), (.62, .54, .42)); c = n.mix(.75, base, n.ramp(g, [(.05, .45), (.6, 1.25)]), 'MULTIPLY'); d = n('ShaderNodeTexNoise', {'Vector': uv, 'Scale': .5, 'Detail': 6}).outputs[0]; c = n.mix(n.ramp(d, [(.45, 0.), (.75, .55)]), c, (.30, .24, .17)); bp = n('ShaderNodeBump', {'Height': g, 'Strength': .5, 'Distance': .02}); n.t.links.new(n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .85, 'Normal': bp.outputs[0]}).outputs[0], o.inputs[0]); return m
def house(name, seed, w, d, fl):
    """a Baghdad block of light brick: deep windows, balconies, air coolers, water tanks and dishes on the roof"""
    r = np.random.default_rng(seed); P = []; H_ = 3.3; W = lambda *a, m=0: P.append((*cube(*a), m)); st = int(r.integers(0, 4)); bay = r.choice([2.6, 3.2, 3.8]); n = max(2, int(w // bay)); bay = w / n; ht = fl * H_ + .9
    W(-w / 2 + .3, w / 2 - .3, -d / 2 + .3, d / 2 - .3, 0, ht - .9, m=2)
    for sx in (-1, 1):  # two long fronts (x) and two sides
        for ax, (LN, off) in enumerate(((d, w / 2), (w, d / 2))):
            k = max(2, int(LN // bay)); b = LN / k
            def B(u0, u1, o0, o1, z0, z1, m):
                e_ = LN / 2 - .004 * (1 + ax); u0, u1 = max(u0, -e_), min(u1, e_); a0, a1 = sorted((sx * o0, sx * (o1 + (.006 * (m == 0 and z1 - z0 > 2))))); W(*((a0, a1, u0, u1) if ax == 0 else (u0, u1, a0, a1)), z0, z1, m=m)
            for f in range(fl):
                z = f * H_
                B(-LN / 2, LN / 2, off - .3, off + (.12 if st == 1 else 0), z + 2.55, z + H_, 0 if st != 2 else 1); 
                if f: B(-LN / 2, LN / 2, off - .3, off, z, z + .85, 0)
                for i in range(k):
                    u = -LN / 2 + i * b; pw = .32 if f else .2; B(u, u + b * pw / 2 + .12, off - .3, off + (.18 if st == 3 else 0), z, z + 2.55, 0); B(u + b * (1 - pw / 2) - .12, u + b, off - .3, off, z, z + 2.55, 0)
                    wu0, wu1 = u + b * pw / 2 + .12, u + b * (1 - pw / 2) - .12
                    if f == 0: B(wu0, wu1, off - .3, off - .22, z, z + 2.55, 4 if r.random() < .5 else 6); continue
                    B((wu0 + wu1) / 2 - .03, (wu0 + wu1) / 2 + .03, off - .3, off - .2, z + .85, z + 2.55, 3); B(wu0, wu1, off - .3, off - .2, z + 1.95, z + 2.0, 3)
                    q = r.random()
                    if ax == 0 and st in (0, 1) and (i + st) % 2 == 0: B(u + .1, u + b - .1, off, off + 1.1, z - .12, z, 1); B(u + .1, u + b - .1, off + 1.02, off + 1.1, z, z + .95, 0 if st else 3)
                    elif q < .32: B(wu0 + .1, wu0 + .95, off, off + .55, z + 1.0, z + 1.7, 5)
                    elif q < .5: B(wu0 - .1, wu1 + .1, off, off + .5, z + 2.5, z + 2.56, 1)
    W(-w / 2 - .12, w / 2 + .12, -d / 2 - .12, d / 2 + .12, fl * H_ - .05, fl * H_ + .12, m=1)
    for q in ((-w / 2, w / 2, -d / 2, -d / 2 + .2), (-w / 2, w / 2, d / 2 - .2, d / 2), (-w / 2, -w / 2 + .2, -d / 2, d / 2), (w / 2 - .2, w / 2, -d / 2, d / 2)): W(*q, fl * H_, ht, m=0)
    x0 = r.uniform(-w / 4, w / 4); W(x0 - 1.6, x0 + 1.6, -2, 2, fl * H_, ht + 2, m=0)
    for i in range(int(r.integers(2, 6))): x, y = r.uniform(-w / 2 + 1, w / 2 - 1), r.uniform(-d / 2 + 1, d / 2 - 1); W(x - .55, x + .55, y - .55, y + .55, ht - .1, ht + 1.1, m=7)
    return flat(join(P, name, [PM['wall'], PM['conc'], PM['win'], PM['frame'], PM['dark'], PM['white'], PM['steel'], PM['tank']]))
def mosque():
    """a turquoise dome and two minarets on the horizon"""
    c = empty('mosque'); tile, n, o = material('tile'); v = n('ShaderNodeTexCoord').outputs['Object']; b = n('ShaderNodeTexVoronoi', {'Vector': v, 'Scale': 1.3}).outputs['Color']; n.t.links.new(n('ShaderNodeBsdfPrincipled', {'Base Color': n.mix(b, (.01, .19, .26), (.02, .36, .38)), 'Roughness': .18, 'Coat Weight': .6}).outputs[0], o.inputs[0]); gold = plain('gold', (.85, .55, .16), .22, 1.)
    B = flat(mesh('mh', *cube(-13, 13, -13, 13, 0, 11))); B.data.materials.append(PM['wall']); B.parent = c; lathe('drum', [(8.2, 11), (8.2, 14.5), (8.6, 14.6), (8.6, 15.2)], PM['wall'], 48, c)
    a = np.linspace(0, 1, 22); lathe('dome', [(8.5 * (np.cos(t * np.pi / 2) ** .62) * (1 + .10 * np.sin(np.pi * min(1, t * 2.2))) if t < 1 else 0.02, 15.2 + 11.5 * t ** .92) for t in a], tile, 64, c); lathe('fin', [(.25, 26.5), (.5, 27.2), (.1, 27.9), (.32, 28.5), (.03, 30.5)], gold, 16, c)
    for s in (-1, 1): lathe('min', [(2.0, 0), (1.9, 8), (1.55, 8.3), (1.35, 27), (2.3, 28), (2.3, 29.2), (1.15, 29.2), (1.05, 35)], PM['wall'], 24, c, (s * 17, 0, 0)); lathe('mt', [(1.25, 35), (1.55, 36.2), (1.0, 38), (.25, 39.5), (.05, 41.5)], tile, 24, c, (s * 17, 0, 0))
    return c
def lamp():
    st = PM['steel']; P = []; r = .09
    a = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    def tube(pts, rr):
        pts = np.array(pts, float); v = []; 
        for i, p in enumerate(pts): t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; t /= np.linalg.norm(t); u = np.cross(t, [0, 1, 0]); u /= np.linalg.norm(u); w = np.cross(t, u); v += [p + rr[i] * (u * np.cos(x) + w * np.sin(x)) for x in a]
        P.append((v, [(i * 10 + j, i * 10 + (j + 1) % 10, i * 10 + 10 + (j + 1) % 10, i * 10 + 10 + j) for i in range(len(pts) - 1) for j in range(10)], 0))
    tube([(0, 0, .8), (0, 0, 5), (0, 0, 10.5)], [.12, .10, .07])
    for s in (-1, 1): t = np.linspace(0, 1, 9); tube(np.stack([s * 2.6 * t, 0 * t, 10.2 + 1.3 * np.sin(t * np.pi / 2)], 1), [.05] * 9); P.append((*cube(*sorted((s * 2.4, s * 3.3)), -.16, .16, 11.42, 11.56), 1))
    return join(P, 'lamp', [st, PM['white']])
def barrier():  # one New Jersey block, 3 m
    p = [(-.30, 0), (-.30, .08), (-.17, .30), (-.10, .92), (.10, .92), (.17, .30), (.30, .08), (.30, 0)]; v = [(x, y, z) for y in (-1.49, 1.49) for x, z in p]; k = len(p); o = flat(join([(v, [(i, i + 1, i + 1 + k, i + k) for i in range(k - 1)] + [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))], 0)], 'block', [PM['conc']])); return o
def highway(L=900, lanes=3, city=True, seed=1, palms=True, y0=-600):
    """x: across; the car goes towards -y on the right-hand lanes (x<0). Median at x=0."""
    r = np.random.default_rng(seed); mats(); c = coll('road'); w = lanes * 3.7; y1 = y0 + L; near = 1.6; far = near + w + 2.6
    m, n, o = material('tarmac'); P = n('ShaderNodeNewGeometry').outputs['Position']; mp = n('ShaderNodeMapping', {'Vector': P, 'Scale': (.28,) * 3}).outputs[0]; t = lambda k, nn=True: n('ShaderNodeTexImage', {'Vector': mp}, image=img(T + f'clean_asphalt_{k}.jpg', nn)).outputs[0]; X = n('ShaderNodeSeparateXYZ', {'Vector': P}); ax = n.math('ABSOLUTE', X.outputs[0]); y = X.outputs[1]
    # painted lines and the tracks that tyres leave, all by formula
    lane = n.math('DIVIDE', n.math('SUBTRACT', ax, near), 3.7); fr = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('ADD', lane, .5)), .5)); inner = n.math('MULTIPLY', n.math('GREATER_THAN', lane, .5), n.math('LESS_THAN', lane, lanes - .5)); dash = n.math('LESS_THAN', n.math('FRACT', n.math('DIVIDE', y, 12.)), .38); ln = n.math('MULTIPLY', n.math('MULTIPLY', n.math('LESS_THAN', fr, .021), inner), dash); ed = n.math('LESS_THAN', n.math('ABSOLUTE', n.math('SUBTRACT', ax, near)), .08); ed2 = n.math('LESS_THAN', n.math('ABSOLUTE', n.math('SUBTRACT', ax, near + w)), .08); ln = n.math('MAXIMUM', ln, n.math('MAXIMUM', ed, ed2))
    wr = n('ShaderNodeTexNoise', {'Vector': P, 'Scale': 9, 'Detail': 6}).outputs[0]; ln = n.math('MULTIPLY', ln, n.ramp(wr, [(.34, .25), (.5, .95)])); tr = n.math('SINE', n.math('MULTIPLY', lane, 4 * math.pi)); big = n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeMapping', {'Vector': P, 'Scale': (.5, .03, 1)}).outputs[0], 'Scale': 1, 'Detail': 5}).outputs[0]
    col = n.mix(1., t('diff', False), n.mix(big, (.55, .55, .57), (1.05, 1.0, .95)), 'MULTIPLY'); col = n.mix(n.math('MULTIPLY', n.math('ADD', tr, 1.), .10), col, (.02, .02, .02)); col = n.mix(ln, col, (.62, .60, .54)); ro = n.math('SUBTRACT', n.math('MULTIPLY', t('rough'), .95), n.math('MULTIPLY', n.math('ADD', tr, 1.), .07)); nn = n('ShaderNodeNormalMap', {'Color': t('nor'), 'Strength': .8})
    n.t.links.new(n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': ro, 'Normal': nn.outputs[0]}).outputs[0], o.inputs[0]); g = mesh('tarmac', np.array([(-far, y0, 0), (far, y0, 0), (far, y1, 0), (-far, y1, 0)], float), [(0, 1, 2, 3)]); g.data.materials.append(m); move(g, c)
    soil = pbr('soil', 'dirt', .3, (1.0, .88, .70), coord='World', var=.6); g = mesh('soil', np.array([(-900, y0 - 900, -.12), (900, y0 - 900, -.12), (900, y1 + 900, -.12), (-900, y1 + 900, -.12)], float), [(0, 1, 2, 3)]); g.data.materials.append(soil); move(g, c)
    for s in (-1, 1): k = box('kerb', (.35, L, .30), (s * (far + .1), (y0 + y1) / 2, 0), PM['conc']); move(k, c); q = box('walk', (3.2, L, .22), (s * (far + 1.9), (y0 + y1) / 2, 0), pbr('pave', 'concrete_pavers', .5, coord='World')); move(q, c)
    ys = np.arange(y0, y1, 3.); k = len(ys); scatter('blocks', [barrier()], [(0, a, 0) for a in ys], np.zeros((k, 3)), np.ones((k, 3)), [0] * k, c); ys = np.arange(y0, y1, 32.); k = len(ys); scatter('lamps', [lamp()], [(0, a, 0) for a in ys], np.zeros((k, 3)), np.ones((k, 3)), [0] * k, c)
    if palms:
        A = [palm(f'palm{i}', i + 11, h) for i, h in enumerate((7.5, 9., 6.2, 10.5))]; pts = [(s * (far + 4.4 + r.normal(0, .3)), a + r.normal(0, .8), 0) for s in (-1, 1) for a in np.arange(y0, y1, 9.5)] + [(s * r.uniform(far + 9, far + 30), r.uniform(y0, y1), 0) for s in (-1, 1) for _ in range(int(L / 7))]; k = len(pts); sc = r.uniform(.85, 1.15, k); scatter('palms', A, pts, np.stack([r.normal(0, .03, k), r.normal(0, .03, k), r.uniform(0, 6.28, k)], 1), np.stack([sc] * 3, 1), r.integers(0, 4, k), c)
    if city:
        B = [house(f'house{i}', 40 + i, *q) for i, q in enumerate(((14, 18, 3), (16, 22, 5), (12, 14, 2), (20, 26, 7), (15, 30, 4), (22, 22, 10)))]; dep = [14, 16, 12, 20, 15, 22]; ln_ = [18, 22, 14, 26, 30, 22]; pts, pk, ro = [], [], []
        for s in (-1, 1):
            for row in range(4):
                a = y0 - 200
                while a < y1 + 200:
                    q = int(r.choice(6, p=[.25, .2, .27, .08, .15, .05] if row < 2 else [.15, .2, .1, .2, .15, .2])); a += ln_[q] / 2 + r.uniform(1.5, 9); pts.append((s * (far + 17 + row * 34 + dep[q] / 2 + r.uniform(0, 5)), a, -.1)); pk.append(q); ro.append((0, 0, math.pi * int(r.integers(0, 2)))); a += ln_[q] / 2
        k = len(pts); scatter('houses', B, pts, ro, np.stack([np.ones(k)] * 2 + [r.uniform(.92, 1.08, k)], 1), pk, c)
    return dict(coll=c, near=near, far=far, w=w, lane=lambda i: near + 3.7 * (i + .5))
def haze(dens=.004, col=(1., .93, .84), size=(200, 700, 40), loc=(0, -200, 19.8), g=.6):
    """dust in the air: a real volume, so that the sun draws rays through the palms"""
    m, n, o = material('haze'); n.t.links.new(n('ShaderNodeVolumeScatter', {'Color': (*col, 1), 'Density': dens, 'Anisotropy': g}).outputs[0], o.inputs[1]); b = box('haze', size, loc, m); b.display_type = 'WIRE'; return b
