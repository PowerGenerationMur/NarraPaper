"""The two drivers in their cars."""
from actor import *
YOUNG = dict(hair=1.); OLDER = dict(beard='stache', long=1., seed=5, extra={'nose/nose-hump-incr': .1, 'chin/chin-width-incr': .4, 'head/head-square': .3, 'cheek/l-cheek-volume-decr': .0, 'cheek/r-cheek-volume-decr': .0, 'mouth/mouth-angles-up': .6})
def place(A, car, pelvis, lean):
    r = A.J['root____head']; A.root.parent = car['root']; A.root.rotation_euler = (-lean, 0, 0); A.root.location = Vector(pelvis) - Euler((-lean, 0, 0)).to_matrix() @ (r * A.root.scale.x)
def young(car, **kw):
    A = Actor(**{**YOUNG, **kw}); place(A, car, (0, -.53, .30), .46); A.sit(knee=.95, hip=1.25); A.rots('spine02', [((1, 0, 0), .10)]); A.rots('spine01', [((1, 0, 0), .10)]); A.look(0, .22)
    A.L = A.reach('L', 'hL', car['root'], (.7, -.45, -.3)); A.R = A.reach('R', 'hR', car['root'], (-.7, -.4, -.3))
    A.hold('L', A.L, (.192, -.842, .655), (-.10, -1, .35), (-1, .05, .1)); A.curl('L', [(.9, 1.2, .8)] * 4, (.2, .35, .3))
    A.hold('R', A.R, (-.20, -.70, .70), (.12, -.35, 1), (.25, 1, .30)); A.curl('R', [(-.08, -.02, .0), (-.10, -.04, .0), (-.08, -.02, .0), (-.02, .05, .0)], (.1, .55, .6)); return A
def older(car, **kw):
    w = car['wheel']; A = Actor(**{**OLDER, **kw}); A.root.scale = (.96,) * 3; place(A, car, (w.x, -.27, .565), .20); A.sit(knee=1.25, hip=1.35); A.rots('spine01', [((1, 0, 0), .10)]); A.look(0, .10)
    A.L = A.reach('L', 'hL', car['root'], (1.0, -.1, .2)); A.R = A.reach('R', 'hR', car['root'], (-.3, -.1, .2))
    A.hold('L', A.L, (w.x + .215, -.655, 1.08), (-.12, -1, .35), (-1, .05, .1)); A.hold('R', A.R, (w.x - .215, -.655, 1.08), (.12, -1, .35), (1, .05, .1)); [A.curl(q, [(.9, 1.2, .8)] * 4, (.2, .35, .3)) for q in 'LR']; return A

def shirt(A, who):
    """what dress.py has sewn: laid on the bones again"""
    d = np.load(f'{H}/dl/cloth_{who}.npz', allow_pickle=True); g = mesh('shirt', d['co'], [[i for i in f if i >= 0] for f in d['faces'].tolist()]); g.parent = A.root; names = list(d['names']); W = d['w']
    for j, n in enumerate(names):
        v = g.vertex_groups.new(name=n)
        for i in np.flatnonzero(W[:, j] > .001): v.add([int(i)], float(W[i, j]), 'REPLACE')
    g.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', d['tex'].astype('f').ravel()); m = g.modifiers.new('rig', 'ARMATURE'); m.object = A.rig; s = g.modifiers.new('so', 'SOLIDIFY'); s.thickness = .0022; s.offset = 1; z = g.modifiers.new('sub', 'SUBSURF'); z.levels = 0; z.render_levels = 1; g.data.materials.append(cloth(who)); return g
def cloth(who):
    m, n, o = material('cloth' + who); r = n('ShaderNodeAttribute', attribute_name='rest').outputs['Vector']; mp = n('ShaderNodeMapping', {'Vector': r, 'Scale': (9, 9, 9)}).outputs[0]
    def t(f, non=True): x = n('ShaderNodeTexImage', {'Vector': mp}, image=img(T + f, non)); x.projection = 'BOX'; x.projection_blend = .3; return x.outputs[0]
    tex = 'cotton_jersey' if who == 'y' else 'denim_fabric'; h = t(tex + '_disp.jpg'); X = n('ShaderNodeSeparateXYZ', {'Vector': r}); ax = n.math('ABSOLUTE', n.math('SUBTRACT', X.outputs[0], .010)); fr = n.math('LESS_THAN', X.outputs[1], .02); seam = n.math('MULTIPLY', fr, n.math('MAXIMUM', n.math('LESS_THAN', n.math('ABSOLUTE', n.math('SUBTRACT', ax, .016)), .0008), n.math('MULTIPLY', 0., ax)))
    base = (.80, .76, .68) if who == 'y' else (.33, .075, .035); c = n.mix(n.math('MULTIPLY', h, .35), base, tuple(x * .6 for x in base)); c = n.mix(n.math('MULTIPLY', seam, .5), c, tuple(x * .4 for x in base))
    if who == 'o':  # a fine stripe of the seventies
        s_ = n.math('GREATER_THAN', n.math('SINE', n.math('MULTIPLY', X.outputs[0], 420.)), .86); c = n.mix(n.math('MULTIPLY', s_, .8), c, (.72, .50, .24))
    b = n('ShaderNodeBump', {'Height': n.math('SUBTRACT', n.math('MULTIPLY', h, .4), seam), 'Strength': .5, 'Distance': .0012}); n.t.links.new(n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .85, 'Sheen Weight': .25, 'Normal': b.outputs[0], 'Subsurface Weight': .05, 'Subsurface Radius': (.01, .01, .01)}).outputs[0], o.inputs[0]); return m
