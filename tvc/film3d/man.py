"""The young man: MakeHuman's free (CC0) body, shaped by numbers, with a skeleton, procedural skin, and hair, brows, lashes and beard grown strand by strand."""
import bpy, json, math, os, numpy as np
from mathutils import Vector, Matrix, Euler
MH = os.environ.get('MH', '/home/user/makehumancommunity/makehuman/makehuman/data/'); MP = os.environ.get('MP', '/home/user/makehumancommunity/mpfb2/src/mpfb/data/textures/')
def target(n):
    r = np.array([l.split() for l in open(MH + 'targets/' + n + '.target') if l.strip() and l[0] != '#'], float).reshape(-1, 4); return r[:, 0].astype(int), r[:, 1:]
def obj(p):
    v, t, F, g = [], [], [], ''
    for l in open(p):
        q = l.split()
        if not q: continue
        if q[0] == 'v': v.append([float(x) for x in q[1:4]])
        elif q[0] == 'vt': t.append([float(x) for x in q[1:3]])
        elif q[0] == 'g': g = q[1] if len(q) > 1 else ''
        elif q[0] == 'f': F.append((g, [int(x.split('/')[0]) - 1 for x in q[1:]], [int(x.split('/')[1]) - 1 for x in q[1:]]))
    return np.array(v), np.array(t), F
TOP = 60000; HAIR = ((1100, .85), .0001); STYLE = (.046, .55, .28)  # how long above, how high, how far to a side
SHAPE = {'macrodetails/caucasian-male-young': .74, 'macrodetails/african-male-young': .12, 'macrodetails/asian-male-young': .14, 'macrodetails/universal-male-young-averagemuscle-averageweight': .8, 'macrodetails/universal-male-young-maxmuscle-minweight': .2,
         'nose/nose-hump-incr': .22, 'nose/nose-width2-decr': .3, 'nose/nose-scale-depth-decr': .25, 'nose/nose-nostrils-width-decr': .2, 'eyes/l-eye-scale-incr': .35, 'eyes/r-eye-scale-incr': .35, 'forehead/forehead-scale-vert-decr': .5, 'head/head-square': .15, 'mouth/mouth-angles-up': .45, 'eyes/l-eye-height2-incr': .35, 'eyes/r-eye-height2-incr': .35, 'chin/chin-prominent-incr': .25, 'cheek/l-cheek-volume-decr': .3, 'cheek/r-cheek-volume-decr': .3}
toB = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1) * .1
def shape(extra={}):
    v, t, F = obj(MH + '3dobjs/base.obj')
    for n, w in {**SHAPE, **extra}.items(): i, d = target(n); v[i] += d * w
    return v, t, F
def mesh(name, co, faces, uv=None, uvi=None):
    m = bpy.data.meshes.new(name); m.from_pydata(co.tolist(), [], faces); 
    if uv is not None: l = m.uv_layers.new(name='UV'); l.data.foreach_set('uv', np.array(uv)[np.concatenate(uvi)].astype('f').ravel())
    m.polygons.foreach_set('use_smooth', [True] * len(m.polygons)); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o
class N:  # a small hand for shader nodes
    def __init__(s, tree): s.t = tree
    def __call__(s, kind, inp={}, **kw):
        n = s.t.nodes.new(kind)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in inp.items():
            i = n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
            else: i.default_value = v
        return n
    def math(s, op, a, b=0., c=None, clamp=False):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b) if c is None else (a, b, c)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode
        for k, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v if not isinstance(v, tuple) or len(v) == 4 else (*v, 1)
        return n.outputs[2]
    def ramp(s, f, stops, mode='LINEAR'):
        n = s.t.nodes.new('ShaderNodeValToRGB'); n.color_ramp.interpolation = mode; e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for x, (p, c) in zip(e, stops): x.position = p; x.color = (c, c, c, 1) if not isinstance(c, tuple) else (*c, 1)[:4]
        s.t.links.new(f, n.inputs[0]); return n.outputs[0]
def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); n = N(t); o = n('ShaderNodeOutputMaterial'); return m, n, o
def img(p, non=False):
    i = bpy.data.images.load(p, check_existing=True)
    if non: i.colorspace_settings.name = 'Non-Color'
    return i
