"""Things of the film: materials, the two cars, phone, radio."""
import bpy, glob, math, os, numpy as np
from mathutils import Vector, Matrix, Euler
from man import N, material, img, mesh
H = os.path.dirname(os.path.abspath(__file__)); T = H + '/dl/tex/'
def coll(name, hide=False):
    c = bpy.data.collections.new(name)
    if not hide: bpy.context.scene.collection.children.link(c)
    return c
def move(o, c):
    for k in list(o.users_collection): k.objects.unlink(o)
    c.objects.link(o)
def empty(name, loc=(0, 0, 0), par=None):
    o = bpy.data.objects.new(name, None); o.location = loc; bpy.context.scene.collection.objects.link(o); o.parent = par; o.empty_display_size = .1; return o
def plain(name, col, rough=.5, metal=0., bump=0., scale=200, coat=0., spec=.5, emit=0., grain=0.):
    m, n, o = material(name); c = (*col, 1); kw = {'Base Color': c, 'Roughness': rough, 'Metallic': metal, 'Coat Weight': coat, 'Coat Roughness': .03, 'Specular IOR Level': spec}
    if bump or grain:
        t = n('ShaderNodeTexCoord').outputs['Object']; s = n('ShaderNodeTexNoise', {'Vector': t, 'Scale': scale, 'Detail': 4}).outputs[0]
        if bump: kw['Normal'] = n('ShaderNodeBump', {'Height': s, 'Strength': bump, 'Distance': .002}).outputs[0]
        if grain: kw['Base Color'] = n.mix(s, c, (*[x * (1 - grain) for x in col], 1))
    if emit: kw['Emission Color'] = c; kw['Emission Strength'] = emit
    n.t.links.new(n('ShaderNodeBsdfPrincipled', kw).outputs[0], o.inputs[0]); return m
