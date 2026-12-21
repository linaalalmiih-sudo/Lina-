"""ESCALE (location d'appartements, marque inventée) — « Tu arrives. Tout est prêt. » Vertical 9:16, 24 i/s, 312 images (13 s).
La clé tourne, la porte s'ouvre, et l'appartement s'installe pendant qu'on entre : tapis qui se déroule, canapé,
lampes qui s'allument, rideaux qui s'ouvrent sur le coucher de soleil, lit fait avec serviettes et carte d'accueil.
Rendu : python render.py escale.py <dossier> [images] [pct]"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import reset, pmat, light, ease_keys

FR = 312
sc = reset(FR, fps=24, res=(720, 1280))
c = sc.cycles
c.samples = 16; c.adaptive_threshold = 0.04
c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 4
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.45
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = 0.0
rnd = random.Random(2412)

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.05, 0.06, 0.09, 1); bg.inputs['Strength'].default_value = 0.4

# ------------------------------------------------------------------ outils
def obj(name, me, mat=None, loc=(0, 0, 0), smooth=True):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = loc
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o

def mesh_from(fn, name):
    bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me

def box(name, sx, sy, sz, mat, loc=(0, 0, 0), bev=0.0, seg=3):
    def fn(bm):
        bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    o = obj(name, mesh_from(fn, name), mat, loc, smooth=False)
    if bev:
        m = o.modifiers.new('bev', 'BEVEL'); m.width = bev; m.segments = seg; m.limit_method = 'NONE'
        o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    return o

def cyl(name, r, h, mat, loc=(0, 0, 0), seg=48):
    def fn(bm):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    o = obj(name, mesh_from(fn, name), mat, loc)
    m = o.modifiers.new('bev', 'BEVEL'); m.width = min(r, h) * 0.08; m.segments = 2; m.limit_method = 'ANGLE'
    return o

def sphere(name, r, mat, loc=(0, 0, 0), u=32, v=16):
    def fn(bm): bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
    return obj(name, mesh_from(fn, name), mat, loc)

def lathe(name, prof, mat, seg=64, loc=(0, 0, 0)):
    def fn(bm):
        rings = []
        for r, z in prof:
            if r < 1e-6: rings.append([bm.verts.new((0, 0, z))])
            else: rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)])
        for a, b in zip(rings[:-1], rings[1:]):
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1:
                for k in range(seg): bm.faces.new((a[0], b[k], b[(k + 1) % seg]))
            elif len(b) == 1:
                for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[0]))
            else:
                for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = obj(name, mesh_from(fn, name), mat, loc)
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = 1; m.render_levels = 2
    return o

def key(o, f, loc=None, rot=None, s=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if s is not None:
        o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.keyframe_insert('scale', frame=f)

def bump(m, scale, strength, detail=4):
    n, l = m.node_tree.nodes, m.node_tree.links
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength
    l.new(nz.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], n['Principled BSDF'].inputs['Normal']); return m

def pop(o, f0, f1, final=1.0, over=1.12):
    """Apparition avec léger rebond (échelle 0 → dépassement → finale)."""
    s = o.scale.copy() if final == 1.0 else None
    fs = (final, final, final) if isinstance(final, (int, float)) else final
    key(o, 1, s=(0.0001, 0.0001, 0.0001)); key(o, f0, s=(0.0001, 0.0001, 0.0001))
    fm = f0 + int((f1 - f0) * 0.7)
    key(o, fm, s=tuple(v * over for v in fs)); key(o, f1, s=fs)
    ease_keys(o, {f0: ('BACK', 'EASE_OUT'), fm: ('SINE', 'EASE_IN_OUT')})

def drop(o, home, f0, f1, h=0.9, squash=True):
    """Chute avec petit écrasement à l'impact."""
    x, y, z = home
    key(o, 1, loc=(x, y, z + 40)); key(o, f0 - 1, loc=(x, y, z + 40)); key(o, f0, loc=(x, y, z + h)); key(o, f1, loc=(x, y, z))
    ease_keys(o, {f0: ('QUAD', 'EASE_IN')})
    if squash:
        key(o, f1 - 1, s=(1, 1, 1)); key(o, f1 + 2, s=(1.12, 1.12, 0.8)); key(o, f1 + 7, s=(1, 1, 1))

# ------------------------------------------------------------------ matières
M_wall = bump(pmat('MAT_wall', base=(0.78, 0.74, 0.68), rough=0.92), 60, 0.06)
M_ceil = pmat('MAT_ceil', base=(0.82, 0.8, 0.76), rough=0.95)
M_corr = bump(pmat('MAT_corridor', base=(0.33, 0.35, 0.38), rough=0.9), 60, 0.06)

