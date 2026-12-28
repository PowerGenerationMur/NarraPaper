"""Still pictures for the advert, one for every light, so that the lights can flash in the edit. scenes.py SCENE wide|tall SAMPLES SCALE%"""
import sys, math, json, random
import bpy, mathutils
from bpy_extras.object_utils import world_to_camera_view as w2c
scene, shape, samples, pct = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
bpy.ops.wm.read_factory_settings(use_empty=True); import addon_utils; addon_utils.enable('cycles', default_set=True)
S = bpy.context.scene; S.render.engine = 'CYCLES'; C = S.cycles; C.samples = samples; C.use_denoising = True; C.device = 'CPU'; C.max_bounces = 8; C.transparent_max_bounces = 8
S.render.resolution_x, S.render.resolution_y = (1920, 1080) if shape == 'wide' else (1080, 1920); S.render.resolution_percentage = pct
S.view_settings.view_transform = 'Raw' if 'Raw' in [i.identifier for i in S.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_depth = '32'; S.render.image_settings.color_mode = 'RGBA'
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[1].default_value = 0
rnd = random.Random(4)
def mat(name, color=(.8, .8, .8), rough=.5, metal=0, trans=0, ior=1.45, coat=0, build=None, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; i = p.inputs
    i['Base Color'].default_value = (*color, 1); i['Roughness'].default_value = rough; i['Metallic'].default_value = metal; i['Transmission Weight'].default_value = trans; i['IOR'].default_value = ior; i['Coat Weight'].default_value = coat
    if build: build(nt, p)
    return m
def obj(mesh_op, m, **k):
    mesh_op(**k); o = bpy.context.object; o.data.materials.append(m); return o
def box(m, size, loc, rot=(0, 0, 0), bevel=.1, seg=6, parent=None):
    o = obj(bpy.ops.mesh.primitive_cube_add, m, size=1); o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.location = loc; o.rotation_euler = rot
    b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    for f in o.data.polygons: f.use_smooth = True
    o.modifiers.new('n', 'WEIGHTED_NORMAL'); o.parent = parent; return o
def slab(m, w, h, t, r, loc, parent, bev=0):  # A plate with round corners.
    import bmesh; bm = bmesh.new(); vs = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(17): a = math.radians(a0 + 90 * k / 16); vs.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), 0)))
    f = bm.faces.new(vs); e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, t), verts=[v for v in e['geom'] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('s', me); S.collection.objects.link(o); me.materials.append(m); o.location = loc; o.parent = parent
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 5; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(40)
    return o
def lathe(m, prof, loc, seg=96):
    import bmesh; bm = bmesh.new(); vs = [bm.verts.new((x, 0, z)) for x, z in prof]; es = [bm.edges.new((a, b)) for a, b in zip(vs, vs[1:])]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=seg, use_merge=True); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('l'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('l', me); S.collection.objects.link(o); me.materials.append(m); o.location = loc
    for f in me.polygons: f.use_smooth = True
    return o
def smooth(pts, n=10):  # A Catmull-Rom curve through the points.
    out = []; p = [pts[0], *pts, pts[-1]]
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(n): t = k / n; out.append(tuple(.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in (0, 1)))
    return out + [pts[-1]]
LIGHTS = {}
def light(name, loc, at, size, power, color):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = power; d.color = color; d.shape = 'DISK'; d.size = size; o = bpy.data.objects.new(name, d); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (mathutils.Vector(at) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); LIGHTS.setdefault(name, []).append(o); o.visible_glossy = (name not in ('screen', 'warm') or scene == 'radio') and not (scene == 'dash' and name == 'sky')
def camera(loc, at, lens, focus, f):
    d = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', d); S.collection.objects.link(o); S.camera = o; o.location = loc; o.rotation_euler = (mathutils.Vector(at) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); d.lens = lens; d.sensor_fit = 'VERTICAL'; d.sensor_height = 24; d.dof.use_dof = True; d.dof.focus_distance = (mathutils.Vector(focus) - mathutils.Vector(loc)).length; d.dof.aperture_fstop = f; d.dof.aperture_blades = 0; return o
def noise(nt, scale, detail=8, rough=.6, coord='Object'):
    t = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; nt.links.new(t.outputs[coord], n.inputs['Vector']); return n
def ramp(nt, a, stops):
    r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for x, (p, c) in zip(e, stops): x.position = p; x.color = (*c, 1) if len(c) == 3 else c
    nt.links.new(a, r.inputs[0]); return r.outputs[0]
def bump(nt, p, h, strength, dist):
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = dist; nt.links.new(h, b.inputs['Height']); nt.links.new(b.outputs[0], p.inputs['Normal'])
# The phone: its middle is at 0, its screen looks up (+z). In centimetres.
root = bpy.data.objects.new('phone', None); S.collection.objects.link(root); SW, SH = 6.9, 13.8
steel = mat('steel', (.09, .085, .08), .28, 1); black = mat('screen', (.002, .002, .002), .06, 0, coat=1)
if scene != 'radio': slab(steel, 7.4, 14.3, .8, 1.05, (0, 0, -.8), root, .16); slab(black, 7.12, 14.02, .02, .92, (0, 0, -.004), root)
for y, h in ((3.2, 1.6), (.9, 1.0)) if scene != 'radio' else (): box(steel, (.12, h, .3), (3.72, y, -.4), bevel=.05, parent=root)
D = 100
if scene == 'road':
    def asphalt(nt, p):
        a, b, c = noise(nt, .8, 4), noise(nt, 3.2, 12, .82), noise(nt, .09, 3); nt.links.new(ramp(nt, b.outputs[0], [(.38, (.004, .004, .0045)), (.55, (.035, .034, .033)), (.68, (.16, .155, .15))]), p.inputs['Base Color'])
        nt.links.new(ramp(nt, c.outputs[0], [(.40, (.7,) * 3), (.58, (.92,) * 3)]), p.inputs['Roughness']); h = nt.nodes.new('ShaderNodeMath'); h.operation = 'MULTIPLY'; nt.links.new(b.outputs[0], h.inputs[0]); nt.links.new(ramp(nt, c.outputs[0], [(.3, (.6,) * 3), (.6, (1,) * 3)]), h.inputs[1]); bump(nt, p, h.outputs[0], .9, .6)
    obj(bpy.ops.mesh.primitive_plane_add, mat('asphalt', build=asphalt), size=900); root.location = (0, 0, .95); root.rotation_euler = (math.radians(3), math.radians(-2), math.radians(-24))
    glass = mat('glass', (.86, .97, .93), .02, 0, 1, 1.5)
    for k in range(230):
        r = 5 + abs(rnd.gauss(0, 17)); a = rnd.uniform(0, 6.28); x, y = r * math.cos(a), r * math.sin(a) * 1.2; s = rnd.uniform(.25, .95) * (1.25 if rnd.random() < .1 else .8)
        o = box(glass, (s, s * rnd.uniform(.6, 1), s * rnd.uniform(.4, .7)), (x, y, s * .3), (rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), rnd.uniform(0, 3)), .05, 2)
    light('sun', (-150, 190, 120), (0, 0, 0), 9, 2.6e6, (1, .80, .56)); light('sky', (30, -40, 260), (0, 0, 0), 330, 1.5e6, (.55, .74, 1)); light('blue', (-70, 90, 40), (0, 0, 0), 24, 4.2e5, (.05, .22, 1)); light('red', (95, 80, 34), (0, 0, 0), 22, 3.4e5, (1, .035, .02)); light('screen', (0, 0, 16), (0, 0, 0), 12, 2.2e3, (.75, .85, 1))
    camera(*(((14, -33, 19), (1.0, 1.2, .5), 50, (0, -1, 1), 2.6) if shape == 'wide' else ((11, -37, 28), (-.9, .9, .5), 42, (0, -1, 1), 2.8)))