def pbr(name, tex, scale=1., tint=None, rough=(0., 1.), nor=1., metal=0., coord='UV', coat=0., proj='FLAT', var=0.):
    """colour, roughness and normal map of a scanned surface"""
    m, n, o = material(name); tc = n('ShaderNodeTexCoord'); v = tc.outputs[coord] if coord != 'World' else n('ShaderNodeNewGeometry').outputs['Position']
    mp = n('ShaderNodeMapping', {'Vector': v, 'Scale': (scale,) * 3 if not isinstance(scale, tuple) else scale}).outputs[0]; 
    def t(k, non=True): x = n('ShaderNodeTexImage', {'Vector': mp}, image=img(T + f'{tex}_{k}.jpg', non)); x.projection = proj; x.projection_blend = .2; return x.outputs[0]
    c = t('diff', False)
    if tint: c = n.mix(1., c, tint, 'MULTIPLY')
    if var: c = n.mix(n.math('MULTIPLY', n('ShaderNodeTexNoise', {'Vector': v, 'Scale': .35, 'Detail': 4}).outputs[0], var), c, (.25, .22, .18), 'MULTIPLY')
    r = n.math('ADD', rough[0], n.math('MULTIPLY', t('rough'), rough[1])); nn = n('ShaderNodeNormalMap', {'Color': t('nor'), 'Strength': nor})
    n.t.links.new(n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Normal': nn.outputs[0], 'Metallic': metal, 'Coat Weight': coat, 'Coat Roughness': .06}).outputs[0], o.inputs[0]); return m
def paint(name, col, flake=.25, dark=.35):
    """car paint: a coloured metal ground with a procedural flake, under clear lacquer"""
    m, n, o = material(name); v = n('ShaderNodeTexCoord').outputs['Object']; f = n('ShaderNodeTexVoronoi', {'Vector': v, 'Scale': 1400}); w = n('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']
    c = n.mix(w, (*col, 1), (*[x * dark for x in col], 1)); no = n('ShaderNodeBump', {'Height': n.math('MULTIPLY', f.outputs['Color'], 1.), 'Strength': flake * .25, 'Distance': .0004}).outputs[0]
    n.t.links.new(n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Metallic': .55 if flake else 0., 'Roughness': .33, 'Normal': no, 'Coat Weight': 1., 'Coat Roughness': .012, 'Coat IOR': 1.55}).outputs[0], o.inputs[0]); return m
def glass(name, tint=(.75, .85, .85), amt=.14):
    """thin glass: mostly see-through, it reflects at the edge and costs little"""
    m, n, o = material(name); f = n('ShaderNodeFresnel', {'IOR': n.math('SUBTRACT', 1.45, n.math('MULTIPLY', n('ShaderNodeNewGeometry').outputs['Backfacing'], 1.45 - 1 / 1.45))}).outputs[0]; f = n.math('MULTIPLY', f, 1.2, clamp=True); t = n('ShaderNodeBsdfTransparent', {'Color': (*tint, 1)}); g = n('ShaderNodeBsdfAnisotropic', {'Roughness': .02}); lp = n('ShaderNodeLightPath').outputs['Is Shadow Ray']
    n.t.links.new(n('ShaderNodeMixShader', {0: n.math('MULTIPLY', f, n.math('SUBTRACT', 1., lp)), 1: t.outputs[0], 2: g.outputs[0]}).outputs[0], o.inputs[0]); return m
def screen(name, path, power=1.):
    """a lit picture; the picture can be a film (frames)"""
    m, n, o = material(name); i = img(path) if isinstance(path, str) else path; t = n('ShaderNodeTexImage', {}, image=i); t.extension = 'EXTEND'; e = n('ShaderNodeEmission', {'Color': t.outputs[0], 'Strength': power}); g = n('ShaderNodeBsdfAnisotropic', {'Roughness': .03}); f = n.math('MULTIPLY', n('ShaderNodeFresnel', {'IOR': 1.4}).outputs[0], .7)
    a = n('ShaderNodeMixShader', {0: f, 1: e.outputs[0], 2: g.outputs[0]}); n.t.links.new(a.outputs[0], o.inputs[0]); m['tex'] = t.name; m['emi'] = e.name; return m
def box(name, size, loc, mat, bevel=.0, par=None, seg=3):
    x, y, z = [s / 2 for s in size]; o = mesh(name, np.array([(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]), [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); o.location = loc; o.parent = par
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; o.modifiers.new('w', 'WEIGHTED_NORMAL')
    else: o.data.polygons.foreach_set('use_smooth', [False] * 6)
    o.data.materials.append(mat); return o
def lathe(name, prof, mat, n=64, par=None, loc=(0, 0, 0), rot=(0, 0, 0)):  # prof: (radius, height)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); P = np.array(prof, float); k = len(P); co = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), 0 * a + h], 1) for r, h in P]); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]
    o = mesh(name, co, F); o.location = loc; o.rotation_euler = rot; o.parent = par; o.data.materials.append(mat); o.modifiers.new('e', 'EDGE_SPLIT').split_angle = .6; return o
def swap(o, new):
    for i in range(len(o.data.materials)): o.data.materials[i] = new
def dash():  # the car's own instruments show that it is moving
    for m in bpy.data.materials:
        if m.name.startswith('Dashboard'):
            for q in m.node_tree.nodes:
                if q.type == 'TEX_IMAGE' and tuple(q.image.size) == (1024, 256): q.image = img(H + '/tx/dash.png')
def modern(col=(.50, .002, .004), inside=False, name='modern'):
    """Khronos' sample "Car Concept" (CC BY 4.0, after Unity Fan's CC0 model), without their marks"""
    b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=H + '/dl/car/CarConcept.glb'); O = [o for o in bpy.data.objects if o not in b]; c = coll(name); [move(o, c) for o in O]; dash(); g = {o.name.split('.')[0]: o for o in O}; root = empty(name); move(root, c); g['BodyUnderside'].parent = root; W = []
    M = {m.name.split('.')[0]: m for o in O if o.type == 'MESH' for m in o.data.materials if m}
    p1, p2, gl, tyre = paint(name + '1', col), plain(name + '2', (.012, .012, .014), .28, .3, coat=1.), glass(name + 'g', (.55, .62, .62) if not inside else (.9, .95, .95)), plain('tyre', (.018, .018, .019), .72, bump=.25, scale=300)
    for o in O:
        if o.type != 'MESH': continue
        for i, m in enumerate(o.data.materials):
            k = m.name.split('.')[0]; r = {'Paint 1 Carmine': p1, 'Paint 2 Carmine': p2, 'Glass': gl, 'Tireside': tyre, 'Tiretread': tyre}.get(k)
            if r: o.data.materials[i] = r
    for k, e in (('Headlight', 9.), ('Brakelight', 4.)):
        if k in M:
            for nd in M[k].node_tree.nodes:
                if nd.type == 'BSDF_PRINCIPLED': nd.inputs['Emission Strength'].default_value = e
    g['InteriorSteeringEmblem'].hide_render = True; swap(g['License Plate'], plain('plate', (.75, .75, .72), .4))
    for k in ('WheelFrontL', 'WheelFrontR', 'WheelRearL', 'WheelRearR'): e = g[k]; e.rotation_mode = 'XYZ'; e.rotation_euler = (0, 0, 0); W.append(e)
    for k in ('WheelFrontLBrakePad', 'WheelFrontRBrakePad', 'WheelRearLBrakePad', 'WheelRearRBrakePad'): g[k].hide_render = True  # it must not turn with the wheel
    if inside:
        for k in ('BodyRoofPanel', 'BodyWindshieldWipers'): g[k].hide_render = True
    return dict(root=root, wheels=W, r=.384, parts=g, coll=c, steer=g['InteriorSteeringCylinder'])
def classic(col=(.03, .30, .30), col2=(.80, .74, .60), name='classic', coupe=True):
    """Adobe Stock 201384101 "Mini pickup truck" (free licence): a small Japanese car of the sixties, repainted"""
    b = set(bpy.data.objects); bpy.ops.wm.obj_import(filepath=glob.glob(H + '/dl/stock/201384101/*.obj')[0]); o = [x for x in bpy.data.objects if x not in b][0]; c = coll(name); move(o, c); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    s = .0074; me = o.data; v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); mw = np.array(o.matrix_world); v = (v @ mw[:3, :3].T + mw[:3, 3]) * s; o.matrix_world = Matrix(); me.vertices.foreach_set('co', v.ravel()); me.update()
    if coupe:  # a two-door car of the time: the load bed becomes a shorter boot under a lid
        z_ = v / s; y = z_[:, 1]; z_[:, 1] = np.interp(y, [-999, 25, 112, 216, 320, 999], [-999, 25, 68, 172, 252, 931]); v = z_ * s; me.vertices.foreach_set('co', v.ravel()); me.update()
    # wheels: everything of the tyre material round the four axles; the spare too
    k = {m.name.split('257_')[1].split('.')[0]: i for i, m in enumerate(me.materials)}; mi = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', mi); fc = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('center', fc); fc = fc.reshape(-1, 3) / s
    D = H + '/dl/stock/201384101/mini_pickup_truck_257/mini_pickup_truck_257_'; ax = [(1, -216.5), (-1, -216.5), (1, 163.5 - 44 * coupe), (-1, 163.5 - 44 * coupe)]; inn = lambda i, *q: (mi == k[i]) & np.all([(fc[:, a] > lo) & (fc[:, a] < hi) for a, lo, hi in q], 0)
    ch = plain('chrome', (.80, .80, .80), .06, 1.); dk = plain('under', (.02, .02, .02), .7); p1, p2 = paint(name + 'a', col, 0., .5), paint(name + 'b', col2, 0., .7); gl = glass(name + 'g', (.88, .95, .93))
    def tex(nm, base, rough=None, metal=None, nor=None, r=.4, tint=None):
        m, n, ou = material(name + nm); t = lambda f, non=True: n('ShaderNodeTexImage', {}, image=img(D + f + '.png', non)).outputs[0]; c_ = t(base + '_baseColor', False); c_ = n.mix(1., c_, tint, 'MULTIPLY') if tint else c_; kw = {'Base Color': c_, 'Roughness': t(rough) if rough else r}
        if metal: kw['Metallic'] = t(metal)
        if nor: kw['Normal'] = n('ShaderNodeNormalMap', {'Color': t(nor)}).outputs[0]
        n.t.links.new(n('ShaderNodeBsdfPrincipled', kw).outputs[0], ou.inputs[0]); return m
    me.materials[k['bumper_Mat']] = tex('bump', 'bumper', 'bumper_roughness', 'bumper_metallic'); me.materials[k['car_body_Mat']] = p1; me.materials[k['carriage_Mat']] = p1; me.materials[k['car_door_Mat']] = p1; me.materials[k['glass_Mat']] = gl; me.materials[k['chassis_Mat']] = dk
    me.materials[k['interior_Mat']] = tex('in', 'interior', 'interior_roughness', 'interior_metallic', 'interior_Normal'); me.materials[k['tire_Mat']] = tex('tyre', 'tire', 'tire_roughness', 'tire_metallic'); me.materials[k['headlights_Mat']] = tex('head', 'headlights', r=.05, nor='headlights_Normal')
    me.materials.append(p2); two = len(me.materials) - 1; body = np.isin(mi, [k['car_body_Mat'], k['car_door_Mat']]); mi[body & (fc[:, 2] > 143) & (fc[:, 1] > -150) & (fc[:, 1] < 20)] = two
    wh = mi == k['tire_Mat']; part = np.zeros(len(mi), int)
    for i, (sx, y) in enumerate(ax): part[wh & (np.sign(fc[:, 0]) == sx) & (np.hypot(fc[:, 1] - y, fc[:, 2] - 45.5) < 50)] = i + 1
    me.polygons.foreach_set('material_index', mi); root = empty(name); move(root, c); W = []
    import bmesh
    out = {}
    mi[inn('car_door_Mat', (2, 30, 68), (0, -30, 30)) & (np.abs(fc[:, 1]) > 230)] = k['chassis_Mat']; me.polygons.foreach_set('material_index', mi)
    if coupe: part[inn('car_door_Mat', (1, 18, 400), (2, 128.5, 999)) | inn('car_door_Mat', (0, 5, 70), (1, 25, 80), (2, 30, 60)) | inn('carriage_Mat', (0, -108, 108), (1, 24, 246), (2, 128, 999)) | (wh & (np.abs(fc[:, 0]) < 60))] = 9
    for i in range(5):
        q = o.copy(); q.data = me.copy(); c.objects.link(q); bm = bmesh.new(); bm.from_mesh(q.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if part[f.index] != i], context='FACES')
        if i: ct = Vector((ax[i - 1][0] * 98, ax[i - 1][1], 45.5)) * s; bmesh.ops.translate(bm, verts=bm.verts, vec=-ct); e = empty(f'{name}w{i}', ct, root); move(e, c); q.parent = e; W.append(e)
        else: q.parent = root
        bm.to_mesh(q.data); bm.free(); out[i] = q
    if coupe:
        u, w = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 41)); X = u * 111.; Y = 13 + w * 240; Zt = 137.4 + 9 * (1 - np.abs(u) ** 2.6) * (1 - w ** 5 * .75) - 1.5 * w ** 4 * 2; Zt -= 14 * (np.abs(u) > .995) + 13 * (w > .995); X = np.where(np.abs(u) > .995, np.sign(u) * 111.5, X)
        d = mesh(name + 'lid', np.stack([X, Y, Zt], -1).reshape(-1, 3) * s, [(a * 41 + b, a * 41 + b + 1, a * 41 + b + 42, a * 41 + b + 41) for a in range(40) for b in range(40)]); d.data.materials.append(p1); d.parent = root; move(d, c)
        for a in (-1, 1): q = box(name + 'trim', (1.2 * s, 236 * s, 1.6 * s), (a * 111.6 * s, 134 * s, 136. * s), ch, .003, root); move(q, c)
    for y_ in (-315.5, 243.5): q = box(name + 'plate', (46 * s, .8 * s, 15 * s), (0, y_ * s, 49 * s), plain('plate2', (.8, .78, .7), .4), .002, root); move(q, c)
    bpy.data.objects.remove(o); return dict(root=root, wheels=W, r=45.5 * s, coll=c, parts=out, wheel=Vector((48.5, -112, 150)) * s, s=s)
