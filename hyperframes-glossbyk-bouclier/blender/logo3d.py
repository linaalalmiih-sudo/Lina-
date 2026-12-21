"""GLOSS BY K — fin de campagne Mirror 72H. Vertical 9:16, 24 i/s, 96 images (4 s).
Le tube Mirror 72H, lancé par la mannequin, arrive en tournoyant et se pose ; derrière lui un disque chocolat
laqué à liseré or s'élève et le logo GLOSS BY K en lettres or en relief s'allume, un reflet passe sur l'or.
Rendu : python render.py logo3d.py <dossier> [images] [pct]"""
import bpy, bmesh, math, os, sys
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import reset, pmat, light, ease_keys, card

FR = 96
sc = reset(FR, fps=24, res=(720, 1280))
c = sc.cycles
c.samples = 24; c.adaptive_threshold = 0.03
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.9, 0.55, 0.6, 1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.12
FONT = os.environ.get('GBK_FONT', '/tmp/claude-0/s/554328139368/scratchpad/Montserrat-500.ttf')
FONT_L = os.environ.get('GBK_FONT_L', '/tmp/claude-0/s/554328139368/scratchpad/Montserrat-300.ttf')

def obj(name, me, mat=None, loc=(0, 0, 0), smooth=True):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = loc
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o
def mesh_from(fn, name):
    bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me
