"""Movement, sun, shake, particles, dust."""
from city import *
import man
_sun = {}
def sunof(path):
    if path not in _sun:
        i = img(f'{H}/dl/hdri/{path}.hdr'); w, h = i.size; a = np.empty(w * h * 4, 'f'); i.pixels.foreach_get(a); l = a.reshape(h, w, 4)[..., :3].sum(-1); y, x = np.unravel_index(l.argmax(), l.shape); _sun[path] = ((.5 - (x + .5) / w) * 2 * math.pi, ((y + .5) / h - .5) * math.pi)
    return _sun[path]
def daylight(path, az, power=1., sun=2.5, col=(1, .86, .68), tint=None, el=None):
    """the photographed sky turned so that its sun stands at the azimuth az (from +x towards +y), with a sharper sun of the same place"""
    a, e = sunof(path); sky(path, a - az, power, tint); l = bpy.data.lights.new('sun', 'SUN'); l.energy = sun; l.angle = .012; l.color = col; o = bpy.data.objects.new('sun', l); bpy.context.scene.collection.objects.link(o); e = el or max(e, .12); d = Vector((math.cos(az) * math.cos(e), math.sin(az) * math.cos(e), math.sin(e))); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return d
class Move:
    """fn(f) sets things; every frame gets a key, so that a frame can be rendered alone anywhere and blurs rightly"""
    def __init__(s, n): s.n = n; bpy.context.scene.frame_start = 1; bpy.context.scene.frame_end = n; s.k = []
    def key(s, o, *paths): s.k += [(o, p) for p in paths]; return o
    def run(s, fn):
        for f in range(0, s.n + 2):
            fn(f)
            for o, p in s.k: o.keyframe_insert(p, frame=f)
        for a in bpy.data.actions: [[setattr(k, 'interpolation', 'LINEAR') for k in c.keyframe_points] for c in fcurves(a)]
def ss(a, b, x): t = min(1., max(0., (x - a) / (b - a))); return t * t * (3 - 2 * t)
def mixv(a, b, t): return Vector(a) * (1 - t) + Vector(b) * t
def shake(f, amp, seed=0., sp=1.):
    g = lambda k: math.sin(f * sp * (.31 + k * .07) + seed + k * 1.7) * .5 + math.sin(f * sp * (.83 + k * .11) + seed * 2 + k) * .3 + math.sin(f * sp * (1.9 + k * .13) + k * 3 + seed) * .2
    return Vector((g(0), g(1), g(2))) * amp
def shot(c, M, f, p, t, lens=None, roll=0.):
    q = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y') @ Euler((0, 0, roll)).to_quaternion(); q.make_compatible(c.rotation_quaternion); c.location = p; c.rotation_quaternion = q
    if lens: c.data.lens = lens
    if c.get('foc'): c.data.dof.focus_distance = (c.location - Vector(c['foc'])).length; c.data.dof.keyframe_insert('focus_distance', frame=f)
def wheels(car, dist):
    for w in car['wheels']: w.rotation_euler.x = dist / car['r']
def burst(name, n, pos, vel, size, mat, birth=None, floor=0., g=9.81, drag=.5, flat=False, seed=1):
    """a particle system by formula: every point knows its birth, speed and size; T is the time in the scene"""
    r = np.random.default_rng(seed); m = bpy.data.meshes.new(name); m.from_pydata(np.asarray(pos, float).tolist(), [], []); at = lambda k, a, t='FLOAT': m.attributes.new(k, t, 'POINT').data.foreach_set('vector' if t == 'FLOAT_VECTOR' else 'value', np.asarray(a, 'f').ravel())
    at('v', vel, 'FLOAT_VECTOR'); at('s', size); at('b', np.zeros(n) if birth is None else birth); at('q', r.uniform(-9, 9, (n, 3)), 'FLOAT_VECTOR'); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
    t = bpy.data.node_groups.new(name, 'GeometryNodeTree'); t.interface.new_socket('g', in_out='INPUT', socket_type='NodeSocketGeometry'); T_ = t.interface.new_socket('T', in_out='INPUT', socket_type='NodeSocketFloat'); t.interface.new_socket('g', in_out='OUTPUT', socket_type='NodeSocketGeometry'); k = N(t); i, u = k('NodeGroupInput'), k('NodeGroupOutput'); a = lambda s, d='FLOAT': k('GeometryNodeInputNamedAttribute', {'Name': s}, data_type=d).outputs[0]
    tau = k.math('MAXIMUM', k.math('SUBTRACT', i.outputs['T'], a('b')), 0.); eff = k.math('DIVIDE', k.math('SUBTRACT', 1., k.math('EXPONENT', k.math('MULTIPLY', tau, -drag))), drag); V = k('ShaderNodeVectorMath', {0: a('v', 'FLOAT_VECTOR')}, operation='SCALE'); t.links.new(eff, V.inputs['Scale']); P = k('GeometryNodeInputPosition').outputs[0]; Q = k('ShaderNodeSeparateXYZ', {'Vector': k('ShaderNodeVectorMath', {0: P, 1: V.outputs[0]}, operation='ADD').outputs[0]})
    z = k.math('SUBTRACT', Q.outputs[2], k.math('MULTIPLY', k.math('MULTIPLY', tau, tau), g / 2)); z = k.math('MAXIMUM', z, floor); C = k('ShaderNodeCombineXYZ', {0: Q.outputs[0], 1: Q.outputs[1], 2: z}).outputs[0]; sp = k('GeometryNodeSetPosition', {'Geometry': i.outputs[0], 'Position': C})
    ic = k('GeometryNodeMeshIcoSphere', {'Radius': 1., 'Subdivisions': 1 if flat else 2}); mt = k('GeometryNodeSetMaterial', {'Geometry': ic.outputs[0]}); mt.inputs['Material'].default_value = mat; sc = k.math('MULTIPLY', a('s'), k.math('GREATER_THAN', i.outputs['T'], a('b'))); S3 = k('ShaderNodeCombineXYZ', {0: sc, 1: k.math('MULTIPLY', sc, .8), 2: k.math('MULTIPLY', sc, .16 if flat else 1.)}).outputs[0]
    ro = k('ShaderNodeVectorMath', {0: a('q', 'FLOAT_VECTOR')}, operation='SCALE'); t.links.new(tau, ro.inputs['Scale']); q = k('GeometryNodeInstanceOnPoints', {'Points': sp.outputs[0], 'Instance': mt.outputs[0], 'Rotation': k('FunctionNodeEulerToRotation', {'Euler': ro.outputs[0]}).outputs[0], 'Scale': S3}); t.links.new(q.outputs[0], u.inputs[0]); md = o.modifiers.new('p', 'NODES'); md.node_group = t; return o, md, T_.identifier