def drive(car, keys, steer=None):
    """keys: (frame, y). The wheels turn as far as the car goes."""
    r = car['root']
    for f, y in keys: r.location.y = y; r.keyframe_insert('location', index=1, frame=f)
    for w in car['wheels']:
        for f, y in keys: w.rotation_euler.x = -y / car['r'] * -1; w.keyframe_insert('rotation_euler', index=0, frame=f)
def lin(o):  # even speed between keys
    for a in [o.animation_data.action] if o.animation_data and o.animation_data.action else []:
        for fc in fcurves(a):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
def fcurves(a):
    return a.fcurves if hasattr(a, 'fcurves') else [f for l in a.layers for s in l.strips for b in s.channelbags for f in b.fcurves]
def sky(path, rot=0., power=1., tint=None, back=None):
    S = bpy.context.scene; w = bpy.data.worlds.new('sky'); S.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); n = N(t); m = n('ShaderNodeMapping', {'Vector': n('ShaderNodeTexCoord').outputs['Generated'], 'Rotation': (0, 0, rot)}); e = n('ShaderNodeTexEnvironment', {'Vector': m.outputs[0]}, image=img(f'{H}/dl/hdri/{path}.hdr')).outputs[0]
    if tint: e = n.mix(1., e, tint, 'MULTIPLY')
    b = n('ShaderNodeBackground', {'Color': e, 'Strength': power}); o = n('ShaderNodeOutputWorld'); n.t.links.new(b.outputs[0], o.inputs[0]); return w
