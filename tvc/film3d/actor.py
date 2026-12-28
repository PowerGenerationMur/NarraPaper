"""A man that can sit, hold and look: poses by bones and inverse kinematics."""
from kit import *
import man
from mathutils import Quaternion
class Actor:
    def __init__(s, **kw):
        s.d = d = man.build(**kw); s.rig = d['rig']; s.body = d['body']; s.J = {k: Vector(v) for k, v in d['J'].items()}; s.P = s.rig.pose.bones; s.B = s.rig.data.bones; s.E = Vector(d['E'])
        for b in s.P: b.rotation_mode = 'QUATERNION'
        sd = s.body.modifiers.new('s', 'SUBSURF'); sd.levels = 1; sd.render_levels = 2
        s.root = empty('man'); s.rig.parent = s.root; s.body.parent = s.root; d['eyes'].parent = s.root; d['lashes'].parent = s.root; s.h = {}
        for S_ in 'LR':
            w, a, b = [np.array(s.J[k]) for k in (f'wrist.{S_}____head', f'finger2-1.{S_}____head', f'finger5-1.{S_}____head')]; f = Vector((a + b) / 2 - w).normalized(); ac = Vector(a - b).normalized(); n = f.cross(ac).normalized()
            if S_ == 'R': n = -n  # n: out of the palm
            s.h[S_] = (f, n, ac)
    def rot(s, bone, axis, ang, frame=None, add=False):
        """turn a bone about an axis of the man's rest space (x: his left, -y: forward, z: up)"""
        p = s.P[bone]; ax = s.B[bone].matrix_local.to_3x3().inverted() @ Vector(axis); q = Quaternion(ax, ang); p.rotation_quaternion = p.rotation_quaternion @ q if add else q
        if frame is not None: p.keyframe_insert('rotation_quaternion', frame=frame)
    def rots(s, bone, l, frame=None):
        p = s.P[bone]; p.rotation_quaternion = (1, 0, 0, 0); [s.rot(bone, a, g, add=True) for a, g in l]
        if frame is not None: p.keyframe_insert('rotation_quaternion', frame=frame)
    def sit(s, lean=.35, knee=1.25, hip=1.45):
        """a seat: thighs forward, shins down, the back leaning; the pelvis stays at the origin of the bones"""
        for S_ in 'LR': s.rot(f'upperleg01.{S_}', (1, 0, 0), -hip); s.rot(f'lowerleg01.{S_}', (1, 0, 0), knee)
    def reach(s, S_, name, par=None, pole=None):
        """an empty that the wrist follows: place it with hold()"""
        t = empty(name, par=par); c = s.P[f'lowerarm02.{S_}'].constraints.new('IK'); c.target = t; c.chain_count = 4
        if pole: p = empty(name + 'pole', pole, par); c.pole_target = p; c.pole_angle = math.pi * (S_ == 'L')
        for b in ('upperarm02', 'lowerarm02'):
            for a in 'xyz': setattr(s.P[f'{b}.{S_}'], f'lock_ik_{a}', True)
        r = s.P[f'wrist.{S_}'].constraints.new('COPY_ROTATION'); r.target = t; t.rotation_mode = 'QUATERNION'; return t
    def hold(s, S_, t, pos, fingers, palm, frame=None):
        """wrist at pos, fingers and palm pointing so (in the space of the target's parent; the man himself must not be turned against it)"""
        f, n, _ = s.h[S_]; a = Matrix((f, n, f.cross(n))).transposed(); F = Vector(fingers).normalized(); Q = Vector(palm); Q = (Q - F * Q.dot(F)).normalized(); b = Matrix((F, Q, F.cross(Q))).transposed(); R = b @ a.inverted(); q = (R @ s.B[f'wrist.{S_}'].matrix_local.to_3x3()).to_quaternion()
        q.make_compatible(t.rotation_quaternion); t.location = pos; t.rotation_quaternion = q
        if frame is not None: t.keyframe_insert('location', frame=frame); t.keyframe_insert('rotation_quaternion', frame=frame)
    def curl(s, S_, amt, thumb=(.3, .3, .2), spread=0., frame=None):
        f, n, ac = s.h[S_]; g = 1 if S_ == 'L' else -1
        amt = amt if isinstance(amt, (list, tuple)) else [amt] * 4
        for i, a in enumerate(amt):
            a = a if isinstance(a, (list, tuple)) else (a, a * 1.1, a * .7)
            for j in range(3):
                h, t = s.J[f'finger{i+2}-{j+1}.{S_}____head'], s.J[f'finger{i+2}-{j+1}.{S_}____tail']; d = (t - h).normalized(); s.rot(f'finger{i+2}-{j+1}.{S_}', d.cross(n), a[j], frame)
        for j in range(3): h, t = s.J[f'finger1-{j+1}.{S_}____head'], s.J[f'finger1-{j+1}.{S_}____tail']; d = (t - h).normalized(); s.rot(f'finger1-{j+1}.{S_}', d.cross((n - ac * .6).normalized()), thumb[j], frame)
    def look(s, yaw=0., pitch=0., roll=0., frame=None):
        """the head, shared by the neck; yaw to his left, pitch down"""
        for b, k in (('neck01', .2), ('neck02', .25), ('head', .55)): s.rots(b, [((0, 0, 1), yaw * k), ((1, 0, 0), pitch * k), ((0, 1, 0), roll * k)], frame)
    def eyes(s, yaw=0., pitch=0., frame=None):
        for S_ in 'LR': s.rots(f'eye.{S_}', [((0, 0, 1), yaw), ((1, 0, 0), pitch)], frame)
    def face(s, frame=None, **kw):
        for k, v in kw.items():
            q = s.body.data.shape_keys.key_blocks[k]; q.value = v
            if frame is not None: q.keyframe_insert('value', frame=frame)
def garment(A, pick, out, name, cuts=1):
    """cloth cut from the body's own surface, pushed out: same bones, so that it follows him"""
    b = A.body; me = b.data; co = np.empty(len(me.vertices) * 3); (me.shape_keys.key_blocks['Basis'].data if me.shape_keys else me.vertices).foreach_get('co', co); co = co.reshape(-1, 3); gn = {g.index: g.name for g in b.vertex_groups}; W = [{gn[g.group]: g.weight for g in v.groups} for v in me.vertices]; keep = np.array([pick(co[i], W[i]) for i in range(len(co))]); F = [p.vertices[:] for p in me.polygons if all(keep[i] for i in p.vertices)]; used = sorted({i for f in F for i in f}); mp = {i: k for k, i in enumerate(used)}
    no = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', no); no = no.reshape(-1, 3); o_ = np.array([out(co[i], W[i]) for i in used])[:, None]; uv = me.uv_layers[0].data; U = [[tuple(uv[l].uv) for l in p.loop_indices] for p in me.polygons if all(keep[i] for i in p.vertices)]
    g = mesh(name, co[used] + no[used] * o_, [[mp[i] for i in f] for f in F]); l = g.data.uv_layers.new(name='UV'); l.data.foreach_set('uv', np.array([q for u in U for q in u], 'f').ravel()); g.parent = A.root
    for k, i in enumerate(used):
        for n, w in W[i].items(): (g.vertex_groups.get(n) or g.vertex_groups.new(name=n)).add([k], w, 'REPLACE')
    m = g.modifiers.new('rig', 'ARMATURE'); m.object = A.rig; return g
