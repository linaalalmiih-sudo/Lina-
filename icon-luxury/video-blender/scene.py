"""Icon Luxury : vidéo 3D (Blender / Cycles), DA noir et or.

python3 scene.py <dossier_assets> <dossier_sortie> [frames]
  dossier_assets : corm.ttf, corm-it.ttf, inter.otf, p0.png..p3.png
  frames         : "all" (défaut) ou liste "0,90,200" pour des images de test
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector

A, OUT = sys.argv[1], sys.argv[2]
FRAMES = sys.argv[3] if len(sys.argv) > 3 else 'all'
FPS, N = 24, 288  # 12 s

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, N - 1

# ---------- matériaux ----------
def mat_gold(name='Gold', rough=.2):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (1.0, .72, .33, 1)
    b.inputs['Metallic'].default_value = 1
    b.inputs['Roughness'].default_value = rough
    return m

def mat_emit(color, strength, name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    return m

def mat_image(path, strength=1.0):
    m = bpy.data.materials.new(os.path.basename(path)); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path)
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Strength'].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(t.outputs['Color'], e.inputs['Color']); nt.links.new(e.outputs[0], o.inputs[0])
    return m, t.image

GOLD = mat_gold()
GOLD_SOFT = mat_gold('GoldSoft', .32)
CREAM = mat_emit((1.0, .93, .82), 1.2, 'Cream')

# ---------- logo (L + cloche), coordonnées du SVG redessiné ----------
def bez(p0, p1, p2, p3, n=24):
    return [tuple(((1 - t) ** 3) * a + 3 * ((1 - t) ** 2) * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3)) for t in [i / n for i in range(n + 1)]]

def poly_obj(name, pts, depth=.14, mat=GOLD):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new(((x - 100) / 50, 0, (75 - y) / 50)) for x, y in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]: v.co.y += depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(mat)
    mod = ob.modifiers.new('bevel', 'BEVEL'); mod.width = .012; mod.segments = 3; mod.limit_method = 'ANGLE'
    ob.modifiers.new('tri', 'TRIANGULATE')
    return ob

def make_logo(name):
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    L = [(58, 12), (72, 12), (72, 118), (150, 118), (150, 130), (46, 130), (54, 122)]
    sw = bez((18, 136), (70, 120), (120, 60), (178, 14))[:-1] + bez((178, 14), (135, 58), (95, 104), (40, 138))
    dome = bez((104, 104), (104, 78), (122, 64), (140, 64))[:-1] + bez((140, 64), (158, 64), (176, 78), (176, 104))
    base = [(98, 104), (182, 104), (182, 111), (98, 111)]
    parts = [poly_obj(name + '_L', L), poly_obj(name + '_swoosh', sw, .1), poly_obj(name + '_dome', dome, .16), poly_obj(name + '_base', base, .18)]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.1, location=((140 - 100) / 50, .08, (75 - 59) / 50))
    knob = bpy.context.object; knob.data.materials.append(GOLD); sc.collection.objects.unlink(knob) if knob.name in sc.collection.objects else None
    parts.append(knob)
    for p in parts:
        if p.name not in sc.collection.objects: sc.collection.objects.link(p)
        p.parent = root
        p.location.x -= 0; p.location.y -= .07
    return root

def text_obj(body, font, size, loc, mat=GOLD, extrude=.035, spacing=1.0, name=None):
    cu = bpy.data.curves.new(name or body[:12], 'FONT'); cu.body = body; cu.font = font
    cu.size = size; cu.extrude = extrude; cu.bevel_depth = .004 * size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.space_character = spacing
    ob = bpy.data.objects.new(cu.name, cu); ob.data.materials.append(mat)
    ob.location = loc; ob.rotation_euler = (math.radians(90), 0, 0)
    sc.collection.objects.link(ob); return ob

def panel(img, loc, w, rot_z=0, strength=1.0):
    m, im = mat_image(img, strength)
    ar = im.size[1] / im.size[0]; h = w * ar
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=(math.radians(90), 0, rot_z))
    p = bpy.context.object; p.scale = (w, h, 1); p.data.materials.append(m)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    # cadre doré fin
    t = .035
    for dx, dz, sx, sz in [(0, h / 2 + t, w + 4 * t, t), (0, -h / 2 - t, w + 4 * t, t), (w / 2 + t, 0, t, h), (-w / 2 - t, 0, t, h)]:
        bpy.ops.mesh.primitive_cube_add(size=1)
        c = bpy.context.object; c.scale = (sx, sz, t * 1.5); c.location = (dx, dz, 0); c.parent = p; c.data.materials.append(GOLD)
    return p, h

fC = bpy.data.fonts.load(os.path.join(A, 'corm.ttf'))
fCi = bpy.data.fonts.load(os.path.join(A, 'corm-it.ttf'))
fI = bpy.data.fonts.load(os.path.join(A, 'inter.otf'))

def key(ob, attr, frames_vals, interp='BEZIER'):
    for f, v in frames_vals:
        setattr(ob, attr, v); ob.keyframe_insert(attr, frame=f)
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves if hasattr(ob.animation_data.action, 'fcurves') else []:
            for kp in fc.keyframe_points: kp.interpolation = interp

# ---------- sol miroir + monde ----------
bpy.ops.mesh.primitive_plane_add(size=400, location=(45, 0, -2.6))
floor = bpy.context.object
fm = bpy.data.materials.new('Floor'); fm.use_nodes = True
fb = fm.node_tree.nodes['Principled BSDF']; fb.inputs['Base Color'].default_value = (.008, .007, .006, 1); fb.inputs['Roughness'].default_value = .12; fb.inputs['Metallic'].default_value = .2
floor.data.materials.append(fm)
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (.004, .0035, .003, 1)

# ---------- groupe 0 : logo ----------
logo = make_logo('Logo'); logo.scale = (1.05, 1.05, 1.05); logo.location = (0, 0, 1.7)
key(logo, 'rotation_euler', [(0, (0, 0, math.radians(-75))), (64, (0, 0, 0))])
key(logo, 'location', [(0, (0, 0, 1.2)), (64, (0, 0, 1.7))])
t1 = text_obj('ICON LUXURY', fC, .78, (0, 0, -.35), spacing=1.35)
key(t1, 'scale', [(26, (0, 0, 0)), (46, (1, 1, 1))])
t2 = text_obj('LUXURY CONCIERGE  ·  MARBELLA  ·  DUBAI', fI, .17, (0, 0, -1.0), mat=GOLD_SOFT, extrude=.01, spacing=1.6)
key(t2, 'scale', [(40, (0, 0, 0)), (58, (1, 1, 1))])

# ---------- groupe 1 : galerie (x = 30) ----------
pA, hA = panel(os.path.join(A, 'p1.png'), (29.6, 0, 3.15), 2.3, math.radians(8))
pB, hB = panel(os.path.join(A, 'p2.png'), (30.4, -.6, -.45), 2.3, math.radians(-8))
text_obj('MERCEDES-AMG G63', fI, .17, (29.6, -.1, 3.15 - hA / 2 - .3), mat=CREAM, extrude=.005, spacing=1.5)
text_obj('LAMBORGHINI URUS', fI, .17, (30.4, -.7, -.45 - hB / 2 - .3), mat=CREAM, extrude=.005, spacing=1.5)
key(pA, 'rotation_euler', [(84, (math.radians(90), 0, math.radians(16))), (190, (math.radians(90), 0, math.radians(2)))])
key(pB, 'rotation_euler', [(84, (math.radians(90), 0, math.radians(-16))), (190, (math.radians(90), 0, math.radians(-2)))])

# ---------- groupe 2 : prix (x = 60) ----------
bg, _ = panel(os.path.join(A, 'p0.png'), (60, 7, .6), 9.5, 0, strength=.22)
text_obj('FROM', fI, .34, (60, 0, 1.75), mat=CREAM, extrude=.01, spacing=2.0)
price = text_obj('€850', fC, 2.3, (60, 0, .35), extrude=.12)
key(price, 'scale', [(196, (.2, .2, .2)), (214, (1, 1, 1))])
text_obj('/ DAY', fC, .62, (60, 0, -1.2), spacing=1.4)
text_obj('MERCEDES-AMG G63  ·  LAMBORGHINI URUS', fI, .15, (60, 0, -1.85), mat=CREAM, extrude=.005, spacing=1.5)

# ---------- groupe 3 : fin (x = 90) ----------
logo2 = make_logo('Logo2'); logo2.scale = (.8, .8, .8); logo2.location = (90, 0, 2.45)
key(logo2, 'rotation_euler', [(236, (0, 0, math.radians(50))), (276, (0, 0, 0))])
text_obj('You dream it,', fCi, .62, (90, 0, 1.0), mat=CREAM, extrude=.01)
text_obj('I handle the rest.', fCi, .62, (90, 0, .3))
text_obj('VILLAS  ·  LUXURY CARS  ·  YACHTS  ·  EVENTS', fI, .14, (90, 0, -.45), mat=CREAM, extrude=.005, spacing=1.5)
cta = text_obj('DM @ICONLUXURYOFFICIEL', fI, .2, (90, 0, -1.25), mat=GOLD, extrude=.02, spacing=1.6)
key(cta, 'scale', [(256, (0, 0, 0)), (272, (1, 1, 1))])

# ---------- poussière dorée ----------
DUST = mat_emit((1.0, .78, .4), 6, 'Dust')
rnd = random.Random(3)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
proto = bpy.context.object; proto.data.materials.append(DUST); proto.hide_render = True; proto.hide_viewport = True
for gx in (0, 30, 60, 90):
    for i in range(45):
        d = bpy.data.objects.new('dust', proto.data); sc.collection.objects.link(d)
        s = rnd.uniform(.008, .028); d.scale = (s, s, s)
        x, y, z = gx + rnd.uniform(-3.5, 3.5), rnd.uniform(-4, 5), rnd.uniform(-2.4, 4.5)
        key(d, 'location', [(0, (x, y, z)), (N, (x + rnd.uniform(-.3, .3), y, z + rnd.uniform(.6, 1.6)))], 'LINEAR')

# ---------- lumières ----------
def area(loc, rot, size, energy, color=(1, .9, .78), sx=None):
    l = bpy.data.lights.new('A', 'AREA'); l.energy = energy; l.color = color; l.size = size
    if sx: l.shape = 'RECTANGLE'; l.size, l.size_y = size, sx
    o = bpy.data.objects.new('A', l); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o); return o

for gx in (0, 30, 60, 90):
    area((gx - 4, -5, 6), (math.radians(55), 0, math.radians(-35)), 4, 900)
    area((gx + 5, 3, 3), (math.radians(70), 0, math.radians(130)), 3, 500, (1, .8, .55))
# bandes lumineuses qui balaient l'or
for gx, f0, f1 in ((0, 10, 80), (60, 196, 250), (90, 244, 287)):
    s = area((gx - 7, -4, 1), (math.radians(90), 0, 0), .5, 1400, (1, .95, .85), 6)
    key(s, 'location', [(f0, (gx - 7, -4, 1)), (f1, (gx + 7, -4, 1))])

# ---------- caméra ----------
cd = bpy.data.cameras.new('Cam'); cd.lens = 50; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.rotation_euler = (math.radians(90), 0, 0)
key(cam, 'location', [
    (0, (0, -21, .55)), (78, (0, -14, .55)),
    (82, (0, -14, .6)), (98, (30, -14.5, 1.0)),
    (178, (30.5, -12.8, 1.0)),
    (182, (30.5, -12.8, .9)), (196, (60, -15, .1)), (234, (60, -11.8, .15)),
    (238, (60, -11.8, .2)), (252, (90, -14, .6)), (287, (90, -12.6, .6)),
])
key(cam, 'rotation_euler', [(0, (math.radians(90), 0, 0)), (78, (math.radians(90), 0, math.radians(2)))])

# ---------- rendu ----------
r = sc.render
r.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get('SAMPLES', 40)); sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6; sc.cycles.glossy_bounces = 4; sc.cycles.transparent_max_bounces = 2
r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = int(os.environ.get('PCT', 100))
r.use_motion_blur = True; r.motion_blur_shutter = .5
r.use_persistent_data = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
r.image_settings.file_format = 'PNG'
os.makedirs(OUT, exist_ok=True)

if FRAMES == 'all':
    start = int(os.environ.get('START', 0))
    for f in range(start, N):
        p = os.path.join(OUT, f'f{f:04d}.png')
        if os.path.exists(p): continue
        sc.frame_set(f); r.filepath = p; bpy.ops.render.render(write_still=True)
else:
    for f in [int(x) for x in FRAMES.split(',')]:
        sc.frame_set(f); r.filepath = os.path.join(OUT, f'test_{f:04d}.png'); bpy.ops.render.render(write_still=True)