M_oak = pmat('MAT_oak', rough=0.42, coat=0.15)
n, l = M_oak.node_tree.nodes, M_oak.node_tree.links
tco = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 0.1, 1)
wv = n.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 2.2; wv.inputs['Distortion'].default_value = 8; wv.inputs['Detail'].default_value = 3
nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 30
cr = n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.32, 0.19, 0.09, 1); cr.color_ramp.elements[1].color = (0.52, 0.34, 0.18, 1)
mxw = n.new('ShaderNodeMix'); mxw.data_type = 'FLOAT'; mxw.inputs[0].default_value = 0.3
br = n.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.0
br.inputs['Mortar Size'].default_value = 0.004; br.inputs['Brick Width'].default_value = 1.6; br.inputs['Row Height'].default_value = 0.18
br.offset = 0.37; br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0.8, 0.8, 0.8, 1); br.inputs['Mortar'].default_value = (0.05, 0.05, 0.05, 1)
mc = n.new('ShaderNodeMix'); mc.data_type = 'RGBA'; mc.blend_type = 'MULTIPLY'; mc.inputs[0].default_value = 1.0
l.new(tco.outputs['Object'], mp.inputs['Vector']); l.new(mp.outputs['Vector'], wv.inputs['Vector']); l.new(mp.outputs['Vector'], nz.inputs['Vector'])
l.new(wv.outputs['Fac'], mxw.inputs[2]); l.new(nz.outputs['Fac'], mxw.inputs[3]); l.new(mxw.outputs[0], cr.inputs[0])
l.new(tco.outputs['Object'], br.inputs['Vector'])
l.new(cr.outputs[0], mc.inputs[6]); l.new(br.outputs['Color'], mc.inputs[7])
l.new(mc.outputs[2], n['Principled BSDF'].inputs['Base Color'])
bpf = n.new('ShaderNodeBump'); bpf.inputs['Strength'].default_value = 0.15; bpf.invert = True
l.new(br.outputs['Fac'], bpf.inputs['Height']); l.new(bpf.outputs['Normal'], n['Principled BSDF'].inputs['Normal'])

M_oakp = bump(pmat('MAT_oakplain', base=(0.42, 0.26, 0.13), rough=0.45, coat=0.15), 8, 0.05)
M_door = bump(pmat('MAT_door', base=(0.08, 0.13, 0.12), rough=0.55), 40, 0.03)
M_brass = pmat('MAT_brass', base=(0.95, 0.72, 0.38), metal=1.0, rough=0.22)
M_sofa = bump(pmat('MAT_sofa', base=(0.62, 0.55, 0.45), rough=0.95), 260, 0.35)
M_cush = bump(pmat('MAT_cushion', base=(0.62, 0.3, 0.16), rough=0.95), 260, 0.35)
M_cush2 = bump(pmat('MAT_cushion2', base=(0.2, 0.32, 0.27), rough=0.95), 260, 0.35)
M_rug = bump(pmat('MAT_rug', base=(0.78, 0.72, 0.6), rough=1.0), 300, 0.5, 2)
M_linen = bump(pmat('MAT_linen', base=(0.9, 0.88, 0.84), rough=0.92), 220, 0.25)
M_throw = bump(pmat('MAT_throw', base=(0.72, 0.52, 0.36), rough=0.95), 200, 0.4)
M_terra = bump(pmat('MAT_terracotta', base=(0.55, 0.26, 0.15), rough=0.8), 30, 0.1)
M_leaf = pmat('MAT_leaf', base=(0.06, 0.2, 0.06), rough=0.5)
M_black = pmat('MAT_blackmetal', base=(0.02, 0.02, 0.02), metal=1.0, rough=0.35)
M_shade = pmat('MAT_shade', base=(0.95, 0.88, 0.75), rough=0.9, emit=(1.0, 0.72, 0.42), estr=0.0)
M_bulb = pmat('MAT_bulb', base=(1, 0.9, 0.7), emit=(1.0, 0.75, 0.45), estr=0.0)
M_ceram = pmat('MAT_ceramic', base=(0.92, 0.9, 0.86), rough=0.25, coat=0.4)
M_card = pmat('MAT_card', base=(0.93, 0.9, 0.82), rough=0.8)
M_curt = bump(pmat('MAT_curtain', base=(0.85, 0.8, 0.7), rough=0.95), 200, 0.2)

# ------------------------------------------------------------------ appartement (x: -3..3, y: 0..6, h 2.8)
H = 2.8
floor = box('FLOOR', 6.2, 6.2, 0.1, M_oak, loc=(0, 3, -0.05))
ceil = box('CEIL', 6.2, 6.2, 0.1, M_ceil, loc=(0, 3, H + 0.05))
box('WALL_L', 0.12, 6.2, H, M_wall, loc=(-3.06, 3, H / 2))
box('WALL_R', 0.12, 6.2, H, M_wall, loc=(3.06, 3, H / 2))
# mur de la porte (ouverture x -0.45..0.45, z 0..2.1)
box('WALL_D1', 2.55, 0.14, H, M_wall, loc=(-1.725, 0, H / 2)); box('WALL_D2', 2.55, 0.14, H, M_wall, loc=(1.725, 0, H / 2))
box('WALL_D3', 0.9, 0.14, H - 2.1, M_wall, loc=(0, 0, 2.1 + (H - 2.1) / 2))
# mur du fond avec grande baie (x -1.4..1.4, z 0.35..2.45)
box('WALL_B1', 1.6, 0.14, H, M_wall, loc=(-2.2, 6, H / 2)); box('WALL_B2', 1.6, 0.14, H, M_wall, loc=(2.2, 6, H / 2))
box('WALL_B3', 2.8, 0.14, 0.35, M_wall, loc=(0, 6, 0.175)); box('WALL_B4', 2.8, 0.14, H - 2.45, M_wall, loc=(0, 6, 2.45 + (H - 2.45) / 2))
box('SILL', 2.9, 0.3, 0.04, M_ceram, loc=(0, 5.95, 0.35))
for x in (-1.4, 0, 1.4):
    box('MULLION%d' % x, 0.04, 0.05, 2.1, M_black, loc=(x, 6.0, 1.4))
