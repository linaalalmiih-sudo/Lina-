"""Villa contemporaine (d'après la photo fournie) — survol en drone. Vertical 9:16, 24 i/s, 336 images (14 s).
Volume blanc en porte-à-faux, menuiseries noires, terrasse vitrée à l'étage, baies coulissantes, piscine à débordement
avec marches, dallage grand format, transats, fauteuils, palmiers. Le drone arrive de haut, tourne, rase l'eau,
monte le long de la façade puis se pose sur le plan de la photo.
Rendu : python render.py villa.py <dossier> [images] [pct]"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import reset, pmat, ease_keys

FR = 336
sc = reset(FR, fps=24, res=(720, 1280))
c = sc.cycles
c.samples = 14; c.adaptive_threshold = 0.05
c.max_bounces = 8; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 6
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.4
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = -0.65
rnd = random.Random(3728)

# ------------------------------------------------------------------ ciel physique + soleil d'été
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
wn, wl = w.node_tree.nodes, w.node_tree.links
sky = wn.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
sky.sun_elevation = math.radians(58); sky.sun_rotation = math.radians(205); sky.sun_disc = False
sky.air_density = 1.0; sky.aerosol_density = 1.2
wl.new(sky.outputs['Color'], wn['Background'].inputs['Color']); wn['Background'].inputs['Strength'].default_value = 0.32
sun = bpy.data.lights.new('SUN', 'SUN'); sun.energy = 5.2; sun.angle = math.radians(0.8); sun.color = (1.0, 0.96, 0.9)
so = bpy.data.objects.new('SUN', sun); sc.collection.objects.link(so)
so.rotation_euler = Vector((0.45, -0.62, -0.75)).to_track_quat('-Z', 'Y').to_euler()

# ------------------------------------------------------------------ outils
def obj(name, me, mat=None, loc=(0, 0, 0), smooth=False):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = loc
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o

def mesh_from(fn, name):
    bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me

def box(name, x0, x1, y0, y1, z0, z1, mat, bev=0.0, seg=2):
    """Boîte définie par ses bornes (plus simple pour l'architecture)."""
    def fn(bm):
        bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=bm.verts)
    o = obj(name, mesh_from(fn, name), mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    if bev:
        m = o.modifiers.new('bev', 'BEVEL'); m.width = bev; m.segments = seg; m.limit_method = 'NONE'
        if seg > 2:
            for p in o.data.polygons: p.use_smooth = True
    return o

def cboxc(name, sx, sy, sz, mat, loc, bev=0.0, seg=3):
    o = box(name, -sx / 2, sx / 2, -sy / 2, sy / 2, -sz / 2, sz / 2, mat, bev, seg); o.location = loc; return o

def cyl(name, r, h, mat, loc, seg=32):
    def fn(bm): bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    return obj(name, mesh_from(fn, name), mat, loc, smooth=True)

def lathe(name, prof, mat, seg=32, loc=(0, 0, 0)):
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
    return obj(name, mesh_from(fn, name), mat, loc, smooth=True)

def bump(m, scale, strength, detail=4):
    n, l = m.node_tree.nodes, m.node_tree.links
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength
    l.new(nz.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], n['Principled BSDF'].inputs['Normal']); return m

