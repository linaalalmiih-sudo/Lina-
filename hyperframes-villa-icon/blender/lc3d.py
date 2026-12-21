"""LUXURY CONCIERGE — logo 3D de fin (logo réel du client, tex/lc_*.png). Vertical 9:16, 24 i/s, 96 images (4 s), rendu Cycles réaliste.
Studio chocolat, sol laqué, poussière d'or (bokeh). Le disque laqué pivote face caméra, un anneau d'or se trace,
puis le logo du client se révèle en or en relief par un balayage lumineux en diagonale ; un reflet balaie l'or à la fin.
Rendu : python render.py icon3d.py <dossier> [images] [pct]"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import reset, pmat, light, ease_keys, card

FR = 96
sc = reset(FR, fps=24, res=(720, 1280))
c = sc.cycles
c.samples = 40; c.adaptive_threshold = 0.025; c.glossy_bounces = 8
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (1.0, 0.72, 0.45, 1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.16
SERIF = os.environ.get('ICON_SERIF', '/tmp/claude-0/s/554328139368/scratchpad/bodoni-moda-latin-500-normal.ttf')
SANS = os.environ.get('ICON_SANS', '/tmp/claude-0/s/554328139368/scratchpad/Montserrat-300.ttf')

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
    if s is not None: o.scale = s if isinstance(s, tuple) else (s, s, s); o.keyframe_insert('scale', frame=f)
def bsdf(m): return m.node_tree.nodes['Principled BSDF']

# ------------------------------------------------------------------ matières
M_bg = pmat('MAT_studio', base=(0.07, 0.032, 0.019), rough=0.55, coat=1.0)
bsdf(M_bg).inputs['Coat Roughness'].default_value = 0.1
_nt = M_bg.node_tree; _g = _nt.nodes.new('ShaderNodeNewGeometry'); _sx = _nt.nodes.new('ShaderNodeSeparateXYZ')
_lt = _nt.nodes.new('ShaderNodeMath'); _lt.operation = 'LESS_THAN'; _lt.inputs[1].default_value = 0.25
_nt.links.new(_g.outputs['Position'], _sx.inputs[0]); _nt.links.new(_sx.outputs['Z'], _lt.inputs[0]); _nt.links.new(_lt.outputs[0], bsdf(M_bg).inputs['Coat Weight'])   # sol laqué, mur mat
M_disc = pmat('MAT_laque', base=(0.03, 0.012, 0.007), rough=0.25, coat=1.0)
bsdf(M_disc).inputs['Coat Roughness'].default_value = 0.015
M_gold = pmat('MAT_or', base=(1.0, 0.78, 0.5), metal=1.0, rough=0.1)
M_gold_s = pmat('MAT_or_satin', base=(0.95, 0.72, 0.44), metal=1.0, rough=0.3)
M_dust = pmat('MAT_poussiere', base=(1, 0.8, 0.5), emit=(1.0, 0.66, 0.3), estr=3.5)

# ------------------------------------------------------------------ studio : cyclo sol -> mur
def fcyc(bm):
    rows = [(-30, 0), (3.0, 0)] + [(3.0 + 3 * math.sin(i / 23 * math.pi / 2), 3 - 3 * math.cos(i / 23 * math.pi / 2)) for i in range(1, 24)] + [(6.0, 16)]
    vs = [[bm.verts.new((x, y, z)) for x in (-16, 16)] for (y, z) in rows]
    for a, b in zip(vs[:-1], vs[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
obj('CYC', mesh_from(fcyc, 'cyc'), M_bg)

# ------------------------------------------------------------------ disque laqué
DZ, DR = 2.3, 1.6
root = bpy.data.objects.new('LOGO_ROOT', None); sc.collection.objects.link(root)
def fdisc(bm):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=160, radius1=DR, radius2=DR, depth=0.14)
d = obj('DISC', mesh_from(fdisc, 'disc'), M_disc); d.parent = root; d.rotation_euler = (math.pi / 2, 0, 0)
bv = d.modifiers.new('bev', 'BEVEL'); bv.width = 0.04; bv.segments = 5
bpy.ops.mesh.primitive_torus_add(major_radius=DR + 0.006, minor_radius=0.034, major_segments=192, minor_segments=14)
rim = bpy.context.active_object; rim.name = 'RIM'; rim.data.materials.append(M_gold); rim.parent = root; rim.rotation_euler = (math.pi / 2, 0, 0)
for p in rim.data.polygons: p.use_smooth = True

# anneau d'or qui se trace (courbe avec épaisseur, bevel_factor_end animé)
cu = bpy.data.curves.new('RING', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.012; cu.bevel_resolution = 4
sp = cu.splines.new('POLY'); N = 193; sp.points.add(N - 1)
for i in range(N):
    a = math.pi / 2 - 2 * math.pi * i / (N - 1)        # part du haut, sens horaire
    sp.points[i].co = (DR * 0.955 * math.cos(a), 0, DR * 0.955 * math.sin(a), 1)
ring = bpy.data.objects.new('RING', cu); sc.collection.objects.link(ring); cu.materials.append(M_gold); ring.parent = root
ring.location = (0, -0.085, 0)
cu.bevel_factor_mapping_end = 'SPLINE'
for f, v in ((1, 0.0), (14, 0.0), (54, 1.0)): cu.bevel_factor_end = v; cu.keyframe_insert('bevel_factor_end', frame=f)

# ------------------------------------------------------------------ logo LUXURY CONCIERGE (logo réel du client) en or sur la laque
TEX = os.path.join(HERE, 'tex')
LS = DR * 0.92
def fdec(bm):
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)): bm.verts.new((x * LS, y * LS, 0))
    bm.faces.new(bm.verts)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops: l[uv].uv = ((l.vert.co.x / LS + 1) / 2, (l.vert.co.y / LS + 1) / 2)
M_dec = bpy.data.materials.new('MAT_logo'); M_dec.use_nodes = True
nt = M_dec.node_tree; N = nt.nodes; L = nt.links.new
out = N['Material Output']; pb = N['Principled BSDF']
pb.inputs['Metallic'].default_value = 1.0; pb.inputs['Roughness'].default_value = 0.13
tc = N.new('ShaderNodeTexCoord')
im_m = N.new('ShaderNodeTexImage'); im_m.image = bpy.data.images.load(os.path.join(TEX, 'lc_mask.png')); im_m.image.colorspace_settings.name = 'Non-Color'
im_c = N.new('ShaderNodeTexImage'); im_c.image = bpy.data.images.load(os.path.join(TEX, 'lc_col.png'))
L(tc.outputs['UV'], im_m.inputs[0]); L(tc.outputs['UV'], im_c.inputs[0])
def math_(op, a=None, b=None):
    m = N.new('ShaderNodeMath'); m.operation = op
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): m.inputs[i].default_value = v
        else: L(v, m.inputs[i])
    return m.outputs[0]
sep = N.new('ShaderNodeSeparateXYZ'); L(tc.outputs['UV'], sep.inputs[0])
# balayage de révélation en diagonale (haut-gauche -> bas-droite)
g = math_('MULTIPLY', math_('ADD', sep.outputs['X'], math_('SUBTRACT', 1.0, sep.outputs['Y'])), 0.5)
rv = N.new('ShaderNodeValue'); rv.name = 'REVEAL'
for f, v in ((1, -0.12), (20, -0.12), (58, 1.12)): rv.outputs[0].default_value = v; rv.outputs[0].keyframe_insert('default_value', frame=f)
d_ = math_('SUBTRACT', rv.outputs[0], g)
vis = math_('MULTIPLY', d_, 12.0); vis = math_('MINIMUM', math_('MAXIMUM', vis, 0.0), 1.0)
band = math_('MAXIMUM', math_('SUBTRACT', 1.0, math_('MULTIPLY', math_('ABSOLUTE', math_('SUBTRACT', d_, 0.05)), 14.0)), 0.0)
alpha = math_('MULTIPLY', im_m.outputs['Color'], vis)
# or : teinte or modulée par le dégradé de l'original
bw = N.new('ShaderNodeRGBToBW'); L(im_c.outputs['Color'], bw.inputs[0])
k = math_('MINIMUM', math_('ADD', math_('MULTIPLY', bw.outputs[0], 1.2), 0.55), 1.0)
mixc = N.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.blend_type = 'MULTIPLY'; mixc.inputs['Factor'].default_value = 1.0
mixc.inputs[6].default_value = (1.0, 0.76, 0.46, 1)
cmb = N.new('ShaderNodeCombineColor'); L(k, cmb.inputs[0]); L(k, cmb.inputs[1]); L(k, cmb.inputs[2]); L(cmb.outputs[0], mixc.inputs[7])
L(mixc.outputs[2], pb.inputs['Base Color'])
bmp = N.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.55; bmp.inputs['Distance'].default_value = 0.012
L(im_m.outputs['Color'], bmp.inputs['Height']); L(bmp.outputs[0], pb.inputs['Normal'])
pb.inputs['Emission Color'].default_value = (1.0, 0.7, 0.38, 1)
L(math_('MULTIPLY', math_('ADD', math_('MULTIPLY', band, 5.0), 0.45), im_m.outputs['Color']), pb.inputs['Emission Strength'])
L(alpha, pb.inputs['Alpha'])
dec = obj('LOGO_LC', mesh_from(fdec, 'logo_lc'), M_dec, smooth=False); dec.parent = root
dec.rotation_euler = (math.pi / 2, 0, 0); dec.location = (0, -0.0725, 0)
dec.visible_shadow = False

# le logo pivote face caméra et monte légèrement
key(root, 1, loc=(0, 0, DZ - 0.2), rot=(0, 0, math.radians(38))); key(root, 50, loc=(0, 0, DZ), rot=(0, 0, 0)); key(root, FR, loc=(0, 0, DZ + 0.05), rot=(0, 0, 0))
ease_keys(root, {1: ('CUBIC', 'EASE_OUT'), 50: ('SINE', 'EASE_IN_OUT')})

# ------------------------------------------------------------------ poussière d'or en suspension
rng = random.Random(1408)
for i in range(55):
    def fs(bm): bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    p = obj('DUST%d' % i, mesh_from(fs, 'dust%d' % i), M_dust)
    p.scale = (s := rng.uniform(0.003, 0.008),) * 3
    x, y, z = rng.uniform(-3.2, 3.2), rng.uniform(-3.5, 2.0), rng.uniform(0.3, 4.6)
    dx, dz = rng.uniform(-0.25, 0.25), rng.uniform(0.15, 0.5)
    key(p, 1, loc=(x, y, z)); key(p, FR, loc=(x + dx, y, z + dz))
    p.visible_shadow = False

# ------------------------------------------------------------------ éclairage
kl = light('AREA', 'KEY', (-3.0, -6.0, 4.6), 380, target=(0, 0, 2.2), size=3.0, color=(1.0, 0.9, 0.8)); kl.visible_glossy = False
light('AREA', 'FILL', (3.4, -5.0, 1.8), 30, target=(0, 0, 2.0), size=2.5, color=(1.0, 0.85, 0.75))
light('SPOT', 'HALO', (0, 1.2, 0.4), 1600, target=(0, 6, 3.6), size=1.5, angle=75, color=(1.0, 0.66, 0.4))
rl = light('AREA', 'RIM', (0, 2.5, 5.0), 220, target=(0, 0, 2.3), size=2.5, color=(1.0, 0.8, 0.55)); rl.visible_glossy = False
for sx in (-1, 1):
    card('STRIP%d' % (sx > 0), (0.2, 4.0), (sx * 3.4, -4.6, 2.4), (0, 0, 2.2), color=(1.0, 0.92, 0.8), strength=7.0, glossy=True)
sweep = card('SWEEP', (0.5, 7.0), (-7, -7.0, 2.4), (0, 0, 2.3), color=(1.0, 0.9, 0.7), strength=0.0, glossy=True)
sm = sweep.data.materials[0].node_tree.nodes['Emission'].inputs[1]
for f, v in ((1, 0), (64, 0), (66, 30), (90, 30), (92, 0)): sm.default_value = v; sm.keyframe_insert('default_value', frame=f)
key(sweep, 64, loc=(-7, -7.0, 2.4)); key(sweep, 92, loc=(7, -7.0, 2.4))

# ------------------------------------------------------------------ caméra : arrivée en arc, puis lent recul
cd = bpy.data.cameras.new('CAM'); cd.lens = 50; cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt)
foc = bpy.data.objects.new('CAM_focus', None); sc.collection.objects.link(foc); foc.location = (0, -0.1, 2.3); cd.dof.focus_object = foc
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
def ck(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
ck(1, (3.2, -6.4, 1.3), (0.1, 0, 2.2))
ck(50, (0.3, -8.0, 1.95), (0, 0, 2.25))
ck(FR, (0.0, -8.7, 2.05), (0, 0, 2.25))
ease_keys(cam, {1: ('CUBIC', 'EASE_OUT'), 50: ('SINE', 'EASE_IN_OUT')}); ease_keys(tgt, {1: ('CUBIC', 'EASE_OUT'), 50: ('SINE', 'EASE_IN_OUT')})

# ------------------------------------------------------------------ light linking : le disque laqué ne reflète ni FILL ni les bandes
_ll = bpy.data.collections.new('LL_noDisc')
_ll.objects.link(bpy.data.objects['DISC'])
_ll.collection_objects[0].light_linking.link_state = 'EXCLUDE'
for _n in ('FILL', 'STRIP0', 'STRIP1', 'SWEEP'):
    bpy.data.objects[_n].light_linking.receiver_collection = _ll