box('TRANSOM', 2.8, 0.05, 0.04, M_black, loc=(0, 6.0, 2.43))
# couloir côté palier
box('CORR_FLOOR', 3, 3, 0.1, M_corr, loc=(0, -1.6, -0.05)); box('CORR_WALL', 3, 0.1, H, M_corr, loc=(0, -2.6, H / 2))
box('CORR_L', 0.1, 3, H, M_corr, loc=(-1.5, -1.6, H / 2)); box('CORR_R', 0.1, 3, H, M_corr, loc=(1.5, -1.6, H / 2))
box('CORR_CEIL', 3, 3, 0.1, M_corr, loc=(0, -1.6, H + 0.05))
box('DOORFRAME_L', 0.06, 0.18, 2.12, M_wall, loc=(-0.48, 0, 1.06)); box('DOORFRAME_R', 0.06, 0.18, 2.12, M_wall, loc=(0.48, 0, 1.06))
box('DOORFRAME_T', 1.02, 0.18, 0.06, M_wall, loc=(0, 0, 2.13))

# vue extérieure : ciel de coucher de soleil + mer (émissif, vu par la caméra par la baie)
M_sky = bpy.data.materials.new('MAT_sky'); M_sky.use_nodes = True
n, l = M_sky.node_tree.nodes, M_sky.node_tree.links; n.clear()
tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], sep.inputs[0])
rmp = n.new('ShaderNodeMapRange'); rmp.inputs['From Min'].default_value = -1.5; rmp.inputs['From Max'].default_value = 4.0
l.new(sep.outputs['Z'], rmp.inputs['Value'])
ramp = n.new('ShaderNodeValToRGB'); E = ramp.color_ramp.elements
E[0].position = 0.0; E[0].color = (0.02, 0.05, 0.1, 1)
E.new(0.3); E[1].color = (0.05, 0.12, 0.2, 1)
E.new(0.33); E[2].color = (1.0, 0.45, 0.16, 1)
E.new(0.45); E[3].color = (0.95, 0.55, 0.3, 1)
E[4].position = 1.0; E[4].color = (0.25, 0.32, 0.55, 1)
l.new(rmp.outputs[0], ramp.inputs[0])
# reflets sur l'eau
wvn = n.new('ShaderNodeTexWave'); wvn.wave_type = 'BANDS'; wvn.bands_direction = 'Z'; wvn.inputs['Scale'].default_value = 9; wvn.inputs['Distortion'].default_value = 14
wmask = n.new('ShaderNodeMath'); wmask.operation = 'LESS_THAN'; wmask.inputs[1].default_value = 0.3
l.new(sep.outputs['Z'], wmask.inputs[0])
rxs = n.new('ShaderNodeMath'); rxs.operation = 'SUBTRACT'; rxs.inputs[1].default_value = 1.5; l.new(sep.outputs['X'], rxs.inputs[0])
rx = n.new('ShaderNodeMath'); rx.operation = 'ABSOLUTE'; l.new(rxs.outputs[0], rx.inputs[0])
rxm = n.new('ShaderNodeMapRange'); rxm.inputs['From Min'].default_value = 0; rxm.inputs['From Max'].default_value = 2.5
rxm.inputs['To Min'].default_value = 1; rxm.inputs['To Max'].default_value = 0; l.new(rx.outputs[0], rxm.inputs['Value'])
gl = n.new('ShaderNodeMath'); gl.operation = 'MULTIPLY'; l.new(wvn.outputs['Fac'], gl.inputs[0]); l.new(wmask.outputs[0], gl.inputs[1])
gl2 = n.new('ShaderNodeMath'); gl2.operation = 'MULTIPLY'; l.new(gl.outputs[0], gl2.inputs[0]); l.new(rxm.outputs[0], gl2.inputs[1])
gl3 = n.new('ShaderNodeMath'); gl3.operation = 'POWER'; gl3.inputs[1].default_value = 6; l.new(gl2.outputs[0], gl3.inputs[0])
glc = n.new('ShaderNodeMix'); glc.data_type = 'RGBA'; glc.blend_type = 'ADD'; glc.inputs[7].default_value = (1.0, 0.6, 0.25, 1)
l.new(gl3.outputs[0], glc.inputs[0]); l.new(ramp.outputs[0], glc.inputs[6])
# soleil
d = n.new('ShaderNodeVectorMath'); d.operation = 'DISTANCE'; d.inputs[1].default_value = (1.5, 0, 0.85)
l.new(tc.outputs['Object'], d.inputs[0])
sm = n.new('ShaderNodeMapRange'); sm.inputs['From Min'].default_value = 0.32; sm.inputs['From Max'].default_value = 1.6
sm.inputs['To Min'].default_value = 1; sm.inputs['To Max'].default_value = 0; l.new(d.outputs['Value'], sm.inputs['Value'])
sp = n.new('ShaderNodeMath'); sp.operation = 'POWER'; sp.inputs[1].default_value = 2.5; l.new(sm.outputs[0], sp.inputs[0])
sunc = n.new('ShaderNodeMix'); sunc.data_type = 'RGBA'; sunc.blend_type = 'ADD'; sunc.inputs[7].default_value = (3.0, 1.9, 0.9, 1)
l.new(sp.outputs[0], sunc.inputs[0]); l.new(glc.outputs[2], sunc.inputs[6])
em = n.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 2.2; l.new(sunc.outputs[2], em.inputs['Color'])
out = n.new('ShaderNodeOutputMaterial'); l.new(em.outputs[0], out.inputs['Surface'])
sky = box('SKY', 30, 0.1, 14, M_sky, loc=(0, 14, 1.0))
for p in sky.data.polygons: p.use_smooth = False
sky.visible_diffuse = False; sky.visible_glossy = True; sky.visible_shadow = False
# le ciel est mis à l'échelle via l'objet : coordonnées objet de -15..15 en x, -7..7 en z → compressées pour le dégradé
sky.scale = (1, 1, 1)