def tiles(name, base, mortar, scale, bw, rh, rough, mortar_size=0.01, var=0.06):
    m = pmat(name, base=base, rough=rough); n, l = m.node_tree.nodes, m.node_tree.links
    tc = n.new('ShaderNodeTexCoord'); br = n.new('ShaderNodeTexBrick'); br.offset = 0.5
    br.inputs['Scale'].default_value = scale; br.inputs['Mortar Size'].default_value = mortar_size
    br.inputs['Brick Width'].default_value = bw; br.inputs['Row Height'].default_value = rh
    br.inputs['Color1'].default_value = (*base, 1); br.inputs['Color2'].default_value = (*(v * (1 - var) for v in base), 1)
    br.inputs['Mortar'].default_value = (*mortar, 1)
    l.new(tc.outputs['Object'], br.inputs['Vector']); l.new(br.outputs['Color'], n['Principled BSDF'].inputs['Base Color'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.2; bp.invert = True
    l.new(br.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], n['Principled BSDF'].inputs['Normal'])
    return m

# ------------------------------------------------------------------ matières
M_white = bump(pmat('MAT_render_white', base=(0.8, 0.8, 0.78), rough=0.88), 80, 0.05)
M_soffit = pmat('MAT_soffit', base=(0.84, 0.84, 0.82), rough=0.9)
M_alu = pmat('MAT_black_alu', base=(0.025, 0.027, 0.03), metal=0.5, rough=0.38)
M_glass = pmat('MAT_glass', base=(0.9, 0.95, 0.95), rough=0.0, trans=1.0, ior=1.45)
M_glassR = pmat('MAT_glass_reflect', base=(0.015, 0.02, 0.025), rough=0.02, coat=1.0)
M_steel = pmat('MAT_steel', base=(0.8, 0.8, 0.8), metal=1.0, rough=0.2)
M_deck = tiles('MAT_deck', (0.56, 0.55, 0.52), (0.64, 0.63, 0.6), 0.55, 0.9, 0.45, 0.75, 0.006)
M_coping = bump(pmat('MAT_coping', base=(0.62, 0.61, 0.58), rough=0.7), 30, 0.08)
M_pooltile = tiles('MAT_pool_tiles', (0.2, 0.72, 0.84), (0.75, 0.88, 0.9), 22, 0.5, 0.5, 0.35, 0.05, 0.12)
M_wood = pmat('MAT_wood', base=(0.36, 0.22, 0.12), rough=0.55)
n, l = M_wood.node_tree.nodes, M_wood.node_tree.links
tco = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 14)
wv = n.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 3; wv.inputs['Distortion'].default_value = 6
cr = n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.22, 0.12, 0.06, 1); cr.color_ramp.elements[1].color = (0.45, 0.28, 0.15, 1)
l.new(tco.outputs['Object'], mp.inputs['Vector']); l.new(mp.outputs['Vector'], wv.inputs['Vector']); l.new(wv.outputs['Fac'], cr.inputs[0])
l.new(cr.outputs[0], n['Principled BSDF'].inputs['Base Color'])
M_cush = bump(pmat('MAT_cushion_cream', base=(0.8, 0.77, 0.7), rough=0.95), 250, 0.25)
M_sofa = bump(pmat('MAT_sofa_grey', base=(0.5, 0.5, 0.48), rough=0.95), 250, 0.25)
M_stone = bump(pmat('MAT_side_table', base=(0.82, 0.81, 0.78), rough=0.6), 40, 0.05)
M_leaf = bump(pmat('MAT_leaf', base=(0.05, 0.16, 0.04), rough=0.55), 30, 0.2)
M_leaf2 = bump(pmat('MAT_leaf2', base=(0.09, 0.22, 0.05), rough=0.6), 30, 0.2)
M_trunk = bump(pmat('MAT_trunk', base=(0.3, 0.24, 0.17), rough=0.9), 12, 0.6)
M_flower = pmat('MAT_agapanthus', base=(0.35, 0.38, 0.85), rough=0.6)
M_grass = bump(pmat('MAT_gravel', base=(0.55, 0.52, 0.46), rough=0.95), 120, 0.4)
M_interior = pmat('MAT_interior_floor', base=(0.75, 0.73, 0.7), rough=0.3)
M_led = pmat('MAT_led', base=(1, 1, 1), emit=(1.0, 0.9, 0.78), estr=6.0)

