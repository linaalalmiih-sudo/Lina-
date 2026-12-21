"""ICON Luxury (Dubaï) — location de voitures de luxe. Vertical 9:16, 24 i/s, 312 images (13 s).
Showroom sombre couleur chocolat : les bandeaux lumineux s'allument un à un et glissent sur la carrosserie or champagne,
les phares s'allument, la voiture avance, le mur du fond descend et révèle Dubaï la nuit.
La voiture est un modèle imaginaire (aucune marque ni logo de constructeur).
Rendu : python render.py icon_car.py <dossier> [images] [pct]"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import reset, pmat, light, ease_keys, card

FR = 312
sc = reset(FR, fps=24, res=(720, 1280))
c = sc.cycles
c.samples = 16; c.adaptive_threshold = 0.04
c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 3; c.transparent_max_bounces = 4
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.45
sc.view_settings.look = 'AgX - Medium High Contrast'
rnd = random.Random(777)

# ciel de nuit (dégradé selon la hauteur), vu seulement par l'ouverture
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
wn, wl = w.node_tree.nodes, w.node_tree.links
tc = wn.new('ShaderNodeTexCoord'); sp = wn.new('ShaderNodeSeparateXYZ'); wl.new(tc.outputs['Generated'], sp.inputs[0])
rp = wn.new('ShaderNodeValToRGB'); E = rp.color_ramp.elements
E[0].position = 0.0; E[0].color = (0.3, 0.13, 0.06, 1); E[1].position = 0.14; E[1].color = (0.01, 0.015, 0.045, 1)
wl.new(sp.outputs['Z'], rp.inputs[0])
bg = wn['Background']; bg.inputs['Strength'].default_value = 1.0; wl.new(rp.outputs[0], bg.inputs['Color'])

# ------------------------------------------------------------------ outils
def obj(name, me, mat=None, loc=(0, 0, 0), smooth=True):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = loc
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o

def mesh_from(fn, name):
    bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me

def box(name, sx, sy, sz, mat, loc=(0, 0, 0), bev=0.0):
    def fn(bm):
        bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    o = obj(name, mesh_from(fn, name), mat, loc, smooth=False)
    if bev:
        m = o.modifiers.new('bev', 'BEVEL'); m.width = bev; m.segments = 3; m.limit_method = 'NONE'
    return o

def lathe_x(name, prof, mat, seg=64):
    """Profil (r, x) tourné autour de l'axe X (roues)."""
    def fn(bm):
        rings = []
        for r, x in prof:
            if r < 1e-6: rings.append([bm.verts.new((x, 0, 0))])
            else: rings.append([bm.verts.new((x, r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg))) for k in range(seg)])
        for a, b in zip(rings[:-1], rings[1:]):
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1:
                for k in range(seg): bm.faces.new((a[0], b[k], b[(k + 1) % seg]))
            elif len(b) == 1:
                for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[0]))
            else:
                for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return obj(name, mesh_from(fn, name), mat)