# ------------------------------------------------------------------ lumières
sun = bpy.data.lights.new('SUN', 'SUN'); sun.energy = 4.5; sun.color = (1.0, 0.62, 0.34); sun.angle = math.radians(2.5)
so = bpy.data.objects.new('SUN', sun); sc.collection.objects.link(so)
so.rotation_euler = (Vector((0.6, -1.0, -0.32))).to_track_quat('-Z', 'Y').to_euler()
# lumière douce par la baie (portail) : plus forte une fois les rideaux ouverts
win = bpy.data.lights.new('WINDOW', 'AREA'); win.shape = 'RECTANGLE'; win.size = 2.7; win.size_y = 2.0; win.color = (1.0, 0.72, 0.5)
wo = bpy.data.objects.new('WINDOW', win); sc.collection.objects.link(wo); wo.location = (0, 5.85, 1.4)
wo.rotation_euler = (math.radians(-90), 0, 0); wo.visible_camera = False if hasattr(wo, 'visible_camera') else None
win.energy = 25; win.keyframe_insert('energy', frame=150); win.energy = 260; win.keyframe_insert('energy', frame=184)
fill = light('AREA', 'FILL', (0, 2.5, 2.7), 18, target=(0, 2.5, 0), size=3.0, color=(0.75, 0.82, 1.0))
corr = light('POINT', 'CORRIDOR', (0, -1.5, 2.5), 25, size=0.4, color=(1.0, 0.85, 0.7))
glow = light('AREA', 'DOORGLOW', (0, 0.6, 1.2), 0, target=(0, -1, 1.1), size=0.8, color=(1.0, 0.7, 0.45))
glow.data.energy = 0; glow.data.keyframe_insert('energy', frame=36); glow.data.energy = 60; glow.data.keyframe_insert('energy', frame=60)
glow.data.energy = 0; glow.data.keyframe_insert('energy', frame=100)
for o in (glow,): o.visible_glossy = False

# ------------------------------------------------------------------ porte, poignée, clé
hinge = bpy.data.objects.new('DOOR_hinge', None); sc.collection.objects.link(hinge); hinge.location = (-0.45, 0.02, 0)
door = box('DOOR', 0.9, 0.05, 2.08, M_door, loc=(0.45, 0, 1.04), bev=0.008); door.parent = hinge
for k, z in enumerate((0.45, 1.55)):
    box('DOOR_panel%d' % k, 0.66, 0.012, 0.8, M_door, loc=(0.45, -0.03, z), bev=0.01).parent = hinge
handle = box('HANDLE', 0.16, 0.025, 0.025, M_brass, loc=(0.72, -0.07, 1.02), bev=0.01); handle.parent = hinge
rose = cyl('ROSE', 0.035, 0.02, M_brass, loc=(0.8, -0.04, 1.02)); rose.rotation_euler = (math.radians(90), 0, 0); rose.parent = hinge
lock = cyl('LOCK', 0.028, 0.02, M_brass, loc=(0.8, -0.04, 0.9)); lock.rotation_euler = (math.radians(90), 0, 0); lock.parent = hinge
# clé (anneau + tige + panneton), axe le long de y, tourne autour de y
keyo = bpy.data.objects.new('KEY', None); sc.collection.objects.link(keyo); keyo.location = (0.8, -0.05, 0.9); keyo.parent = hinge
def ftorus(bm):
    bmesh.ops.create_circle(bm, cap_ends=False, radius=0.03, segments=48)