# eau : transparente, légèrement turquoise, vaguelettes animées
M_water = pmat('MAT_water', base=(0.85, 0.97, 1.0), rough=0.015, trans=1.0, ior=1.333)
n, l = M_water.node_tree.nodes, M_water.node_tree.links
nz = n.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6
nz.inputs['W'].default_value = 0; nz.inputs['W'].keyframe_insert('default_value', frame=1)
nz.inputs['W'].default_value = 4; nz.inputs['W'].keyframe_insert('default_value', frame=FR)
bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12; bp.inputs['Distance'].default_value = 0.05
l.new(nz.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], n['Principled BSDF'].inputs['Normal'])
vol = n.new('ShaderNodeVolumeAbsorption'); vol.inputs['Color'].default_value = (0.3, 0.9, 0.95, 1); vol.inputs['Density'].default_value = 0.25
l.new(vol.outputs[0], n['Material Output'].inputs['Volume'])
# fausses caustiques sur le fond du bassin
n, l = M_pooltile.node_tree.nodes, M_pooltile.node_tree.links
vo = n.new('ShaderNodeTexVoronoi'); vo.voronoi_dimensions = '4D'; vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 3.2
vo.inputs['W'].default_value = 0; vo.inputs['W'].keyframe_insert('default_value', frame=1)
vo.inputs['W'].default_value = 3; vo.inputs['W'].keyframe_insert('default_value', frame=FR)
cmr = n.new('ShaderNodeMapRange'); cmr.inputs['From Min'].default_value = 0.0; cmr.inputs['From Max'].default_value = 0.035
cmr.inputs['To Min'].default_value = 1.0; cmr.inputs['To Max'].default_value = 0.0
l.new(vo.outputs['Distance'], cmr.inputs['Value'])
tcw = [x for x in n if x.bl_idname == 'ShaderNodeTexCoord'][0]; l.new(tcw.outputs['Object'], vo.inputs['Vector'])
em_ = n['Principled BSDF']; em_.inputs['Emission Color'].default_value = (0.75, 1.0, 1.0, 1)
cms = n.new('ShaderNodeMath'); cms.operation = 'MULTIPLY'; cms.inputs[1].default_value = 0.22
l.new(cmr.outputs[0], cms.inputs[0]); l.new(cms.outputs[0], em_.inputs['Emission Strength'])

# ------------------------------------------------------------------ terrain, dallage, piscine
# repère : x vers la droite, y vers la maison, z vers le haut ; le sol fini est à z = 0
PX0, PX1, PY0, PY1, PD = 0.9, 7.6, -7.0, 3.0, 1.45   # bassin
WL = -0.1                                             # niveau de l'eau
def fdeck(bm):
    # dalle avec un trou pour la piscine : quatre bandes
    for (a, b, c_, d) in ((-11, 13, -14, PY0), (-11, 13, PY1, 15), (-11, PX0, PY0, PY1), (PX1, 13, PY0, PY1)):
        vs = [bm.verts.new(v) for v in ((a, c_, 0), (b, c_, 0), (b, d, 0), (a, d, 0))]
        bm.faces.new(vs)
deck = obj('DECK', mesh_from(fdeck, 'deck'), M_deck)
# bassin : fond + parois
pool_shell = []
pool_shell.append(box('POOL_floor', PX0, PX1, PY0, PY1, -PD - 0.05, -PD, M_pooltile))
pool_shell.append(box('POOL_wall_L', PX0 - 0.05, PX0, PY0, PY1, -PD, 0.0, M_pooltile))
pool_shell.append(box('POOL_wall_R', PX1, PX1 + 0.05, PY0, PY1, -PD, 0.0, M_pooltile))
pool_shell.append(box('POOL_wall_F', PX0, PX1, PY0 - 0.05, PY0, -PD, 0.0, M_pooltile))
pool_shell.append(box('POOL_wall_B', PX0, PX1, PY1, PY1 + 0.05, -PD, 0.0, M_pooltile))
# marches dans l'angle côté maison (gauche)
for k in range(4):
    zt = -0.3 - k * 0.27
    box('POOL_step%d' % k, PX0, PX0 + 2.6 + k * 0.0, PY1 - 1.0 - k * 0.42, PY1, -PD, zt, M_pooltile)
box('POOL_bench', PX0, PX0 + 4.2, PY1 - 0.6, PY1, -PD, -0.55, M_pooltile)
water = box('WATER', PX0 - 0.03, PX1 + 0.03, PY0 - 0.03, PY1 + 0.03, -PD - 0.03, WL, M_water)
water.visible_shadow = False
# margelle
for (a, b, c_, d) in ((PX0 - 0.3, PX1 + 0.3, PY0 - 0.3, PY0), (PX0 - 0.3, PX1 + 0.3, PY1, PY1 + 0.3), (PX0 - 0.3, PX0, PY0, PY1), (PX1, PX1 + 0.3, PY0, PY1)):
    box('COPING', a, b, c_, d, -0.002, 0.012, M_coping, bev=0.006)
# projecteurs de piscine
for y in (-4.5, -1.0):
    cyl('POOL_lamp', 0.09, 0.02, M_steel, (PX1 - 0.005, y, -0.45)).rotation_euler = (0, math.radians(90), 0)