def setT(b, T, f): o, md, i = b; q = getattr(md.properties.inputs, i); q.value = float(T); q.keyframe_insert('value', frame=f)
def cloud(name, loc, r, dens, col=(.80, .68, .52), scale=1.2):
    """a puff of dust: density by a formula, inside a box"""
    m, n, o = material(name); v = n('ShaderNodeTexCoord').outputs['Object']; mp = n('ShaderNodeMapping', {'Vector': v}); w = n('ShaderNodeTexNoise', {'Vector': mp.outputs[0], 'Scale': scale, 'Detail': 5, 'Roughness': .62}).outputs[0]; l = n('ShaderNodeVectorMath', {0: v}, operation='LENGTH').outputs['Value']; d = n.math('SUBTRACT', n.math('MULTIPLY', w, 1.7), n.math('ADD', n.math('POWER', l, 2.2), .42)); d = n.math('MULTIPLY', n.math('MAXIMUM', d, 0.), dens); val = n('ShaderNodeValue'); val.outputs[0].default_value = 1.; d = n.math('MULTIPLY', d, val.outputs[0])
    n.t.links.new(n('ShaderNodeVolumePrincipled', {'Color': (*col, 1), 'Density': d, 'Anisotropy': .35}).outputs[0], o.inputs[1]); b = box(name, (2, 2, 2), loc, m); b.scale = (r, r, r) if not isinstance(r, tuple) else r; m['val'] = val.name; m['map'] = mp.name; return b
def crumple(car, amt=.42, seed=4):
    """the front gives way: a shape key on every part of the nose; value 0 to 1"""
    r = np.random.default_rng(seed); ph = r.uniform(0, 6, 6); ks = []
    for o in car['coll'].objects:
        if o.type != 'MESH' or o.hide_render: continue
        mw = np.array(car['root'].matrix_world.inverted() @ o.matrix_world); v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); p = v @ mw[:3, :3].T + mw[:3, 3]
        w = np.clip((-1.05 - p[:, 1]) / 1.35, 0, 1) ** 1.5
        if w.max() <= 0 or 'Wheel' in o.name or (o.parent and 'Wheel' in o.parent.name): continue
        off = .55 + .45 * np.clip(-p[:, 0] / 1.1, -1, 1); q = p.copy(); q[:, 1] += w * amt * off; buck = np.sin(p[:, 1] * 7 + ph[0]) * np.cos(p[:, 0] * 2.2 + ph[1]) * .055 + np.sin(p[:, 0] * 9 + p[:, 1] * 4 + ph[2]) * .02; q[:, 2] += np.sin(np.clip(w, 0, 1) * np.pi) * .11 * off * (p[:, 2] > .6) + buck * w; q[:, 0] += np.sin(p[:, 1] * 8 + p[:, 2] * 6 + ph[3]) * .03 * w
        loc = np.linalg.solve(mw[:3, :3], (q - mw[:3, 3]).T).T; o.shape_key_add(name='Basis'); kb = o.shape_key_add(name='hit', from_mix=False); kb.data.foreach_set('co', loc.astype('f').ravel()); kb.value = 0; ks.append(kb)
    return ks
def wbarrier(col, name='wb'):
    p = [(-.27, .02), (-.27, .16), (-.17, .34), (-.13, .82), (-.09, .86), (.09, .86), (.13, .82), (.17, .34), (.27, .16), (.27, .02)]; v = [(x, y, z - .43) for y in (-.62, .62) for x, z in p]; k = len(p); o = join([(v, [(i, i + 1, i + 1 + k, i + k) for i in range(k - 1)] + [(k - 1, 0, k, 2 * k - 1), tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))], 0)], name, [plain('pl' + name, col, .32, bump=.12, scale=60, coat=.25)]); b = o.modifiers.new('b', 'BEVEL'); b.width = .03; b.segments = 3; o.modifiers.new('w', 'WEIGHTED_NORMAL'); return o
def throw(p0, v, t, spin, h=.43):
    """where a thrown block is after t seconds: falls, bounces twice, slides to rest"""
    p = Vector(p0); a = Euler((0, 0, 0)); vz = v[2]; z = p.z; T = t; s = 1.; tt = 0.
    while True:
        tf = (vz + math.sqrt(max(0, vz * vz + 2 * 9.81 * max(0, z - h * .7)))) / 9.81
        if T <= tf or vz < .4: break
        T -= tf; z = h * .7; vz *= .38; 
    z = z + vz * T - 4.9 * T * T if vz >= .4 else h * .7; e = (1 - math.exp(-1.3 * t)) / 1.3; return Vector((p.x + v[0] * e, p.y + v[1] * e, max(z, h * .7))), Euler([q * e for q in spin])