ring = lathe('KEY_ring', [(0.018, -0.004), (0.032, -0.004), (0.032, 0.004), (0.018, 0.004), (0.018, -0.004)], M_brass, 48)
ring.rotation_euler = (0, 0, 0); ring.location = (0, -0.075, 0); ring.parent = keyo
ring.rotation_euler = (math.radians(90), 0, 0)
shaft = box('KEY_shaft', 0.012, 0.06, 0.006, M_brass, loc=(0, -0.03, 0), bev=0.002); shaft.parent = keyo
bit = box('KEY_bit', 0.004, 0.02, 0.016, M_brass, loc=(0, -0.005, -0.008)); bit.parent = keyo
key(keyo, 1, loc=(0.8, -0.16, 0.9), rot=(0, 0, 0)); key(keyo, 12, loc=(0.8, -0.05, 0.9), rot=(0, 0, 0))
key(keyo, 18, rot=(0, 0, 0)); key(keyo, 30, rot=(0, math.radians(-90), 0))
ease_keys(keyo, {1: ('CUBIC', 'EASE_OUT'), 18: ('BACK', 'EASE_OUT')})
key(handle, 30, rot=(0, 0, 0)); key(handle, 34, rot=(0, math.radians(-25), 0)); key(handle, 44, rot=(0, 0, 0))
key(hinge, 1, rot=(0, 0, 0)); key(hinge, 34, rot=(0, 0, 0)); key(hinge, 68, rot=(0, 0, math.radians(102)))
ease_keys(hinge, {34: ('CUBIC', 'EASE_IN_OUT')})

# ------------------------------------------------------------------ salon : tapis, canapé, table basse, plante, lampes
RUG = (-0.6, 3.0)
def frug(bm):
    bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(2.6, 1.8, 0.015), verts=bm.verts)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(1.3, 0, 0.0075))
rug = obj('RUG', mesh_from(frug, 'rug'), M_rug, loc=(RUG[0] - 1.3, RUG[1], 0), smooth=False)
key(rug, 1, s=(0.001, 1, 1)); key(rug, 66, s=(0.001, 1, 1)); key(rug, 92, s=(1, 1, 1)); ease_keys(rug, {66: ('CUBIC', 'EASE_OUT')})
roll = cyl('RUG_roll', 0.06, 1.8, M_rug, loc=(0, 0, 0.06), seg=24); roll.rotation_euler = (math.radians(90), 0, 0)
key(roll, 1, loc=(RUG[0] - 1.3, RUG[1], 0.06), s=1); key(roll, 66, loc=(RUG[0] - 1.3, RUG[1], 0.06), s=1)
key(roll, 92, loc=(RUG[0] + 1.3, RUG[1], 0.02), s=(0.2, 0.2, 1)); key(roll, 94, s=(0.0001, 0.0001, 0.0001))
ease_keys(roll, {66: ('CUBIC', 'EASE_OUT')})

# canapé (face à droite, contre le mur gauche)
sofa = bpy.data.objects.new('SOFA', None); sc.collection.objects.link(sofa); sofa.location = (-2.45, 3.0, 0)
for nm, dims, loc in (('base', (0.9, 2.2, 0.42), (0, 0, 0.25)), ('back', (0.22, 2.2, 0.5), (-0.34, 0, 0.66)),
                      ('armL', (0.9, 0.18, 0.3), (0, -1.0, 0.6)), ('armR', (0.9, 0.18, 0.3), (0, 1.0, 0.6)),
                      ('seat1', (0.66, 0.9, 0.14), (0.08, -0.46, 0.53)), ('seat2', (0.66, 0.9, 0.14), (0.08, 0.46, 0.53))):
    b = box('SOFA_' + nm, *dims, M_sofa, loc=loc, bev=0.06, seg=4); b.parent = sofa
for k in range(4):
    lg = cyl('SOFA_leg%d' % k, 0.025, 0.06, M_black, loc=((0.36 if k % 2 else -0.36), (0.98 if k > 1 else -0.98), 0.03), seg=16); lg.parent = sofa
pop(sofa, 74, 94)
cushions = []
for k, (y, m, rz) in enumerate(((-0.62, M_cush, 0.25), (0.62, M_cush2, -0.2), (0.15, M_throw, 0.1))):
    cu = box('CUSHION%d' % k, 0.16, 0.48, 0.44, m, bev=0.08, seg=4); cu.rotation_euler = (0, math.radians(-14), rz)
    drop(cu, (-2.22, 3.0 + y, 0.84), 96 + 4 * k, 104 + 4 * k); cushions.append(cu)
# table basse ronde + mug + livre
tbl = bpy.data.objects.new('TABLE', None); sc.collection.objects.link(tbl); tbl.location = (-0.9, 3.0, 0)
top = cyl('TABLE_top', 0.45, 0.04, M_oakp, loc=(0, 0, 0.4)); top.parent = tbl
for k in range(3):
    a = 2 * math.pi * k / 3; lg = cyl('TABLE_leg%d' % k, 0.018, 0.38, M_black, loc=(0.3 * math.cos(a), 0.3 * math.sin(a), 0.19), seg=12); lg.parent = tbl