# ------------------------------------------------------------------ maison
GF = 3.05      # hauteur rez-de-chaussée (dessous de dalle)
SL = 0.55      # épaisseur de dalle / bandeau blanc
UF = 2.9       # hauteur étage
# rez-de-chaussée : boîte fermée derrière les baies (x 0..13, y 4..13)
box('GF_back', -6.5, 13, 12.6, 13.0, 0, GF, M_white)
box('GF_right', 12.6, 13.0, 4.0, 13.0, 0, GF, M_white)
box('GF_floorin', -6.5, 13, 4.0, 13.0, -0.01, 0.0, M_interior)
box('GF_ceilin', -6.5, 13, 4.0, 13.0, GF - 0.01, GF, M_soffit)
# baies coulissantes (y = 4.0), x 0.0 .. 12.6, montants noirs tous les 2,1 m
xs = [0.0 + 2.1 * i for i in range(7)]
for i, x in enumerate(xs):
    box('GF_mullion%d' % i, x - 0.06, x + 0.06, 3.92, 4.08, 0, GF, M_alu)
    if i < len(xs) - 1:
        box('GF_glass%d' % i, x + 0.06, x + 2.04, 3.98, 4.0, 0.05, GF - 0.05, M_glass)
box('GF_head', 0.0, 12.6, 3.9, 4.1, GF - 0.12, GF, M_alu)
box('GF_sill', 0.0, 12.6, 3.9, 4.1, 0.0, 0.05, M_alu)
# mur de la terrasse couverte (gauche) avec habillage bois
box('TER_wall', -6.5, 0.0, 9.0, 9.3, 0, GF, M_white)
box('TER_wood', -2.3, -0.1, 8.98, 9.0, 0.0, GF, M_wood)
box('TER_side', -0.15, 0.0, 4.0, 9.3, 0, GF, M_alu)
# dalle du rez + bandeau blanc épais
box('SLAB_right', 0.0, 13.0, 3.85, 13.0, GF, GF + SL, M_white)
# étage gauche : grande boîte en porte-à-faux (x -7.2..3.6, y 2.2..12.6)
UX0, UX1, UY0, UY1 = -7.2, 3.6, 2.2, 12.6
Z0, Z1 = GF, GF + SL + UF
box('UP_box_floor', UX0, UX1, UY0, UY1, Z0, Z0 + SL, M_white)
box('UP_box_roof', UX0, UX1, UY0, UY1, Z1 - 0.45, Z1, M_white)
box('UP_box_L', UX0, UX0 + 0.45, UY0, UY1, Z0, Z1, M_white)
box('UP_box_R', UX1 - 0.3, UX1, UY0, UY1, Z0, Z1, M_white)
box('UP_box_back', UX0, UX1, UY1 - 0.3, UY1, Z0, Z1, M_white)
box('UP_soffit', UX0, UX1, UY0, 9.3, Z0 - 0.005, Z0, M_soffit)
# façade avant de l'étage (y = UY0 + 0.25, en retrait du cadre blanc)
FY = UY0 + 0.3
fz0, fz1 = Z0 + SL, Z1 - 0.45
box('UP_louver_bg', UX0 + 0.45, -4.6, FY, FY + 0.05, fz0, fz1, M_alu)
for k in range(26):
    z = fz0 + 0.05 + k * (fz1 - fz0 - 0.1) / 25
    box('UP_louver%d' % k, UX0 + 0.45, -4.6, FY - 0.06, FY, z - 0.025, z + 0.025, M_alu).rotation_euler = (math.radians(-12), 0, 0)