if scene == 'floor':  # The mat of a car: the phone has only slipped from his hand.
    def carpet(nt, p):
        a, b = noise(nt, 14, 6, .8), noise(nt, .35, 3); nt.links.new(ramp(nt, a.outputs[0], [(.35, (.006, .0058, .0055)), (.65, (.052, .049, .046))]), p.inputs['Base Color']); p.inputs['Sheen Weight'].default_value = .5; bump(nt, p, a.outputs[0], 1, .35)
    cm = mat('carpet', rough=.95, build=carpet); obj(bpy.ops.mesh.primitive_plane_add, cm, size=600); rubber = mat('rubber', (.012, .012, .012), .42, build=lambda nt, p: bump(nt, p, noise(nt, 9, 3).outputs[0], .25, .05))
    box(rubber, (52, 66, 1.0), (3, 4, .2), (0, 0, -.12), .5)
    for k in range(-9, 10): box(rubber, (.9, 58, .55), (3 + k * 2.6 * math.cos(-.12), 4 + k * 2.6 * math.sin(-.12), .85), (0, 0, -.12), .22, 4)
    root.location = (0, 0, 2.05); root.rotation_euler = (math.radians(2), math.radians(3), math.radians(17))
    chrome = mat('chrome', (.8, .8, .8), .16, 1); box(rubber, (11, 17, 1.6), (-4, 33, 9), (math.radians(52), 0, .05), .8)
    for k in (-3, 0, 3): box(chrome, (.7, 13, .4), (-4 + k, 32.4, 10.1), (math.radians(52), 0, .05), .15)
    light('sun', (150, 110, 60), (0, 0, 0), 6, 1.5e6, (1, .62, .30)); light('sky', (-60, -30, 150), (0, 0, 0), 120, 2.2e5, (.62, .72, 1)); light('hazard', (-70, 60, 50), (0, 0, 0), 26, 1.6e5, (1, .36, .04)); light('screen', (0, 0, 14), (0, 0, 1), 11, 1.6e3, (.8, .88, 1))
    camera((7, -34, 31), (-.2, 2.6, 1.6), 42, (0, 0, 2), 2.6)
