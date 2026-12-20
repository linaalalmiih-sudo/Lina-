"""Plan 1 — le pendentif en cristal sort de l'écran d'un téléphone posé sur une laque noire (3,4 s)."""
import bpy, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from common import reset, pmat, emit_mat, card, light, brilliant_mesh, ease_keys

FR = 51  # 3,4 s à 15 i/s
sc = reset(FR)

M_crystal = pmat('MAT_crystal', base=(1, 1, 1), rough=0.0, trans=1.0, ior=1.6, disp=0.45)
M_silver = pmat('MAT_silver', base=(0.95, 0.95, 0.97), metal=1.0, rough=0.08)
M_body = pmat('MAT_phone_body', base=(0.05, 0.05, 0.055), metal=0.95, rough=0.22)
M_floor = pmat('MAT_floor_lacquer', base=(0.006, 0.006, 0.008), rough=0.06, coat=1.0)

R = 0.0105
pend = bpy.data.objects.new('HERO_pendant', None); sc.collection.objects.link(pend)
cry = bpy.data.objects.new('HERO_crystal', brilliant_mesh(M_crystal)); sc.collection.objects.link(cry)
cry.parent = pend; cry.scale = (R, R, R); cry.rotation_euler = (math.radians(90), 0, 0)

def torus(name, major, minor, loc, rot, segs=(48, 12)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=segs[0], minor_segments=segs[1], location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(M_silver); bpy.ops.object.shade_smooth(); return o
torus('HERO_bezel', R * 1.004, 0.00065, (0, 0, 0), (math.radians(90), 0, 0)).parent = pend
torus('HERO_bail', 0.0023, 0.0006, (0, 0, R + 0.0038), (0, math.radians(90), 0)).parent = pend
bpy.ops.mesh.primitive_cylinder_add(radius=0.0008, depth=0.0026, location=(0, 0, R + 0.0011))
o = bpy.context.active_object; o.name = 'HERO_connector'; o.data.materials.append(M_silver); o.parent = pend; bpy.ops.object.shade_smooth()

bpy.ops.mesh.primitive_torus_add(major_radius=0.00105, minor_radius=0.0003, major_segments=16, minor_segments=6)
lk = bpy.context.active_object; lk.data.materials.append(M_silver); bpy.ops.object.shade_smooth(); link_me = lk.data
bpy.data.objects.remove(lk, do_unlink=True)
chain = bpy.data.objects.new('HERO_chain', None); sc.collection.objects.link(chain); chain.parent = pend
start = Vector((0, 0, R + 0.006)); step = 0.0018
for side in (-1, 1):
    end = Vector((side * 0.15, 0.01, 0.40)); d = end - start; L = d.length; d.normalize(); n = int(L / step)
    q = d.to_track_quat('Z', 'Y')
    for i in range(n):
        o = bpy.data.objects.new('LINK_%d_%03d' % (side + 1, i), link_me); sc.collection.objects.link(o); o.parent = chain
        o.location = start + d * (step * (i + 0.6))
        o.rotation_euler = q.to_euler(); o.rotation_euler.rotate_axis('Z', (i % 2) * math.pi / 2); o.rotation_euler.rotate_axis('X', math.pi / 2)

# téléphone posé
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.04, 0.0039))
ph = bpy.context.active_object; ph.name = 'SET_phone_body'; ph.scale = (0.0745, 0.154, 0.0078); bpy.ops.object.transform_apply(scale=True)
bv = ph.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0036; bv.segments = 8
ph.data.materials.append(M_body); bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.04, 0.00785))
scr = bpy.context.active_object; scr.name = 'SET_phone_screen'; scr.scale = (0.0702, 0.1495, 1); bpy.ops.object.transform_apply(scale=True)
M_screen = bpy.data.materials.new('MAT_screen'); M_screen.use_nodes = True
nt = M_screen.node_tree; N = nt.nodes; Lk = nt.links
b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (0.003, 0.003, 0.004, 1); b.inputs['Roughness'].default_value = 0.03; b.inputs['Coat Weight'].default_value = 1.0
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
mp.inputs['Location'].default_value = (0, -0.04, 0); mp.inputs['Scale'].default_value = (40, 40, 40)
cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0, 0, 0, 1); cr.color_ramp.elements[1].position = 1.0; cr.color_ramp.elements[1].color = (0.55, 0.65, 1.0, 1)
cr.color_ramp.interpolation = 'EASE'
Lk.new(tc.outputs['Object'], mp.inputs['Vector']); Lk.new(mp.outputs['Vector'], gr.inputs['Vector']); Lk.new(gr.outputs['Color'], cr.inputs['Fac'])
Lk.new(cr.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 0.9
scr.data.materials.append(M_screen)
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, 0)); fl = bpy.context.active_object; fl.name = 'ENV_floor'; fl.data.materials.append(M_floor)

