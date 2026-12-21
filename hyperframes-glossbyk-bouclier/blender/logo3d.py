"""GLOSS BY K — fin de campagne Mirror 72H, rendu produit réaliste. Vertical 9:16, 24 i/s, 96 images (4 s).
Studio brun chocolat, sol laqué qui reflète. Le vrai tube Mirror 72H (forme, étiquette foncée, lettrage blanc argenté,
ligne MICRO-PERLES or, bouchon clapet noir, soudure striée) arrive en tournoyant et se pose ; derrière lui le disque
logo laqué à liseré or s'élève, GLOSS BY K en or en relief, un reflet balaie l'or et le tube.
L'impression du tube est une texture (tube_tex.py), enroulée par longueur d'arc comme un vrai manchon.
Rendu : python render.py logo3d.py <dossier> [images] [pct]"""
import bpy, bmesh, math, os, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import reset, pmat, light, ease_keys, card

FR = 96
sc = reset(FR, fps=24, res=(720, 1280))
c = sc.cycles
c.samples = 36; c.adaptive_threshold = 0.025; c.glossy_bounces = 8
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.35, 0.2, 0.13, 1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.05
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
def bsdf(m): return m.node_tree.nodes['Principled BSDF']

# ------------------------------------------------------------------ matières
M_bg = pmat('MAT_studio', base=(0.2, 0.095, 0.055), rough=0.5, coat=1.0)           # brun caramel, sol laqué
bsdf(M_bg).inputs['Coat Roughness'].default_value = 0.12
M_cap = pmat('MAT_cap', base=(0.012, 0.011, 0.01), rough=0.2, coat=0.4)              # plastique noir brillant
M_gold = pmat('MAT_gold', base=(1.0, 0.74, 0.4), metal=1.0, rough=0.15)
M_gold_print = pmat('MAT_gold_print', base=(0.9, 0.68, 0.38), metal=0.9, rough=0.3)
M_disc = pmat('MAT_disc', base=(0.028, 0.012, 0.007), rough=0.2, coat=1.0)
bsdf(M_disc).inputs['Coat Roughness'].default_value = 0.02

def tube_material(name, ribs=False):
    """Brun prune métallisé nacré + impression (texture) ; micro-paillettes ; stries pour la soudure."""
    m = pmat(name, base=(0.3, 0.165, 0.14), metal=0.85, rough=0.3, coat=1.0)
    nt = m.node_tree; b = bsdf(m); b.inputs['Coat Roughness'].default_value = 0.06
    if not ribs:
        col = nt.nodes.new('ShaderNodeTexImage'); col.image = bpy.data.images.load(os.path.join(HERE, 'tex', 'tube_col.png')); col.extension = 'EXTEND'
        rm = nt.nodes.new('ShaderNodeTexImage'); rm.image = bpy.data.images.load(os.path.join(HERE, 'tex', 'tube_rm.png')); rm.extension = 'EXTEND'
        rm.image.colorspace_settings.name = 'Non-Color'
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(col.outputs['Color'], b.inputs['Base Color']); nt.links.new(rm.outputs['Color'], sep.inputs[0])
        nt.links.new(sep.outputs[0], b.inputs['Metallic']); nt.links.new(sep.outputs[1], b.inputs['Roughness'])
    tc = nt.nodes.new('ShaderNodeTexCoord'); bump = nt.nodes.new('ShaderNodeBump')
    if ribs:      # stries verticales de la soudure
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 60
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector']); nt.links.new(wv.outputs['Fac'], bump.inputs['Height'])
        bump.inputs['Strength'].default_value = 0.6
    else:         # nacre : micro-paillettes
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 1
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], bump.inputs['Height'])
        bump.inputs['Strength'].default_value = 0.04
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m
M_tube = tube_material('MAT_tube'); M_seal = tube_material('MAT_seal', ribs=True)
bsdf(M_seal).inputs['Base Color'].default_value = (0.11, 0.06, 0.05, 1); bsdf(M_seal).inputs['Roughness'].default_value = 0.42
bsdf(M_seal).inputs['Coat Weight'].default_value = 0.0