pop(tbl, 88, 104)
mug = lathe('MUG', [(0, 0), (0.04, 0), (0.042, 0.005), (0.043, 0.09), (0.038, 0.09), (0.037, 0.012), (0, 0.012)], M_ceram, 40)
drop(mug, (-0.8, 2.9, 0.42), 112, 118)
book = box('BOOK', 0.22, 0.16, 0.03, M_cush2, bev=0.004); book.rotation_euler = (0, 0, 0.4); drop(book, (-1.05, 3.12, 0.435), 108, 114)
# plante en pot
pot = lathe('POT', [(0, 0), (0.15, 0), (0.19, 0.38), (0.17, 0.38), (0.135, 0.03), (0, 0.03)], M_terra, 48, loc=(-2.5, 4.55, 0))
plant = bpy.data.objects.new('PLANT', None); sc.collection.objects.link(plant); plant.location = (-2.5, 4.55, 0.36)
for k in range(16):
    a = rnd.uniform(0, 2 * math.pi); t = rnd.uniform(0.35, 1.0)
    lf = sphere('LEAF%d' % k, 0.16, M_leaf, u=16, v=8); lf.scale = (0.35, 1.0, 0.06); lf.parent = plant
    lf.location = (math.cos(a) * 0.18 * t, math.sin(a) * 0.18 * t, 0.25 + t * 0.7)
    lf.rotation_euler = (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.7, 0.7), a)
pop(pot, 100, 112); pop(plant, 104, 120)
# lampadaire (arc) qui monte et s'allume
lamp = bpy.data.objects.new('FLOORLAMP', None); sc.collection.objects.link(lamp); lamp.location = (-2.55, 1.7, 0)
cyl('FL_base', 0.16, 0.03, M_black, loc=(0, 0, 0.015)).parent = lamp
cyl('FL_pole', 0.012, 1.5, M_black, loc=(0, 0, 0.765), seg=12).parent = lamp
shade = lathe('FL_shade', [(0.11, 1.42), (0.2, 1.42), (0.2, 1.7), (0.11, 1.7)], M_shade, 48); shade.parent = lamp
bulb = sphere('FL_bulb', 0.04, M_bulb, loc=(0, 0, 1.52)); bulb.parent = lamp
key(lamp, 1, loc=(-2.55, 1.7, -2.0)); key(lamp, 108, loc=(-2.55, 1.7, -2.0)); key(lamp, 124, loc=(-2.55, 1.7, 0))
ease_keys(lamp, {108: ('BACK', 'EASE_OUT')})
lampL = light('POINT', 'L_floorlamp', (-2.55, 1.7, 1.52), 0, size=0.1, color=(1.0, 0.68, 0.38))
for f, e in ((1, 0), (126, 0), (128, 70), (129, 20), (131, 90), (140, 80)):
    lampL.data.energy = e; lampL.data.keyframe_insert('energy', frame=f)
for f, e in ((1, 0), (126, 0), (128, 6), (129, 2), (131, 8), (140, 7)):
    M_shade.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = e * 0.5
    M_shade.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    M_bulb.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = e * 4
    M_bulb.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
# suspension au-dessus de la table, descend du plafond et s'allume
M_pend = pmat('MAT_pendant', base=(0.9, 0.55, 0.3), rough=0.35, metal=0.0)
pend = bpy.data.objects.new('PENDANT', None); sc.collection.objects.link(pend)
cord = cyl('PD_cord', 0.004, 1.0, M_black, loc=(0, 0, 0.5), seg=8); cord.parent = pend
dome = lathe('PD_dome', [(0, 0.18), (0.05, 0.18), (0.2, 0.02), (0.22, 0.0), (0.2, 0.0), (0.18, 0.02), (0.04, 0.16), (0, 0.16)], M_pend, 64)
dome.parent = pend
pbulb = sphere('PD_bulb', 0.045, M_bulb, loc=(0, 0, 0.04)); pbulb.parent = pend
key(pend, 1, loc=(-0.9, 3.0, 3.6)); key(pend, 116, loc=(-0.9, 3.0, 3.6)); key(pend, 132, loc=(-0.9, 3.0, 1.65))
ease_keys(pend, {116: ('BACK', 'EASE_OUT')})
pendL = light('POINT', 'L_pendant', (-0.9, 3.0, 1.6), 0, size=0.08, color=(1.0, 0.66, 0.36))
for f, e in ((1, 0), (134, 0), (136, 110), (137, 30), (139, 120)):
    pendL.data.energy = e; pendL.data.keyframe_insert('energy', frame=f)
pendL.constraints.new('COPY_LOCATION').target = pbulb