def skinmat():
    m, n, o = material('skin'); uv = n('ShaderNodeTexCoord').outputs['UV']; ob = n('ShaderNodeAttribute', attribute_name='rest').outputs['Vector']
    tx = lambda f: n('ShaderNodeTexImage', {'Vector': uv}, image=img(MP + f'mpfb_{f}.jpg', True)).outputs[0]
    lips, face, ears, lids, nail = tx('lips'), tx('face'), tx('ears'), tx('eyelids'), tx('fingernails')
    a = n('ShaderNodeTexNoise', {'Vector': ob, 'Scale': 14, 'Detail': 5}).outputs[0]; b = n('ShaderNodeTexNoise', {'Vector': ob, 'Scale': 120, 'Detail': 4}).outputs[0]
    c = n.mix(n.ramp(a, [(.35, 0.), (.7, 1.)]), (.36, .200, .122), (.44, .255, .160)); c = n.mix(n.math('MULTIPLY', n.ramp(b, [(.45, 0.), (.75, 1.)]), .35), c, (.28, .145, .088))
    red = n('ShaderNodeAttribute', attribute_name='flush').outputs['Fac']; c = n.mix(n.math('MULTIPLY', red, .30), c, (.52, .24, .17)); c = n.mix(n.math('MULTIPLY', ears, .35), c, (.52, .20, .14)); c = n.mix(n.math('MULTIPLY', lids, .35), c, (.27, .13, .085)); c = n.mix(n.math('MULTIPLY', lips, .72), c, (.36, .125, .10)); c = n.mix(n.math('MULTIPLY', nail, .5), c, (.60, .36, .28))
    c = n.mix(n.math('MULTIPLY', n('ShaderNodeAttribute', attribute_name='rim').outputs['Fac'], .85), c, (.035, .018, .012))
    stub = n('ShaderNodeAttribute', attribute_name='beard').outputs['Fac']; c = n.mix(n.math('MULTIPLY', stub, .72), c, (.085, .055, .045))
    pore = n('ShaderNodeTexVoronoi', {'Vector': ob, 'Scale': 620}).outputs['Distance']; fine = n('ShaderNodeTexNoise', {'Vector': ob, 'Scale': 260, 'Detail': 6, 'Roughness': .6}).outputs[0]
    h = n.math('ADD', n.math('MULTIPLY', pore, .5), fine); bump = n('ShaderNodeBump', {'Height': h, 'Strength': .10, 'Distance': .0009})
    r = n.math('ADD', .46, n.math('MULTIPLY', a, .16)); r = n.math('SUBTRACT', r, n.math('MULTIPLY', lips, .10))
    p = n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Normal': bump.outputs[0], 'Subsurface Weight': .55, 'Subsurface Radius': (.010, .0035, .0018), 'Subsurface Scale': 1., 'Specular IOR Level': .45, 'Coat Weight': .0, 'Coat Roughness': .32}); n.t.links.new(p.outputs[0], o.inputs[0]); return m
def hairmat(name, mel=.96, red=.25, rough=.42):
    m, n, o = material(name); h = n('ShaderNodeBsdfHairPrincipled', {}); h.parametrization = 'MELANIN'; h.inputs['Melanin'].default_value = mel; h.inputs['Melanin Redness'].default_value = red; h.inputs['Roughness'].default_value = rough; h.inputs['Radial Roughness'].default_value = .4; h.inputs['Random Color'].default_value = .25; h.inputs['IOR'].default_value = 1.2; n.t.links.new(h.outputs[0], o.inputs[0]); return m
def curves(name, P, rad, mat):  # P: strands, points, 3
    S_, K, _ = P.shape; c = bpy.data.hair_curves.new(name); c.add_curves([K] * S_); c.points.foreach_set('position', P.astype('f').ravel()); taper = np.linspace(1, .25, K)[None].repeat(S_, 0) * rad
    c.points.foreach_set('radius', taper.astype('f').ravel()); c.materials.append(mat); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); return o