# ------------------------------------------------------------------ studio brun : cyclo sol -> mur
def fcyc(bm):
    rows = [(-20, 0), (2.0, 0)] + [(2.0 + 3 * math.sin(i / 23 * math.pi / 2), 3 - 3 * math.cos(i / 23 * math.pi / 2)) for i in range(1, 24)] + [(5.0, 14)]
    vs = [[bm.verts.new((x, y, z)) for x in (-14, 14)] for (y, z) in rows]
    for a, b in zip(vs[:-1], vs[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
obj('CYC', mesh_from(fcyc, 'cyc'), M_bg)

# ------------------------------------------------------------------ disque logo laqué + liseré or
DZ, DR = 2.95, 1.35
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
logo = text3d('LOGO', 'GLOSS BY K', FONT, 0.36, 0.035, M_gold, (0, -0.085, 0.14), 1.12, disc)
tag = text3d('TAG', 'MIRROR 72H', FONT_L, 0.11, 0.006, M_gold_print, (0, -0.066, -0.2), 1.6, disc)

key(disc, 1, loc=(0, -1.5, DZ - 0.25), rot=(0, 0, 0), s=0.0001); key(disc, 28, s=0.0001, loc=(0, -1.5, DZ - 0.25))
key(disc, 52, loc=(0, -1.5, DZ), s=1.0); key(disc, FR, loc=(0, -1.5, DZ + 0.06), s=1.02)
ease_keys(disc, {28: ('BACK', 'EASE_OUT'), 52: ('SINE', 'EASE_IN_OUT')})
for o, f0 in ((logo, 38), (tag, 48)):
    key(o, 1, s=0.0001); key(o, f0, s=0.0001); key(o, f0 + 12, s=1.0)

# ------------------------------------------------------------------ le tube Mirror 72H
CAPH, SH, TH = 0.3, 0.07, 1.7          # bouchon, épaule arrondie, corps (TH : identique à tube_tex.py)
def rx(t): return 0.29 + 0.125 * t
def rz(t): return 0.27 * (1 - t) ** 0.85 + 0.014
def ftube(bm):
    R = 96; prof = []                  # (y, demi-largeur, demi-épaisseur, v)
    for i in range(10):                # épaule arrondie : du bouchon (r 0.245) au corps rond (r 0.29)
        a = i / 9; r = 0.245 + 0.045 * math.sin(a * math.pi / 2); prof.append((SH * a, r, r * (1 - 0.02 * a), 0.0))
    for i in range(1, 90):
        t = i / 89; prof.append((SH + t * TH, rx(t), rz(t), t))
    uv = bm.loops.layers.uv.new('UVMap'); rings = []
    for (y, ax, az, v) in prof:        # θ part du dos (-π/2) : la couture UV est cachée derrière
        rings.append([bm.verts.new((ax * math.cos(-math.pi / 2 + 2 * math.pi * k / R), y, az * math.sin(-math.pi / 2 + 2 * math.pi * k / R))) for k in range(R)])
    for j, (a, b) in enumerate(zip(rings[:-1], rings[1:])):
        va, vb = prof[j][3], prof[j + 1][3]
        for k in range(R):
            f = bm.faces.new((a[k], a[(k + 1) % R], b[(k + 1) % R], b[k]))
            u0, u1 = k / R, (k + 1) / R
            for lp, (u, v) in zip(f.loops, ((u0, va), (u1, va), (u1, vb), (u0, vb))): lp[uv].uv = (u, v)
    for ring_, yy in ((rings[0], 0), (rings[-1], prof[-1][0])):
        cen = bm.verts.new((0, yy, 0))
        for k in range(R): bm.faces.new((ring_[k], ring_[(k + 1) % R], cen))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
tube = bpy.data.objects.new('TUBE', None); sc.collection.objects.link(tube)
body = obj('TUBE_body', mesh_from(ftube, 'tube'), M_tube); body.parent = tube
body.rotation_euler = (math.pi / 2, 0, 0); body.location = (0, 0, CAPH)   # z local (face imprimée) -> -Y monde, face caméra
# bouchon clapet noir
def fcap(bm):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=0.25, radius2=0.245, depth=CAPH)
cap = obj('CAP', mesh_from(fcap, 'cap'), M_cap, loc=(0, 0, CAPH / 2)); cap.parent = tube
cb = cap.modifiers.new('bev', 'BEVEL'); cb.width = 0.035; cb.segments = 5
bpy.ops.mesh.primitive_torus_add(major_radius=0.251, minor_radius=0.004, major_segments=96, minor_segments=8, location=(0, 0, 0.085))
seam = bpy.context.active_object; seam.data.materials.append(pmat('MAT_seam', base=(0.002, 0.002, 0.002), rough=0.6)); seam.parent = tube
# soudure striée
top = SH + TH + CAPH
seal_bm = bmesh.new(); bmesh.ops.create_cube(seal_bm, size=1); bmesh.ops.scale(seal_bm, vec=(2 * rx(1) + 0.03, 0.034, 0.13), verts=seal_bm.verts)
sme = bpy.data.meshes.new('seal'); seal_bm.to_mesh(sme); seal_bm.free()
seal = obj('SEAL', sme, M_seal, loc=(0, 0, top + 0.055), smooth=False); seal.parent = tube
sb = seal.modifiers.new('bev', 'BEVEL'); sb.width = 0.012; sb.segments = 3

# le tube tournoie depuis le haut à droite (lancé) puis se pose debout, légèrement de trois quarts
key(tube, 1, loc=(2.2, -3.2, 5.4), rot=(1.2, -2.6, 3.4)); key(tube, 30, loc=(0.0, -2.35, 0.0), rot=(0, 0, math.radians(-14)))
key(tube, 36, loc=(0.0, -2.35, 0.05), rot=(0.02, 0, math.radians(-12))); key(tube, 42, loc=(0.0, -2.35, 0.0), rot=(0, 0, math.radians(-10)))
key(tube, FR, loc=(0.0, -2.35, 0.0), rot=(0, 0, math.radians(5)))
ease_keys(tube, {1: ('QUART', 'EASE_OUT'), 30: ('SINE', 'EASE_OUT'), 36: ('SINE', 'EASE_IN_OUT'), 42: ('SINE', 'EASE_IN_OUT')})

# ------------------------------------------------------------------ éclairage photo produit
key_l = light('AREA', 'KEY', (-2.8, -6.2, 4.2), 420, target=(0, -2.3, 1.3), size=3.0, color=(1.0, 0.93, 0.86)); key_l.visible_glossy = False
light('AREA', 'FILL', (3.4, -5.6, 1.6), 90, target=(0, -2.3, 1.0), size=2.5, color=(1.0, 0.86, 0.78))
top_l = light('AREA', 'TOP', (0, -2.6, 6.5), 180, target=(0, -2.3, 0), size=3.0, color=(1.0, 0.95, 0.9)); top_l.visible_glossy = False
card('SOFTBOX', (1.2, 0.5), (-2.2, -6.0, 3.6), (0, -2.3, 1.6), color=(1.0, 0.95, 0.9), strength=6.0, glossy=True)   # petit reflet net
card('REFLECTOR', (7.0, 3.5), (0, -14.0, 10.2), (0, -1.5, 2.9), color=(1.0, 0.82, 0.55), strength=2.2, glossy=True)   # réflecteur chaud derrière la caméra : fait briller l'or
for sx in (-1.0, 1.0):   # bandes verticales : liserés de lumière sur les bords du tube
    light('AREA', 'STRIP%d' % (sx > 0), (sx * 2.0, -3.4, 1.3), 140, target=(0, -2.35, 1.1), size=0.25, size_y=3.2, color=(1.0, 0.95, 0.9))
    card('RSTRIP%d' % (sx > 0), (0.18, 3.4), (sx * 2.4, -4.6, 1.4), (0, -2.35, 1.2), color=(1.0, 0.95, 0.88), strength=9.0, glossy=True)
light('SPOT', 'HALO', (0, 0.6, 0.3), 1500, target=(0, 5, 3.6), size=1.5, angle=70, color=(1.0, 0.7, 0.45))   # halo chaud sur le mur
light('AREA', 'RIM', (0, 1.5, 4.0), 160, target=(0, -2.3, 1.6), size=2.0, color=(1.0, 0.82, 0.6))           # contre-jour
sweep = card('SWEEP', (0.5, 6.0), (-6, -6.0, 2.6), (0, -2.0, 2.0), color=(1.0, 0.9, 0.72), strength=0.0, glossy=True)
sm = sweep.data.materials[0].node_tree.nodes['Emission'].inputs[1]
for f, v in ((1, 0), (60, 0), (62, 28), (88, 28), (90, 0)): sm.default_value = v; sm.keyframe_insert('default_value', frame=f)
key(sweep, 60, loc=(-6, -6.0, 2.6)); key(sweep, 90, loc=(6, -6.0, 2.6))

# ------------------------------------------------------------------ caméra (légère contre-plongée, focale produit)
cd = bpy.data.cameras.new('CAM'); cd.lens = 58; cd.dof.use_dof = True; cd.dof.aperture_fstop = 5.6
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt)
foc = bpy.data.objects.new('CAM_focus', None); sc.collection.objects.link(foc); foc.location = (0, -2.35, 1.2); cd.dof.focus_object = foc
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
def ck(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
ck(1, (0.3, -10.2, 2.0), (0.15, -2.3, 1.8))
ck(40, (0.0, -10.8, 1.55), (0.0, -2.2, 1.66))
ck(FR, (0.0, -11.3, 1.45), (0.0, -2.1, 1.62))
ease_keys(cam, {1: ('SINE', 'EASE_OUT'), 40: ('SINE', 'EASE_IN_OUT')}); ease_keys(tgt, {1: ('SINE', 'EASE_OUT'), 40: ('SINE', 'EASE_IN_OUT')})
