"""dress.py y|o : sews a shirt on the body, lets the cloth fall while he sits down to the wheel (cloth simulation), and keeps it as a mesh in the rest pose."""
import sys; from cast import *; import bmesh
who = sys.argv[1]; fresh(); S = bpy.context.scene; car = modern(inside=True) if who == 'y' else classic(); A = (young if who == 'y' else older)(car, hair=.01); J = A.J; F1 = 24
# the pose grows from the rest pose
for b in A.P:
    q = b.rotation_quaternion.copy()
    if abs(q.w) < .99999: b.rotation_quaternion = (1, 0, 0, 0); b.keyframe_insert('rotation_quaternion', frame=1); b.rotation_quaternion = q; b.keyframe_insert('rotation_quaternion', frame=F1)
    for c in b.constraints: c.influence = 0; c.keyframe_insert('influence', frame=1); c.influence = 1; c.keyframe_insert('influence', frame=F1)
nk = J['neck01____head']; wr = J['wrist.L____head']; el = J['lowerarm01.L____head']; hip = J['root____head']; sleeve = .84 if who == 'y' else -.25
def along(p):  # 0 at the elbow, 1 at the wrist
    q = Vector((abs(p[0]), p[1], p[2])); d = wr - el; return (q - el).dot(d) / d.length_squared
def pick(p, w):
    if any(k.startswith(('finger', 'metac', 'wrist', 'head', 'neck02', 'neck03', 'jaw', 'upperleg02', 'lowerleg')) and v > .3 for k, v in w.items()): return False
    arm = sum(v for k, v in w.items() if 'arm' in k)
    if arm > .5 and along(p) > sleeve + .05: return False
    return p[2] > hip.z - .06 and p[2] < nk.z + .045
def out(p, w): arm = sum(v for k, v in w.items() if 'arm' in k); return .013 + .010 * min(1, max(0, (nk.z - .12 - p[2]) / .3)) * (arm < .3) + .006 * (arm > .5)
g = garment(A, pick, out, 'shirt'); bm = bmesh.new(); bm.from_mesh(g.data); bm.verts.layers.deform.verify()
# straight hems: planes through sleeve and waist; the open collar is a V
def cut(co, no, sel): f = [x for x in bm.faces if sel(x.calc_center_median())]; e = {q for x in f for q in x.edges}; v = {q for x in f for q in x.verts}; bmesh.ops.bisect_plane(bm, geom=list(v) + list(e) + f, plane_co=co, plane_no=no, clear_outer=True, dist=1e-5)
for s in (-1, 1): m = Vector((s, 1, 1)); d = wr - el; d = Vector((d.x * s, d.y, d.z)); e = Vector((el.x * s, el.y, el.z)); cut(e + d * sleeve, d, lambda c: c.x * s > .15 and along(c) > sleeve - .4)
cut(Vector((0, 0, hip.z - .045)), (0, 0, -1), lambda c: c.z < hip.z + .05 and abs(c.x) < .3)
bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True, smooth=.5)
V0 = Vector((.010, 0, nk.z - (.105 if who == 'y' else .135))); hw = .040 if who == 'y' else .052; dz = nk.z + .02 - V0.z
for s in (-1, 1): cut(V0, Vector((-s * dz, 0, hw)).normalized(), lambda c: (c.x - .010) * s > 0 and abs(c.x) < .11 and c.z > V0.z - .012 and c.y < nk.y - .0)
cut(Vector((0, nk.y, nk.z + .012)), Vector((0, .30, 1)).normalized(), lambda c: c.z > nk.z - .05 and abs(c.x) < .14)
bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .012], cuts=1, use_grid_fill=True, smooth=.3); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.0012)
lone = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=lone, context='VERTS'); bm.to_mesh(g.data); bm.free(); print('>> verts', len(g.data.vertices))
me = g.data; n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
pin = g.vertex_groups.new(name='PIN')
for i, p in enumerate(co):
    a = along(p); w = 0.
    if p[2] < hip.z + .0 and abs(p[0]) < .25: w = .9
    if p[2] > nk.z - .035 and abs(p[0]) < .13: w = max(w, .8)
    if p[1] > nk.y - .0 and abs(p[0]) < .2 and p[2] < nk.z - .1: w = max(w, .35)  # the back leans on the seat
    if a > sleeve - .10 and abs(p[0]) > .2: w = max(w, .5)
    if w: pin.add([i], w, 'REPLACE')