def area(loc, at, size, energy, col=(1, 1, 1), par=None, name='area', shape='SQUARE'):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size; l.color = col; o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o); o.parent = par; return o
def camera(lens=35, name='cam'):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera = c; c.data.lens = lens; c.data.sensor_width = 36; c.data.sensor_fit = 'HORIZONTAL'; c.data.clip_start = .02; c.data.clip_end = 3000; c.rotation_mode = 'QUATERNION'; return c
def aim(c, p, t, roll=0., frame=None):
    q = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y') @ Euler((0, 0, roll)).to_quaternion(); q.make_compatible(c.rotation_quaternion); c.location = p; c.rotation_quaternion = q
    if frame is not None: c.keyframe_insert('location', frame=frame); c.keyframe_insert('rotation_quaternion', frame=frame)
def setup(w=1080, h=1920, spp=32, pct=100):
    S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = spp; S.cycles.use_denoising = True; S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = .03; S.render.resolution_x = w; S.render.resolution_y = h; S.render.resolution_percentage = pct; S.render.fps = 24
    S.cycles.max_bounces = 6; S.cycles.diffuse_bounces = 3; S.cycles.glossy_bounces = 3; S.cycles.transmission_bounces = 4; S.cycles.transparent_max_bounces = 12; S.cycles.volume_bounces = 0; S.cycles.volume_biased = True; S.cycles.volume_step_rate = 3; S.cycles.volume_max_steps = 64; S.cycles.sample_clamp_indirect = 6; S.cycles.caustics_reflective = S.cycles.caustics_refractive = False; S.cycles.blur_glossy = .5
    S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.render.use_persistent_data = True; S.render.image_settings.file_format = 'PNG'; return S
