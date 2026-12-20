"""Plan 2 — la boutique, de nuit : pavé mouillé, vitrines qui s'allument, enseigne en relief (2,4 s)."""
import bpy, math, sys, os, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mathutils import Vector
from common import reset, pmat, emit_mat, card, light, brilliant_mesh, ease_keys

FR = 36  # 2,4 s à 15 i/s
sc = reset(FR)
sc.cycles.samples = 48
w = sc.world.node_tree.nodes['Background']; w.inputs[0].default_value = (0.006, 0.008, 0.014, 1); w.inputs[1].default_value = 1.0

M_stone = pmat('MAT_facade_stone', base=(0.035, 0.035, 0.038), rough=0.45)
M_trim = pmat('MAT_trim_metal', base=(0.75, 0.72, 0.66), metal=1.0, rough=0.25)
M_glass = pmat('MAT_window_glass', base=(1, 1, 1), rough=0.0, trans=1.0, ior=1.5)
M_wall_in = pmat('MAT_interior_wall', base=(0.75, 0.66, 0.55), rough=0.7)
M_plinth = pmat('MAT_plinth', base=(0.9, 0.9, 0.9), rough=0.3)
M_crys = pmat('MAT_crystal', base=(1, 1, 1), rough=0.0, trans=1.0, ior=1.6, disp=0.4)
M_curb = pmat('MAT_curb', base=(0.09, 0.09, 0.095), rough=0.6)

# sol mouillé : rugosité qui varie (flaques)
M_wet = bpy.data.materials.new('MAT_wet_pavement'); M_wet.use_nodes = True
nt = M_wet.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
b.inputs['Base Color'].default_value = (0.02, 0.02, 0.022, 1)
nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 6
cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.45; cr.color_ramp.elements[0].color = (0.07, 0.07, 0.07, 1)
cr.color_ramp.elements[1].position = 0.6; cr.color_ramp.elements[1].color = (0.45, 0.45, 0.45, 1)
L.new(nz.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], b.inputs['Roughness'])
bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.08
nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 40
L.new(nz2.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])

def box(name, size, loc, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = size; bpy.ops.object.transform_apply(scale=True)
    if bevel:
        m = o.modifiers.new('bevel', 'BEVEL'); m.width = bevel; m.segments = 3
    o.data.materials.append(mat); return o

# rue + trottoir
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0)); g = bpy.context.active_object; g.name = 'ENV_street'; g.data.materials.append(M_wet)
box('ENV_sidewalk', (14, 3.2, 0.14), (0, 1.6, 0.07), M_wet)
box('ENV_curb', (14, 0.18, 0.16), (0, 0.0, 0.08), M_curb, bevel=0.02)

# façade (mur avec deux vitrines et une porte, creusées par booléens)
fac = box('SET_facade', (9, 0.5, 12), (0, 3.45, 6), M_stone, bevel=0.01)
holes = []
for x in (-2.6, 2.6):
    holes.append(box('CUT_win', (2.6, 1.2, 2.5), (x, 3.45, 1.85), M_stone))
holes.append(box('CUT_door', (1.5, 1.2, 2.7), (0, 3.45, 1.49), M_stone))
for h in holes:
    m = fac.modifiers.new('cut', 'BOOLEAN'); m.object = h; m.operation = 'DIFFERENCE'; h.hide_render = True; h.hide_viewport = True
# encadrements laiton
for x, wdt, hgt, zc in ((-2.6, 2.6, 2.5, 1.85), (2.6, 2.6, 2.5, 1.85), (0, 1.5, 2.7, 1.49)):
    for dx, sx in ((-wdt / 2, 0.06), (wdt / 2, 0.06)):
        box('TRIM_v', (sx, 0.08, hgt + 0.06), (x + dx, 3.22, zc), M_trim)
    box('TRIM_h', (wdt + 0.12, 0.08, 0.06), (x, 3.22, zc + hgt / 2), M_trim)
    box('TRIM_hb', (wdt + 0.12, 0.08, 0.06), (x, 3.22, zc - hgt / 2), M_trim)
# étages : fenêtres sombres
M_upper = pmat('MAT_upper_window', base=(0.01, 0.012, 0.016), rough=0.05, emit=(0.9, 0.75, 0.55), estr=0.0)
for row, z in enumerate((6.0, 8.6, 11.2)):
    for j, x in enumerate((-3.0, -1.0, 1.0, 3.0)):
        mat = M_upper if (row + j) % 3 else pmat('MAT_upper_lit_%d%d' % (row, j), base=(0.02, 0.02, 0.02), emit=(1, 0.78, 0.55), estr=0.6)
        box('SET_upper_win', (1.1, 0.06, 1.6), (x, 3.18, z), mat)
        box('SET_upper_sill', (1.3, 0.14, 0.08), (x, 3.14, z - 0.85), M_stone)
# vitres + porte vitrée
for x in (-2.6, 2.6):
    box('SET_glass', (2.56, 0.02, 2.46), (x, 3.3, 1.85), M_glass)
