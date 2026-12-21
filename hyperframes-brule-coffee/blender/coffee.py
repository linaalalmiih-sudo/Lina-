"""BRÛLÉ — café glacé caramel (marque inventée). Vertical 9:16, 24 i/s, 360 images (15 s).
Chute grain / glaçon / caramel, gobelet héros, ruban de caramel + couronne d'éclaboussure,
plan serré, puis CTA doux : le livre-menu qui s'ouvre.
Rendu : python render.py coffee.py <dossier> [images] [pct]"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Euler, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import reset, pmat, light, ease_keys

HERE = os.path.dirname(os.path.abspath(__file__))
FR = 360
sc = reset(FR, fps=24, res=(720, 1280))
c = sc.cycles
c.samples = 24; c.adaptive_threshold = 0.03
c.max_bounces = 8; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 8; c.transparent_max_bounces = 8
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.view_settings.look = 'AgX - Punchy'
rnd = random.Random(1895)

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
# fond vu par la caméra : dégradé radial chaud (coordonnées écran) ; éclairage d'ambiance : brun chaud uni
wn, wl = w.node_tree.nodes, w.node_tree.links
bgA = wn['Background']; bgA.inputs['Color'].default_value = (0.32, 0.18, 0.09, 1); bgA.inputs['Strength'].default_value = 0.6
tcw = wn.new('ShaderNodeTexCoord'); sub_ = wn.new('ShaderNodeVectorMath'); sub_.operation = 'SUBTRACT'; sub_.inputs[1].default_value = (0.5, 0.56, 0)
mul_ = wn.new('ShaderNodeVectorMath'); mul_.operation = 'MULTIPLY'; mul_.inputs[1].default_value = (1.0, 1.78, 0)
ln_ = wn.new('ShaderNodeVectorMath'); ln_.operation = 'LENGTH'
rw = wn.new('ShaderNodeValToRGB')
rw.color_ramp.elements[0].position = 0.0; rw.color_ramp.elements[0].color = (1.0, 0.6, 0.26, 1)
rw.color_ramp.elements[1].position = 1.05; rw.color_ramp.elements[1].color = (0.1, 0.035, 0.01, 1)
rw.color_ramp.elements.new(0.45).color = (0.55, 0.26, 0.08, 1)
bgC = wn.new('ShaderNodeBackground'); bgC.inputs['Strength'].default_value = 1.0
lp = wn.new('ShaderNodeLightPath'); mx = wn.new('ShaderNodeMixShader')
wl.new(tcw.outputs['Window'], sub_.inputs[0]); wl.new(sub_.outputs[0], mul_.inputs[0]); wl.new(mul_.outputs[0], ln_.inputs[0])
wl.new(ln_.outputs['Value'], rw.inputs[0]); wl.new(rw.outputs[0], bgC.inputs['Color'])
wl.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); wl.new(bgA.outputs[0], mx.inputs[1]); wl.new(bgC.outputs[0], mx.inputs[2])
wl.new(mx.outputs[0], wn['World Output'].inputs['Surface'])

# ------------------------------------------------------------------ outils
def obj(name, me, mat=None, loc=(0, 0, 0), smooth=True):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = loc
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o

def mesh_from(fn, name):
    bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me

def mod(o, kind, **kw):
    m = o.modifiers.new(kind, kind)
    for k, v in kw.items(): setattr(m, k, v)
    return m

def nodes(m): return m.node_tree.nodes, m.node_tree.links

def bump(m, scale, strength, dist=0.1):
    n, l = nodes(m); nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = dist
    l.new(nz.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], n['Principled BSDF'].inputs['Normal']); return m

def sss(m, w, rad, scale=0.08):
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Subsurface Weight'].default_value = w; b.inputs['Subsurface Radius'].default_value = rad; b.inputs['Subsurface Scale'].default_value = scale
    return m

# ------------------------------------------------------------------ matières
M_plastic = pmat('MAT_cup_plastic', base=(1, 1, 1), rough=0.04, trans=1.0, ior=1.45)
M_drop = pmat('MAT_condensation', base=(1, 1, 1), rough=0.0, trans=1.0, ior=1.33)
M_ice = bump(pmat('MAT_ice', base=(0.96, 0.98, 1.0), rough=0.06, trans=1.0, ior=1.31), 6, 0.25, 0.02)
M_bean = bump(pmat('MAT_bean', base=(0.13, 0.06, 0.03), rough=0.32, coat=0.4), 40, 0.15, 0.01)
M_car = sss(pmat('MAT_caramel_cube', base=(0.74, 0.32, 0.05), rough=0.22, coat=0.6), 0.6, (1.0, 0.45, 0.12), 0.15)
M_sauce = sss(pmat('MAT_caramel_sauce', base=(0.5, 0.18, 0.03), rough=0.06, coat=1.0), 0.25, (1.0, 0.4, 0.1), 0.2)
M_gold = pmat('MAT_gold', base=(0.95, 0.74, 0.38), metal=1.0, rough=0.25)
M_white = pmat('MAT_label_white', base=(0.97, 0.94, 0.88), rough=0.5)
# café au lait + caramel qui coule à l'intérieur du gobelet
M_coffee = pmat('MAT_iced_coffee', base=(0.78, 0.52, 0.3), rough=0.35)
n, l = nodes(M_coffee)
tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (9, 9, 0.9)
nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 3
grd = n.new('ShaderNodeSeparateXYZ'); mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.2; mr.inputs['From Max'].default_value = 1.25
add = n.new('ShaderNodeMath'); add.operation = 'ADD'
cr = n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.86; cr.color_ramp.elements[0].color = (0.78, 0.52, 0.3, 1)
cr.color_ramp.elements[1].position = 0.92; cr.color_ramp.elements[1].color = (0.5, 0.2, 0.03, 1)
l.new(tc.outputs['Object'], mp.inputs['Vector']); l.new(mp.outputs['Vector'], nz.inputs['Vector'])
l.new(tc.outputs['Object'], grd.inputs[0]); l.new(grd.outputs['Z'], mr.inputs['Value'])
l.new(nz.outputs['Fac'], add.inputs[0]); l.new(mr.outputs['Result'], add.inputs[1])
l.new(add.outputs[0], cr.inputs[0]); l.new(cr.outputs[0], n['Principled BSDF'].inputs['Base Color'])
# fond : dégradé radial chaud (plan émissif attaché à la caméra)
M_bg = bpy.data.materials.new('MAT_backdrop'); M_bg.use_nodes = True
n, l = nodes(M_bg); n.clear()
tc = n.new('ShaderNodeTexCoord'); gr = n.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
mp = n.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (0, 0.15, 0); mp.inputs['Scale'].default_value = (1.5, 0.95, 1)
cr = n.new('ShaderNodeValToRGB')
cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = (0.12, 0.045, 0.012, 1)
cr.color_ramp.elements[1].position = 0.8; cr.color_ramp.elements[1].color = (1.0, 0.58, 0.24, 1)
em = n.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.3; out = n.new('ShaderNodeOutputMaterial')
l.new(tc.outputs['Object'], mp.inputs['Vector']); l.new(mp.outputs['Vector'], gr.inputs['Vector']); l.new(gr.outputs['Color'], cr.inputs[0])
l.new(cr.outputs[0], em.inputs['Color']); l.new(em.outputs[0], out.inputs['Surface'])

# ------------------------------------------------------------------ objets de base
def rounded_cube(name, size, mat, bev=0.25):
    def fn(bm): bmesh.ops.create_cube(bm, size=size)
    o = obj(name, mesh_from(fn, name), mat, smooth=False)
    mod(o, 'BEVEL', width=size * bev, segments=4); mod(o, 'WEIGHTED_NORMAL') if False else None
    for p in o.data.polygons: p.use_smooth = True
    return o

def bean(name, s=0.16):
    def fn(bm):
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=1)
        for v in bm.verts:
            v.co.x *= 0.72; v.co.z *= 0.5
            if v.co.z > 0:
                x = v.co.x - 0.08 * math.sin(v.co.y * math.pi)
                g = max(0.0, 1 - abs(x) / 0.12)
                v.co.z -= 0.32 * g * g
        bmesh.ops.scale(bm, vec=(s, s, s), verts=bm.verts)
    return obj(name, mesh_from(fn, name), M_bean)

# ------------------------------------------------------------------ gobelet
H, R0, R1 = 1.55, 0.4, 0.52
def cone_open(name, r0, r1, h, mat, seg=64, top=True):
    def fn(bm):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r0, radius2=r1, depth=h)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h / 2))
        if top:
            f = [f for f in bm.faces if f.normal.z > 0.9]; bmesh.ops.delete(bm, geom=f, context='FACES')
    return obj(name, mesh_from(fn, name), mat)
cup = cone_open('CUP_shell', R0, R1, H, M_plastic); mod(cup, 'SOLIDIFY', thickness=0.012); mod(cup, 'BEVEL', width=0.004, segments=2)
def torus(name, R, r, mat, M=64, m=12):
    def fn(bm):
        vs = [[bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
               for b in [j * 2 * math.pi / m for j in range(m)]] for a in [k * 2 * math.pi / M for k in range(M)]]
        for k in range(M):
            for j in range(m): bm.faces.new((vs[k][j], vs[(k + 1) % M][j], vs[(k + 1) % M][(j + 1) % m], vs[k][(j + 1) % m]))
    return obj(name, mesh_from(fn, name), mat)
rim = torus('CUP_lip', R1 + 0.006, 0.014, M_plastic); rim.parent = cup; rim.location = (0, 0, H)
liq = cone_open('CUP_coffee', R0 - 0.015, R0 + (R1 - R0) * 0.82 - 0.015, H * 0.82, M_coffee, top=False); liq.parent = cup; liq.location = (0, 0, 0.02)
# glaçons dans le haut du gobelet
for i in range(7):
    a = i * 2.39; r = 0.16 + 0.17 * (i % 3) / 2
    o = rounded_cube('CUP_ice%d' % i, 0.24, M_ice, 0.18); o.parent = cup
    o.location = (math.cos(a) * r, math.sin(a) * r, H * 0.82 + 0.02 + (i % 2) * 0.06); o.rotation_euler = (rnd.random(), rnd.random(), rnd.random())
# gouttes de condensation
for i in range(170):
    z = 0.12 + rnd.random() * (H * 0.78); rr = R0 + (R1 - R0) * z / H + 0.012
    a = rnd.uniform(-2.2, 2.2) - math.pi / 2
    s = 0.007 + rnd.random() ** 2 * 0.02
    def fn(bm, s=s): bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=s)
    d = obj('CUP_drop', mesh_from(fn, 'drop'), M_drop); d.parent = cup
    d.location = (math.cos(a) * rr, math.sin(a) * rr, z); d.scale = (1, 1, 0.55 if rnd.random() < 0.5 else 1.4)
    d.rotation_euler = (0, 0, a); d.scale = (0.5, 1, 1.2)
# étiquette : texte enroulé sur le gobelet (modificateur Curve)
fB = bpy.data.fonts.load(os.path.join(HERE, 'bodoni-moda-latin-500-normal.ttf'))
fI = bpy.data.fonts.load(os.path.join(HERE, 'inter-500.ttf'))
fBi = bpy.data.fonts.load(os.path.join(HERE, 'bodoni-italic.ttf'))
def wrap_text(name, body, font, size, z, mat, space=0.0, ext=0.006):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.font = font; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.extrude = ext; cu.space_character = 1 + space
    t = bpy.data.objects.new(name, cu); sc.collection.objects.link(t); cu.materials.append(mat)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(t.evaluated_get(dg)); bpy.data.objects.remove(t)
    me.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))   # debout : hauteur → Z, épaisseur → Y
    o = obj(name, me, None); o.parent = cup
    rr = R0 + (R1 - R0) * z / H + 0.014
    crv = bpy.data.curves.new(name + '_path', 'CURVE'); crv.dimensions = '3D'
    sp = crv.splines.new('POLY'); N = 96; sp.points.add(N - 1)
    for k in range(N):
        a = -math.pi / 2 - math.pi + 2 * math.pi * k / (N - 1)
        sp.points[k].co = (math.cos(a) * rr, math.sin(a) * rr, 0, 1)
    pth = bpy.data.objects.new(name + '_path', crv); sc.collection.objects.link(pth); pth.parent = cup; pth.location = (0, 0, 0)
    o.location = (0, 0, z)
    # le texte doit démarrer au milieu du chemin pour être centré face caméra
    me.transform(Matrix.Translation((math.pi * rr, 0, z)))
    m = o.modifiers.new('wrap', 'CURVE'); m.object = pth; m.deform_axis = 'POS_X'
    o.location = (0, 0, 0)
    return o
wrap_text('LBL_brand', 'BRÛLÉ', fB, 0.36, 1.0, M_white, 0.05, 0.008)
wrap_text('LBL_line', 'ICED CARAMEL', fI, 0.085, 0.76, M_white, 0.6)
wrap_text('LBL_since', 'café glacé', fBi, 0.11, 0.62, M_gold)

# ------------------------------------------------------------------ ruban de caramel + couronne
rib_c = bpy.data.curves.new('RIB_curve', 'CURVE'); rib_c.dimensions = '3D'
sp = rib_c.splines.new('BEZIER'); pts = 14; sp.bezier_points.add(pts - 1)
for k in range(pts):
    t = k / (pts - 1); a = -2.4 + t * 2.3 * 2 * math.pi; r = 0.78 + 0.18 * math.sin(t * 5)
    p = sp.bezier_points[k]; p.co = (math.cos(a) * r, math.sin(a) * r, 0.15 + t * 1.55)
    p.handle_left_type = p.handle_right_type = 'AUTO'
rib_c.bevel_depth = 0.09; rib_c.bevel_resolution = 6; rib_c.resolution_u = 24; rib_c.twist_mode = 'MINIMUM'
rib = bpy.data.objects.new('RIB_caramel', rib_c); sc.collection.objects.link(rib); rib_c.materials.append(M_sauce)
rib.scale = (1, 1, 1)
rib_c.bevel_factor_start = 0.0; rib_c.bevel_factor_end = 0.0
def crown():
    def fn(bm):
        N, M = 72, 10
        rows = []
        for j in range(M + 1):
            t = j / M; row = []
            for k in range(N):
                a = 2 * math.pi * k / N
                spike = 0.5 + 0.5 * math.cos(a * 12)
                r = 0.55 + 0.35 * t + 0.08 * t * spike
                z = t * (0.18 + 0.32 * spike ** 3)
                row.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z)))
            rows.append(row)
        for j in range(M):
            for k in range(N): bm.faces.new((rows[j][k], rows[j][(k + 1) % N], rows[j + 1][(k + 1) % N], rows[j + 1][k]))
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.03)
    o = obj('SPL_crown', mesh_from(fn, 'crown'), M_sauce); mod(o, 'SUBSURF', levels=1, render_levels=1)
    return o
crn = crown(); crn.location = (0, 0, -0.02)
pool = cone_open('SPL_pool', 0.95, 0.95, 0.02, M_sauce, top=False); pool.location = (0, 0, -0.03)

# ------------------------------------------------------------------ éléments qui volent
flyers = []
def flyer(o, path, spin, scale=1.0):
    """path: [(frame, (x,y,z))]"""
    o.scale = (scale,) * 3
    for f, p in path:
        o.location = p; o.keyframe_insert('location', frame=f)
    f0, f1 = path[0][0], path[-1][0]
    o.rotation_euler = Euler((rnd.random() * 3, rnd.random() * 3, rnd.random() * 3)); o.keyframe_insert('rotation_euler', frame=f0)
    o.rotation_euler = Euler((o.rotation_euler[0] + spin[0], o.rotation_euler[1] + spin[1], o.rotation_euler[2] + spin[2])); o.keyframe_insert('rotation_euler', frame=f1)
    for fc in fcurves(o):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    flyers.append(o)

def fcurves(o):
    act = o.animation_data.action; fcs = getattr(act, 'fcurves', None)
    if fcs is None: fcs = [fc for la in act.layers for s in la.strips for cb in s.channelbags for fc in cb.fcurves]
    return fcs

# S1 (f1–60) : trois éléments qui tombent en gros plan devant la caméra (zone haute, z≈7)
flyer(bean('S1_bean'), [(1, (0.05, -2.6, 8.4)), (60, (-0.25, -2.6, 5.6))], (2.5, 1.5, 3), 1.6)
flyer(rounded_cube('S1_ice', 0.42, M_ice, 0.18), [(10, (0.75, -2.2, 9.0)), (60, (0.45, -2.2, 6.0))], (1.8, 2.4, 0.7))
flyer(rounded_cube('S1_caramel', 0.38, M_car, 0.14), [(18, (-0.4, -2.9, 8.9)), (60, (0.15, -2.9, 6.4))], (1.4, -2.0, 1.1))
# S2→S4 (f48–290) : grains, glaçons et caramels autour du gobelet, en lente apesanteur
def ring_item(i, kind):
    a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0.95, 1.75); z = rnd.uniform(-0.2, 2.3)
    y_bias = -0.4 if math.sin(a) < 0 else 0.3
    p0 = Vector((math.cos(a) * r, math.sin(a) * r + y_bias, z + 1.6)); p1 = Vector((math.cos(a + 0.5) * r * 1.05, math.sin(a + 0.5) * r + y_bias, z - 0.4))
    if kind == 'bean': o = bean('FL_bean%d' % i); sc_ = rnd.uniform(0.8, 1.2)
    elif kind == 'ice': o = rounded_cube('FL_ice%d' % i, 0.26, M_ice, 0.18); sc_ = rnd.uniform(0.8, 1.15)
    else: o = rounded_cube('FL_car%d' % i, 0.22, M_car, 0.14); sc_ = rnd.uniform(0.8, 1.2)
    flyer(o, [(40, tuple(p0)), (300, tuple(p1))], (rnd.uniform(2, 4), rnd.uniform(1, 3), rnd.uniform(-2, 2)), sc_)
for i in range(16): ring_item(i, 'bean')
for i in range(8): ring_item(i, 'ice')
for i in range(8): ring_item(i, 'car')
# gouttelettes de caramel au moment de l'éclaboussure
for i in range(40):
    a = rnd.uniform(0, 2 * math.pi); v = rnd.uniform(0.9, 1.9)
    def fn(bm, s=rnd.uniform(0.02, 0.05)): bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=s)
    d = obj('SPL_drop%d' % i, mesh_from(fn, 'sd'), M_sauce)
    p0 = (math.cos(a) * 0.7, math.sin(a) * 0.7, 0.1); p1 = (math.cos(a) * (0.7 + v), math.sin(a) * (0.7 + v), 0.4 + rnd.uniform(0.3, 1.3)); p2 = (math.cos(a) * (0.8 + v * 1.3), math.sin(a) * (0.8 + v * 1.3), rnd.uniform(0.0, 0.8))
    d.scale = (0.001,) * 3; d.keyframe_insert('scale', frame=150)
    d.scale = (1, 1, 1.3); d.keyframe_insert('scale', frame=156)
    for f, p in [(150, p0), (172, p1), (210, p2)]:
        d.location = p; d.keyframe_insert('location', frame=f)
    d.scale = (0.001,) * 3; d.keyframe_insert('scale', frame=228)

# gobelet : apparition + rotation lente
cup.location = (0, 0, 0)
cup.rotation_euler = (0, 0, -0.35); cup.keyframe_insert('rotation_euler', frame=40)
cup.rotation_euler = (0, 0, 0.25); cup.keyframe_insert('rotation_euler', frame=290)
# ruban : s'enroule (f140–176), reste, puis se déroule vers le haut (f214–240)
rib_c.bevel_factor_end = 0.0; rib_c.keyframe_insert('bevel_factor_end', frame=140)
rib_c.bevel_factor_end = 1.0; rib_c.keyframe_insert('bevel_factor_end', frame=176)
rib_c.bevel_factor_start = 0.0; rib_c.keyframe_insert('bevel_factor_start', frame=214)
rib_c.bevel_factor_start = 1.0; rib_c.keyframe_insert('bevel_factor_start', frame=242)
rib.rotation_euler = (0, 0, 0); rib.keyframe_insert('rotation_euler', frame=140)
rib.rotation_euler = (0, 0, 1.2); rib.keyframe_insert('rotation_euler', frame=242)
# couronne : jaillit (f148–170) puis retombe (f190–222)
for f, s, sz in [(146, 0.3, 0.001), (168, 1.0, 1.0), (190, 1.08, 0.85), (222, 0.001, 0.001)]:
    crn.scale = (s, s, sz); crn.keyframe_insert('scale', frame=f)
for f, s in [(146, 0.001), (160, 1.0), (222, 1.0), (236, 0.001)]:
    pool.scale = (s, s, 1); pool.keyframe_insert('scale', frame=f)

# ------------------------------------------------------------------ CTA : livre-menu (zone x≈9)
BK = Vector((9.0, 0.0, 1.2))
bk = bpy.data.objects.new('BK_root', None); sc.collection.objects.link(bk); bk.location = BK
M_leather = bump(pmat('MAT_leather', base=(0.16, 0.07, 0.03), rough=0.55, coat=0.15), 80, 0.12, 0.01)
M_paper = bump(pmat('MAT_paper', base=(0.96, 0.92, 0.84), rough=0.85), 200, 0.05, 0.005)
M_ink = pmat('MAT_ink', base=(0.2, 0.1, 0.05), rough=0.7)
BW, BH, BT = 1.5, 2.1, 0.07
def slab(name, sx, sy, sz, mat, parent, loc):
    def fn(bm): bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    o = obj(name, mesh_from(fn, name), mat, smooth=False); mod(o, 'BEVEL', width=0.012, segments=3)
    o.parent = parent; o.location = loc; return o
back = slab('BK_back', BW, BH, 0.04, M_leather, bk, (0, 0, 0))
pages = slab('BK_pages', BW - 0.06, BH - 0.08, BT, M_paper, bk, (0, 0, 0.055))
hingeC = bpy.data.objects.new('BK_hinge', None); sc.collection.objects.link(hingeC); hingeC.parent = bk; hingeC.location = (0, BH / 2, 0.1)
cover = slab('BK_cover', BW, BH, 0.04, M_leather, hingeC, (0, -BH / 2, 0.0))
lining = slab('BK_lining', BW - 0.1, BH - 0.12, 0.004, M_paper, cover, (0, 0, -0.022))
def flat_text(name, body, font, size, parent, loc, mat, rot=(0, 0, 0), align='CENTER', ext=0.002):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.font = font; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = ext
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); cu.materials.append(mat); o.parent = parent; o.location = loc; o.rotation_euler = rot
    return o
# couverture (dessus) : BRÛLÉ en or + LA CARTE
flat_text('BK_t_brand', 'BRÛLÉ', fB, 0.36, cover, (0, 0.18, 0.022), M_gold)
flat_text('BK_t_carte', 'LA CARTE', fI, 0.09, cover, (0, -0.12, 0.022), M_gold)
# doublure (visible quand le livre est ouvert, à l'envers sous la couverture)
flat_text('BK_l_brand', 'BRÛLÉ', fB, 0.22, lining, (0, -0.22, -0.004), M_ink, rot=(math.pi, 0, 0))
flat_text('BK_l_sub', 'café · glacé · caramel', fBi, 0.1, lining, (0, 0.02, -0.004), M_ink, rot=(math.pi, 0, 0))
# page de droite : le menu
menu = [('Iced Caramel', '5,50'), ('Cold Brew Vanille', '5,00'), ('Latte Noisette', '4,80'), ('Mocha Glacé', '5,20')]
flat_text('BK_p_title', 'Nos boissons glacées', fBi, 0.13, pages, (0, 0.74, BT / 2 + 0.002), M_ink)
for k, (nm, pr) in enumerate(menu):
    y = 0.42 - k * 0.3
    flat_text('BK_p_n%d' % k, nm, fI, 0.085, pages, (-0.62, y, BT / 2 + 0.002), M_ink, align='LEFT')
    flat_text('BK_p_p%d' % k, pr + ' €', fI, 0.085, pages, (0.62, y, BT / 2 + 0.002), M_ink, align='RIGHT')
    flat_text('BK_p_d%d' % k, '. . . . . . . . . . . . .', fI, 0.05, pages, (0.06, y - 0.012, BT / 2 + 0.002), M_gold)
# petit gobelet dessiné en bas de page : un vrai mini gobelet posé sur le menu
# animation du livre : arrive en tournant, s'ouvre
hingeC.rotation_euler = (0, 0, 0); hingeC.keyframe_insert('rotation_euler', frame=300)
hingeC.rotation_euler = (math.radians(168), 0, 0); hingeC.keyframe_insert('rotation_euler', frame=326)
ease_keys(hingeC, {300: ('CUBIC', 'EASE_IN_OUT')})
bk.rotation_euler = (math.radians(40), math.radians(-14), math.radians(20)); bk.location = BK + Vector((0.4, 0, -3.2)); bk.keyframe_insert('rotation_euler', frame=272); bk.keyframe_insert('location', frame=272)
bk.rotation_euler = (math.radians(58), 0, math.radians(-3)); bk.location = BK; bk.keyframe_insert('rotation_euler', frame=300); bk.keyframe_insert('location', frame=300)
bk.rotation_euler = (math.radians(55), 0, math.radians(2)); bk.location = BK + Vector((0, 0, 0.06)); bk.keyframe_insert('rotation_euler', frame=360); bk.keyframe_insert('location', frame=360)
ease_keys(bk, {272: ('QUINT', 'EASE_OUT'), 300: ('SINE', 'EASE_IN_OUT')})
# quelques grains et caramels qui tombent doucement autour du livre
for i in range(9):
    o = bean('BK_bean%d' % i) if i % 3 else rounded_cube('BK_car%d' % i, 0.18, M_car, 0.14)
    x = BK.x + rnd.choice([-1, 1]) * rnd.uniform(1.0, 1.7); y = rnd.uniform(-1.0, 0.8)
    flyer(o, [(276, (x, y, 4.2 + rnd.random() * 1.5)), (360, (x + rnd.uniform(-0.3, 0.3), y, 0.4 + rnd.random() * 1.6))], (rnd.uniform(1, 3), rnd.uniform(1, 3), 1))

# ------------------------------------------------------------------ lumières
light('AREA', 'LGT_key', (-3.2, -3.4, 3.4), 520, (0, 0, 0.9), size=2.6, color=(1.0, 0.86, 0.7))
light('AREA', 'LGT_rimL', (-2.6, 2.6, 2.2), 650, (0, 0, 1.0), size=1.2, size_y=3.0, color=(1.0, 0.75, 0.45))
light('AREA', 'LGT_rimR', (2.8, 2.4, 2.0), 650, (0, 0, 1.0), size=1.2, size_y=3.0, color=(1.0, 0.8, 0.55))
light('AREA', 'LGT_top', (0, 0, 5.5), 260, (0, 0, 0), size=3, color=(1.0, 0.9, 0.8))
light('AREA', 'LGT_fill', (3.0, -4.0, 1.2), 160, (0, 0, 1.0), size=3, color=(1.0, 0.9, 0.8))
light('AREA', 'LGT_s1', (-2.0, -5.0, 8.5), 380, (0, -2.5, 7), size=2.5, color=(1.0, 0.85, 0.65))
light('AREA', 'LGT_s1rim', (1.5, 0.5, 8.0), 400, (0, -2.5, 7), size=2.0, color=(1.0, 0.75, 0.45))
light('AREA', 'LGT_bk', (7.6, -3.5, 4.5), 700, (9.0, 0, 1.2), size=3, color=(1.0, 0.88, 0.72))
light('AREA', 'LGT_bkrim', (10.5, 2.0, 3.5), 380, (9.0, 0, 1.2), size=2, color=(1.0, 0.78, 0.5))

# ------------------------------------------------------------------ caméra (+ fond attaché)
cd = bpy.data.cameras.new('CAM'); cd.lens = 50; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
cd.dof.use_dof = True; cd.dof.aperture_fstop = 3.2
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt); cd.dof.focus_object = tgt
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
def ck(f, cl, tl, fs=None):
    cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
ck(1, (0, -5.2, 7.2), (0.1, -2.5, 7.4))
ck(44, (0, -5.2, 6.6), (0.1, -2.5, 6.4))
ck(62, (0, -5.6, 1.6), (0, 0, 0.95))
ck(140, (0.5, -5.0, 1.25), (0, 0, 0.95))
ck(200, (-0.6, -4.6, 0.7), (0, 0, 0.9))
ck(236, (-0.4, -4.4, 0.8), (0, 0, 0.95))
ck(262, (0.3, -3.3, 1.2), (0, 0, 1.0))
ck(276, (0.4, -3.2, 1.25), (0, 0, 1.0))
ck(294, (9.0, -6.2, 5.3), (9.0, 0, 1.25))
ck(360, (9.0, -5.8, 5.0), (9.0, 0, 1.25))
ease_keys(cam, {44: ('CUBIC', 'EASE_IN_OUT'), 276: ('QUINT', 'EASE_IN_OUT'), 294: ('SINE', 'EASE_OUT')})
ease_keys(tgt, {44: ('CUBIC', 'EASE_IN_OUT'), 276: ('QUINT', 'EASE_IN_OUT'), 294: ('SINE', 'EASE_OUT')})

# la lumière traverse le plastique et les glaçons (pas de caustiques en Cycles) : ils ne bloquent pas l'éclairage
for o in sc.objects:
    if o.name.startswith(('CUP_shell', 'CUP_lip', 'CUP_drop', 'CUP_ice')):
        o.visible_shadow = False