# studio : softboxes invisibles à la caméra (le cristal les réfracte → éclat), clé dure, liseré
T = (0, 0, 0.05)
card('CARD_left', (0.05, 0.40), (-0.22, -0.05, 0.10), T, strength=14)
card('CARD_right', (0.04, 0.40), (0.22, -0.02, 0.12), T, color=(0.92, 0.95, 1.0), strength=12)
card('CARD_top', (0.30, 0.10), (0.0, 0.02, 0.34), T, strength=9)
card('CARD_front_low', (0.20, 0.03), (0.0, -0.30, 0.03), T, strength=10)
card('CARD_back', (0.25, 0.05), (0.03, 0.30, 0.10), T, color=(0.85, 0.9, 1.0), strength=10)
# petites sources dures tout autour : chaque facette en attrape une → scintillement + arc-en-ciel (dispersion)
import random
rnd = random.Random(1895)
for i in range(70):
    th = rnd.random() * 2 * math.pi; ph = math.acos(2 * rnd.random() - 1); r = 0.25
    loc = (r * math.sin(ph) * math.cos(th), r * math.sin(ph) * math.sin(th), 0.05 + abs(r * math.cos(ph)))
    card('CARD_sp_%02d' % i, (0.006 + rnd.random() * 0.014, 0.006 + rnd.random() * 0.014), loc, T, strength=180 + rnd.random() * 320)
# tente de lumière : grands panneaux blancs à trous (le cristal « voit » du blanc et du noir → contraste des facettes)
for i in range(46):
    th = i * 2.39996; zf = 1 - 2 * ((i + 0.5) / 46); rr = math.sqrt(1 - zf * zf); r = 0.22
    loc = (r * rr * math.cos(th), r * rr * math.sin(th), 0.05 + r * zf)
    if loc[2] < 0.012:
        continue
    card('CARD_tent_%02d' % i, (0.035 + (i % 3) * 0.012, 0.035 + (i % 4) * 0.01), loc, T, strength=5 + (i % 5) * 3)
k = light('SPOT', 'LGT_key', (-0.16, -0.20, 0.09), 35, target=(0, 0, 0.052), angle=8, size=0.002); k.data.use_shadow = False
rm = light('SPOT', 'LGT_rim', (0.14, 0.22, 0.10), 30, target=(0, 0, 0.052), angle=8, color=(0.85, 0.9, 1.0)); rm.data.use_shadow = False
for i, p in enumerate([(-0.05, -0.10, 0.11), (0.06, -0.09, 0.08), (0.0, -0.12, 0.14), (-0.08, 0.0, 0.13), (0.09, 0.02, 0.09)]):
    light('POINT', 'LGT_glint_%d' % i, p, 1.2, size=0.0008, color=(1, 0.98, 0.95))

# light linking : les softboxes n'éclairent / ne se reflètent que dans le bijou
HERO = bpy.data.collections.new('HERO_jewel'); sc.collection.children.link(HERO)
for o in bpy.data.objects:
    if o.name.startswith(('HERO_', 'LINK_')) and o.type == 'MESH':
        HERO.objects.link(o)
for o in bpy.data.objects:
    if o.name.startswith('CARD_'):
        o.visible_glossy = True
        o.light_linking.receiver_collection = HERO

# caméra : légère plongée, avance lente
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt); tgt.location = (0, 0.012, 0.036)
cd = bpy.data.cameras.new('CAM_main'); cd.lens = 50; cd.dof.use_dof = True; cd.dof.focus_object = pend; cd.dof.aperture_fstop = 5.6
cam = bpy.data.objects.new('CAM_main', cd); sc.collection.objects.link(cam); sc.camera = cam
tcn = cam.constraints.new('TRACK_TO'); tcn.target = tgt; tcn.track_axis = 'TRACK_NEGATIVE_Z'; tcn.up_axis = 'UP_Y'
cam.location = (-0.006, -0.165, 0.112); cam.keyframe_insert('location', frame=1)
cam.location = (0.006, -0.145, 0.100); cam.keyframe_insert('location', frame=FR)

def key(f, z, s, rz):
    pend.location = (0, 0.0, z); pend.scale = (s, s, s); pend.rotation_euler = (0, 0, rz)
    for p in ('location', 'scale', 'rotation_euler'):
        pend.keyframe_insert(p, frame=f)
key(1, 0.009, 0.15, 0.0)
key(20, 0.050, 1.0, math.radians(390))
key(FR, 0.053, 1.0, math.radians(455))
ease_keys(pend, {1: ('QUINT', 'EASE_OUT'), 20: ('SINE', 'EASE_IN_OUT')})

if __name__ == '__main__' and '--save' in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index('--save') + 1])