if scene != 'road' and scene != 'floor':
    def wood(nt, p):
        t = nt.nodes.new('ShaderNodeTexCoord'); m = nt.nodes.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = (.03, .9, .5); nt.links.new(t.outputs['Object'], m.inputs[0]); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.4; n.inputs['Detail'].default_value = 10; n.inputs['Distortion'].default_value = 1.2; nt.links.new(m.outputs[0], n.inputs['Vector'])
        nt.links.new(ramp(nt, n.outputs[0], [(.3, (.05, .018, .007)), (.52, (.17, .068, .025)), (.72, (.27, .125, .05))]), p.inputs['Base Color']); nt.links.new(ramp(nt, n.outputs[0], [(.3, (.55,) * 3), (.7, (.4,) * 3)]), p.inputs['Roughness']); bump(nt, p, n.outputs[0], .25, .1)
if scene == 'table':
    obj(bpy.ops.mesh.primitive_plane_add, mat('wood', build=wood), size=600); root.location = (0, 0, .82); root.rotation_euler = (0, 0, math.radians(9))
    # An istikan, the Iraqi tea glass, on its saucer, with tea.
    gl = mat('istikan', (1, 1, 1), 0, 0, 1, 1.48); tea = mat('tea', (.62, .1, .012), 0, 0, 1, 1.33); china = mat('china', (.86, .84, .8), .12, coat=1); gold = mat('gold', (.95, .62, .22), .16, 1)
    X, Y = (-9.6, 4.6) if shape == 'wide' else (-5.6, 12.6)
    out = smooth([(1.75, .0), (1.95, .25), (2.1, 1.1), (1.85, 2.5), (1.52, 3.9), (1.75, 5.4), (2.35, 7.2)]); inn = smooth([(2.22, 7.2), (1.62, 5.4), (1.38, 3.9), (1.7, 2.5), (1.93, 1.2), (1.5, .55), (0, .5)])
    lathe(gl, [(0, 0), *out, *inn], (X, Y, .62)); full = [q for q in inn if q[1] <= 6.0]; lathe(tea, [(0, 6.0), (full[0][0] - .01, 6.0), *[(max(0, a - .012), b + .012) for a, b in full]], (X, Y, .62))
    lathe(china, [(0, 0), (2.6, 0), *smooth([(2.8, .1), (4.2, .6), (5.4, 1.05)]), (5.45, 1.15), *smooth([(5.3, 1.17), (4.1, .78), (2.7, .4)]), (2.4, .55), (0, .55)], (X, Y, .02)); lathe(gold, [(5.36, 1.1), (5.47, 1.1), (5.47, 1.18), (5.36, 1.18), (5.36, 1.1)], (X, Y, .02)); lathe(gold, [(2.3, 7.2), (2.38, 7.2), (2.36, 7.32), (2.3, 7.32), (2.3, 7.2)], (X, Y, .6))
    spoon = obj(bpy.ops.mesh.primitive_uv_sphere_add, gold, radius=1, segments=32, ring_count=16); spoon.scale = (.55, .85, .14); spoon.location = (X + 3.5, Y - 1.8, 1.05); spoon.rotation_euler = (.1, -.12, .5); rod = box(gold, (.2, 7, .1), (X + 1.75, Y - 4.9 + 6.8, 1.5), (.06, 0, .5), .04); rod.location = (X + 1.75 + .0, Y + 1.4, 1.35)
    # The keys of the car: he is home.
    fob = mat('fob', (.012, .012, .013), .35); kx, ky = (9.6, -2.6) if shape == 'wide' else (6.2, -11.2)
    box(fob, (3.3, 5.6, 1.1), (kx, ky, .56), (0, 0, -.5), .5, 8)
    for i in (-1.2, .3): box(mat('btn', (.05, .05, .05), .5), (1.5, .9, .12), (kx + math.sin(.5) * i, ky + math.cos(.5) * i, 1.13), (0, 0, -.5), .05)
    r = obj(bpy.ops.mesh.primitive_torus_add, steel, major_radius=1.35, minor_radius=.09, major_segments=64); r.location = (kx + 1.9, ky + 3.5, .3); r.rotation_euler = (.12, .1, 0); box(mat('key', (.6, .58, .55), .25, 1), (.75, 4.6, .18), (kx + 3.6, ky + 5.6, .25), (0, 0, -.75), .08)
    light('lamp', (-38, 46, 44), (0, 0, 0), 15, 6.5e4, (1, .56, .24)); light('fill', (60, -10, 70), (0, 0, 0), 60, 1.6e4, (.45, .6, 1)); light('screen', (0, 0, 14), (0, 0, 0), 10, 6e2, (.8, .9, 1))
    camera(*(((3.5, -30, 31), (.1, .9, .6), 56, (0, 0, 1), 2.4) if shape == 'wide' else ((2.5, -26, 44), (.2, .7, .6), 46, (0, 0, 1), 2.6)))