box('SET_door_glass', (1.46, 0.02, 2.66), (0, 3.3, 1.49), M_glass)
# intérieur chaud
box('SET_interior_back', (9, 0.1, 5), (0, 6.2, 2.5), M_wall_in)
box('SET_interior_floor', (9, 3, 0.1), (0, 4.7, 0.25), pmat('MAT_interior_floor', base=(0.55, 0.5, 0.45), rough=0.25))
box('SET_interior_ceiling', (9, 3, 0.1), (0, 4.7, 3.4), M_wall_in)
for xs in (-4.4, 4.4):
    box('SET_interior_side', (0.1, 3, 5), (xs, 4.7, 2.5), M_wall_in)
# présentoirs avec cristaux
crys_me = brilliant_mesh(M_crys)
rnd = random.Random(7)
crystals = []
for x in (-3.3, -2.6, -1.9, 1.9, 2.6, 3.3):
    h = 0.75 + rnd.random() * 0.35
    box('SET_plinth', (0.38, 0.38, h), (x, 3.95, 0.3 + h / 2), M_plinth, bevel=0.01)
    o = bpy.data.objects.new('HERO_display_crystal', crys_me); sc.collection.objects.link(o)
    o.location = (x, 3.95, 0.3 + h + 0.11); o.scale = (0.11, 0.11, 0.11); o.rotation_euler = (0.5, 0, rnd.random() * 3)
    crystals.append(o)
    sp = light('SPOT', 'LGT_display', (x, 3.6, 3.2), 180, target=(x, 3.95, 0.3 + h), angle=14, size=0.02, color=(1, 0.93, 0.82))
# éclairage intérieur (s'allume)
ins = [light('AREA', 'LGT_interior_%d' % i, (x, 4.9, 3.25), 0, target=(x, 4.9, 0), size=1.6, size_y=1.6, color=(1, 0.82, 0.6)) for i, x in enumerate((-2.6, 0, 2.6))]

# enseigne : lettres en relief rétro-éclairées
font = bpy.data.fonts.load(os.path.join(HERE, 'bodoni-moda-latin-500-normal.ttf'))
box('SET_sign_band', (7.6, 0.12, 0.9), (0, 3.15, 3.9), pmat('MAT_sign_band', base=(0.012, 0.012, 0.014), rough=0.3))
cu = bpy.data.curves.new('TXT_sign', 'FONT'); cu.body = 'SWAROVSKI'; cu.font = font; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
cu.size = 0.62; cu.extrude = 0.025; cu.space_character = 1.45; cu.bevel_depth = 0.003
txt = bpy.data.objects.new('SET_sign_text', cu); sc.collection.objects.link(txt)
txt.location = (0, 3.07, 3.9); txt.rotation_euler = (math.radians(90), 0, 0)
M_letters = pmat('MAT_sign_letters', base=(0.95, 0.95, 0.95), metal=0.6, rough=0.2, emit=(1, 0.97, 0.92), estr=0)
txt.data.materials.append(M_letters)
halo = light('AREA', 'LGT_sign_wash', (0, 2.6, 4.6), 0, target=(0, 3.1, 3.9), size=6, size_y=0.3, color=(1, 0.95, 0.88))

# lumière de rue + lune froide + quelques reflets
moon = light('SUN', 'LGT_moon', (0, 0, 10), 0.12, target=(1, 5, 0), color=(0.6, 0.7, 1.0))
lamp_pos = (-5.2, 0.6, 3.6)
bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=3.6, location=(lamp_pos[0], lamp_pos[1], 1.8)); p = bpy.context.active_object; p.name = 'SET_lamp_post'; p.data.materials.append(pmat('MAT_post', base=(0.02, 0.02, 0.02), metal=0.8, rough=0.4))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=lamp_pos); bl = bpy.context.active_object; bl.name = 'SET_lamp_bulb'; bl.data.materials.append(emit_mat('MAT_bulb', (1, 0.85, 0.65), 30))
light('POINT', 'LGT_street', (lamp_pos[0], lamp_pos[1], lamp_pos[2] - 0.2), 300, size=0.15, color=(1, 0.8, 0.55))

# caméra : travelling avant lent, légère contre-plongée
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt); tgt.location = (-1.2, 3.3, 2.6)
cd = bpy.data.cameras.new('CAM_main'); cd.lens = 24; cd.dof.use_dof = True; cd.dof.focus_object = tgt; cd.dof.aperture_fstop = 8
cam = bpy.data.objects.new('CAM_main', cd); sc.collection.objects.link(cam); sc.camera = cam
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
cam.location = (4.6, -5.2, 1.5); cam.keyframe_insert('location', frame=1)
cam.location = (3.6, -4.3, 1.6); cam.keyframe_insert('location', frame=FR)

# allumage : intérieur, présentoirs, enseigne
def k(datablock, prop, frame, val):
    setattr(datablock, prop, val); datablock.keyframe_insert(prop, frame=frame)
for l in ins:
    k(l.data, 'energy', 3, 0); k(l.data, 'energy', 9, 55)
for o in bpy.data.objects:
    if o.name.startswith('LGT_display'):
        e = o.data.energy; k(o.data, 'energy', 5, 0); k(o.data, 'energy', 10, e)
bsdf = M_letters.node_tree.nodes['Principled BSDF']
inp = bsdf.inputs['Emission Strength']
inp.default_value = 0; inp.keyframe_insert('default_value', frame=8)
inp.default_value = 9; inp.keyframe_insert('default_value', frame=13)
k(halo.data, 'energy', 8, 0); k(halo.data, 'energy', 13, 120)