def in_hand(A, S_, t, thing, along=.112, off=.029, side=.0, turn=0.):
    """lay the phone in the palm: the screen looks out of the palm"""
    f, n, _ = A.h[S_]; i = A.B[f'wrist.{S_}'].matrix_local.to_3x3().inverted(); f, n = i @ f, i @ n; x = f.cross(n); M = Matrix((x, f, n)).transposed() @ Euler((0, 0, turn)).to_matrix(); thing.parent = t; thing.rotation_mode = 'QUATERNION'; thing.rotation_quaternion = M.to_quaternion(); thing.location = f * along + n * off + x * side
def trousers(A, col=(.018, .022, .035)):
    J = A.J; hip = J['root____head'].z; an = J['foot.L____head'].z
    g = garment(A, lambda p, w: an + .02 < p[2] < hip + (.05 if A.kind == 'y' else .13) and abs(p[0]) < .34 and not any('arm' in k or 'wrist' in k or 'finger' in k or 'metac' in k for k in w), lambda p, w: .010 + .012 * max(0, min(1, (hip - .25 - p[2]) / .4)), 'trousers'); g.modifiers.new('s', 'SUBSURF').render_levels = 1; m = pbr('denim', 'denim_fabric', 14, (*[x * 6 for x in col],), nor=1.); g.data.materials.append(m)
    [shoe(A, q) for q in 'LR']; u = garment(A, lambda p, w: hip + .02 < p[2] < J['neck01____head'].z - .085 and abs(p[0]) < .17 and not any('arm' in k or 'wrist' in k or 'finger' in k or 'metac' in k for k in w), lambda p, w: .0045, 'tee'); u.modifiers.new('s', 'SUBSURF').render_levels = 1; u.data.materials.append(plain('tee', (.62, .60, .56), .9)); return g
def shoe(A, S_):
    """a leather trainer over the foot: the foot's hull, rounded, with a pale sole"""
    import bmesh
    b = A.body; me = b.data; co = np.empty(len(me.vertices) * 3); me.shape_keys.key_blocks['Basis'].data.foreach_get('co', co); co = co.reshape(-1, 3); an = A.J[f'foot.{S_}____head']; sg = 1 if an.x > 0 else -1; P = co[(co[:, 0] * sg > 0) & (co[:, 2] < an.z + .015) & (np.abs(co[:, 0] - an.x) < .12)]; lo = P[:, 2].min(); bm = bmesh.new(); [bm.verts.new(p) for p in P]; r = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)}), context='VERTS'); m = bpy.data.meshes.new('shoe'); bm.to_mesh(m); bm.free(); o = bpy.data.objects.new('shoe', m); bpy.context.scene.collection.objects.link(o); o.parent = A.root
    q = o.modifiers.new('r', 'REMESH'); q.mode = 'VOXEL'; q.voxel_size = .006; q = o.modifiers.new('sm', 'SMOOTH'); q.iterations = 6; q.factor = .6; q = o.modifiers.new('d', 'DISPLACE'); q.strength = .009; q.mid_level = 0.; dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update(); n = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = n
    c = np.empty(len(n.vertices) * 3); n.vertices.foreach_get('co', c); c = c.reshape(-1, 3); sole = c[:, 2] < lo + .016; n.materials.clear(); n.materials.append(plain('shoe', (.10, .11, .13) if A.kind == 'y' else (.06, .025, .012), .45, bump=.1, scale=500)); n.materials.append(plain('sole', (.75, .73, .68) if A.kind == 'y' else (.02, .015, .01), .6)); n.polygons.foreach_set('material_index', [int(all(sole[i] for i in p.vertices)) for p in n.polygons]); n.polygons.foreach_set('use_smooth', [True] * len(n.polygons)); g = o.vertex_groups.new(name=f'foot.{S_}'); g.add(list(range(len(c))), 1, 'REPLACE'); a = o.modifiers.new('rig', 'ARMATURE'); a.object = A.rig; return o
def watch(A, S_, col=(.75, .75, .76)):
    f, n, ac = A.h[S_]; b = A.B[f'wrist.{S_}']; m = plain('watch', col, .18, 1.); w = A.J[f'wrist.{S_}____head'] - f * .030; r = .0335
    o = lathe('watch', [(r, -.009), (r + .003, -.009), (r + .003, .009), (r, .009)], m, 48); fa = lathe('case', [(0, .0), (.019, .0), (.0195, .008), (.017, .010), (.0, .0095)], m, 48, o, (0, -r - .001, 0), (math.pi / 2, 0, 0)); di = lathe('face', [(0, .0101), (.0165, .0101)], plain('wface', (.01, .02, .05), .08, coat=1.), 48, o, (0, -r - .001, 0), (math.pi / 2, 0, 0))
    R = Matrix((f.cross(n), n, f)).transposed().to_4x4(); R.translation = w; o.scale = (1.0, .78, 1); o.parent = A.rig; o.parent_type = 'BONE'; o.parent_bone = b.name; o.matrix_parent_inverse = (A.rig.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted(); o.matrix_basis = R @ Matrix.Diagonal((1, .8, 1, 1)); return o