def key(o, f, loc=None, rot=None, s=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if s is not None:
        o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.keyframe_insert('scale', frame=f)

def interp(pts, y):
    if y <= pts[0][0]: return pts[0][1]
    for (y0, v0), (y1, v1) in zip(pts[:-1], pts[1:]):
        if y <= y1:
            t = (y - y0) / (y1 - y0); t = t * t * (3 - 2 * t); return v0 + (v1 - v0) * t
    return pts[-1][1]

def emis_key(m, frames_vals, inp='Emission Strength'):
    s = m.node_tree.nodes['Principled BSDF'].inputs[inp]
    for f, v in frames_vals: s.default_value = v; s.keyframe_insert('default_value', frame=f)

# ------------------------------------------------------------------ matières
M_paint = pmat('MAT_paint_champagne', base=(0.62, 0.46, 0.28), metal=0.85, rough=0.3, coat=1.0)
pb = M_paint.node_tree.nodes['Principled BSDF']; pb.inputs['Coat Roughness'].default_value = 0.02
# paillettes métallisées
pn, pl = M_paint.node_tree.nodes, M_paint.node_tree.links
fl = pn.new('ShaderNodeTexVoronoi'); fl.inputs['Scale'].default_value = 900
fbp = pn.new('ShaderNodeBump'); fbp.inputs['Strength'].default_value = 0.08
pl.new(fl.outputs['Distance'], fbp.inputs['Height']); pl.new(fbp.outputs['Normal'], pb.inputs['Normal'])
M_glass = pmat('MAT_glass_tint', base=(0.01, 0.009, 0.008), rough=0.04, coat=1.0)
M_black = pmat('MAT_gloss_black', base=(0.01, 0.01, 0.01), rough=0.18, coat=0.6)
M_matte = pmat('MAT_matte_black', base=(0.002, 0.002, 0.002), rough=0.9)
M_tire = pmat('MAT_tire', base=(0.007, 0.007, 0.007), rough=0.7)
M_rim = pmat('MAT_rim', base=(0.55, 0.53, 0.5), metal=1.0, rough=0.2)
M_gold = pmat('MAT_gold', base=(0.95, 0.72, 0.38), metal=1.0, rough=0.25)
M_drl = pmat('MAT_drl', base=(1, 1, 1), emit=(1.0, 0.93, 0.82), estr=0.0)
M_tail = pmat('MAT_tail', base=(0.3, 0.0, 0.0), emit=(1.0, 0.05, 0.02), estr=0.0)
M_floor = pmat('MAT_floor', base=(0.03, 0.022, 0.018), rough=0.14, coat=0.3)
M_wall = pmat('MAT_wall', base=(0.05, 0.026, 0.016), rough=0.8)
M_road = pmat('MAT_road', base=(0.015, 0.014, 0.014), rough=0.35)

# ------------------------------------------------------------------ carrosserie (loft de sections super-ellipse)
Hpts = [(-2.36, 0.64), (-2.25, 0.84), (-2.0, 0.93), (-1.4, 0.98), (-0.95, 1.05), (-0.35, 1.2), (0.25, 1.19), (0.9, 0.88),
        (1.4, 0.76), (2.0, 0.66), (2.28, 0.56), (2.36, 0.46)]
Wpts = [(-2.36, 0.6), (-2.25, 0.86), (-2.0, 0.97), (-1.4, 1.0), (-0.2, 0.95), (1.4, 0.99), (2.05, 0.9), (2.28, 0.74), (2.36, 0.5)]
Bpts = [(-2.36, 0.42), (-2.2, 0.32), (2.15, 0.3), (2.36, 0.36)]
Kpts = [(-2.36, 0.08), (-1.6, 0.1), (-1.05, 0.44), (0.85, 0.44), (1.25, 0.1), (2.36, 0.08)]
BELT = 0.82
NS, NR = 90, 64
def section_pt(y, th):
    Wd, Ht, zb = interp(Wpts, y), interp(Hpts, y), interp(Bpts, y)
    zc, hh = (Ht + zb) / 2, (Ht - zb) / 2
    cth, sth = math.cos(th), math.sin(th)
    nx = 4.0 if sth > 0 else 6.0
    x = Wd * math.copysign(abs(cth) ** (2 / nx), cth)
    z = zc + hh * math.copysign(abs(sth) ** (2 / nx), sth)
    if z > BELT:
        k = interp(Kpts, y); t = (z - BELT) / max(1e-3, Ht - BELT); x *= 1 - k * t ** 1.4
    return (x, y, z)
def fbody(bm):
    ys = [-2.36 + 4.72 * i / (NS - 1) for i in range(NS)]
    rings = [[bm.verts.new(section_pt(y, 2 * math.pi * k / NR)) for k in range(NR)] for y in ys]
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(NR): bm.faces.new((a[k], a[(k + 1) % NR], b[(k + 1) % NR], b[k]))
    for ring, yy in ((rings[0], ys[0]), (rings[-1], ys[-1])):
        cen = bm.verts.new((0, yy, sum(v.co.z for v in ring) / NR))
        for k in range(NR): bm.faces.new((ring[k], ring[(k + 1) % NR], cen))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
car = bpy.data.objects.new('CAR', None); sc.collection.objects.link(car)
body = obj('CAR_body', mesh_from(fbody, 'body'), M_paint); body.parent = car
body.data.materials.append(M_glass); body.data.materials.append(M_matte)
for p in body.data.polygons:
    cy, cz = p.center.y, p.center.z
    if cz > 0.9 and -1.25 < cy < 0.88 and abs(p.center.x) < 0.9: p.material_index = 1
    elif cz < 0.36: p.material_index = 2
sub = body.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2

# passages de roue (disques noirs mats affleurant la carrosserie) + roues
WHEELS = [(0.9, 1.42), (-0.9, 1.42), (0.9, -1.4), (-0.9, -1.4)]
R = 0.36
wheels = []
for k, (x, y) in enumerate(WHEELS):
    sgn = 1 if x > 0 else -1
    arch = lathe_x('ARCH%d' % k, [(0, 0), (0.44, 0), (0.44, 0.24), (0, 0.24)], M_matte, 48)
    arch.location = (0.72 if sgn > 0 else -0.96, y, R); arch.parent = car
    wh = bpy.data.objects.new('WHEEL%d' % k, None); sc.collection.objects.link(wh); wh.parent = car; wh.location = (0.9 * sgn, y, R)
    tire = lathe_x('TIRE%d' % k, [(0.24, -0.125), (0.33, -0.13), (0.352, -0.11), (R, -0.06), (R, 0.06), (0.352, 0.11), (0.33, 0.13), (0.24, 0.125)], M_tire, 64)
    tire.parent = wh
    rim = lathe_x('RIM%d' % k, [(0.0, 0.1 * sgn), (0.06, 0.1 * sgn), (0.07, 0.115 * sgn), (0.25, 0.1 * sgn), (0.255, 0.07 * sgn), (0.25, -0.1 * sgn), (0, -0.1 * sgn)], M_rim, 64)
    rim.parent = wh
    for s in range(10):
        a = 2 * math.pi * s / 10
        spk = box('SPOKE%d_%d' % (k, s), 0.03, 0.03, 0.19, M_gold if s % 2 == 0 else M_rim, bev=0.006)
        spk.parent = wh; spk.location = (0.11 * sgn, 0.135 * math.sin(a), 0.135 * math.cos(a)); spk.rotation_euler = (-a, 0, 0)
    cal = box('CALIPER%d' % k, 0.05, 0.16, 0.1, M_gold, bev=0.01); cal.parent = car; cal.location = (0.8 * sgn, y - 0.12, R + 0.16)
    wheels.append(wh)

# phares (DRL) et feux arrière : courbes posées sur la surface par lancer de rayons
dg = bpy.context.evaluated_depsgraph_get()
def surface_curve(name, pts_from, direction, mat, depth=0.012):
    pts = []
    for o in pts_from:
        hit, loc, nor, idx = body.ray_cast(Vector(o), Vector(direction), depsgraph=dg)
        if hit: pts.append(loc + nor * 0.006)
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = depth; cu.bevel_resolution = 3
    sp_ = cu.splines.new('POLY'); sp_.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp_.points[i].co = (p.x, p.y, p.z, 1)
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); o.parent = car; cu.materials.append(mat); return o
for sgn in (1, -1):
    surface_curve('DRL%d' % sgn, [(sgn * (0.3 + 0.5 * t), 4.0, 0.6 + 0.05 * t - 0.06 * t * t) for t in [i / 24 for i in range(25)]], (0, -1, 0), M_drl, 0.011)
    surface_curve('DRL_low%d' % sgn, [(sgn * (0.62 + 0.18 * t), 4.0, 0.48 - 0.08 * t) for t in [i / 12 for i in range(13)]], (0, -1, 0), M_drl, 0.008)