box('UP_frame_a', -4.6, -4.45, FY - 0.04, FY + 0.06, fz0, fz1, M_alu)
box('UP_glass_a', -4.45, -0.85, FY, FY + 0.02, fz0, fz1, M_glass)
box('UP_frame_b', -0.85, -0.55, FY - 0.04, FY + 0.06, fz0, fz1, M_alu)
box('UP_glass_b', -0.55, 0.95, FY, FY + 0.02, fz0, fz1, M_glass)
box('UP_transom_b', -0.55, 0.95, FY - 0.03, FY + 0.05, fz1 - 0.75, fz1 - 0.68, M_alu)
box('UP_frame_c', 0.95, 2.0, FY - 0.04, FY + 0.06, fz0, fz1, M_alu)
box('UP_glass_c', 2.0, UX1 - 0.3, FY, FY + 0.02, fz0, fz1, M_glassR)
box('UP_mull_c', 2.0, 2.06, FY - 0.04, FY + 0.06, fz0, fz1, M_alu)
box('UP_lamp', 1.35, 1.5, FY - 0.1, FY - 0.04, fz1 - 0.95, fz1 - 0.8, M_soffit)
# pièce de l'étage (on la voit à travers les vitres) : sol, plafond avec bandeau LED, lit
box('UP_in_floor', UX0 + 0.45, UX1 - 0.3, FY + 0.05, UY1 - 0.3, Z0 + SL - 0.01, Z0 + SL, M_interior)
box('UP_in_led', -4.0, 0.5, FY + 0.6, FY + 0.7, fz1 - 0.02, fz1, M_led)
box('UP_bed', -3.6, -1.4, FY + 2.5, FY + 4.6, Z0 + SL, Z0 + SL + 0.55, M_cush, bev=0.06, seg=3)
box('UP_bedhead', -3.7, -1.3, FY + 4.6, FY + 4.75, Z0 + SL, Z0 + SL + 1.2, M_sofa, bev=0.03, seg=3)
# étage droit, en retrait : volume vitré + terrasse avec garde-corps en verre
RX0, RX1, RY0 = UX1, 12.4, 7.6
box('UP2_roof', RX0, RX1 + 0.2, RY0, 13.0, Z1 - 0.65, Z1 - 0.3, M_white)
box('UP2_back', RX0, RX1, 12.6, 13.0, Z0 + SL, Z1 - 0.65, M_white)
box('UP2_right', RX1, RX1 + 0.2, RY0, 13.0, Z0 + SL, Z1 - 0.3, M_white)
for i, x in enumerate([RX0 + 0.1 + 2.2 * k for k in range(5)]):
    box('UP2_mull%d' % i, x - 0.05, x + 0.05, RY0, RY0 + 0.1, Z0 + SL, Z1 - 0.65, M_alu)
    if x + 2.2 <= RX1 + 0.2:
        box('UP2_glass%d' % i, x + 0.05, min(x + 2.15, RX1), RY0 + 0.04, RY0 + 0.06, Z0 + SL, Z1 - 0.65, M_glassR)
box('UP2_floorin', RX0, RX1, RY0, 12.6, Z0 + SL - 0.01, Z0 + SL, M_interior)
# garde-corps verre + poteaux inox au bord de la terrasse (y = 3.9) et côté droit
gz0, gz1 = GF + SL, GF + SL + 1.05
box('RAIL_glass_f', UX1, 12.9, 3.92, 3.94, gz0, gz1, M_glass)
box('RAIL_glass_r', 12.88, 12.9, 3.92, 7.6, gz0, gz1, M_glass)
for k in range(9):
    x = UX1 + 0.25 + k * 1.15
    cyl('RAIL_post%d' % k, 0.025, 0.22, M_steel, (x, 3.98, gz0 + 0.3)).rotation_euler = (0, 0, 0)
    cyl('RAIL_clip%d' % k, 0.03, 0.06, M_steel, (x, 3.96, gz0 + 0.55)).rotation_euler = (math.radians(90), 0, 0)
# poteau noir sous le porte-à-faux
box('COLUMN', -3.75, -3.55, 3.0, 3.2, 0, GF, M_alu)
# plafonnier caméra / petit spot
cyl('SPOT', 0.05, 0.08, M_alu, (-5.8, 2.6, GF - 0.04))

# ------------------------------------------------------------------ mobilier
def lounger(name, x, y, rot):
    g = bpy.data.objects.new(name, None); sc.collection.objects.link(g); g.location = (x, y, 0); g.rotation_euler = (0, 0, rot)
    for o in (box(name + '_frame', -0.45, 0.45, -1.05, 1.05, 0.0, 0.32, M_wood, bev=0.02),
              box(name + '_mat', -0.42, 0.42, -0.98, 0.45, 0.32, 0.46, M_cush, bev=0.06, seg=3)):
        o.parent = g
    back = box(name + '_back', -0.42, 0.42, -0.02, 0.85, -0.07, 0.07, M_cush, bev=0.06, seg=3); back.parent = g
    back.location = (0, 0.5, 0.5); back.rotation_euler = (math.radians(55), 0, 0)
    sup = box(name + '_prop', -0.38, 0.38, -0.02, 0.75, -0.03, 0.03, M_wood); sup.parent = g
    sup.location = (0, 0.72, 0.28); sup.rotation_euler = (math.radians(60), 0, 0)
    return g
