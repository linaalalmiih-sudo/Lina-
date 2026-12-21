"""SMASH CLUB (marque inventée) — « Compose ton burger ». Vertical 9:16, 24 i/s, 288 images (12 s).
Chaque ingrédient tombe sur le rythme et s'empile, puis plan héros. L'interface (puces de l'appli,
bouton Commander) est ajoutée par-dessus dans index.html. Rendu : python render.py smash.py <dossier> [images] [pct]"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import reset, pmat, light, ease_keys

HERE = os.path.dirname(os.path.abspath(__file__))
FR = 288
sc = reset(FR, fps=24, res=(720, 1280))
c = sc.cycles
c.samples = 22; c.adaptive_threshold = 0.03
c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 4
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.view_settings.look = 'AgX - Punchy'
rnd = random.Random(42)

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
wn, wl = w.node_tree.nodes, w.node_tree.links
bgA = wn['Background']; bgA.inputs['Color'].default_value = (0.55, 0.3, 0.24, 1); bgA.inputs['Strength'].default_value = 0.45
tcw = wn.new('ShaderNodeTexCoord'); sub_ = wn.new('ShaderNodeVectorMath'); sub_.operation = 'SUBTRACT'; sub_.inputs[1].default_value = (0.5, 0.5, 0)
mul_ = wn.new('ShaderNodeVectorMath'); mul_.operation = 'MULTIPLY'; mul_.inputs[1].default_value = (1.0, 1.78, 0)
ln_ = wn.new('ShaderNodeVectorMath'); ln_.operation = 'LENGTH'
rw = wn.new('ShaderNodeValToRGB')
rw.color_ramp.elements[0].position = 0.0; rw.color_ramp.elements[0].color = (1.0, 0.08, 0.02, 1)
rw.color_ramp.elements[1].position = 1.1; rw.color_ramp.elements[1].color = (0.14, 0.01, 0.01, 1)
rw.color_ramp.elements.new(0.5).color = (0.6, 0.015, 0.01, 1)
bgC = wn.new('ShaderNodeBackground'); bgC.inputs['Strength'].default_value = 1.0
lp = wn.new('ShaderNodeLightPath'); mx = wn.new('ShaderNodeMixShader')
wl.new(tcw.outputs['Window'], sub_.inputs[0]); wl.new(sub_.outputs[0], mul_.inputs[0]); wl.new(mul_.outputs[0], ln_.inputs[0])
wl.new(ln_.outputs['Value'], rw.inputs[0]); wl.new(rw.outputs[0], bgC.inputs['Color'])
wl.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); wl.new(bgA.outputs[0], mx.inputs[1]); wl.new(bgC.outputs[0], mx.inputs[2])
wl.new(mx.outputs[0], wn['World Output'].inputs['Surface'])

light('AREA', 'LGT_key', (-4.5, -5.0, 5.0), 900, (0, 0, 1.0), size=3.5, color=(1.0, 0.9, 0.8))
light('AREA', 'LGT_rimL', (-3.5, 3.5, 3.0), 900, (0, 0, 1.0), size=1.5, size_y=4.0, color=(1.0, 0.55, 0.35))
light('AREA', 'LGT_rimR', (3.8, 3.0, 2.6), 1000, (0, 0, 1.0), size=1.5, size_y=4.0, color=(1.0, 0.8, 0.45))
light('AREA', 'LGT_top', (0, 0, 7), 500, (0, 0, 0), size=4, color=(1.0, 0.95, 0.9))
light('AREA', 'LGT_fill', (4.5, -6.0, 1.5), 260, (0, 0, 1.0), size=4, color=(1.0, 0.92, 0.85))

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
M_bun = bump_mat(pmat('MAT_bun', base=(0.8, 0.3, 0.05), rough=0.42, coat=0.35), 30, 0.08)
M_bunIn = bump_mat(pmat('MAT_bun_in', base=(0.98, 0.86, 0.62), rough=0.8), 60, 0.3)
M_ses = pmat('MAT_sesame', base=(0.98, 0.92, 0.74), rough=0.5)
M_patty = bump_mat(pmat('MAT_patty', base=(0.1, 0.035, 0.015), rough=0.55, coat=0.25), 60, 1.2)
M_cheese = sss(pmat('MAT_cheese', base=(1.0, 0.5, 0.02), rough=0.3, coat=0.3), 0.3, (1, 0.6, 0.2))
M_let = sss(pmat('MAT_lettuce', base=(0.34, 0.74, 0.1), rough=0.35, coat=0.4), 0.2, (0.3, 1, 0.2))
M_tom = pmat('MAT_tomato', base=(0.9, 0.1, 0.05), rough=0.22, coat=0.6)
M_tomIn = pmat('MAT_tomato_in', base=(1.0, 0.35, 0.22), rough=0.3, coat=0.5)
M_onion = sss(pmat('MAT_onion', base=(0.96, 0.88, 0.96), rough=0.3, coat=0.4), 0.3, (1, 0.8, 1))
M_pick = bump_mat(pmat('MAT_pickle', base=(0.42, 0.58, 0.14), rough=0.35, coat=0.5), 25, 0.2)
M_cup = pmat('MAT_cup', base=(0.96, 0.96, 0.95), rough=0.35, coat=0.2)
M_lid = pmat('MAT_lid', base=(0.93, 0.93, 0.92), rough=0.25)
M_ice = pmat('MAT_ice', base=(0.9, 0.97, 1.0), rough=0.08, trans=1.0, ior=1.31)

M_plate = pmat('MAT_plate', base=(0.05, 0.02, 0.02), rough=0.25, coat=0.6)
M_bacon = bump_mat(pmat('MAT_bacon', base=(0.55, 0.12, 0.06), rough=0.4, coat=0.5), 40, 0.4)
M_sauce = pmat('MAT_sauce', base=(1.0, 0.45, 0.05), rough=0.15, coat=0.8)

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
    o = cyl('BG_patty', R * 1.1, 0.3, M_patty, bevel=0.1); sub(o, 1); disp(o, 0.09, 0.08); return o

def cheese():
    def fn(bm):
        bmesh.ops.create_grid(bm, x_segments=24, y_segments=24, size=R * 1.08)
        for v in bm.verts:
            m = max(abs(v.co.x), abs(v.co.y)) / (R * 1.08)
            dr = max(0.0, (math.hypot(v.co.x, v.co.y) - R * 0.95) / (R * 0.5))
            v.co.z = -0.4 * dr ** 1.6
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


def bacon(i):
    def fn(bm):
        bmesh.ops.create_grid(bm, x_segments=40, y_segments=6, size=1.0)
        for v in bm.verts:
            x, y = v.co.x, v.co.y
            v.co.x = x * 1.25; v.co.y = y * 0.2
            v.co.z = 0.07 * math.sin(x * 7 + i) + 0.03 * math.sin(x * 17)
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.04)
    o = obj('BG_bacon%d' % i, mesh_from(fn, 'bacon'), M_bacon); disp(o, 0.03, 0.1); return o

def plate():
    o = cyl('PL_plate', 1.75, 0.22, M_plate, seg=96, bevel=0.08); o.location = (0, 0, -0.22); return o
plate()

# pile : (objet, z posé, xy, image d'atterrissage)
L = {'bun_bottom': 14, 'patty': 38, 'cheese': 60, 'bacon': 82, 'lettuce': 104, 'tomato': 124, 'onion': 142, 'pickle': 156, 'bun_top': 180}
stack = [(bun_bottom(), 0.0, (0, 0), L['bun_bottom'], 0), (patty(), 0.42, (0, 0), L['patty'], 0), (cheese(), 0.74, (0, 0), L['cheese'], 0),
         (bacon(0), 0.84, (0, 0.18), L['bacon'], 0), (bacon(1), 0.86, (0, -0.2), L['bacon'], 3),
         (lettuce(), 0.92, (0, 0), L['lettuce'], 0),
         (tomato(0), 1.02, (-0.42, 0.18), L['tomato'], 0), (tomato(1), 1.02, (0.42, 0.2), L['tomato'], 2), (tomato(2), 1.02, (0.0, -0.42), L['tomato'], 4),
         (onion(0), 1.15, (-0.3, -0.15), L['onion'], 0), (onion(1), 1.15, (0.32, -0.1), L['onion'], 3),
         (pickle(0), 1.18, (-0.35, 0.35), L['pickle'], 0), (pickle(1), 1.18, (0.4, -0.35), L['pickle'], 2), (pickle(2), 1.18, (0.05, 0.3), L['pickle'], 4),
         (bun_top(), 1.24, (0, 0), L['bun_top'], 0)]

ROOT = bpy.data.objects.new('BURGER', None); sc.collection.objects.link(ROOT)
def key(o, f, loc=None, rot=None, s=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if s is not None: o.scale = s; o.keyframe_insert('scale', frame=f)

for o, z, xy, land, d in stack:
    o.parent = ROOT
    land += d
    home = Vector((xy[0], xy[1], z)); top = home + Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 6.5))
    r0 = Euler((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.uniform(-1, 1))); r1 = Euler((0, 0, rnd.uniform(-0.4, 0.4)))
    key(o, 1, top, r0, (1, 1, 1)); key(o, land - 13, top, r0, (1, 1, 1))
    key(o, land, home, r1, (1.1, 1.1, 0.78))
    key(o, land + 4, home + Vector((0, 0, 0.05)), r1, (0.96, 0.96, 1.08))
    key(o, land + 9, home, r1, (1, 1, 1))
    ease_keys(o, {land - 13: ('QUAD', 'EASE_IN'), land: ('QUAD', 'EASE_OUT'), land + 4: ('SINE', 'EASE_IN_OUT')})

# le burger tourne lentement ; secousse légère à chaque impact
ROOT.rotation_euler = (0, 0, math.radians(-25)); ROOT.keyframe_insert('rotation_euler', frame=1)
ROOT.rotation_euler = (0, 0, math.radians(35)); ROOT.keyframe_insert('rotation_euler', frame=FR)
for f in sorted(set(L.values())):
    if f < 30: continue
    ROOT.location = (0, 0, 0); ROOT.keyframe_insert('location', frame=f - 1)
    ROOT.location = (0, 0, -0.04); ROOT.keyframe_insert('location', frame=f + 1)
    ROOT.location = (0, 0, 0); ROOT.keyframe_insert('location', frame=f + 6)

# miettes de sésame qui sautent quand le pain du haut tombe
for i in range(14):
    def fs(bm): bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.045)
    s = obj('FX_ses%d' % i, mesh_from(fs, 'ses'), M_ses); s.scale = (1, 0.55, 0.3)
    a = i / 14 * 6.283 + rnd.uniform(-0.2, 0.2); r = rnd.uniform(1.05, 1.4); f0 = L['bun_top']
    p0 = Vector((math.cos(a) * 1.0, math.sin(a) * 1.0, 1.3)); p1 = Vector((math.cos(a) * r * 1.5, math.sin(a) * r * 1.5, 1.3 + rnd.uniform(0.6, 1.1)))
    p2 = Vector((math.cos(a) * min(1.6, r * 1.3), math.sin(a) * min(1.6, r * 1.3), 0.02))
    key(s, 1, p0, s=(0.001, 0.001, 0.001)); key(s, f0, p0, s=(0.001, 0.001, 0.001)); key(s, f0 + 1, p0, s=(1, 0.55, 0.3))
    key(s, f0 + 8, p1, Euler((rnd.uniform(0, 6), rnd.uniform(0, 6), 0))); key(s, f0 + 18, p2, Euler((rnd.uniform(0, 6), rnd.uniform(0, 6), 0)))
    ease_keys(s, {f0 + 1: ('QUAD', 'EASE_OUT'), f0 + 8: ('QUAD', 'EASE_IN')})

# ------------------------------------------------------------------ caméra
cd = bpy.data.cameras.new('CAM'); cd.lens = 50; cd.dof.use_dof = True; cd.dof.aperture_fstop = 4.0
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt); cd.dof.focus_object = tgt
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
def ck(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
ck(1, (0, -10.5, 4.2), (0, 0, 1.6))
ck(180, (0, -10.0, 3.6), (0, 0, 1.5))
ck(200, (0, -9.0, 2.6), (0, 0, 1.25))
ck(288, (0, -8.6, 1.9), (0, 0, 1.2))
ease_keys(cam, {180: ('SINE', 'EASE_IN_OUT'), 200: ('SINE', 'EASE_IN_OUT')})