surface_curve('INTAKE', [(-0.6 + 1.2 * i / 40, 4.0, 0.4) for i in range(41)], (0, -1, 0), M_black, 0.04)
surface_curve('TAIL', [(-0.86 + 1.72 * i / 60, -4.0, 0.8) for i in range(61)], (0, 1, 0), M_tail, 0.013)
surface_curve('GOLDLINE_R', [(4.0, -2.0 + 3.9 * i / 60, 0.5) for i in range(61)], (-1, 0, 0), M_gold, 0.005)
surface_curve('GOLDLINE_L', [(-4.0, -2.0 + 3.9 * i / 60, 0.5) for i in range(61)], (1, 0, 0), M_gold, 0.005)
emis_key(M_drl, [(1, 0), (64, 0), (66, 30), (67, 5), (69, 40), (72, 26)])
emis_key(M_tail, [(1, 0), (64, 0), (68, 14)])

# la voiture avance (roues qui tournent) puis s'arrête en position héros
key(car, 1, loc=(0, -1.3, 0)); key(car, 112, loc=(0, -1.3, 0)); key(car, 168, loc=(0, 0, 0))
ease_keys(car, {112: ('SINE', 'EASE_IN_OUT')})
for wh in wheels:
    key(wh, 1, rot=(0, 0, 0)); key(wh, 112, rot=(0, 0, 0)); key(wh, 168, rot=(-1.3 / R, 0, 0))
    ease_keys(wh, {112: ('SINE', 'EASE_IN_OUT')})