lounger('LOUNGER1', -0.55, -5.3, math.radians(-8))
lounger('LOUNGER2', -2.3, -0.8, math.radians(70))
lounger('LOUNGER3', -2.6, 1.0, math.radians(70))

def armchair(name, x, y, rot):
    g = bpy.data.objects.new(name, None); sc.collection.objects.link(g); g.location = (x, y, 0); g.rotation_euler = (0, 0, rot)
    t = 0.035
    parts = []
    for sx in (-0.4, 0.4):
        parts.append(box(name + '_legF', sx - t / 2, sx + t / 2, -0.38, -0.38 + t, 0, 0.62, M_alu))
        parts.append(box(name + '_legB', sx - t / 2, sx + t / 2, 0.38 - t, 0.38, 0, 0.8, M_alu))
        parts.append(box(name + '_arm', sx - t / 2, sx + t / 2, -0.38, 0.38, 0.6, 0.6 + t, M_alu))
        parts.append(box(name + '_bot', sx - t / 2, sx + t / 2, -0.38, 0.38, 0.05, 0.05 + t, M_alu))
    parts.append(box(name + '_seatbar', -0.4, 0.4, -0.38, -0.38 + t, 0.3, 0.3 + t, M_alu))
    parts.append(box(name + '_seat', -0.37, 0.37, -0.36, 0.34, 0.3, 0.46, M_cush, bev=0.05, seg=3))
    bk = box(name + '_back', -0.37, 0.37, -0.08, 0.08, 0.0, 0.5, M_cush, bev=0.05, seg=3); bk.location = (0, 0.27, 0.48)
    bk.rotation_euler = (math.radians(-12), 0, 0); parts.append(bk)
    for p in parts: p.parent = g
    return g
armchair('ARM1', -1.0, -2.3, math.radians(-20))
armchair('ARM2', -2.6, -2.9, math.radians(15))
lathe('SIDETABLE', [(0, 0), (0.18, 0), (0.18, 0.45), (0.3, 0.45), (0.3, 0.5), (0, 0.5)], M_stone, 40, loc=(-1.9, -2.0, 0))
lathe('STUMP', [(0, 0), (0.22, 0), (0.24, 0.35), (0, 0.35)], M_trunk, 24, loc=(-0.5, -3.6, 0))
# salon d'extérieur sous le porte-à-faux + table et chaises
for k in range(4):
    x = -5.6 + k * 1.0
    box('SOFA_base%d' % k, x, x + 0.98, 6.9, 7.9, 0.0, 0.4, M_sofa, bev=0.07, seg=3)
    box('SOFA_back%d' % k, x, x + 0.98, 7.65, 8.0, 0.35, 0.8, M_sofa, bev=0.08, seg=3)
box('DINING', -4.0, -1.8, 5.0, 6.0, 0.72, 0.76, M_wood, bev=0.01)
for (x, y) in ((-3.8, 5.5), (-2.0, 5.5)):
    cyl('DINING_leg', 0.04, 0.72, M_alu, (x, y, 0.36))
for k in range(6):
    x = -3.7 + (k % 3) * 0.8; y = 4.55 if k < 3 else 6.45
    box('CHAIR%d' % k, x - 0.22, x + 0.22, y - 0.22, y + 0.22, 0.42, 0.46, M_wood)
    box('CHAIRb%d' % k, x - 0.22, x + 0.22, y + (-0.24 if k < 3 else 0.2), y + (-0.2 if k < 3 else 0.24), 0.42, 0.9, M_wood)
    for (dx, dy) in ((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)):
        box('CHAIRl', x + dx - 0.015, x + dx + 0.015, y + dy - 0.015, y + dy + 0.015, 0, 0.42, M_wood)