# ------------------------------------------------------------------ rideaux devant la baie (s'ouvrent f150-182)
def fcurtain(bm):
    # panneau plissé : ondulation le long de x
    nx, nz = 40, 2
    vs = [[bm.verts.new((i / nx * 1.45, 0.06 * math.sin(i / nx * 1.45 * 2 * math.pi * 5), z * 2.4)) for z in range(nz)] for i in range(nx + 1)]
    for i in range(nx):
        bm.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1]))
cL = obj('CURTAIN_L', mesh_from(fcurtain, 'curtL'), M_curt, loc=(-1.45, 5.82, 0.15))
cR = obj('CURTAIN_R', mesh_from(fcurtain, 'curtR'), M_curt, loc=(1.45, 5.82, 0.15)); cR.scale = (-1, 1, 1)
for o in (cL, cR):
    sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.01
key(cL, 1, loc=(-1.45, 5.82, 0.15), s=(1, 1, 1)); key(cL, 150, loc=(-1.45, 5.82, 0.15), s=(1, 1, 1))
key(cL, 184, loc=(-2.85, 5.82, 0.15), s=(0.28, 1.6, 1))
key(cR, 1, loc=(1.45, 5.82, 0.15), s=(-1, 1, 1)); key(cR, 150, loc=(1.45, 5.82, 0.15), s=(-1, 1, 1))
key(cR, 184, loc=(2.85, 5.82, 0.15), s=(-0.28, 1.6, 1))
ease_keys(cL, {150: ('CUBIC', 'EASE_IN_OUT')}); ease_keys(cR, {150: ('CUBIC', 'EASE_IN_OUT')})
box('CURTAIN_rod', 5.8, 0.03, 0.03, M_black, loc=(0, 5.82, 2.6))

# ------------------------------------------------------------------ chambre (côté droit) : lit fait, oreillers, serviettes, carte
BED = (1.9, 3.9)
bed = bpy.data.objects.new('BED', None); sc.collection.objects.link(bed); bed.location = (BED[0], BED[1], 0)
box('BED_frame', 1.7, 2.1, 0.3, M_oakp, loc=(0, 0, 0.17), bev=0.02).parent = bed
box('BED_head', 1.8, 0.1, 0.9, M_sofa, loc=(0, 1.08, 0.6), bev=0.04, seg=4).parent = bed
box('BED_mattress', 1.6, 2.0, 0.22, M_linen, loc=(0, 0, 0.42), bev=0.06, seg=4).parent = bed
pop(bed, 186, 204)
duvet = box('DUVET', 1.66, 1.4, 0.08, M_linen, bev=0.035, seg=4)
drop(duvet, (BED[0], BED[1] - 0.32, 0.57), 200, 208)
throwb = box('BED_throw', 1.7, 0.45, 0.03, M_throw, bev=0.012)
drop(throwb, (BED[0], BED[1] - 0.6, 0.625), 206, 213)
for k, x in enumerate((-0.4, 0.4)):
    pl = box('PILLOW%d' % k, 0.62, 0.22, 0.4, M_linen, bev=0.07, seg=4); pl.rotation_euler = (math.radians(-20), 0, 0)
    drop(pl, (BED[0] + x, BED[1] + 0.82, 0.74), 208 + 3 * k, 215 + 3 * k)
towels = []
for k in range(2):
    tw = box('TOWEL%d' % k, 0.42, 0.28, 0.06, M_linen if k == 0 else M_cush2, bev=0.025, seg=3)
    drop(tw, (BED[0] + 0.28, BED[1] - 0.2, 0.655 + 0.06 * k), 216 + 3 * k, 222 + 3 * k)
card = box('CARD', 0.24, 0.16, 0.004, M_card)
card.rotation_euler = (0, 0, math.radians(12)); drop(card, (BED[0] - 0.25, BED[1] - 0.62, 0.643), 224, 230, squash=False)
# petit brin d'olivier sur la carte : non — on garde une carte simple, le texte est posé en surimpression vidéo

# table de chevet + lampe
ns = box('NIGHTSTAND', 0.45, 0.4, 0.5, M_oakp, loc=(BED[0] - 1.15, BED[1] + 0.8, 0.25), bev=0.01)
pop(ns, 194, 208)
nl = lathe('NIGHTLAMP', [(0, 0.5), (0.08, 0.5), (0.1, 0.62), (0.04, 0.72), (0.14, 0.74), (0.16, 0.9), (0, 0.9)], M_shade, 40, loc=(BED[0] - 1.15, BED[1] + 0.8, 0))
pop(nl, 204, 216)
nlL = light('POINT', 'L_night', (BED[0] - 1.15, BED[1] + 0.8, 0.84), 0, size=0.06, color=(1.0, 0.66, 0.36))
for f, e in ((1, 0), (218, 0), (220, 40), (221, 12), (223, 45)):
    nlL.data.energy = e; nlL.data.keyframe_insert('energy', frame=f)