# ------------------------------------------------------------------ showroom
box('FLOOR', 14, 18, 0.1, M_floor, loc=(0, 1, -0.05))
box('CEIL', 14, 18, 0.1, M_wall, loc=(0, 1, 3.65))
box('WALL_L', 0.1, 18, 3.7, M_wall, loc=(-7, 1, 1.85)); box('WALL_R', 0.1, 18, 3.7, M_wall, loc=(7, 1, 1.85))
box('WALL_F', 14, 0.1, 3.7, M_wall, loc=(0, 10, 1.85))
back = box('WALL_BACK', 14, 0.2, 3.7, M_wall, loc=(0, -8, 1.85))
key(back, 1, loc=(0, -8, 1.85)); key(back, 172, loc=(0, -8, 1.85)); key(back, 214, loc=(0, -8, -1.9))
ease_keys(back, {172: ('CUBIC', 'EASE_IN_OUT')})
# bandeaux lumineux au plafond, allumés un par un
strips = []
for i, x in enumerate((-2.4, -1.2, 0.0, 1.2, 2.4)):
    m = pmat('MAT_strip%d' % i, base=(1, 1, 1), emit=(1.0, 0.9, 0.75), estr=0.0)
    st = box('STRIP%d' % i, 0.07, 7.5, 0.02, m, loc=(x, 0.3, 3.55)); strips.append(st)
    f0 = 6 + i * 7
    emis_key(m, [(1, 0), (f0, 0), (f0 + 1, 40), (f0 + 2, 8), (f0 + 4, 32)])
# grande boîte à lumière au-dessus (vue seulement en reflet) et lumières de contour
for sx in (-0.8, 0.8):
    soft = card('SOFTBOX%d' % (sx > 0), (0.35, 7.0), (sx, 0, 3.4), (sx, 0, 0), color=(1.0, 0.92, 0.8), strength=0.0, glossy=True)
    sm_ = soft.data.materials[0].node_tree.nodes['Emission'].inputs[1]
    for f, v in ((1, 0), (8, 0), (24, 6.0)): sm_.default_value = v; sm_.keyframe_insert('default_value', frame=f)
for sgn in (1, -1):
    cd_ = card('SIDECARD%d' % sgn, (0.5, 5.0), (sgn * 3.2, 0, 1.6), (0, 0, 0.6), color=(1.0, 0.85, 0.65), strength=0.0, glossy=True)
    s_ = cd_.data.materials[0].node_tree.nodes['Emission'].inputs[1]
    for f, v in ((1, 0), (20 + 10 * (sgn > 0), 0), (32 + 10 * (sgn > 0), 4.0)): s_.default_value = v; s_.keyframe_insert('default_value', frame=f)
key_l = light('AREA', 'KEY', (0, 0.5, 3.3), 0, target=(0, 0.5, 0), size=3.0, color=(1.0, 0.85, 0.68), size_y=6)
key_l.visible_glossy = False
for f, v in ((1, 0), (10, 0), (40, 420)): key_l.data.energy = v; key_l.data.keyframe_insert('energy', frame=f)
wl_ = light('AREA', 'WHEELFILL', (2.6, 0.6, 0.6), 0, target=(0.9, 0.2, 0.36), size=1.2, color=(1.0, 0.85, 0.7))
wl_.visible_glossy = True
for f, v in ((1, 0), (90, 0), (104, 90), (170, 90), (190, 40)): wl_.data.energy = v; wl_.data.keyframe_insert('energy', frame=f)
rim_l = light('SPOT', 'RIM', (0, -5.5, 2.2), 0, target=(0, 0, 0.6), size=0.4, angle=50, color=(1.0, 0.7, 0.4))
for f, v in ((1, 120), (172, 120), (214, 600)): rim_l.data.energy = v; rim_l.data.keyframe_insert('energy', frame=f)