# canapé intérieur (visible derrière les baies)
for k in range(3):
    box('IN_sofa%d' % k, 4.0 + k * 1.0, 5.0 + k * 1.0, 8.0, 9.0, 0.0, 0.42, M_cush, bev=0.06, seg=3)
box('IN_led', 1.0, 11.0, 5.0, 5.1, GF - 0.03, GF - 0.01, M_led)

# ------------------------------------------------------------------ végétation : palmiers, haie, agapanthes
def frond(name, length, mat):
    """Palme : nervure courbée + folioles."""
    def fn(bm):
        segs = 14
        for i in range(segs):
            t = i / segs; t2 = (i + 1) / segs
            for tt, (a_, b_) in ((t, (0, 1)),):
                pass
            y0, y1 = t * length, t2 * length
            z0, z1 = -0.6 * (t ** 2) * length * 0.5, -0.6 * (t2 ** 2) * length * 0.5
            wdt = 0.55 * math.sin(math.pi * min(1, t * 1.05 + 0.05)) * length * 0.35
            for side in (-1, 1):
                vs = [bm.verts.new(v) for v in ((0, y0, z0), (0, y1, z1), (side * wdt, y1 + 0.12 * length * 0.2, z1 - 0.12 * length * 0.2), (side * wdt, y0 + 0.12 * length * 0.2, z0 - 0.12 * length * 0.2))]
                bm.faces.new(vs)
    o = obj(name, mesh_from(fn, name), mat, smooth=True)
    o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.008
    return o
def palm(name, x, y, h, lean=0.1):
    g = bpy.data.objects.new(name, None); sc.collection.objects.link(g); g.location = (x, y, 0)
    prof = [(0.22, 0), (0.18, 0.4)] + [(0.15 + 0.012 * math.sin(k * 1.7), h * k / 12) for k in range(2, 13)] + [(0, h + 0.1)]
    tr = lathe(name + '_trunk', prof, M_trunk, 16); tr.parent = g; tr.rotation_euler = (lean, 0, 0)
    head = bpy.data.objects.new(name + '_head', None); sc.collection.objects.link(head); head.parent = g
    head.location = (0, -math.sin(lean) * h, math.cos(lean) * h)
    for k in range(16):
        f = frond('%s_f%d' % (name, k), rnd.uniform(1.6, 2.3), M_leaf if k % 2 else M_leaf2); f.parent = head
        f.rotation_euler = (rnd.uniform(-0.35, 0.25), 0, 2 * math.pi * k / 16 + rnd.uniform(-0.1, 0.1))
    return g
palm('PALM1', -9.2, 1.5, 7.5, 0.12); palm('PALM2', -9.8, -3.5, 6.2, -0.08); palm('PALM3', -8.8, 7.5, 8.2, 0.05)
palm('PALM4', 14.5, -6.0, 7.0, 0.1)
# haie le long de la limite gauche et du fond
def hedge(name, x0, x1, y0, y1, h):
    o = box(name, x0, x1, y0, y1, 0, h, M_leaf2, bev=0.25, seg=3)
    sd = o.modifiers.new('sub', 'SUBSURF'); sd.levels = 2; sd.render_levels = 3
    tx = bpy.data.textures.new(name + '_tx', 'CLOUDS'); tx.noise_scale = 0.25
    dp = o.modifiers.new('disp', 'DISPLACE'); dp.texture = tx; dp.strength = 0.22
    return o
hedge('HEDGE_L', -11.0, -10.0, -13.0, 12.0, 1.9)
hedge('HEDGE_R', 13.0, 14.0, -13.0, 4.0, 1.6)
box('WALL_boundary', -11.0, 14.0, 14.6, 15.0, 0, 1.6, M_white)
box('WALL_boundaryL', -11.2, -11.0, -13.0, 15.0, 0, 1.6, M_white)
box('PLANTER', -9.8, -7.2, -1.0, 8.5, 0, 0.45, M_coping)
box('PLANTER_soil', -9.7, -7.3, -0.9, 8.4, 0.44, 0.47, M_grass)
for k in range(14):
    x = rnd.uniform(-9.4, -7.6); y = rnd.uniform(-0.6, 8.0)
    for j in range(5):
        a = rnd.uniform(0, 2 * math.pi)
        lf = cyl('AGA_leaf', 0.012, 0.6, M_leaf, (x + 0.08 * math.cos(a), y + 0.08 * math.sin(a), 0.7), seg=6)
        lf.rotation_euler = (0.5 * math.cos(a), 0.5 * math.sin(a), 0)
    st = cyl('AGA_stem', 0.006, 0.7, M_leaf2, (x, y, 0.8), seg=6)
    fl = obj('AGA_flower', mesh_from(lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.12), 'aga'), M_flower, (x, y, 1.18), smooth=True)
    tx = bpy.data.textures.new('aga_tx%d' % k, 'VORONOI'); tx.noise_scale = 0.04
    dm = fl.modifiers.new('d', 'DISPLACE'); dm.texture = tx; dm.strength = 0.05
