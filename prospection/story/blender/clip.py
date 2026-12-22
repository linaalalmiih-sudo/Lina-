"""Vidéo produit 130 images (25 i/s) sur fond transparent, pour le moteur scroll-story.
VARIANT=barbier|onglerie|institut  python render.py clip.py <out> [frames|all] [pct]
Déroulé calé sur le brief : 0-8 le coffret s'ouvre, 20-31 l'objet sort, 32-38 le coffret part,
45-66 l'outil dépose le dôme, 67-83 la coulée, 76-85 les éléments arrivent en volant, 97-110 la pluie de paillettes, puis tenue."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Euler, noise
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import reset

V = os.environ.get('VARIANT', 'barbier')
SPP = int(os.environ.get('SPP', 24))
sc = reset(130, fps=25, res=(1280, 720))
sc.frame_start, sc.frame_end = 0, 129
c = sc.cycles; c.samples = SPP; c.adaptive_threshold = 0.02; c.max_bounces = 8; c.transmission_bounces = 8; c.glossy_bounces = 4
sc.render.film_transparent = True
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
R = random.Random(72)

# ------------------------------------------------------------------ palette par variante
P = {
 'barbier': dict(case=(0.16, 0.08, 0.04), case_r=0.35, trim=(0.85, 0.62, 0.3), hero=(0.015, 0.015, 0.017), hero_r=0.18, rim=(0.9, 0.68, 0.32),
                 dollop=(0.93, 0.93, 0.9), dollop_r=0.55, foam=True, pour=(0.85, 0.42, 0.06), pour_t=0.55, pour_r=0.05,
                 fly=['blade', 'chip'], fly_col=[(0.85, 0.85, 0.88), (0.55, 0.3, 0.14)], drop=(0.95, 0.97, 1.0), drop_metal=0.0, tool='brush'),
 'onglerie': dict(case=(0.78, 0.55, 0.58), case_r=0.3, trim=(0.92, 0.7, 0.62), hero=(0.97, 0.9, 0.92), hero_r=0.12, rim=(0.95, 0.72, 0.62),
                  dollop=(0.98, 0.72, 0.8), dollop_r=0.25, foam=False, pour=(0.55, 0.0, 0.05), pour_t=0.0, pour_r=0.02,
                  fly=['gem', 'tip'], fly_col=[(1, 1, 1), (0.85, 0.08, 0.18)], drop=(1.0, 0.78, 0.85), drop_metal=1.0, tool='polish'),
 'institut': dict(case=(0.88, 0.84, 0.78), case_r=0.4, trim=(0.85, 0.66, 0.38), hero=(0.95, 0.96, 0.97), hero_r=0.25, rim=(0.85, 0.66, 0.38),
                  dollop=(0.97, 0.95, 0.92), dollop_r=0.35, foam=False, pour=(0.95, 0.62, 0.12), pour_t=0.7, pour_r=0.03,
                  fly=['petal', 'pearl'], fly_col=[(0.95, 0.55, 0.6), (0.96, 0.93, 0.88)], drop=(1.0, 0.75, 0.3), drop_metal=1.0, tool='spatula'),
}[V]


def mat(name, col, rough=0.4, metal=0.0, trans=0.0, coat=0.0, sss=0.0, ior=1.45, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.03
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (0.6, 0.4, 0.3)
    return m


def obj(me, name, m=None, parent=None):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if m: me.materials.append(m)
    if parent: o.parent = parent
    return o


def smooth(o):
    for p in o.data.polygons: p.use_smooth = True


def box(name, sx, sy, sz, m, bevel=0.04, seg=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=seg, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = obj(me, name, m); smooth(o); return o


def lathe(name, prof, m, seg=96):
    """prof : liste (r, z) ; révolution autour de Z."""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            try: bm.faces.new((a[i], a[j], b[j], b[i]))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = obj(me, name, m); smooth(o)
    mo = o.modifiers.new('sub', 'SUBSURF'); mo.levels = 1; mo.render_levels = 2
    return o


def key(o, f, loc=None, rot=None, scl=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if scl is not None: o.scale = scl if hasattr(scl, '__len__') else (scl,) * 3; o.keyframe_insert('scale', frame=f)


def ease(o, kind='BEZIER'):
    ad = o.animation_data
    if not ad or not ad.action: return
    act = ad.action; fcs = getattr(act, 'fcurves', None)
    if fcs is None: fcs = [fc for l in act.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points: kp.interpolation = kind


# ------------------------------------------------------------------ éclairage studio (la caméra ne voit pas le monde)
w = sc.world; nt = w.node_tree; nt.nodes.clear()
bg = nt.nodes.new('ShaderNodeBackground'); grad = nt.nodes.new('ShaderNodeTexGradient'); tc = nt.nodes.new('ShaderNodeTexCoord')
mp = nt.nodes.new('ShaderNodeMapRange'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(tc.outputs['Generated'], sep.inputs[0])
ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.05, 0.045, 0.04, 1); ramp.color_ramp.elements[1].color = (0.9, 0.86, 0.8, 1)
nt.links.new(sep.outputs[2], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.6
out = nt.nodes.new('ShaderNodeOutputWorld'); nt.links.new(bg.outputs[0], out.inputs[0])


def area(name, loc, tgt, e, col, size, sy=None):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = e; d.color = col; d.size = size
    if sy: d.shape = 'RECTANGLE'; d.size_y = sy
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area('KEY', (-4.5, -6, 5.5), (0, 0, 1), 1400, (1.0, 0.95, 0.88), 4)
area('FILL', (5, -6, 2.5), (0, 0, 1), 420, (0.92, 0.95, 1.0), 5)
area('RIM_L', (-5, 4, 3), (0, 0, 1), 900, (1.0, 0.85, 0.7), 1.2, 6)
area('RIM_R', (5, 4, 3), (0, 0, 1), 900, (1.0, 0.85, 0.7), 1.2, 6)
area('TOP', (0, 0, 7), (0, 0, 0), 500, (1, 1, 1), 5)

# ------------------------------------------------------------------ caméra : 1 m ≈ 283 px, base de l'objet vers y ≈ 820
cd = bpy.data.cameras.new('CAM'); cd.lens = 50; cd.sensor_width = 36
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -5.4, 2.0); cam.rotation_euler = (Vector((0, 0, 0.78)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

# ------------------------------------------------------------------ 1. le coffret (0-38)
M_case = mat('case', P['case'], P['case_r'], coat=0.4)
M_trim = mat('trim', P['trim'], 0.22, metal=1.0)
M_in = mat('lining', tuple(x * 0.5 for x in P['case']), 0.8)
case = bpy.data.objects.new('CASE', None); sc.collection.objects.link(case)
cw, cdp, ch = 2.3, 1.7, 0.42
base = box('case_base', cw, cdp, ch, M_case, 0.05); base.parent = case; base.location = (0, 0, ch / 2)
lining = box('case_lining', cw - 0.16, cdp - 0.16, 0.05, M_in, 0.02); lining.parent = case; lining.location = (0, 0, ch - 0.02)
band = box('case_band', cw + 0.02, cdp + 0.02, 0.05, M_trim, 0.02); band.parent = case; band.location = (0, 0, ch - 0.06)
hinge = bpy.data.objects.new('LID_HINGE', None); sc.collection.objects.link(hinge); hinge.parent = case; hinge.location = (0, cdp / 2, ch)
lid = box('case_lid', cw, cdp, 0.18, M_case, 0.06); lid.parent = hinge; lid.location = (0, -cdp / 2, 0.09)
latch = box('case_latch', 0.3, 0.06, 0.12, M_trim, 0.02); latch.parent = hinge; latch.location = (0, -cdp - 0.02, 0.05)
key(hinge, 0, rot=(math.radians(-6), 0, 0)); key(hinge, 1, rot=(math.radians(-8), 0, 0)); key(hinge, 8, rot=(math.radians(-112), 0, 0)); key(hinge, 10, rot=(math.radians(-106), 0, 0))
key(case, 0, loc=(0, 0, 0)); key(case, 31, loc=(0, 0, 0)); key(case, 38, loc=(0, 1.5, 8.5))
key(case, 31, rot=(0, 0, 0)); key(case, 38, rot=(math.radians(-25), 0, math.radians(8)))

# vapeur : plans à bruit, émissifs et transparents
def steam(i):
    bpy.ops.mesh.primitive_plane_add(size=1); s = bpy.context.active_object; s.name = f'steam{i}'
    s.scale = (1.3, 1, 2.2); s.rotation_euler = (math.pi / 2, 0, R.uniform(-.3, .3))
    m = bpy.data.materials.new(f'steam{i}'); m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links; N.clear()
    tc2 = N.new('ShaderNodeTexCoord'); mp2 = N.new('ShaderNodeMapping'); mp2.inputs['Location'].default_value = (i * 3.1, 0, 0)
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.5; nz.inputs['Detail'].default_value = 4; nz.noise_dimensions = '4D'
    L.new(tc2.outputs['Generated'], mp2.inputs[0]); L.new(mp2.outputs[0], nz.inputs['Vector'])
    for f, v in ((0, 0), (40, 3)): nz.inputs['W'].default_value = v + i; nz.inputs['W'].keyframe_insert('default_value', frame=f)
    gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; mp3 = N.new('ShaderNodeMapping'); mp3.inputs['Location'].default_value = (-.5, -.5, 0); mp3.inputs['Scale'].default_value = (2, 2, 1)
    L.new(tc2.outputs['Generated'], mp3.inputs[0]); L.new(mp3.outputs[0], gr.inputs[0])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.45; cr.color_ramp.elements[1].position = 0.75; L.new(nz.outputs['Fac'], cr.inputs[0])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(cr.outputs[0], mul.inputs[0]); L.new(gr.outputs[0], mul.inputs[1])
    am = N.new('ShaderNodeMath'); am.operation = 'MULTIPLY'; L.new(mul.outputs[0], am.inputs[0])
    for f, v in ((0, .15), (3, .55), (14, .45), (26, 0.0)): am.inputs[1].default_value = v; am.inputs[1].keyframe_insert('default_value', frame=f)
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1, 1, 1, 1); em.inputs['Strength'].default_value = 1.4
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); L.new(am.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    o2 = N.new('ShaderNodeOutputMaterial'); L.new(mx.outputs[0], o2.inputs[0]); s.data.materials.append(m)
    s.visible_shadow = False
    x0 = (i - 1) * 0.6
    key(s, 0, loc=(x0, -0.2, 1.2)); key(s, 28, loc=(x0 + R.uniform(-.3, .3), -0.2, 3.6))
# vapeur retirée (artefacts carrés)

# ------------------------------------------------------------------ 2. l'objet héros (sort 20-31, se pose 32-38)
M_hero = mat('hero', P['hero'], P['hero_r'], coat=0.6, trans=0.9 if V == 'institut' else 0.0, ior=1.5)
if V == 'institut':
    b = M_hero.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.28
M_rim = mat('rim', P['rim'], 0.2, metal=1.0)
hero = bpy.data.objects.new('HERO', None); sc.collection.objects.link(hero)
if V == 'barbier':      # bol à raser : céramique noire, liseré or
    prof = [(0.0, 0.0), (0.5, 0.0), (0.56, 0.03), (0.6, 0.1), (0.78, 0.45), (0.82, 0.62), (0.84, 0.66), (0.8, 0.68), (0.76, 0.62), (0.6, 0.22), (0.0, 0.2)]
    rim_z, top_z, dome_r = 0.66, 0.66, 0.66
elif V == 'onglerie':   # coupelle nacrée basse
    prof = [(0.0, 0.0), (0.42, 0.0), (0.5, 0.04), (0.92, 0.3), (0.98, 0.4), (0.99, 0.44), (0.94, 0.46), (0.88, 0.38), (0.45, 0.16), (0.0, 0.14)]
    rim_z, top_z, dome_r = 0.45, 0.4, 0.62
else:                   # pot en verre épais
    prof = [(0.0, 0.0), (0.72, 0.0), (0.78, 0.04), (0.8, 0.12), (0.8, 0.78), (0.76, 0.82), (0.7, 0.82), (0.7, 0.3), (0.0, 0.3)]
    rim_z, top_z, dome_r = 0.82, 0.82, 0.6
body = lathe('hero_body', prof, M_hero); body.parent = hero
rim = lathe('hero_rim', [(prof[6][0] + 0.005, rim_z - 0.02), (prof[6][0] + 0.02, rim_z), (prof[6][0] - 0.05, rim_z + 0.012)], M_rim); rim.parent = hero
if V == 'institut':   # fond de pot doré, visible à travers le verre
    gold = lathe('hero_base', [(0, 0.02), (0.7, 0.02), (0.7, 0.08), (0, 0.08)], M_rim); gold.parent = hero
key(hero, 0, loc=(0, 0, 0.12)); key(hero, 20, loc=(0, 0, 0.12)); key(hero, 31, loc=(0, -0.3, 1.25)); key(hero, 38, loc=(0, 0, 0.0)); key(hero, 41, loc=(0, 0, 0.03)); key(hero, 44, loc=(0, 0, 0.0))
key(hero, 0, rot=(0, 0, 0)); key(hero, 20, rot=(0, 0, 0)); key(hero, 28, rot=(math.radians(-14), math.radians(6), 0)); key(hero, 38, rot=(0, 0, math.radians(-8)))
key(hero, 0, scl=0.92); key(hero, 20, scl=0.92); key(hero, 31, scl=1.0)

# ------------------------------------------------------------------ 3. le dôme déposé par l'outil (45-66)
def blob(name, r, m, flat=0.72, rough_amp=0.06, seed=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=r); o = bpy.context.active_object; o.name = name
    for v in o.data.vertices:
        p = v.co.copy(); n = noise.noise(p * 3.0 + Vector((seed, 0, 0)))
        v.co = p * (1 + rough_amp * n + (0.025 * noise.noise(p * 14.0 + Vector((0, seed, 0))) if rough_amp > 0.08 else 0))
        if v.co.z < -r * 0.15: v.co.z = -r * 0.15 + (v.co.z + r * 0.15) * 0.25
        v.co.z *= flat
    smooth(o); o.data.materials.append(m); return o
M_dol = mat('dollop', P['dollop'], P['dollop_r'], sss=0.4 if V != 'onglerie' else 0.2, coat=0.0 if P['foam'] else 0.5)
if P['foam']:   # mousse : bump fin
    t = M_dol.node_tree; nz = t.nodes.new('ShaderNodeTexVoronoi'); nz.inputs['Scale'].default_value = 90
    bmp = t.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.35
    t.links.new(nz.outputs['Distance'], bmp.inputs['Height']); t.links.new(bmp.outputs['Normal'], t.nodes['Principled BSDF'].inputs['Normal'])
dol = blob('DOLLOP', dome_r, M_dol, flat=0.78 if V != 'onglerie' else 0.7, rough_amp=0.09 if P['foam'] else 0.035)
if V == 'institut':   # crème en tourbillon : pointe en haut
    for v in dol.data.vertices:
        if v.co.z > 0: v.co.z *= 1 + 0.35 * (v.co.z / dome_r) ** 3
D_REST = Vector((0, 0, top_z + 0.08))

# outil : arrive d'en haut à droite, manche qui sort du cadre
M_tool = mat('tool', (0.04, 0.04, 0.045), 0.25, coat=0.5)
M_chrome = mat('chrome', (0.92, 0.92, 0.95), 0.12, metal=1.0)
tool = bpy.data.objects.new('TOOL', None); sc.collection.objects.link(tool)
if P['tool'] == 'brush':
    h1 = lathe('brush_handle', [(0, 0), (0.22, 0), (0.26, 0.15), (0.2, 0.5), (0.24, 0.9), (0.28, 1.0), (0, 1.0)], M_tool); h1.parent = tool
    knot = lathe('brush_knot', [(0, -0.75), (0.22, -0.6), (0.36, -0.3), (0.3, 0.0), (0, 0.0)], mat('bristle', (0.82, 0.76, 0.66), 0.7)); knot.parent = tool
    ring = lathe('brush_ring', [(0.27, -0.02), (0.27, 0.1), (0.23, 0.1), (0.23, -0.02)], M_rim); ring.parent = tool
    for o in (h1, knot, ring): o.rotation_euler = (0, math.radians(-90), 0)
    h1.location = (0.15, 0, 0); ring.location = (0.15, 0, 0); knot.location = (0.15, 0, 0)
    tip = Vector((-0.7, 0, 0))
elif P['tool'] == 'polish':
    cap = lathe('polish_cap', [(0, 0), (0.16, 0), (0.16, 2.4), (0.12, 2.45), (0, 2.45)], M_tool); cap.parent = tool
    stem = lathe('polish_stem', [(0, -0.6), (0.03, -0.6), (0.03, 0), (0, 0)], M_chrome); stem.parent = tool
    br = lathe('polish_brush', [(0, -0.95), (0.08, -0.9), (0.09, -0.6), (0, -0.6)], mat('pbr', P['pour'], 0.15, coat=1.0)); br.parent = tool
    for o in (cap, stem, br): o.rotation_euler = (0, math.radians(-90), 0)
    tip = Vector((-0.95, 0, 0))
else:
    sp = box('spatula', 2.6, 0.34, 0.035, M_rim, 0.015); sp.parent = tool; sp.location = (1.1, 0, 0)
    tip = Vector((-0.15, 0, 0))
tool.rotation_mode = 'XYZ'
# arrivée 45-51, pose 51-58, tenue jusqu'à 63, départ 64-66
key(tool, 0, loc=(7, -0.2, 6)); key(tool, 44, loc=(7, -0.2, 6)); key(tool, 51, loc=Vector((1.0, -0.2, 1.75)) - tip); key(tool, 58, loc=D_REST + Vector((0.55, -0.2, 0.55)) - tip)
key(tool, 63, loc=D_REST + Vector((0.75, -0.2, 0.75)) - tip); key(tool, 66, loc=(2.5, -0.2, 7.5))
key(tool, 0, rot=(0, math.radians(18), 0)); key(tool, 51, rot=(0, math.radians(22), 0)); key(tool, 58, rot=(0, math.radians(30), 0)); key(tool, 66, rot=(0, math.radians(10), 0))
# le dôme voyage avec l'outil jusqu'à 56 puis reste posé
key(dol, 0, loc=(7, -0.2, 6), scl=0.0); key(dol, 44, loc=(7, -0.2, 6), scl=0.0)
key(dol, 45, loc=Vector((7, -0.2, 6)) + Vector((0, 0, 0)), scl=0.9)
key(dol, 51, loc=Vector((1.0, -0.2, 1.75)) + Vector((-0.45, 0, -0.35)), scl=0.9)
key(dol, 56, loc=D_REST + Vector((0, 0, 0.12)), scl=(1.0, 1.0, 0.9)); key(dol, 58, loc=D_REST, scl=(1.06, 1.06, 0.86)); key(dol, 62, loc=D_REST, scl=1.0)

# ------------------------------------------------------------------ 4. la coulée (67-83) : filet qui descend + nappage révélé de haut en bas
M_pour = mat('pour', P['pour'], P['pour_r'], coat=1.0, trans=P['pour_t'], ior=1.47, sss=0.0)
cu = bpy.data.curves.new('stream', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.075; cu.bevel_resolution = 6; cu.use_fill_caps = True
spl = cu.splines.new('BEZIER'); spl.bezier_points.add(2)
top = D_REST + Vector((0.05, 0, dome_r * 0.78 + 0.02))
for i, pz in enumerate((7.5, 4.0, top.z)):
    bp = spl.bezier_points[i]; bp.co = (0.05 + 0.02 * i, 0, pz); bp.handle_left_type = bp.handle_right_type = 'AUTO'
stream = obj(cu, 'STREAM', M_pour)
for f, bs, be in ((0, 0, 0), (66, 0, 0), (67, 0, 0.05), (71, 0, 1.0), (78, 0, 1.0), (83, 1.0, 1.0)):
    cu.bevel_factor_start = bs; cu.bevel_factor_end = be
    cu.keyframe_insert('bevel_factor_start', frame=f); cu.keyframe_insert('bevel_factor_end', frame=f)
for f, d in ((66, 0.075), (78, 0.07), (82, 0.03)): cu.bevel_depth = d; cu.keyframe_insert('bevel_depth', frame=f)
# nappage : copie du dôme gonflée, coulures, révélée par un seuil en Z animé
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=dome_r * 1.035); gl = bpy.context.active_object; gl.name = 'GLAZE'
for v in gl.data.vertices:
    p = v.co.copy(); ang = math.atan2(p.y, p.x)
    drip = max(0.0, math.sin(ang * 5 + 0.7) * 0.6 + math.sin(ang * 9 + 2.1) * 0.4) ** 1.6
    zf = p.z / (dome_r * 1.035)
    if zf < 0.35:
        p.z -= drip * 0.5 * (0.35 - zf) * 2.2
        p.x *= 1 + 0.06 * drip; p.y *= 1 + 0.06 * drip
    v.co = p
    if v.co.z < -dome_r * 0.6: v.co.z = -dome_r * 0.6
    v.co.z *= 0.8 if V != 'onglerie' else 0.72
bm = bmesh.new(); bm.from_mesh(gl.data); kill = []
for v in bm.verts:
    p = v.co; ang = math.atan2(p.y, p.x); zf = p.z / (dome_r * 0.8)
    drip = max(0.0, math.sin(ang * 5 + 0.7) * 0.6 + math.sin(ang * 9 + 2.1) * 0.4) ** 1.6
    if zf < 0.32 - drip * 1.2: kill.append(v)
bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(gl.data); bm.free()
smooth(gl); so = gl.modifiers.new('ep', 'SOLIDIFY'); so.thickness = 0.035; so.offset = 1
sb = gl.modifiers.new('sub', 'SUBSURF'); sb.levels = 1; sb.render_levels = 2
Mg = M_pour.copy(); Mg.name = 'glaze'; t = Mg.node_tree; N = t.nodes; L = t.links
geo = N.new('ShaderNodeNewGeometry'); sepz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sepz.inputs[0])
thr = N.new('ShaderNodeValue')
for f, v in ((0, 9.0), (70, top.z + 0.05), (86, D_REST.z - dome_r * 0.75)): thr.outputs[0].default_value = v; thr.outputs[0].keyframe_insert('default_value', frame=f)
cmp = N.new('ShaderNodeMath'); cmp.operation = 'GREATER_THAN'; L.new(sepz.outputs[2], cmp.inputs[0]); L.new(thr.outputs[0], cmp.inputs[1])
tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); outm = N['Material Output']
L.new(cmp.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(N['Principled BSDF'].outputs[0], mx.inputs[2]); L.new(mx.outputs[0], outm.inputs[0])
gl.data.materials.append(Mg)
gl.parent = dol   # suit le dôme
gl.location = (0, 0, 0.02)

# ------------------------------------------------------------------ 5. les éléments qui arrivent en volant (76-85)
def piece(kind, col):
    if kind == 'blade':
        o = box('blade', 0.62, 0.02, 0.24, mat('blade', col, 0.1, metal=1.0), 0.008, 2)
        hole = box('blade_slot', 0.36, 0.05, 0.05, mat('slot', (0.05, 0.05, 0.05), 0.5), 0.01); hole.parent = o
    elif kind == 'chip':
        o = box('chip', 0.32, 0.09, 0.2, mat('cedar', col, 0.65), 0.02, 2)
    elif kind == 'gem':
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.17, radius2=0.1, depth=0.12); o = bpy.context.active_object
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.17, radius2=0.0, depth=0.18, location=(0, 0, -0.15)); o2 = bpy.context.active_object
        o2.parent = o; m = mat('gem', col, 0.0, trans=1.0, ior=2.0); o.data.materials.append(m); o2.data.materials.append(m)
    elif kind == 'tip':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.2); o = bpy.context.active_object
        o.scale = (0.75, 0.25, 1.25); bpy.ops.object.transform_apply(scale=True); smooth(o); o.data.materials.append(mat('tipm', col, 0.05, coat=1.0))
    elif kind == 'petal':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.28); o = bpy.context.active_object
        for v in o.data.vertices: v.co.y *= 0.12; v.co.y += 0.12 * (v.co.x ** 2 + v.co.z ** 2) * 3
        smooth(o); o.data.materials.append(mat('petalm', col, 0.45, sss=0.5))
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.13); o = bpy.context.active_object; smooth(o)
        o.data.materials.append(mat('pearlm', col, 0.18, coat=1.0, sss=0.3))
    return o
spots = [(-1.75, 1.55), (-1.95, 0.75), (-1.6, 0.05), (-2.25, 1.95), (1.7, 1.65), (2.0, 0.85), (1.65, 0.1), (2.25, 1.35), (-1.05, 2.15), (1.1, 2.1), (-2.35, 0.3), (2.4, 0.35)]
spots = [(x * 0.62, z * 0.62 + 0.15) for x, z in spots]
for i, (x, z) in enumerate(spots):
    kind = P['fly'][i % 2]; o = piece(kind, P['fly_col'][i % 2]); o.name = f'FLY{i}'
    y = R.uniform(-0.7, 0.3); sgn = 1 if x > 0 else -1
    start = Vector((x * 3.2 + sgn * 2, y - 2, z + R.uniform(-1.5, 2.5)))
    t0 = 76 + (i % 6) * 1.2; t1 = t0 + 5 + R.uniform(0, 2)
    r0 = Euler((R.uniform(-3, 3), R.uniform(-3, 3), R.uniform(-3, 3))); r1 = Euler((R.uniform(-.6, .6), R.uniform(-.6, .6), R.uniform(-.8, .8)))
    s = R.uniform(0.85, 1.25)
    key(o, 0, loc=start, rot=r0, scl=0.0); key(o, int(t0) - 1, loc=start, rot=r0, scl=0.0); key(o, int(t0), loc=start, rot=r0, scl=s)
    key(o, int(t1), loc=(x, y, z), rot=r1, scl=s)
    key(o, 129, loc=(x + sgn * 0.08, y, z + R.uniform(-.08, .1)), rot=(r1.x + .2, r1.y - .15, r1.z + .25), scl=s)

# ------------------------------------------------------------------ 6. pluie de paillettes / copeaux sur le dôme (97-110)
M_drop = mat('drop', P['drop'], 0.2, metal=P['drop_metal'], coat=0.5)
for i in range(70):
    a = R.uniform(0, 2 * math.pi); rr = dome_r * math.sqrt(R.uniform(0, 0.75))
    x, y = rr * math.cos(a), rr * math.sin(a)
    zs = D_REST.z + math.sqrt(max(0.0, dome_r ** 2 - rr ** 2)) * (0.8 if V != 'onglerie' else 0.72) + 0.07
    o = box(f'flake{i}', R.uniform(.05, .09), R.uniform(.05, .09), 0.03, M_drop, 0.004, 1)
    t0 = 97 + R.uniform(0, 9); t1 = t0 + 3.5
    hi = Vector((x + R.uniform(-.3, .3), y, zs + 2.4)); rest = (x, y, zs)
    r0 = Euler((R.uniform(-3, 3), R.uniform(-3, 3), R.uniform(-3, 3))); r1 = Euler((R.uniform(-.4, .4), R.uniform(-.4, .4), R.uniform(-3, 3)))
    key(o, 0, loc=hi, rot=r0, scl=0.0); key(o, int(t0), loc=hi, rot=r0, scl=0.0); key(o, int(t0) + 1, loc=hi, rot=r0, scl=1.0)
    key(o, int(t1) + 1, loc=rest, rot=r1, scl=1.0)
    o.parent = None

for o in sc.objects: ease(o)
print('SCENE OK', V)