def fresh(): bpy.ops.wm.read_factory_settings(use_empty=True)
def phone(name, tex, power=1.6, case=(.02, .02, .025)):
    """a phone, 77 x 160 mm; the screen looks along +z"""
    import bmesh
    e = empty(name); w, h, t, r = .0755, .160, .0082, .0125
    def plate(nm, w, h, r, z, mat, uv=False):
        a = [(sx * (w / 2 - r) + r * math.cos(q), sy * (h / 2 - r) + r * math.sin(q)) for sx, sy, q0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for q in np.radians(np.linspace(q0, q0 + 90, 9))]; o = mesh(nm, np.array([(x, y, z) for x, y in a]), [tuple(range(len(a)))]); o.parent = e; o.data.materials.append(mat)
        l = o.data.uv_layers.new(name='UV'); l.data.foreach_set('uv', np.array([(x / w + .5, y / h + .5) for x, y in a], 'f').ravel()); return o
    b = plate(name + 'b', w, h, r, -t / 2, plain(name + 'case', case, .3, coat=.6)); m = b.modifiers.new('s', 'SOLIDIFY'); m.thickness = t; m.offset = 1; v = b.modifiers.new('v', 'BEVEL'); v.width = .0022; v.segments = 3
    plate(name + 'g', w - .0014, h - .0014, r - .001, t / 2 + .00012, plain(name + 'black', (.004, .004, .004), .05)); s = plate(name + 's', w - .005, h - .005, r - .0028, t / 2 + .00025, screen(name + 'scr', tex, power))
    for i, (x, y) in enumerate(((-.02, .058), (-.02, .036), (-.004, .047))): lathe(name + f'c{i}', [(.0, .0), (.0072, 0), (.0072, .0016), (.0055, .0018), (.0, .0014)], plain('lens', (.01, .01, .015), .05), 24, e, (x, y, -t / 2), (math.pi, 0, 0))
    e['screen'] = s.data.materials[0].name; return e
