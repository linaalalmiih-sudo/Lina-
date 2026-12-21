"""Burger dans les nuages : le burger et la boisson explosent en ingrédients,
la caméra traverse les ingrédients, tout se reforme dans la boîte « Burger à emporter ».
24 i/s, 336 images (14 s). Rendu : python render.py burger.py <dossier> [images] [pct]"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import reset, pmat, light, ease_keys

HERE = os.path.dirname(os.path.abspath(__file__))
FR = 336
sc = reset(FR, fps=24, res=(1280, 720))
c = sc.cycles
c.samples = 20; c.adaptive_threshold = 0.03
c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 4; c.transparent_max_bounces = 4
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.45
sc.view_settings.look = 'AgX - Punchy'
rnd = random.Random(7)

# ------------------------------------------------------------------ ciel
w = bpy.data.worlds.new('SKY'); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
ramp = nt.nodes.new('ShaderNodeValToRGB'); bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Window'], sep.inputs[0]); nt.links.new(sep.outputs['Y'], ramp.inputs[0])
ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (0.6, 0.76, 1.0, 1)
ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (0.1, 0.32, 0.95, 1)
nt.links.new(ramp.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.9
nt.links.new(bg.outputs[0], out.inputs[0])

light('SUN', 'LGT_sun', (-6, -8, 12), 4.5, (0, 0, 0), angle=12, color=(1, 0.95, 0.86))
light('AREA', 'LGT_fill', (6, -10, 5), 600, (8, 0, 1), size=8, color=(0.9, 0.95, 1))

# ------------------------------------------------------------------ outils
def obj(name, me, mat=None, loc=(0, 0, 0), smooth=True):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = loc
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o

def mesh_from(fn, name):
    bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me

def cyl(name, r, h, mat, seg=48, bevel=0.0, r2=None):
    def fn(bm):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r2 if r2 is not None else r, depth=h)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h / 2))
    o = obj(name, mesh_from(fn, name), mat)
    if bevel:
        m = o.modifiers.new('bev', 'BEVEL'); m.width = bevel; m.segments = 4; m.limit_method = 'ANGLE'
    return o

def sub(o, lv=2):
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = lv; m.render_levels = lv; return o

def disp(o, strength, size, tex_type='CLOUDS', direction='Z'):
    t = bpy.data.textures.new(o.name + '_tx', tex_type); t.noise_scale = size
    m = o.modifiers.new('disp', 'DISPLACE'); m.texture = t; m.strength = strength; m.direction = direction; m.texture_coords = 'LOCAL'
    return o

def bump_mat(m, scale, strength):
    n = m.node_tree.nodes; l = m.node_tree.links
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength
    l.new(nz.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], n['Principled BSDF'].inputs['Normal'])
    return m

def sss(m, w=0.25, rad=(0.4, 0.25, 0.1)):
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Subsurface Weight'].default_value = w; b.inputs['Subsurface Radius'].default_value = rad
    b.inputs['Subsurface Scale'].default_value = 0.05
    return m

# ------------------------------------------------------------------ matières
M_cloud = pmat('MAT_cloud', base=(0.97, 0.97, 1.0), rough=0.9)
M_cloud.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = 0.6
M_bun = bump_mat(pmat('MAT_bun', base=(0.86, 0.47, 0.14), rough=0.42, coat=0.35), 30, 0.08)
M_bunIn = bump_mat(pmat('MAT_bun_in', base=(0.98, 0.86, 0.62), rough=0.8), 60, 0.3)
M_ses = pmat('MAT_sesame', base=(0.98, 0.92, 0.74), rough=0.5)
M_patty = bump_mat(pmat('MAT_patty', base=(0.22, 0.1, 0.05), rough=0.6, coat=0.15), 45, 0.6)
M_cheese = sss(pmat('MAT_cheese', base=(1.0, 0.66, 0.08), rough=0.3, coat=0.3), 0.3, (1, 0.6, 0.2))
M_let = sss(pmat('MAT_lettuce', base=(0.34, 0.74, 0.1), rough=0.35, coat=0.4), 0.2, (0.3, 1, 0.2))
M_tom = pmat('MAT_tomato', base=(0.9, 0.1, 0.05), rough=0.22, coat=0.6)
M_tomIn = pmat('MAT_tomato_in', base=(1.0, 0.35, 0.22), rough=0.3, coat=0.5)
M_onion = sss(pmat('MAT_onion', base=(0.96, 0.88, 0.96), rough=0.3, coat=0.4), 0.3, (1, 0.8, 1))
M_pick = bump_mat(pmat('MAT_pickle', base=(0.42, 0.58, 0.14), rough=0.35, coat=0.5), 25, 0.2)
M_cup = pmat('MAT_cup', base=(0.96, 0.96, 0.95), rough=0.35, coat=0.2)
M_lid = pmat('MAT_lid', base=(0.93, 0.93, 0.92), rough=0.25)
M_ice = pmat('MAT_ice', base=(0.9, 0.97, 1.0), rough=0.08, trans=1.0, ior=1.31)
M_lime = sss(pmat('MAT_lime', base=(0.62, 0.86, 0.15), rough=0.3, coat=0.5), 0.3, (0.6, 1, 0.2))
M_box = bump_mat(pmat('MAT_box', base=(0.72, 0.5, 0.3), rough=0.85), 120, 0.15)
M_ink = pmat('MAT_ink', base=(0.22, 0.12, 0.05), rough=0.7)
# paille rayée
M_straw = pmat('MAT_straw', rough=0.3, coat=0.4)
n = M_straw.node_tree.nodes; l = M_straw.node_tree.links
tco = n.new('ShaderNodeTexCoord'); wv = n.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
wv.inputs['Scale'].default_value = 4.0; wv.inputs['Distortion'].default_value = 0
cr = n.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
cr.color_ramp.elements[0].color = (0.92, 0.08, 0.08, 1); cr.color_ramp.elements[1].position = 0.5; cr.color_ramp.elements[1].color = (0.98, 0.98, 0.98, 1)
l.new(tco.outputs['Object'], wv.inputs['Vector']); l.new(wv.outputs['Color'], cr.inputs[0]); l.new(cr.outputs[0], n['Principled BSDF'].inputs['Base Color'])

# ------------------------------------------------------------------ nuages
def cloud(name, center, size, k=7, flat=0.55):
    for i in range(k):
        r = size * (0.45 + rnd.random() * 0.55)
        def fn(bm, r=r): bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
        o = obj('%s_%d' % (name, i), mesh_from(fn, name), M_cloud)
        a = rnd.random() * 6.283; d = size * 0.9 * rnd.random()
        o.location = (center[0] + math.cos(a) * d * 1.4, center[1] + math.sin(a) * d * 0.8, center[2] + r * 0.2 * rnd.random())
        o.scale = (1, 1, flat + rnd.random() * 0.3)

# îles A et B, mer de nuages, nuages lointains
cloud('CLD_islandA', (0.6, 0.2, -1.1), 2.3, 9, 0.45)
cloud('CLD_islandB', (17.6, 0.2, -1.1), 2.5, 9, 0.45)
for i in range(46):
    x = -14 + i * 0.85 + rnd.random(); y = 4 + rnd.random() * 18
    cloud('CLD_sea%d' % i, (x, y, -3.2 + rnd.random() * 1.4), 2.4 + rnd.random() * 1.6, 4, 0.5)
for i in range(22):
    x = -10 + i * 1.6 + rnd.random(); y = -9 - rnd.random() * 5
    cloud('CLD_front%d' % i, (x, y, -3.6), 2.0 + rnd.random() * 1.2, 3, 0.4)
for i in range(10):
    cloud('CLD_puff%d' % i, (-4 + i * 2.6 + rnd.random(), 9 + rnd.random() * 10, 2 + rnd.random() * 5), 1.2 + rnd.random(), 4, 0.7)

# ------------------------------------------------------------------ burger
R = 1.0
parts = []   # (objet, z assemblé, épaisseur)

def bun_bottom():
    o = cyl('BG_bun_bottom', R, 0.42, M_bun, bevel=0.16); sub(o, 1)
    top = cyl('BG_bun_bottom_in', R * 0.93, 0.02, M_bunIn); top.parent = o; top.location = (0, 0, 0.42)
    return o

def bun_top():
    def fn(bm): bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=R * 1.04)
    me = mesh_from(fn, 'BG_bun_top')
    bm = bmesh.new(); bm.from_mesh(me)
    for v in bm.verts:
        if v.co.z < 0: v.co.z = 0
        v.co.z *= 0.78
    bm.to_mesh(me); bm.free()
    o = obj('BG_bun_top', me, M_bun)
    for i in range(70):   # sésame
        u = rnd.random() * 6.283; t = math.acos(1 - rnd.random() * 0.75)
        p = Vector((math.sin(t) * math.cos(u), math.sin(t) * math.sin(u), math.cos(t) * 0.78)) * R * 1.04
        def fs(bm): bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.045)
        s = obj('BG_sesame', mesh_from(fs, 'ses'), M_ses); s.parent = o; s.location = p
        s.scale = (1, 0.55, 0.3); s.rotation_euler = Vector((0, 0, 1)).rotation_difference(p.normalized()).to_euler(); s.rotation_euler.rotate_axis('Z', rnd.random() * 3)
    return o

def patty():
    o = cyl('BG_patty', R * 1.06, 0.3, M_patty, bevel=0.1); sub(o, 1); disp(o, 0.05, 0.12); return o

def cheese():
    def fn(bm):
        bmesh.ops.create_grid(bm, x_segments=24, y_segments=24, size=R * 1.08)
        for v in bm.verts:
            m = max(abs(v.co.x), abs(v.co.y)) / (R * 1.08)
            dr = max(0.0, (math.hypot(v.co.x, v.co.y) - R * 0.95) / (R * 0.5))
            v.co.z = -0.55 * dr ** 1.6
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.05)
    o = obj('BG_cheese', mesh_from(fn, 'cheese'), M_cheese); o.rotation_euler = (0, 0, 0.3); return o

def lettuce():
    def fn(bm):
        bmesh.ops.create_grid(bm, x_segments=48, y_segments=48, size=1.0)
        for v in bm.verts:
            x, y = v.co.x, v.co.y
            v.co.x = x * math.sqrt(max(0.0, 1 - y * y / 2)) * R * 1.22; v.co.y = y * math.sqrt(max(0.0, 1 - x * x / 2)) * R * 1.22
            r = math.hypot(v.co.x, v.co.y); a = math.atan2(v.co.y, v.co.x)
            v.co.z = (0.12 * math.sin(a * 9) + 0.06 * math.sin(a * 23)) * (r / R) ** 2 - 0.12 * (r / R) ** 3
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.03)
    o = obj('BG_lettuce', mesh_from(fn, 'lettuce'), M_let); disp(o, 0.12, 0.25); return o

def tomato(i):
    o = cyl('BG_tomato%d' % i, R * 0.5, 0.11, M_tom, bevel=0.03)
    o.data.materials.append(M_tomIn)
    for p in o.data.polygons:
        if abs(p.normal.z) > 0.9: p.material_index = 1
    return o

def onion(i):
    def fn(bm, Rm=R * 0.42, rm=0.035, M=48, m=12):
        vs = [[bm.verts.new(((Rm + rm * math.cos(b)) * math.cos(a), (Rm + rm * math.cos(b)) * math.sin(a), rm * math.sin(b)))
               for b in [j * 2 * math.pi / m for j in range(m)]] for a in [k * 2 * math.pi / M for k in range(M)]]
        for k in range(M):
            for j in range(m):
                bm.faces.new((vs[k][j], vs[(k + 1) % M][j], vs[(k + 1) % M][(j + 1) % m], vs[k][(j + 1) % m]))
    return obj('BG_onion%d' % i, mesh_from(fn, 'onion'), M_onion)

def pickle(i):
    o = cyl('BG_pickle%d' % i, R * 0.24, 0.05, M_pick, seg=32, bevel=0.015); return o

stack = [(bun_bottom(), 0.0), (patty(), 0.42), (cheese(), 0.74), (lettuce(), 0.8),
         (tomato(0), 0.9), (tomato(1), 0.9), (tomato(2), 0.9), (onion(0), 1.03), (onion(1), 1.03),
         (pickle(0), 1.06), (pickle(1), 1.06), (pickle(2), 1.06), (bun_top(), 1.12)]
xy = {'BG_tomato0': (-0.42, 0.18), 'BG_tomato1': (0.42, 0.2), 'BG_tomato2': (0.0, -0.42),
      'BG_onion0': (-0.3, -0.15), 'BG_onion1': (0.32, -0.1), 'BG_pickle0': (-0.35, 0.35), 'BG_pickle1': (0.4, -0.35), 'BG_pickle2': (0.05, 0.3)}

# ------------------------------------------------------------------ boisson
cup = cyl('DK_cup', 0.62, 2.0, M_cup, bevel=0.03, r2=0.78); cup.data.materials.append(M_cup)
lid = cyl('DK_lid', 0.82, 0.12, M_lid, bevel=0.04)
straw = cyl('DK_straw', 0.06, 2.0, M_straw, seg=24)
ices = [cyl('DK_ice%d' % i, 0.2, 0.36, M_ice, seg=4, bevel=0.05) for i in range(3)]
for o in ices: sub(o, 1)
limes = [cyl('DK_lime%d' % i, 0.36, 0.06, M_lime, bevel=0.02) for i in range(2)]

# ------------------------------------------------------------------ boîte (île B)
B = Vector((17.0, 0.0, 0.0))
BOX_W, BOX_D, BOX_H = 2.9, 2.6, 1.2
def box_part(name, h):
    def fn(bm):
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=(BOX_W, BOX_D, h), verts=bm.verts)
        top = [f for f in bm.faces if f.normal.z > 0.9]
        bmesh.ops.delete(bm, geom=top, context='FACES')
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=-0.05)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h / 2))
    o = obj(name, mesh_from(fn, name), M_box, smooth=False)
    m = o.modifiers.new('bev', 'BEVEL'); m.width = 0.02; m.segments = 2
    return o
base = box_part('BX_base', BOX_H); base.location = B
hinge = bpy.data.objects.new('BX_hinge', None); sc.collection.objects.link(hinge); hinge.location = B + Vector((0, BOX_D / 2, BOX_H))
lidb = box_part('BX_lid', 1.0); lidb.parent = hinge; lidb.location = (0, -BOX_D / 2, 1.0); lidb.rotation_euler = (math.pi, 0, 0)
fnt = bpy.data.fonts.load(os.path.join(HERE, 'caveat-700.ttf'))
def label(name, body, size, y, rot=0.0):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.font = fnt; cu.size = size; cu.align_x = 'CENTER'; cu.extrude = 0.004
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); cu.materials.append(M_ink)
    o.parent = lidb; o.location = (0, y, -0.075); o.rotation_euler = (math.pi, 0, rot)
    return o
T1 = label('TX_burger', '', 0.75, -0.3, 0.08); T2 = label('TX_emporte', '', 0.5, 0.45, 0.08)
W1, W2 = 'Burger', 'à emporter'
def type_on(scene, *_):
    f = scene.frame_current
    T1.data.body = W1[:max(0, min(len(W1), int((f - 300) / 2.2)))]
    T2.data.body = W2[:max(0, min(len(W2), int((f - 314) / 1.6)))]
bpy.app.handlers.frame_change_pre.clear(); bpy.app.handlers.frame_change_pre.append(type_on)
# couvercle : ouvert puis se ferme
hinge.rotation_euler = (math.radians(-118), 0, 0); hinge.keyframe_insert('rotation_euler', frame=1); hinge.keyframe_insert('rotation_euler', frame=270)
hinge.rotation_euler = (math.radians(4), 0, 0); hinge.keyframe_insert('rotation_euler', frame=292)
hinge.rotation_euler = (0, 0, 0); hinge.keyframe_insert('rotation_euler', frame=298)
ease_keys(hinge, {270: ('QUAD', 'EASE_IN'), 292: ('SINE', 'EASE_OUT')})

# ------------------------------------------------------------------ chorégraphie
A = Vector((0, 0, 0))
CUPA = Vector((2.3, 0.6, 0)); CUPB = Vector((19.5, 0.8, 0))
def key(o, f, loc, rot, s=None):
    o.location = loc; o.rotation_euler = rot; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    if s is not None:
        o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.keyframe_insert('scale', frame=f)

def flight(o, home_a, home_b, rot0, spot, spin, pop=True):
    """home_a → (explosion) spot → dérive → home_b"""
    if pop:
        key(o, 6, home_a + Vector((0, 0, 0.6)), rot0, 0.001); key(o, 22, home_a, rot0, 1.0)
        ease_keys(o, {6: ('BACK', 'EASE_OUT')})
    key(o, 40, home_a, rot0)
    r1 = Euler((rot0[0] + spin[0], rot0[1] + spin[1], rot0[2] + spin[2]))
    key(o, 76, spot, r1)
    r2 = Euler((r1[0] + spin[0] * 0.5, r1[1] + spin[1] * 0.5, r1[2] + spin[2] * 0.5))
    key(o, 226, spot + Vector((0.6, 0.0, 0.35)), r2)
    key(o, 262, home_b, rot0)
    ease_keys(o, {40: ('QUINT', 'EASE_OUT'), 76: ('SINE', 'EASE_IN_OUT'), 226: ('CUBIC', 'EASE_IN_OUT')})

# points de passage de l'explosion : de x≈1.5 à x≈14, de part et d'autre du trajet caméra (y≈-3)
names = [o.name for o, _ in stack]
spots = {}
xs = [1.8 + i * 0.95 for i in range(len(stack) + 9)]
order = ['BG_bun_top', 'BG_lettuce', 'BG_tomato0', 'BG_pickle0', 'BG_cheese', 'BG_onion0', 'BG_tomato1', 'BG_patty',
         'BG_pickle1', 'BG_onion1', 'BG_tomato2', 'BG_pickle2', 'BG_bun_bottom']
side = [1, -1]
for i, nm in enumerate(order):
    y = (-1.35 if i % 2 else 0.9) + rnd.uniform(-0.3, 0.3)
    spots[nm] = Vector((1.8 + i * 1.02, y, 1.3 + rnd.uniform(0, 1.3)))
for o, z in stack:
    off = Vector((*xy.get(o.name, (0, 0)), z))
    spin = (rnd.uniform(1.2, 2.6) * rnd.choice(side), rnd.uniform(0.8, 2.0) * rnd.choice(side), rnd.uniform(-2, 2))
    flight(o, A + off, B + Vector((0, 0, 0.06)) + off, Euler((0, 0, 0)), spots[o.name], spin)
# boisson : couvercle, paille, glaçons, citrons, gobelet
cup_spots = [Vector((5.2, -0.4, 2.9)), Vector((8.8, 0.2, 3.1)), Vector((3.6, -1.6, 2.2)), Vector((7.4, -1.9, 0.9)), Vector((11.6, -1.5, 2.6)),
             Vector((6.3, -1.2, 2.5)), Vector((10.2, 0.4, 1.0)), Vector((13.3, 1.0, 1.9))]
drink = [(lid, Vector((0, 0, 2.0))), (straw, Vector((0.18, 0.1, 1.2))), (ices[0], Vector((-0.45, -0.35, 2.12))), (ices[1], Vector((0.1, -0.55, 2.12))),
         (ices[2], Vector((0.45, -0.3, 2.12))), (limes[0], Vector((-0.9, -0.6, 0.03))), (limes[1], Vector((0.9, -0.8, 0.03))), (cup, Vector((0, 0, 0)))]
for (o, off), sp in zip(drink, cup_spots):
    rot0 = Euler((0.2, 0, 0)) if o.name.startswith('DK_straw') else (Euler((math.pi / 2, 0, rnd.random())) if 'lime' in o.name else Euler((0, 0, rnd.random())))
    flight(o, CUPA + off, CUPB + off, rot0, sp, (rnd.uniform(1, 2.5), rnd.uniform(-2, 2), rnd.uniform(-1.5, 1.5)))
# léger rebond du burger reformé
for o, z in stack:
    if o.name == 'BG_bun_top':
        hb = B + Vector((0, 0, 0.06 + z))
        key(o, 266, hb + Vector((0, 0, 0.12)), Euler((0, 0, 0))); key(o, 270, hb - Vector((0, 0, 0.06)), Euler((0, 0, 0)))

# ------------------------------------------------------------------ caméra
cd = bpy.data.cameras.new('CAM'); cd.lens = 32; cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.2
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt)
cd.dof.focus_object = tgt
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
def ck(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
ck(1, (-5.5, -10.5, 4.2), (0.9, 0, 0.9))
ck(38, (-2.4, -7.0, 2.4), (0.9, 0, 0.9))
ck(70, (-0.6, -5.2, 2.0), (2.5, 0, 1.4))
ck(100, (2.2, -3.4, 1.9), (5.0, 0, 1.8))
ck(150, (6.0, -3.0, 1.8), (9.0, 0, 1.8))
ck(200, (10.4, -3.0, 1.9), (13.5, 0, 1.6))
ck(232, (13.4, -4.2, 2.2), (17.0, 0, 1.2))
ck(262, (15.0, -6.6, 3.4), (17.4, 0, 1.0))
ck(336, (16.5, -4.4, 6.2), (17.0, 0.1, 1.7))
ease_keys(cam, {1: ('SINE', 'EASE_IN_OUT'), 262: ('SINE', 'EASE_OUT')})