# ------------------------------------------------------------------ cadre au-dessus du canapé
M_print = bpy.data.materials.new('MAT_print'); M_print.use_nodes = True
pn, pl_ = M_print.node_tree.nodes, M_print.node_tree.links
ptc = pn.new('ShaderNodeTexCoord'); pd = pn.new('ShaderNodeVectorMath'); pd.operation = 'DISTANCE'; pd.inputs[1].default_value = (0, -0.05, 0.06)
pl_.new(ptc.outputs['Object'], pd.inputs[0])
pst = pn.new('ShaderNodeMath'); pst.operation = 'LESS_THAN'; pst.inputs[1].default_value = 0.17; pl_.new(pd.outputs['Value'], pst.inputs[0])
pz = pn.new('ShaderNodeSeparateXYZ'); pl_.new(ptc.outputs['Object'], pz.inputs[0])
ph = pn.new('ShaderNodeMath'); ph.operation = 'LESS_THAN'; ph.inputs[1].default_value = -0.08; pl_.new(pz.outputs['Z'], ph.inputs[0])
pm1 = pn.new('ShaderNodeMix'); pm1.data_type = 'RGBA'; pm1.inputs[6].default_value = (0.86, 0.8, 0.7, 1); pm1.inputs[7].default_value = (0.62, 0.3, 0.16, 1)
pl_.new(pst.outputs[0], pm1.inputs[0])
pm2 = pn.new('ShaderNodeMix'); pm2.data_type = 'RGBA'; pm2.inputs[7].default_value = (0.2, 0.32, 0.27, 1)
pl_.new(ph.outputs[0], pm2.inputs[0]); pl_.new(pm1.outputs[2], pm2.inputs[6])
pl_.new(pm2.outputs[2], pn['Principled BSDF'].inputs['Base Color']); pn['Principled BSDF'].inputs['Roughness'].default_value = 0.9
fr = box('PRINT_frame', 0.04, 0.72, 0.92, M_black, loc=(-2.98, 3.0, 1.65), bev=0.005)
cv = box('PRINT_canvas', 0.01, 0.62, 0.82, M_print, loc=(-2.955, 3.0, 1.65))
pop(fr, 120, 132); pop(cv, 120, 132)

# ------------------------------------------------------------------ poussière dans le rayon de soleil
M_dust = pmat('MAT_dust', base=(1, 0.8, 0.5), emit=(1, 0.75, 0.45), estr=2.5)
for k in range(60):
    p = sphere('DUST%d' % k, rnd.uniform(0.0018, 0.0035), M_dust, u=6, v=4)
    x0, y0, z0 = rnd.uniform(-1.2, 1.2), rnd.uniform(3.6, 5.6), rnd.uniform(0.4, 2.3)
    p.visible_shadow = False; p.visible_diffuse = False; p.visible_glossy = False
    key(p, 1, loc=(x0, y0, z0)); key(p, FR, loc=(x0 + rnd.uniform(-0.2, 0.2), y0 + rnd.uniform(-0.2, 0.2), z0 + rnd.uniform(-0.25, 0.1)))
    key(p, 1, s=0.0001); key(p, 160, s=0.0001); key(p, 186, s=1)
    for fc in ([fc for fc in (p.animation_data.action.fcurves if hasattr(p.animation_data.action, 'fcurves') else [])]):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ------------------------------------------------------------------ caméra : de la serrure jusqu'au salon, puis la baie, puis le lit
cd = bpy.data.cameras.new('CAM'); cd.lens = 24; cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8; cd.sensor_width = 36
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt); cd.dof.focus_object = tgt
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
cd.lens = 50; cd.keyframe_insert('lens', frame=1); cd.keyframe_insert('lens', frame=34); cd.lens = 24; cd.keyframe_insert('lens', frame=64)
def ck(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
ck(1, (0.62, -0.62, 1.02), (0.36, -0.05, 0.9))     # macro sur la serrure : la clé entre
ck(34, (0.45, -0.75, 1.08), (0.3, -0.04, 0.92))    # la clé tourne
ck(64, (0.0, -1.35, 1.5), (-0.2, 2.5, 1.0))        # la porte s'ouvre : on voit l'intérieur
ck(96, (0.15, 0.7, 1.45), (-1.4, 3.0, 0.45))       # on entre : tapis, canapé
ck(126, (0.2, 1.4, 1.25), (-1.9, 2.4, 1.0))        # le lampadaire monte et s'allume
ck(146, (0.3, 2.2, 1.35), (0.0, 6.0, 1.35))        # face aux rideaux
ck(186, (0.05, 3.7, 1.3), (0.15, 7.5, 1.05))       # les rideaux s'ouvrent : coucher de soleil
ck(206, (0.2, 2.6, 1.6), (1.8, 4.0, 0.55))         # on se tourne vers le lit
ck(238, (0.75, 2.35, 1.4), (1.75, 3.85, 0.62))    # gros plan : oreillers, serviettes, carte
ck(FR, (-0.35, 0.55, 1.95), (0.2, 4.0, 0.7))       # plan large final
ease_keys(cam, {k: ('SINE', 'EASE_IN_OUT') for k in (1, 34, 64, 96, 126, 146, 186, 206, 238)})
ease_keys(tgt, {k: ('SINE', 'EASE_IN_OUT') for k in (1, 34, 64, 96, 126, 146, 186, 206, 238)})