def build(extra={}, seed=3, hair=1., beard='full', long=0.):
    v, t, F = shape(extra); sk = json.load(open(MH + 'rigs/default.mhskel')); wt = json.load(open(MH + 'rigs/default_weights.mhw'))['weights']; J = {k: toB(v[q].mean(0)) for k, q in sk['joints'].items()}; low = toB(v)[:13380, 2].min()
    body = [(f, u) for g, f, u in F if g == 'body']; used = np.unique(np.concatenate([f for f, _ in body])); mp = -np.ones(len(v), int); mp[used] = np.arange(len(used)); co = toB(v)[used]
    o = mesh('body', co, [[int(mp[i]) for i in f] for f, _ in body], t, [u for _, u in body]); me = o.data; out = dict(body=o, J=J, used=used, mp=mp)
    me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', co.astype('f').ravel())
    # where on the head: landmarks of the face
    eL, eR = J['eye.L____head'], J['eye.R____head']; E = (eL + eR) / 2; mo = J['oris05____tail']; mo2 = J['oris01____tail']; mouth = (mo + mo2) / 2; ch = J['jaw____tail']; hd = J['head____head']; top = J['head____tail']; out.update(E=E, mouth=mouth, chin=ch)
    x, y, z = (co - E).T; ax = np.abs(x); mz = mouth[2] - E[2]; cz = ch[2] - E[2]
    S = lambda a, b, q: np.clip((q - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((q - a) / (b - a), 0, 1))
    front = y - (E[1] * 0)
    # beard: cheeks low, jaw, chin, moustache; not on the lips
    line = np.interp(ax, [0, .022, .045, .062, .075], [mz - .012, mz - .006, mz + .012, mz + .034, mz + .062]); be = S(line + .004, line - .008, z) * S(cz - .045, cz - .022, z) * np.where(ax > .052, S(.078, .070, y), S(.052, .040, y)) * (1 - S(cz + .006, cz - .010, z) * S(.012, .026, y) * (ax < .05)) 
    ld = np.sqrt((x / .030) ** 2 + ((z - mz) / .0125) ** 2); be *= S(.95, 1.25, ld); mu = S(.034, .026, ax) * S(mz + .008, mz + .012, z) * S(mz + .024, mz + .019, z); neck = S(cz - .02, cz + .02, z); be = np.maximum(be, mu) * (y < .080) if beard == 'full' else S(.036, .030, ax) * S(mz + .004, mz + .010, z) * S(mz + .026, mz + .020, z) * (y < .06)
    sc0 = 0 * be
    hood = z > cz - .08; be = np.where(hood, be, 0)
    fl = np.exp(-(((ax - .040) / .022) ** 2 + ((z + .038) / .020) ** 2)) + .9 * np.exp(-((x / .014) ** 2 + ((z + .042) / .014) ** 2)); fl = np.where(hood, fl, 0)
    for n_, a in (('rim', 0 * be), ('beard', np.maximum(be, sc0)), ('flush', np.clip(fl, 0, 1))): me.attributes.new(n_, 'FLOAT', 'POINT').data.foreach_set('value', a.astype('f'))
    me.materials.append(skinmat()); out['reg'] = (x, y, z, ax, mz, cz)
    # skeleton
    ad = bpy.data.armatures.new('rig'); rig = bpy.data.objects.new('rig', ad); bpy.context.scene.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for k, b in sk['bones'].items(): e = ad.edit_bones.new(k); e.head = Vector(J[b['head']]); e.tail = Vector(J[b['tail']])
    for k, b in sk['bones'].items():
        if b['parent']: ad.edit_bones[k].parent = ad.edit_bones[b['parent']]
    bpy.ops.object.mode_set(mode='OBJECT'); out['rig'] = rig
    for k, l in wt.items():
        g = o.vertex_groups.new(name=k)
        for i, w in l:
            if i < len(mp) and mp[i] >= 0: g.add([int(mp[i])], w, 'REPLACE')
    a = o.modifiers.new('rig', 'ARMATURE'); a.object = rig; 
    # eyes, fitted
    ev, et, eF = obj(MH + 'eyes/high-poly/high-poly.obj'); q = []; sc = {}
    rd = False
    for l in open(MH + 'eyes/high-poly/high-poly.mhclo'):
        s = l.split()
        if len(s) == 4 and s[0][1:] == '_scale': sc[s[0][0]] = abs(v[int(s[1])]['xyz'.index(s[0][0])] - v[int(s[2])]['xyz'.index(s[0][0])]) / float(s[3])
        elif s[:1] == ['verts']: rd = True
        elif rd and len(s) == 9: q.append([float(x) for x in s])
        elif rd and len(s) == 1 and s[0].isdigit(): q.append([int(s[0])] * 3 + [1, 0, 0, 0, 0, 0])
        elif rd and s: rd = False
    q = np.array(q); ec = sum(v[q[:, i].astype(int)] * q[:, 3 + i:4 + i] for i in range(3)) + q[:, 6:9] * [sc['x'], sc['y'], sc['z']]; ec = toB(ec); eo = mesh('eyes', ec, [f for _, f, _ in eF], et, [u for _, _, u in eF]); eo.data.materials.append(eyemat()); out['eyes'] = eo; out['eco'] = ec
    for s in 'LR': g = eo.vertex_groups.new(name=f'eye.{s}'); g.add([int(i) for i in np.flatnonzero((ec[:, 0] > 0) == (s == 'L'))], 1, 'REPLACE')
    a = eo.modifiers.new('rig', 'ARMATURE'); a.object = rig
    # teeth and tongue are not seen; the hair grows from the skin
    rng = np.random.default_rng(seed); tri = np.array([[mp[f[0]], mp[f[a]], mp[f[a + 1]]] for f, _ in body for a in range(1, len(f) - 1)]); A, B, C = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]; nr = np.cross(B - A, C - A); ar = np.linalg.norm(nr, axis=1) / 2; nr /= (2 * ar[:, None] + 1e-12); vn = np.zeros_like(co)
    for i in range(3): np.add.at(vn, tri[:, i], nr * ar[:, None])
    vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-9
    def seeds(dens, n):
        d = dens[tri].mean(1) * ar; k = rng.choice(len(tri), n, p=d / d.sum()); u = rng.random((n, 2)); f = u.sum(1) > 1; u[f] = 1 - u[f]; w = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1); keep = rng.random(n) < (dens[tri[k]] * w).sum(1) / max(1e-6, dens.max())
        return (co[tri[k]] * w[..., None]).sum(1)[keep], (lambda m: m / np.linalg.norm(m, axis=1)[:, None])((vn[tri[k]] * w[..., None]).sum(1))[keep]
    def grow(p, nn, flow, L, K, lift, curl=0., down=0., clump=0.):
        k_ = len(p); L = L * rng.uniform(.75, 1.1, k_); P = np.zeros((k_, K, 3)); d = nn * lift + flow * (1 - lift) + rng.normal(0, .12, (k_, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; P[:, 0] = p - nn * .0008; ph = rng.uniform(0, 6.28, k_)
        for j in range(1, K):
            s = j / (K - 1); e = d + flow * .5 * s + np.array([0, 0, -down * s]) + curl * np.stack([np.sin(ph + s * 9), np.cos(ph + s * 9), np.sin(ph * 2 + s * 7)], 1); e -= nn * np.minimum(0, (e * nn).sum(1) + .02)[:, None] * 1.; e /= np.linalg.norm(e, axis=1)[:, None]; P[:, j] = P[:, j - 1] + e * (L / (K - 1))[:, None]; d = e
        if clump:  # strands gather into locks: each follows a near guide, more towards the tip
            from mathutils.kdtree import KDTree
            g = rng.choice(k_, max(8, int(clump[0])), replace=False); kd = KDTree(len(g)); [kd.insert(P[i, 0], q) for q, i in enumerate(g)]; kd.balance(); w = g[np.array([kd.find(x)[1] for x in P[:, 0]])]; own = rng.uniform(.55, 1., k_)
            for j in range(1, K): c = (clump[1] * (j / (K - 1)) ** .7 * own)[:, None]; P[:, j] += (P[w, j] + (P[:, 0] - P[w, 0]) * .25 - P[:, j]) * c
        return P
    tz = top[2] - E[2]; hs = out['hs'] = []
    # scalp: above a line that runs from the forehead over the temples behind the ears
    hl = np.interp(y, [-.02, .004, .022, .040, .050, .056, .062, .074, .080, .086, .104, .114, .135, .16, .21], [.068, .063, .054, .042, .020, -.004, -.030, -.026, .004, .022, .020, -.018, -.050, -.062, -.068])
    sc_ = S(hl - .003, hl + .005, z) * (z > -.075); out['scalp'] = sc_; me.attributes['beard'].data.foreach_set('value', np.maximum(be, sc_ * .95).astype('f'))
    p, nn = seeds(sc_, int(TOP * hair)); q = p - E; up = S(.030, .078, q[:, 2] - .10 * np.clip(q[:, 1] - .06, 0, .1)); sx = np.sign(q[:, 0])
    wv = np.sin(q[:, 0] * 210 + q[:, 1] * 60) * .5 + np.sin(q[:, 1] * 140 + q[:, 0] * 90) * .5  # locks
    fl = np.stack([STYLE[2] * up + .30 * wv * up, .55 + .35 * up, (-1.0 * (1 - up) + STYLE[1] * up) + .15 * wv], 1); fl -= nn * (fl * nn).sum(1)[:, None]; fl /= np.linalg.norm(fl, axis=1)[:, None]; L = .0035 + .008 * S(-.03, .04, q[:, 2]) + STYLE[0] * up ** 1.3 + long * (.006 + .010 * S(-.05, .0, q[:, 2])); hm = hairmat('hair')
    hs.append(curves('hair', grow(p, nn, fl, L, 10, .30, .05, .30, HAIR[0]), HAIR[1], hm))
    if be.max() > 0:
        p, nn = seeds(be, int((42000 if beard == 'full' else 9000) * hair)); fl = np.tile([0, .15, -1.], (len(p), 1)); fl[:, 0] = np.sign(p[:, 0]) * -.15; fl -= nn * (fl * nn).sum(1)[:, None]; hs.append(curves('beard', grow(p, nn, fl, (.0085 if beard == 'full' else .011), 6, .30, .16, .2, (2600, .55)), .000075, hm))
        if beard == 'full': p, nn = seeds(S(.033, .027, ax) * S(mz + .005, mz + .010, z) * S(mz + .024, mz + .019, z) * (y < .06), int(7000 * hair)); fl = np.tile([0, .15, -1.], (len(p), 1)); fl[:, 0] = np.sign(p[:, 0]) * -.45; fl -= nn * (fl * nn).sum(1)[:, None]; hs.append(curves('tash', grow(p, nn, fl, .0085, 6, .30, .16, .2, (900, .5)), .0001, hm))
    bx = ax - .034; br = S(.026, .018, np.abs(bx)) * S(.0062, .003, np.abs(z - (.0180 + .0055 * S(-.020, .008, bx) - .0045 * S(.012, .026, bx)))) * (y < .06); p, nn = seeds(br, int(4200)); s = np.sign(p[:, 0]); fl = np.stack([s * .95, .1 * np.ones(len(p)), .30 - 11 * (np.abs(p[:, 0] - E[0]) - .02)], 1); fl -= nn * (fl * nn).sum(1)[:, None]; fl /= np.linalg.norm(fl, axis=1)[:, None]; hs.append(curves('brows', grow(p, nn, fl, .0085, 6, .25, .06), .00006, hm))
    # lashes: along the rim of each lid
    for h in hs: h.parent = rig; h.parent_type = 'BONE'; h.parent_bone = 'head'; b = rig.data.bones['head']; h.matrix_parent_inverse = (rig.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    # the face can move: closed eyes, brows, mouth
    o.shape_key_add(name='Basis')
    for k, l in EXPR.items():
        q = co.copy()
        for f, w in l: i, d = target('expression/units/caucasian/' + f); ok = mp[i] >= 0; q[mp[i[ok]]] += toB(d[ok]) * w
        kb = o.shape_key_add(name=k, from_mix=False); kb.data.foreach_set('co', q.astype('f').ravel()); kb.value = 0.
    lashes(out, co)
    return out
def lashes(out, co):
    """the rim of the upper lid is dark and carries lashes, which follow the lid as it closes"""
    o = out['body']; E = out['E']; kb = o.data.shape_keys.key_blocks; K = {}
    for k in EXPR: a = np.empty(len(co) * 3); kb[k].data.foreach_get('co', a); K[k] = a.reshape(-1, 3) - co
    dz = np.linalg.norm(K['blink'], axis=1); rim = np.zeros(len(co)); V = []; F = []; D = {k: [] for k in EXPR}; rg = np.random.default_rng(2)
    for s in (1, -1):
        m = (co[:, 0] * s > 0) & (K['blink'][:, 2] < 0); t = dz[m].max(); i = np.flatnonzero(m & (dz > .55 * t)); print('RIM', len(i), round(t, 4)); rim[i] = np.clip((dz[i] / t - .55) / .3, 0, 1); i = np.flatnonzero(m & (dz > .22 * t)); cx = E[0] + s * abs(out['J']['eye.L____head'][0] - E[0])
        b = np.round((co[i, 0]) / .0015); i = np.array([i[b == q][np.argmin(co[i[b == q], 2])] for q in np.unique(b)]); i = i[np.argsort(co[i, 0])]
        for x in rg.uniform(co[i[0], 0], co[i[-1], 0], 85):
            f = lambda A: np.array([np.interp(x, co[i, 0], A[i, c]) for c in range(3)]); r = f(co); u = (x - cx) / .015; d = np.array([u * .7 + rg.normal(0, .12), -1., -.05]); d /= np.linalg.norm(d); L = rg.uniform(.0055, .0085) * (1 - .3 * abs(u) ** 2 * (u * s < 0)); w = np.array([.00018, 0, 0]); n0 = len(V); p1 = r + d * L * .55 + [0, 0, .0002]; p2 = r + d * L + [0, 0, .0022]; V += [r - w, r + w, p1 - w * .7, p1 + w * .7, p2]; F += [(n0, n0 + 1, n0 + 3, n0 + 2), (n0 + 2, n0 + 3, n0 + 4)]
            for k in EXPR: q = f(K[k]); D[k] += [q, q] + [q + ([0, 0, -.0025] if k == 'blink' else 0)] * 2 + [q + ([0, 0, -.006] if k == 'blink' else 0)]
    o.data.attributes['rim'].data.foreach_set('value', rim.astype('f')); V = np.array(V); l = mesh('lashes', V, F); l.data.materials.append(plain_('lash')); g = l.vertex_groups.new(name='head'); g.add(list(range(len(V))), 1, 'REPLACE'); m = l.modifiers.new('rig', 'ARMATURE'); m.object = out['rig']; l.shape_key_add(name='Basis'); out['lashes'] = l
    for k in EXPR:
        q = l.shape_key_add(name=k, from_mix=False); q.data.foreach_set('co', (V + np.array(D[k])).astype('f').ravel()); q.value = 0.; dr = q.driver_add('value').driver; v = dr.variables.new(); v.name = 'v'; v.type = 'SINGLE_PROP'; v.targets[0].id_type = 'KEY'; v.targets[0].id = o.data.shape_keys; v.targets[0].data_path = f'key_blocks["{k}"].value'; dr.type = 'SUM'
def plain_(nm): m, n, o = material(nm); p = n('ShaderNodeBsdfPrincipled', {'Base Color': (.012, .008, .006, 1), 'Roughness': .5}); n.t.links.new(p.outputs[0], o.inputs[0]); return m
EXPR = dict(blink=[('eye-left-closure', 1.), ('eye-right-closure', 1.)], wide=[('eye-left-opened-up', 1.), ('eye-right-opened-up', 1.), ('eyebrows-left-up', .8), ('eyebrows-right-up', .8)], open=[('mouth-open', 1.)], smile=[('mouth-corner-puller', 1.)], frown=[('eyebrows-left-down', 1.), ('eyebrows-right-down', 1.)], squint=[('eye-left-slit', 1.), ('eye-right-slit', 1.)])
def eyemat():
    m, n, o = material('eye'); uv = n('ShaderNodeTexCoord').outputs['UV']; t = n('ShaderNodeTexImage', {'Vector': uv}, image=img(MH + 'eyes/materials/brown_eye.png')); c = n.mix(.35, t.outputs[0], (.6, .5, .45), 'MULTIPLY'); g = n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .12, 'Specular IOR Level': .6, 'Coat Weight': 1., 'Coat Roughness': .01, 'Coat IOR': 1.38, 'Subsurface Weight': .1, 'Subsurface Radius': (.003, .001, .001)}); tr = n('ShaderNodeBsdfTransparent'); mx = n('ShaderNodeMixShader', {0: t.outputs[1], 1: tr.outputs[0], 2: g.outputs[0]}); n.t.links.new(mx.outputs[0], o.inputs[0]); return m