def radio(name='radio', w=.40, power=2.2, on=True):
    """the wooden radio of the app: walnut, a lit glass dial with a red needle, two brass knobs, a cloth grille. Looks along -y, stands on z=0"""
    e = empty(name); h, d = w * .56, w * .36; wood = pbr('walnut', 'natural_walnut_veneer', (3.2, 3.2, 3.2), (.62, .40, .27), (.05, .55), .6, coord='Object', coat=.7, proj='BOX'); brass = plain('brass', (.83, .56, .22), .20, 1., bump=.02, scale=900)
    P = lambda n, s, l, m, b: box(name + n, [q * w for q in s], [q * w for q in l], m, b * w, e, 5)
    P('body', (1, .36, .56), (0, 0, .30), wood, .045); P('rim', (.93, .03, .49), (0, -.178, .30), brass, .02); P('face', (.905, .034, .465), (0, -.180, .30), pbr('dark', 'natural_walnut_veneer', (3, 3, 3), (.30, .17, .10), (.05, .6), .6, coord='Object', coat=.5, proj='BOX'), .02)
    m, n, o = material('grille'); v = n('ShaderNodeTexCoord').outputs['Object']; X = n('ShaderNodeSeparateXYZ', {'Vector': v}); a = n.math('SINE', n.math('MULTIPLY', X.outputs[0], 2100.)); b = n.math('SINE', n.math('MULTIPLY', X.outputs[2], 2100.)); q = n.math('MULTIPLY', n.math('ADD', a, b), .5); n.t.links.new(n('ShaderNodeBsdfPrincipled', {'Base Color': n.mix(n.math('ADD', n.math('MULTIPLY', q, .5), .5), (.20, .11, .045), (.58, .40, .20)), 'Roughness': .8, 'Normal': n('ShaderNodeBump', {'Height': q, 'Strength': .6, 'Distance': .0008}).outputs[0]}).outputs[0], o.inputs[0])
    P('cloth', (.80, .02, .165), (0, -.196, .425), m, .012)
    for i in range(7): P(f'slat{i}', (.012, .02, .165), (-.36 + i * .12, -.204, .425), brass, .004)
    P('bez', (.60, .02, .205), (0, -.196, .205), brass, .016); D = w * .57; H_ = D * 620 / 1800; g = mesh(name + 'dial', np.array([(-D / 2, 0, -H_ / 2), (D / 2, 0, -H_ / 2), (D / 2, 0, H_ / 2), (-D / 2, 0, H_ / 2)]), [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], [[0, 1, 2, 3]]); g.location = (0, -.2075 * w, .205 * w); g.parent = e; sm = screen(name + 'dialm', H + '/tx/dial.png', power); g.data.materials.append(sm)
    nd = box(name + 'needle', (.006 * w, .003 * w, H_ * .96), (0, -.211 * w, .205 * w), plain('needle', (.9, .05, .02), .4, emit=1.2), .001 * w, e); K = []
    for s in (-1, 1):
        k = lathe(name + 'knob', [(.0, .060), (.050, .060), (.062, .054), (.066, .044), (.066, .006), (.078, .004), (.078, 0)], brass, 72, e, (s * .378 * w, -.196 * w, .205 * w), (math.pi / 2, 0, 0)); k.scale = (w,) * 3; k.rotation_mode = 'XYZ'; mk = box(name + 'mark', (.008, .040, .006), (0, .036, .061), plain('mark', (.05, .02, .01), .5), .001, k); K.append(k)
    for s in (-1, 1): P(f'foot{s}', (.10, .26, .04), (s * .36, 0, .012), plain('foot', (.02, .012, .008), .5), .01)
    return dict(root=e, needle=nd, knobs=K, dial=sm, w=w, span=D * .44)