# voisinage lointain : volumes blancs + arbres
for k in range(16):
    x = rnd.uniform(-60, 60); y = rnd.uniform(25, 70)
    if abs(x) < 15 and y < 35: continue
    hh = rnd.uniform(4, 11)
    box('NEIGH%d' % k, x, x + rnd.uniform(8, 16), y, y + rnd.uniform(8, 14), 0, hh, M_white)
for k in range(22):
    x = rnd.uniform(-55, 55); y = rnd.uniform(-40, 60)
    if -14 < x < 17 and -16 < y < 18: continue
    tr = obj('TREE%d' % k, mesh_from(lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rnd.uniform(1.8, 3.2)), 't'), M_leaf2, (x, y, rnd.uniform(2.5, 4.0)), smooth=True)
    tx = bpy.data.textures.new('tree_tx%d' % k, 'CLOUDS'); tx.noise_scale = 0.6
    dm = tr.modifiers.new('d', 'DISPLACE'); dm.texture = tx; dm.strength = 0.9
M_lawn = bump(pmat('MAT_lawn', base=(0.12, 0.17, 0.07), rough=0.95), 60, 0.5)
for (a, b, c_, d) in ((-2000, 2000, -2000, -14.2), (-2000, 2000, 15.2, 2000), (-2000, -11.2, -14.2, 15.2), (14.2, 2000, -14.2, 15.2)):
    box('GROUND', a, b, c_, d, -0.45, -0.4, M_lawn)
for (a, b, c_, d) in ((-11.2, 14.2, -14.2, PY0 - 0.06), (-11.2, 14.2, PY1 + 0.06, 15.2), (-11.2, PX0 - 0.06, PY0, PY1), (PX1 + 0.06, 14.2, PY0, PY1)):
    box('LOT', a, b, c_, d, -0.41, -0.001, M_coping)

# ------------------------------------------------------------------ drone
cd = bpy.data.cameras.new('CAM'); cd.lens = 20; cd.sensor_width = 36
cd.dof.use_dof = False
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt)
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
def ck(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
ck(1, (-16.0, -24.0, 21.0), (1.5, 3.0, 0.0))     # arrivée haute : toit, piscine, jardin
ck(70, (-4.0, -19.0, 13.0), (3.0, 3.5, 0.5))
ck(130, (13.0, -13.0, 6.5), (3.5, 2.5, 1.0))     # virage par la droite
ck(180, (6.0, -9.5, 1.0), (4.2, 4.0, 0.6))       # descente au ras de l'eau
ck(232, (4.4, -1.5, 0.55), (4.4, 6.0, 1.0))      # on rase la piscine vers les baies
ck(270, (6.5, 0.6, 4.9), (6.0, 10.0, 4.4))       # on monte le long de la façade : terrasse vitrée
ck(300, (-1.5, -4.5, 5.6), (-1.5, 4.0, 4.6))     # face au porte-à-faux
ck(FR, (-2.7, -9.6, 1.65), (2.2, 5.0, 2.6))      # le plan de la photo
ease_keys(cam, {k: ('SINE', 'EASE_IN_OUT') for k in (1, 300)})
ease_keys(tgt, {k: ('SINE', 'EASE_IN_OUT') for k in (1, 300)})
# légère dérive de drone (tangage / lacet minuscules)
cam.constraints.new('LIMIT_ROTATION').enabled = False
cd.lens = 18; cd.keyframe_insert('lens', frame=1); cd.keyframe_insert('lens', frame=200); cd.lens = 22; cd.keyframe_insert('lens', frame=FR)