if scene == 'dash':
    C.film_exposure = 1; S.render.film_transparent = True
    root.location = (0, 0, 0); root.rotation_euler = (math.radians(80), 0, math.radians(-13 if shape == 'wide' else -9))
    leather = mat('leather', (.012, .011, .011), .48, build=lambda nt, p: bump(nt, p, noise(nt, 2.6, 5).outputs[0], .35, .12)); rub = mat('rub', (.01, .01, .01), .6)
    for x in (-3.95, 3.95): box(rub, (.55, 3.2, 1.7), (x, -.6, -.55), bevel=.18, parent=root)
    box(rub, (8.2, 2.4, .7), (0, -.6, -1.4), bevel=.2, parent=root); j = obj(bpy.ops.mesh.primitive_uv_sphere_add, rub, radius=1.1); j.location = (0, -.6, -2.6); j.parent = root
    box(rub, (1.0, 9, 1.0), (.8, 7, -5.4), (math.radians(35), 0, 0), .3)
    walnut = mat('walnut', build=wood, coat=.5); d = box(leather, (190, 60, 24), (0, 33, -20.4), (math.radians(-6), 0, 0), 6, 12); box(walnut, (190, 10, 15), (0, -1, -17.0), (math.radians(8), 0, 0), 2.4, 10); chrome = mat('chrome', (.9, .88, .84), .1, 1); box(chrome, (190, .5, .6), (0, -6.3, -10.6), (0, 0, 0), .2)
    w = obj(bpy.ops.mesh.primitive_torus_add, walnut, major_radius=18.5, minor_radius=1.05, major_segments=128, minor_segments=32); w.location = (-31, -7, -14) if shape == 'wide' else (-24, -5, -19); w.rotation_euler = (math.radians(66), 0, math.radians(4))
    for f in w.data.polygons: f.use_smooth = True
    light('sun', (-90, 70, 95), (0, 0, 0), 7, 9e5, (1, .76, .48)); light('sky', (20, 60, 120), (0, 0, 0), 150, 3.2e5, (.62, .78, 1)); light('screen', (0, -14, 2), (0, 0, 0), 11, 1.1e3, (1, .66, .3))
    camera(*(((0, -39, 6.5), (-.1, 0, -.4), 50, (0, -.6, 0), 2.2) if shape == 'wide' else ((0, -40, 6), (0, 0, -.6), 40, (0, -.6, 0), 2.4)))