# ------------------------------------------------------------------ dehors : route et skyline de Dubaï la nuit
box('ROAD', 600, 300, 0.1, M_road, loc=(0, -150, -0.06))
M_win = bpy.data.materials.new('MAT_buildings'); M_win.use_nodes = True
n, l = M_win.node_tree.nodes, M_win.node_tree.links
b_ = n['Principled BSDF']; b_.inputs['Base Color'].default_value = (0.01, 0.012, 0.02, 1); b_.inputs['Roughness'].default_value = 0.3
tco = n.new('ShaderNodeTexCoord'); brk = n.new('ShaderNodeTexBrick'); brk.inputs['Scale'].default_value = 0.3
brk.inputs['Mortar Size'].default_value = 0.25; brk.inputs['Brick Width'].default_value = 0.9; brk.inputs['Row Height'].default_value = 0.6; brk.offset = 0
brk.inputs['Mortar'].default_value = (0, 0, 0, 1); brk.inputs['Color1'].default_value = (1.0, 0.72, 0.42, 1); brk.inputs['Color2'].default_value = (0.008, 0.007, 0.006, 1)
brk.inputs['Bias'].default_value = 0.55
sxz = n.new('ShaderNodeSeparateXYZ'); l.new(tco.outputs['Object'], sxz.inputs[0])
axy = n.new('ShaderNodeMath'); axy.operation = 'ADD'; l.new(sxz.outputs['X'], axy.inputs[0]); l.new(sxz.outputs['Y'], axy.inputs[1])
cxz = n.new('ShaderNodeCombineXYZ'); l.new(axy.outputs[0], cxz.inputs['X']); l.new(sxz.outputs['Z'], cxz.inputs['Y'])
l.new(cxz.outputs[0], brk.inputs['Vector'])
l.new(brk.outputs['Color'], b_.inputs['Emission Color']); b_.inputs['Emission Strength'].default_value = 2.5
for i in range(38):
    x = rnd.uniform(-150, 150); y = rnd.uniform(-230, -130); hgt = rnd.uniform(15, 70) * (1.5 if abs(x) < 40 else 1)
    wdt = rnd.uniform(8, 16)
    bld = box('BLD%d' % i, wdt, wdt, hgt, M_win, loc=(x, y, hgt / 2 - 0.1)); bld.visible_shadow = False
# la tour la plus haute, effilée
def ftower(bm):
    segs = [(0, 7.0), (60, 5.2), (110, 3.6), (150, 2.2), (180, 1.0), (215, 0.15)]
    rings = []
    for z, r in segs:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / 6 + 0.3), r * math.sin(2 * math.pi * k / 6 + 0.3), z)) for k in range(6)])
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(6): bm.faces.new((a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k]))
tw = obj('TOWER', mesh_from(ftower, 'tower'), M_win, loc=(-30, -270, 0), smooth=False); tw.scale = (1.6, 1.6, 1.5); tw.visible_shadow = False
for i in range(40):
    bl = box('STREETL%d' % i, 0.15, 0.15, 0.15, M_drl, loc=(rnd.choice((-6, 6)) + rnd.uniform(-0.5, 0.5), -12 - i * 2.2, 5.0))
    bl.visible_shadow = False
emis_key(M_drl, [(1, 0), (64, 0), (66, 30), (67, 5), (69, 40), (72, 26)])

# ------------------------------------------------------------------ caméra
cd = bpy.data.cameras.new('CAM'); cd.lens = 45; cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.2
cd.dof.keyframe_insert('aperture_fstop', frame=180); cd.dof.aperture_fstop = 8.0; cd.dof.keyframe_insert('aperture_fstop', frame=215)
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt); cd.dof.focus_object = tgt
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
def ck(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
ck(1, (1.45, -3.6, 0.7), (1.0, -2.3, 0.62))      # au ras de l'aile arrière, les bandeaux s'allument
ck(50, (1.5, -0.4, 0.72), (0.95, 0.5, 0.6))      # on glisse le long du flanc
ck(76, (0.85, 1.85, 0.52), (0.45, 0.75, 0.58))   # phare qui s'allume
ck(110, (2.35, -0.55, 0.48), (0.95, 0.12, 0.38)) # roue avant : la voiture démarre
ck(150, (2.45, 0.7, 0.45), (0.95, 1.32, 0.4))
ck(196, (0.0, 6.2, 1.45), (0.0, -0.2, 0.75))     # face avant, le mur descend : Dubaï
ck(246, (-3.1, 4.1, 0.85), (0.0, -0.3, 0.6))
ck(FR, (3.3, 4.7, 1.1), (0.0, -0.5, 0.62))       # plan héros trois quarts
ease_keys(cam, {k: ('SINE', 'EASE_IN_OUT') for k in (1, 50, 76, 110, 150, 196, 246)})
ease_keys(tgt, {k: ('SINE', 'EASE_IN_OUT') for k in (1, 50, 76, 110, 150, 196, 246)})