bd = A.body; bd.modifiers['s'].levels = 0; col = bd.modifiers.new('col', 'COLLISION'); bd.collision.thickness_outer = .004; bd.collision.cloth_friction = 12
cl = g.modifiers.new('cloth', 'CLOTH'); q = cl.settings; q.quality = 5; q.mass = .25; q.tension_stiffness = 18; q.compression_stiffness = 8; q.shear_stiffness = 6; q.bending_stiffness = .12 if who == 'y' else .06; q.vertex_group_mass = 'PIN'; q.pin_stiffness = 1.; q.shrink_min = -.07; q.air_damping = 2.; cl.collision_settings.distance_min = .004; cl.collision_settings.collision_quality = 2; cl.collision_settings.use_self_collision = False; cl.collision_settings.self_distance_min = .003; cl.point_cache.frame_end = F1 + 14
for o in S.objects:
    if o not in (g, A.body, A.rig): o.hide_viewport = True if o.type != 'EMPTY' else False
import time; t0 = time.time()
for f in range(1, F1 + 14): S.frame_set(f); f % 6 or print('>> f', f, time.time() - t0, flush=True)
print('>> sim', time.time() - t0); dg = bpy.context.evaluated_depsgraph_get(); ev = g.evaluated_get(dg); P = np.empty(n * 3); ev.data.vertices.foreach_get('co', P); P = P.reshape(-1, 3); r = A.rig.evaluated_get(dg)
gn = [v.name for v in g.vertex_groups]; use = [k for k in gn if k in A.P]; ix = {k: j for j, k in enumerate(use)}; W = np.zeros((n, len(use)))
for i, v in enumerate(me.vertices):
    for x in v.groups:
        if gn[x.group] in ix: W[i, ix[gn[x.group]]] = x.weight
W /= W.sum(1)[:, None] + 1e-9; B = np.array([np.array(r.pose.bones[k].matrix @ A.B[k].matrix_local.inverted()) for k in use]); M = np.einsum('ij,jkl->ikl', W, B); rest = np.array([np.linalg.solve(m, [*p, 1])[:3] for m, p in zip(M, P)]); faces = [list(p.vertices) for p in me.polygons]
print('>> moved', np.abs(rest - co).max(0), np.linalg.norm(rest - co, axis=1).mean())
# the collar: from the loop round the neck, up and folded over
ec = {}
for p in faces:
    for a, b in zip(p, p[1:] + p[:1]): k = (min(a, b), max(a, b)); ec[k] = ec.get(k, 0) + 1
bv = {i for k, c in ec.items() if c == 1 for i in k}; lp = [i for i in bv if co[i, 2] > V0.z - .004 and abs(co[i, 0]) < .13]; c0 = np.array([.0, nk.y + .012]); an = np.array([np.arctan2(rest[i, 0] - c0[0], -(rest[i, 1] - c0[1])) for i in lp]); od = np.argsort(an); lp = np.array(lp)[od]; an = an[od]; up = co[lp][:, 2] > nk.z - .062; 
ring = rest[lp]; K = 90; full = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]; s = full / full[-1]; t = np.linspace(.0, 1., K); R = np.stack([np.interp(t, s, ring[:, j]) for j in range(3)], 1)
for _ in range(4): R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
ctr = np.array([0, nk.y + .012, 0]); o_ = R - ctr; o_[:, 2] = 0; o_ /= np.linalg.norm(o_, axis=1)[:, None]; hi = np.clip((R[:, 2] - (V0.z + .035)) / (dz * .5), 0, 1) ** .7; pt = np.exp(-((np.minimum(t, 1 - t) - .20) / .07) ** 2)
st, fo = (.026, .040) if who == 'y' else (.026, .056); rows = [R - o_ * .001]; rows.append(R + o_ * .001 + np.array([0, 0, 1.]) * (st * hi)[:, None] * .6); rows.append(R + o_ * .004 + np.array([0, 0, 1.]) * (st * hi)[:, None]); rows.append(R + o_ * .010 + np.array([0, 0, 1.]) * (st * hi)[:, None]); dn = lambda f, x: R + o_ * (.013 + x * hi)[:, None] + np.array([0, 0, 1.]) * (st * hi - f * (fo + .030 * pt) * hi)[:, None] + np.stack([np.sign(R[:, 0]) * .018 * pt * f, 0 * t - .004 * f, 0 * t], 1); rows += [dn(.35, .008), dn(.7, .014), dn(1., .019)]
cc = np.concatenate(rows); nR = len(rows); cf = [[n + a * K + b, n + a * K + b + 1, n + (a + 1) * K + b + 1, n + (a + 1) * K + b] for a in range(nR - 1) for b in range(K - 1)]; near = np.array([np.argmin(((rest[lp] - p) ** 2).sum(1)) for p in R]); cw = W[lp][near]
for _ in range(6): cw[1:-1] = (cw[:-2] + cw[1:-1] + cw[2:]) / 3
np.savez_compressed(f'{H}/dl/cloth_{who}.npz', co=np.concatenate([rest, cc]), tex=np.concatenate([co, cc]), faces=np.array([f if len(f) == 4 else f + [-1] for f in faces + cf], int), w=np.concatenate([W] + [cw] * nR), names=np.array(use))