def key(o, f, loc=None, rot=None, s=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if s is not None: o.scale = (s, s, s); o.keyframe_insert('scale', frame=f)

# ------------------------------------------------------------------ matières
M_pink = pmat('MAT_pink', base=(0.78, 0.36, 0.43), rough=0.6)
M_tube = pmat('MAT_tube', base=(0.085, 0.045, 0.036), metal=0.75, rough=0.3, coat=1.0)      # brun prune métallisé nacré
M_label = pmat('MAT_label', base=(0.032, 0.017, 0.013), metal=0.55, rough=0.34, coat=0.8)  # étiquette plus foncée
M_silver = pmat('MAT_silver', base=(0.92, 0.9, 0.88), metal=0.85, rough=0.28)                 # lettrage blanc argenté
M_tube.node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value = 0.05
M_cap = pmat('MAT_cap', base=(0.012, 0.01, 0.009), rough=0.35, coat=0.5)
M_gold = pmat('MAT_gold', base=(1.0, 0.74, 0.4), metal=1.0, rough=0.16)
M_gold_print = pmat('MAT_gold_print', base=(0.9, 0.68, 0.38), metal=0.9, rough=0.3)
M_disc = pmat('MAT_disc', base=(0.035, 0.015, 0.009), rough=0.2, coat=1.0)
M_disc.node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value = 0.02

# ------------------------------------------------------------------ fond rose (studio) + sol
def fcyc(bm):
    # cyclo : sol qui remonte en mur derrière le disque (+Y)
    rows = [(-20, 0), (2.0, 0)] + [(2.0 + 3 * math.sin(i / 23 * math.pi / 2), 3 - 3 * math.cos(i / 23 * math.pi / 2)) for i in range(1, 24)] + [(5.0, 14)]
    vs = [[bm.verts.new((x, y, z)) for x in (-14, 14)] for (y, z) in rows]
    for a, b in zip(vs[:-1], vs[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
obj('CYC', mesh_from(fcyc, 'cyc'), M_pink)

# ------------------------------------------------------------------ disque logo laqué + liseré or
DZ, DR = 2.9, 1.35
disc = bpy.data.objects.new('DISC_ROOT', None); sc.collection.objects.link(disc)
def fdisc(bm):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=128, radius1=DR, radius2=DR, depth=0.12)
d = obj('DISC', mesh_from(fdisc, 'disc'), M_disc); d.parent = disc; d.rotation_euler = (math.pi / 2, 0, 0)
bv = d.modifiers.new('bev', 'BEVEL'); bv.width = 0.03; bv.segments = 4
bpy.ops.mesh.primitive_torus_add(major_radius=DR * 0.965, minor_radius=0.014, major_segments=160, minor_segments=12)
ring = bpy.context.active_object; ring.name = 'RING'; ring.data.materials.append(M_gold); ring.parent = disc
ring.rotation_euler = (math.pi / 2, 0, 0); ring.location = (0, -0.075, 0)
for p in ring.data.polygons: p.use_smooth = True
bpy.ops.mesh.primitive_torus_add(major_radius=DR + 0.005, minor_radius=0.03, major_segments=160, minor_segments=12)
rim = bpy.context.active_object; rim.name = 'RIM'; rim.data.materials.append(M_gold); rim.parent = disc; rim.rotation_euler = (math.pi / 2, 0, 0)
for p in rim.data.polygons: p.use_smooth = True

def text3d(name, body, font, size, extrude, mat, loc, spacing=1.0, parent=None):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.font = bpy.data.fonts.load(font)
    cu.size = size; cu.extrude = extrude; cu.bevel_depth = extrude * 0.35; cu.bevel_resolution = 3
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.space_character = spacing
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); cu.materials.append(mat)
    o.rotation_euler = (math.pi / 2, 0, 0); o.location = loc
    if parent: o.parent = parent
    return o
logo = text3d('LOGO', 'GLOSS BY K', FONT, 0.36, 0.035, M_gold, (0, -0.085, 0.06), 1.12, disc)
tag = text3d('TAG', 'MIRROR 72H', FONT_L, 0.11, 0.006, M_gold_print, (0, -0.066, -0.32), 1.6, disc)

# disque : arrive du fond (f30-58), logo et sous-titre apparaissent par l'échelle
key(disc, 1, loc=(0, -1.5, DZ - 0.25), rot=(0, 0, 0), s=0.0001); key(disc, 28, s=0.0001, loc=(0, -1.5, DZ - 0.25))
key(disc, 52, loc=(0, -1.5, DZ), s=1.0); key(disc, FR, loc=(0, -1.5, DZ + 0.06), s=1.02)
ease_keys(disc, {28: ('BACK', 'EASE_OUT'), 52: ('SINE', 'EASE_IN_OUT')})
for o, f0 in ((logo, 38), (tag, 48)):
    key(o, 1, s=0.0001); key(o, f0, s=0.0001); key(o, f0 + 12, s=1.0)
    ease_keys(o, {f0: ('BACK', 'EASE_OUT')})

# ------------------------------------------------------------------ tube Mirror 72H (loft rond -> soudure plate)
TH = 1.7
def tube_sec(t, th):
    # t = 0 au bouchon, 1 à la soudure
    rx = 0.25 + 0.1 * t ** 1.4; rz = 0.22 * (1 - t ** 1.8) + 0.012
    return (rx * math.cos(th), rz * math.sin(th))
def ftube(bm):
    N, R = 60, 48
    rings = []
    for i in range(N):
        t = i / (N - 1); y = t * TH
        rings.append([bm.verts.new((*(lambda p: (p[0], y, p[1]))(tube_sec(t, 2 * math.pi * k / R)),)) for k in range(R)])
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(R): bm.faces.new((a[k], a[(k + 1) % R], b[(k + 1) % R], b[k]))
    for ring_, yy in ((rings[0], 0), (rings[-1], TH)):
        cen = bm.verts.new((0, yy, 0))
        for k in range(R): bm.faces.new((ring_[k], ring_[(k + 1) % R], cen))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
tube = bpy.data.objects.new('TUBE', None); sc.collection.objects.link(tube)
body = obj('TUBE_body', mesh_from(ftube, 'tube'), M_tube); body.parent = tube
body.rotation_euler = (math.pi / 2, 0, 0)          # axe du tube vertical (Y -> Z), bouchon en bas
body.location = (0, 0, 0.32)
sub = body.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
def fcap(bm):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=0.24, radius2=0.25, depth=0.32)
cap = obj('CAP', mesh_from(fcap, 'cap'), M_cap, loc=(0, 0, 0.16)); cap.parent = tube
cb = cap.modifiers.new('bev', 'BEVEL'); cb.width = 0.03; cb.segments = 4
# soudure striée
seal_bm = bmesh.new(); bmesh.ops.create_cube(seal_bm, size=1); bmesh.ops.scale(seal_bm, vec=(0.72, 0.035, 0.1), verts=seal_bm.verts)
sme = bpy.data.meshes.new('seal'); seal_bm.to_mesh(sme); seal_bm.free()
seal = obj('SEAL', sme, M_tube, loc=(0, 0, 0.32 + TH + 0.02), smooth=False); seal.parent = tube
# étiquette rectangulaire plus foncée sur la face avant (-Y), comme sur le vrai tube
def flabel(bm):
    N, R, t0, t1, a0, a1 = 40, 32, 0.1, 0.9, 0.2 * math.pi, 0.8 * math.pi
    rows = []
    for i in range(N):
        t = t0 + (t1 - t0) * i / (N - 1); y = t * TH
        row = []
        for k in range(R):
            th = a0 + (a1 - a0) * k / (R - 1); px, pz = tube_sec(t, th)
            row.append(bm.verts.new((px * 1.004, y, pz * 1.004 + 0.0015)))
        rows.append(row)
    for a, b in zip(rows[:-1], rows[1:]):
        for k in range(R - 1): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