if scene == 'radio':  # The radio in the dashboard of the classic car: the same dial, knobs, keys and wood as the app.
    S.render.film_transparent = True; SW, SH, DY = 14.4, 5.6, 5.2; root.location = (0, 0, 0); root.rotation_euler = (math.radians(78), 0, 0)
    def wood2(nt, p):
        t = nt.nodes.new('ShaderNodeTexCoord'); m = nt.nodes.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = (.05, .9, .5); nt.links.new(t.outputs['Object'], m.inputs[0]); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.1; n.inputs['Detail'].default_value = 10; n.inputs['Distortion'].default_value = 1.6; nt.links.new(m.outputs[0], n.inputs['Vector'])
        nt.links.new(ramp(nt, n.outputs[0], [(.3, (.045, .014, .005)), (.52, (.16, .055, .018)), (.72, (.30, .125, .045))]), p.inputs['Base Color']); p.inputs['Roughness'].default_value = .32; bump(nt, p, n.outputs[0], .12, .05)
    walnut = mat('walnut', build=wood2, coat=1); brass = mat('brass', (.86, .60, .26), .24, 1); chrome = mat('chrome', (.9, .87, .8), .10, 1); cream = mat('cream', (.80, .70, .50), .30, coat=.8); dark = mat('dark', (.012, .007, .004), .6)
    leather = mat('leather', (.035, .012, .006), .5, build=lambda nt, p: bump(nt, p, noise(nt, 2.6, 5).outputs[0], .35, .12))
    box(walnut, (19.4, 19.6, 3), (0, 0, -1.5), bevel=.9, seg=10, parent=root)
    for w, h, x, y in ((19.9, .34, 0, 9.75), (19.9, .34, 0, -9.75), (.34, 19.4, 9.75, 0), (.34, 19.4, -9.75, 0)): box(chrome, (w, h, .5), (x, y, -.35), bevel=.15, parent=root)
    slab(brass, SW + .9, SH + .9, .34, .95, (0, DY, .0), root, .14); slab(black, SW, SH, .05, .6, (0, DY, .34), root)
    slab(brass, SW + .7, 2.5, .22, .7, (0, .55, .0), root, .08); slab(dark, SW + .1, 1.95, .06, .45, (0, .55, .22), root)
    for k in range(19): box(brass, (.42, 1.6, .3), (-6.75 + k * .75, .55, .3), bevel=.12, seg=4, parent=root)
    for k in range(3):
        slab(dark, 2.1, 2.9, .12, .3, ((k - 1) * 2.25, -5.3, .0), root); box(cream, (1.92, 2.66, .8), ((k - 1) * 2.25, -5.3, .3), (math.radians(-4 if k != 1 else 5), 0, 0), .22, 6, root)
    for x in (-6.25, 6.25):
        n = 240; prof = [(0, 1.25), (1.45, 1.25), (1.62, 1.38), (1.95, 1.38), (2.12, 1.22), (2.2, .2), (2.45, .1), (2.5, 0)]; o = lathe(brass, prof, (x, -5.3, 0), n); o.parent = root
        for v in o.data.vertices:
            q = math.hypot(v.co.x, v.co.y)
            if 2.0 < q < 2.3: a = math.atan2(v.co.y, v.co.x); f = 1 + .018 * math.sin(a * 60); v.co.x *= f; v.co.y *= f
    d = box(leather, (190, 60, 14), (0, 33.6, 3.2), (math.radians(-5), 0, 0), 5, 12); box(leather, (190, 6, 40), (0, 4.6, -8), (math.radians(-12), 0, 0), 2, 8); box(chrome, (190, .5, .6), (0, 1.4, 10.9))
    rim = obj(bpy.ops.mesh.primitive_torus_add, mat('rim', (.03, .012, .006), .25, coat=1), major_radius=19, minor_radius=1.0, major_segments=160, minor_segments=32); rim.location = (-26.5, -11, -1); rim.rotation_euler = (math.radians(68), 0, math.radians(4))
    for f in rim.data.polygons: f.use_smooth = True
    light('sun', (-70, -60, 85), (0, 0, 0), 7, 4.6e5, (1, .80, .55)); light('sky', (30, -50, 90), (0, 0, 0), 120, 2.6e5, (.70, .82, 1)); light('screen', (0, -9, 6), (0, 0, 0), 9, 1.5e3, (1, .60, .22))
    camera((3.2, -56, 11.5), (0, 0, .6), 42, (0, 0, 2), 2.8)
bpy.context.view_layer.update()
corner = [root.matrix_world @ mathutils.Vector((x * SW / 2, y * SH / 2 + (DY if scene == 'radio' else 0), .40 if scene == 'radio' else .02)) for x, y in ((-1, 1), (1, 1), (1, -1), (-1, -1))]; q = [w2c(S, S.camera, c) for c in corner]
json.dump([[round(a.x * S.render.resolution_x, 2), round((1 - a.y) * S.render.resolution_y, 2)] for a in q], open(f'work/b/{scene}-{shape}.json', 'w'))
for name in LIGHTS:
    for n, os_ in LIGHTS.items():
        for o in os_: o.hide_render = n != name
    S.render.filepath = f'work/b/{scene}-{shape}-{name}.exr'; bpy.ops.render.render(write_still=True)