label = obj('LABEL', mesh_from(flabel, 'label'), M_label); label.parent = tube
label.rotation_euler = (math.pi / 2, 0, 0); label.location = (0, 0, 0.32)
# inscriptions blanc argenté (et la ligne MICRO-PERLES en or), placées comme sur le vrai tube
for nm, txt, fnt, sz, z, sp, mt in (('T1', 'GLOSS BY K', FONT_L, 0.068, 1.74, 1.15, M_silver), ('T2', 'MIRROR 72h', FONT_L, 0.08, 1.38, 1.05, M_silver),
                                     ('T3', 'ANTI-FRISOTTIS · ANTI-HUMIDITÉ', FONT, 0.024, 1.2, 1.05, M_silver), ('T3b', 'Leave-in · Sans rinçage', FONT_L, 0.024, 1.14, 1.05, M_silver),
                                     ('T4', 'PROTECTION THERMIQUE', FONT, 0.023, 1.03, 1.05, M_silver), ('T4b', 'JUSQU\'À 230°C', FONT, 0.023, 0.98, 1.05, M_silver),
                                     ('T5', 'MICRO - PERLES', FONT_L, 0.024, 0.74, 1.05, M_gold_print), ('T5b', 'D\'AMLA & BIOTINE', FONT_L, 0.024, 0.69, 1.05, M_gold_print),
                                     ('T6', '100 ml', FONT_L, 0.026, 0.5, 1.0, M_silver)):
    t_ = text3d(nm, txt, fnt, sz, 0.002, mt, (0, 0, z), sp, tube)
    tt = (z - 0.32) / TH
    t_.location.y = -(0.22 * (1 - tt ** 1.8) + 0.012) - 0.005
    t_.rotation_euler = (math.pi / 2, 0, 0)

# le tube tournoie depuis le haut à droite (lancé) puis se pose debout, légèrement de trois quarts
key(tube, 1, loc=(2.2, -3.2, 5.4), rot=(1.2, -2.6, 3.4)); key(tube, 30, loc=(0.0, -2.35, 0.0), rot=(0, 0, math.radians(-14)))
key(tube, 36, loc=(0.0, -2.35, 0.05), rot=(0.02, 0, math.radians(-12))); key(tube, 42, loc=(0.0, -2.35, 0.0), rot=(0, 0, math.radians(-12)))
key(tube, FR, loc=(0.0, -2.35, 0.0), rot=(0, 0, math.radians(8)))
ease_keys(tube, {1: ('QUART', 'EASE_OUT'), 30: ('SINE', 'EASE_OUT'), 36: ('SINE', 'EASE_IN_OUT'), 42: ('SINE', 'EASE_IN_OUT')})

# ------------------------------------------------------------------ lumières
key_l = light('AREA', 'KEY', (-2.6, -6.5, 4.8), 520, target=(0, -2, 1.4), size=3.5, color=(1.0, 0.92, 0.88))
fill = light('AREA', 'FILL', (3.2, -5.0, 2.0), 160, target=(0, -2, 1.0), size=3.0, color=(1.0, 0.8, 0.8))
top = light('AREA', 'TOP', (0, -2.5, 7.0), 260, target=(0, -2, 0), size=4.0, color=(1.0, 0.95, 0.9))
for sx in (-1.0, 1.0):
    s_ = card('STRIP%d' % (sx > 0), (0.12, 3.0), (sx * 3.2, -5.0, 2.4), (0, -2, 1.6), color=(1.0, 0.95, 0.88), strength=6.0, glossy=True)
# reflet qui balaye l'or (carte lumineuse qui traverse, vue seulement en reflet)
sweep = card('SWEEP', (0.6, 6.0), (-6, -6.0, 3.0), (0, -1.5, 2.4), color=(1.0, 0.9, 0.7), strength=0.0, glossy=True)
sm = sweep.data.materials[0].node_tree.nodes['Emission'].inputs[1]
for f, v in ((1, 0), (60, 0), (62, 30), (88, 30), (90, 0)): sm.default_value = v; sm.keyframe_insert('default_value', frame=f)
key(sweep, 60, loc=(-6, -6.0, 3.0)); key(sweep, 90, loc=(6, -6.0, 3.0))

# ------------------------------------------------------------------ caméra
cd = bpy.data.cameras.new('CAM'); cd.lens = 50; cd.dof.use_dof = True; cd.dof.aperture_fstop = 4.0
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt); cd.dof.focus_object = tgt
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
def ck(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
ck(1, (0.3, -9.0, 2.5), (0.2, -2.3, 1.9))
ck(40, (0.0, -9.6, 2.3), (0.0, -2.2, 1.95))
ck(FR, (0.0, -10.4, 2.2), (0.0, -2.0, 1.95))
ease_keys(cam, {1: ('SINE', 'EASE_OUT'), 40: ('SINE', 'EASE_IN_OUT')}); ease_keys(tgt, {1: ('SINE', 'EASE_OUT'), 40: ('SINE', 'EASE_IN_OUT')})
