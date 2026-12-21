"""ÉCLAT (marque inventée) — « La goutte ». Vertical 9:16, 24 i/s, 336 images (14 s).
Une goutte de sérum se forme au bout de la pipette, tombe dans un bain de sérum (ondes),
les ingrédients remontent à la surface, puis le flacon émerge. Rendu : python render.py eclat.py <dossier> [images] [pct]"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Euler, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import reset, pmat, light, ease_keys

HERE = os.path.dirname(os.path.abspath(__file__))
FR = 336
sc = reset(FR, fps=24, res=(720, 1280))
c = sc.cycles
c.samples = 14; c.adaptive_threshold = 0.04
c.max_bounces = 10; c.diffuse_bounces = 2; c.glossy_bounces = 4; c.transmission_bounces = 6; c.transparent_max_bounces = 6
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.4
sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -0.55
rnd = random.Random(2027)

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
wn, wl = w.node_tree.nodes, w.node_tree.links
bgA = wn['Background']; bgA.inputs['Color'].default_value = (1.0, 0.74, 0.64, 1); bgA.inputs['Strength'].default_value = 0.9
tcw = wn.new('ShaderNodeTexCoord'); sub_ = wn.new('ShaderNodeVectorMath'); sub_.operation = 'SUBTRACT'; sub_.inputs[1].default_value = (0.5, 0.62, 0)
mul_ = wn.new('ShaderNodeVectorMath'); mul_.operation = 'MULTIPLY'; mul_.inputs[1].default_value = (1.0, 1.78, 0)
ln_ = wn.new('ShaderNodeVectorMath'); ln_.operation = 'LENGTH'
rw = wn.new('ShaderNodeValToRGB')
rw.color_ramp.elements[0].position = 0.0; rw.color_ramp.elements[0].color = (1.0, 0.86, 0.76, 1)
rw.color_ramp.elements[1].position = 1.15; rw.color_ramp.elements[1].color = (0.42, 0.2, 0.17, 1)
rw.color_ramp.elements.new(0.5).color = (0.86, 0.52, 0.42, 1)
bgC = wn.new('ShaderNodeBackground'); bgC.inputs['Strength'].default_value = 1.0
lp = wn.new('ShaderNodeLightPath'); mx = wn.new('ShaderNodeMixShader')
wl.new(tcw.outputs['Window'], sub_.inputs[0]); wl.new(sub_.outputs[0], mul_.inputs[0]); wl.new(mul_.outputs[0], ln_.inputs[0])
wl.new(ln_.outputs['Value'], rw.inputs[0]); wl.new(rw.outputs[0], bgC.inputs['Color'])
wl.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); wl.new(bgA.outputs[0], mx.inputs[1]); wl.new(bgC.outputs[0], mx.inputs[2])
wl.new(mx.outputs[0], wn['World Output'].inputs['Surface'])

light('AREA', 'LGT_key', (-3.0, -3.0, 4.5), 700, (0, 0, 0.8), size=3.0, color=(1.0, 0.92, 0.85))
light('AREA', 'LGT_back', (0.6, 4.0, 2.2), 900, (0, 0, 0.8), size=2.5, color=(1.0, 0.8, 0.6))
light('AREA', 'LGT_rim', (3.2, 1.5, 2.6), 500, (0, 0, 1.0), size=1.2, size_y=3.0, color=(1.0, 0.85, 0.75))
light('AREA', 'LGT_top', (0, -0.5, 6.0), 300, (0, 0, 0), size=4, color=(1.0, 0.95, 0.92))
for _n in ('LGT_key', 'LGT_top', 'LGT_back'): bpy.data.objects[_n].visible_glossy = False
light('AREA', 'LGT_drop', (-1.2, -1.5, 3.2), 120, (0, 0, 2.3), size=0.8, color=(1.0, 0.95, 0.9))

# ------------------------------------------------------------------ outils
def obj(name, me, mat=None, loc=(0, 0, 0), smooth=True):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = loc
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o

def mesh_from(fn, name):
    bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me

def cyl(name, r, h, mat, seg=64, bevel=0.0, r2=None, z0=0.0):
    def fn(bm):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r2 if r2 is not None else r, depth=h)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h / 2 + z0))
    o = obj(name, mesh_from(fn, name), mat)
    if bevel:
        m = o.modifiers.new('bev', 'BEVEL'); m.width = bevel; m.segments = 5; m.limit_method = 'ANGLE'
    return o

def sphere(name, r, mat, u=48, v=24):
    def fn(bm): bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
    return obj(name, mesh_from(fn, name), mat)

def noshadow(*os_):
    for o in os_: o.visible_shadow = False

def key(o, f, loc=None, rot=None, s=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if s is not None:
        o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.keyframe_insert('scale', frame=f)

def sss(m, w, rad, scale=0.06):
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Subsurface Weight'].default_value = w; b.inputs['Subsurface Radius'].default_value = rad; b.inputs['Subsurface Scale'].default_value = scale
    return m

def bump(m, scale, strength):
    n, l = m.node_tree.nodes, m.node_tree.links
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength
    l.new(nz.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], n['Principled BSDF'].inputs['Normal']); return m

# ------------------------------------------------------------------ matières
M_pool = sss(pmat('MAT_pool', base=(0.92, 0.52, 0.3), rough=0.03, coat=1.0), 0.25, (1, 0.6, 0.3), 0.15)
M_serum = pmat('MAT_serum', base=(1.0, 0.72, 0.3), rough=0.01, trans=1.0, ior=1.42)
M_glass = pmat('MAT_glass', base=(1.0, 0.97, 0.94), rough=0.03, trans=1.0, ior=1.5)
M_amber = pmat('MAT_amber_glass', base=(1.0, 0.8, 0.62), rough=0.12, trans=1.0, ior=1.5)
M_fill = sss(pmat('MAT_fill', base=(1.0, 0.55, 0.18), rough=0.15, coat=0.5), 0.6, (1, 0.6, 0.3), 0.3)
M_gold = pmat('MAT_gold', base=(1.0, 0.78, 0.5), metal=1.0, rough=0.18)
M_bulb = pmat('MAT_bulb', base=(0.72, 0.36, 0.3), rough=0.4, coat=0.3)
M_label = pmat('MAT_label', base=(1.0, 0.98, 0.95), rough=0.35)
M_rind = sss(pmat('MAT_rind', base=(1.0, 0.42, 0.04), rough=0.4, coat=0.3), 0.2, (1, 0.5, 0.1))
M_flesh = bump(sss(pmat('MAT_flesh', base=(1.0, 0.6, 0.12), rough=0.15, coat=0.6), 0.6, (1, 0.6, 0.2), 0.1), 30, 0.25)
M_pith = pmat('MAT_pith', base=(1.0, 0.93, 0.8), rough=0.5)
M_leaf = sss(pmat('MAT_leaf', base=(0.1, 0.42, 0.07), rough=0.3, coat=0.5), 0.2, (0.3, 1, 0.2))

# ------------------------------------------------------------------ bain de sérum + ondes
def fgrid(bm): bmesh.ops.create_grid(bm, x_segments=420, y_segments=420, size=13)
pool = obj('POOL', mesh_from(fgrid, 'pool'), M_pool)
def wave(o, start, x=0.0, y=0.0, h=0.05):
    m = o.modifiers.new('wave%d' % start, 'WAVE'); m.time_offset = start; m.height = h; m.width = 0.3; m.speed = 0.035
    m.narrowness = 1.6; m.start_position_x = x; m.start_position_y = y; m.use_cyclic = True; m.damping_time = 70; m.falloff_radius = 3.5
    return m
wave(pool, 70, h=0.045); wave(pool, 214, h=0.04)

# ------------------------------------------------------------------ pipette + goutte
TIP = 2.35
pip = bpy.data.objects.new('PIP', None); sc.collection.objects.link(pip)
tube = cyl('PIP_tube', 0.03, 1.2, M_glass, seg=48, r2=0.085, z0=TIP); tube.parent = pip
inner = cyl('PIP_inner', 0.018, 0.9, M_serum, seg=32, r2=0.06, z0=TIP + 0.02); inner.parent = pip
col = cyl('PIP_collar', 0.17, 0.16, M_gold, bevel=0.02, z0=TIP + 1.2); col.parent = pip
bulb = sphere('PIP_bulb', 0.2, M_bulb); bulb.parent = pip; bulb.location = (0, 0, TIP + 1.55); bulb.scale = (1, 1, 1.6)
noshadow(tube, inner)

def fdrop(bm):
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=0.1)
    for v in bm.verts:
        if v.co.z > 0:
            k = v.co.z / 0.1; v.co.z *= 1.0 + 0.9 * k; s = 1 - 0.75 * k ** 2.2; v.co.x *= s; v.co.y *= s
drop = obj('DROP', mesh_from(fdrop, 'drop'), M_serum); noshadow(drop)
key(drop, 1, (0, 0, TIP - 0.05), s=0.4)
key(drop, 38, (0, 0, TIP - 0.12), s=(1.0, 1.0, 1.15))
key(drop, 44, (0, 0, TIP - 0.14), s=(0.95, 0.95, 1.25))
key(drop, 70, (0, 0, 0.06), s=(0.9, 0.9, 1.35))
key(drop, 71, (0, 0, -0.05), s=0.001)
ease_keys(drop, {1: ('SINE', 'EASE_IN_OUT'), 44: ('QUAD', 'EASE_IN')})
key(pip, 1, (0, 0, 0)); key(pip, 50, (0, 0, 0)); key(pip, 90, (0, 0, 2.5))
ease_keys(pip, {50: ('SINE', 'EASE_IN')})

# rebond : jet + gouttelette
jet = sphere('JET', 0.06, M_serum); noshadow(jet)
key(jet, 1, (0, 0, -0.1), s=0.001); key(jet, 70, (0, 0, -0.1), s=0.001)
key(jet, 72, (0, 0, 0.02), s=(1.2, 1.2, 1.0)); key(jet, 82, (0, 0, 0.2), s=(0.8, 0.8, 3.4)); key(jet, 94, (0, 0, 0.02), s=(1, 1, 1)); key(jet, 98, (0, 0, -0.06), s=0.001)
ease_keys(jet, {72: ('QUAD', 'EASE_OUT'), 82: ('QUAD', 'EASE_IN')})
bead = sphere('BEAD', 0.05, M_serum); noshadow(bead)
key(bead, 1, (0, 0, -0.1), s=0.001); key(bead, 80, (0, 0, 0.35), s=0.001); key(bead, 81, (0, 0, 0.4), s=1)
key(bead, 92, (0, 0, 0.62), s=1); key(bead, 104, (0, 0, 0.02), s=(1.1, 1.1, 0.8)); key(bead, 106, (0, 0, -0.06), s=0.001)
ease_keys(bead, {81: ('QUAD', 'EASE_OUT'), 92: ('QUAD', 'EASE_IN')})

# ------------------------------------------------------------------ ingrédients qui remontent
def slice_mat():
    m = pmat('MAT_slice', rough=0.18, coat=0.6)
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Subsurface Weight'].default_value = 0.5
    b.inputs['Subsurface Radius'].default_value = (1, 0.55, 0.2); b.inputs['Subsurface Scale'].default_value = 0.05
    n, l = m.node_tree.nodes, m.node_tree.links
    def M(op, a, b=None, v=None):
        nd = n.new('ShaderNodeMath'); nd.operation = op
        l.new(a, nd.inputs[0]) if not isinstance(a, (int, float)) else setattr(nd.inputs[0], 'default_value', a)
        if b is not None:
            l.new(b, nd.inputs[1]) if not isinstance(b, (int, float)) else setattr(nd.inputs[1], 'default_value', b)
        return nd.outputs[0]
    tc = n.new('ShaderNodeTexCoord'); sp = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], sp.inputs[0])
    x, y = sp.outputs['X'], sp.outputs['Y']
    r = M('SQRT', M('ADD', M('MULTIPLY', x, x), M('MULTIPLY', y, y)))
    ang = M('ARCTAN2', y, x)
    f = M('FRACT', M('MULTIPLY', ang, 9 / (2 * math.pi)))
    arc = M('MULTIPLY', M('SUBTRACT', 0.5, M('ABSOLUTE', M('SUBTRACT', f, 0.5))), M('MULTIPLY', r, 2 * math.pi / 9))
    line = M('LESS_THAN', arc, 0.007)
    pith = M('MAXIMUM', M('MAXIMUM', line, M('LESS_THAN', r, 0.03)), M('GREATER_THAN', r, 0.25))
    rind = M('GREATER_THAN', r, 0.275)
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60; l.new(tc.outputs['Object'], nz.inputs['Vector'])
    fl = n.new('ShaderNodeValToRGB'); l.new(nz.outputs['Fac'], fl.inputs[0])
    fl.color_ramp.elements[0].color = (1.0, 0.42, 0.04, 1); fl.color_ramp.elements[1].color = (1.0, 0.66, 0.16, 1)
    m1 = n.new('ShaderNodeMix'); m1.data_type = 'RGBA'; l.new(pith, m1.inputs['Factor']); l.new(fl.outputs[0], m1.inputs['A']); m1.inputs['B'].default_value = (1.0, 0.92, 0.78, 1)
    m2 = n.new('ShaderNodeMix'); m2.data_type = 'RGBA'; l.new(rind, m2.inputs['Factor']); l.new(m1.outputs['Result'], m2.inputs['A']); m2.inputs['B'].default_value = (0.95, 0.32, 0.02, 1)
    l.new(m2.outputs['Result'], b.inputs['Base Color'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; l.new(M('MULTIPLY', nz.outputs['Fac'], M('SUBTRACT', 1, pith)), bp.inputs['Height'])
    l.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
M_slice = slice_mat()

def orange_slice(i):
    return cyl('ORG%d' % i, 0.3, 0.06, M_slice, seg=96, bevel=0.014, z0=-0.03)

def leaf(i):
    def fn(bm):
        bmesh.ops.create_grid(bm, x_segments=24, y_segments=8, size=1.0)
        for v in bm.verts:
            x, y = v.co.x, v.co.y; wdt = 0.17 * (1 - x * x) ** 0.8
            v.co.x = x * 0.42; v.co.y = y * wdt; v.co.z = 0.08 * x * x - 0.05 * abs(y) * 4 * wdt
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.012)
    return obj('LEAF%d' % i, mesh_from(fn, 'leaf'), M_leaf)

items = []
for i in range(3): items.append((orange_slice(i), 'org'))
for i in range(4): items.append((leaf(i), 'leaf'))
for i in range(9):
    b = sphere('OIL%d' % i, rnd.uniform(0.045, 0.1), M_serum, 32, 16); noshadow(b); items.append((b, 'oil'))
rnd.shuffle(items)
for k, (o, kind) in enumerate(items):
    a = k / len(items) * 2 * math.pi + rnd.uniform(-0.15, 0.15)
    r = rnd.uniform(0.85, 1.55) if kind != 'oil' else rnd.uniform(0.6, 1.6)
    zf = rnd.uniform(0.25, 1.45); f0 = 118 + int(k * 4.5)
    if math.radians(215) < a % (2 * math.pi) < math.radians(315): a += math.radians(100)   # rien devant le flacon
    p0 = Vector((math.cos(a) * r, math.sin(a) * r, -0.5)); p1 = Vector((math.cos(a) * r, math.sin(a) * r, zf))
    p2 = Vector((math.cos(a + 0.18) * (r + 0.12), math.sin(a + 0.18) * (r + 0.12), zf + 0.25))
    r0 = Euler((rnd.uniform(0.6, 1.3), rnd.uniform(-0.5, 0.5), rnd.uniform(0, 6))); spin = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1.2, 1.2)))
    key(o, 1, p0, r0); key(o, f0, p0, r0)
    key(o, f0 + 46, p1, Euler(Vector(r0) + spin * 0.6))
    key(o, FR, p2, Euler(Vector(r0) + spin * 1.4))
    ease_keys(o, {f0: ('CUBIC', 'EASE_OUT'), f0 + 46: ('SINE', 'EASE_IN_OUT')})

fg = [(orange_slice(9), Vector((1.0, -0.72, 0.42)), 124), (leaf(9), Vector((1.62, -0.5, 0.78)), 136), (leaf(8), Vector((0.55, -0.85, 0.3)), 116)]
for k in range(4):
    bb = sphere('OILFG%d' % k, 0.05 + 0.02 * k, M_serum, 32, 16); noshadow(bb)
    fg.append((bb, Vector((0.9 + 0.25 * k, -1.1 + 0.18 * k, 0.4 + 0.15 * k)), 126 + 6 * k))
for o, pf, f0 in fg:
    r0 = Euler((rnd.uniform(0.5, 1.2), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 6)))
    key(o, 1, pf - Vector((0, 0, 0.9)), r0); key(o, f0, pf - Vector((0, 0, 0.9)), r0)
    key(o, f0 + 40, pf, Euler(Vector(r0) + Vector((0.4, 0.2, 0.6)))); key(o, FR, pf + Vector((0.15, 0.1, 0.3)), Euler(Vector(r0) + Vector((0.9, 0.5, 1.4))))
    ease_keys(o, {f0: ('CUBIC', 'EASE_OUT'), f0 + 40: ('SINE', 'EASE_IN_OUT')})

# ------------------------------------------------------------------ flacon qui émerge
fB = bpy.data.fonts.load(os.path.join(HERE, 'bodoni-moda-latin-500-normal.ttf'))
fBi = bpy.data.fonts.load(os.path.join(HERE, 'bodoni-italic.ttf'))
fI = bpy.data.fonts.load(os.path.join(HERE, 'inter-500.ttf'))
BOT = bpy.data.objects.new('BOTTLE', None); sc.collection.objects.link(BOT)
BR, BH = 0.42, 1.2
shell = cyl('BOT_shell', BR, BH, M_amber, bevel=0.09); shell.parent = BOT
fill = cyl('BOT_fill', BR - 0.05, BH - 0.22, M_fill, bevel=0.05, z0=0.06); fill.parent = BOT
shoulder = cyl('BOT_shoulder', BR - 0.02, 0.16, M_amber, r2=0.17, z0=BH - 0.03); shoulder.parent = BOT
neck = cyl('BOT_collar', 0.2, 0.26, M_gold, bevel=0.025, z0=BH + 0.12); neck.parent = BOT
cap = sphere('BOT_bulb', 0.17, M_bulb); cap.parent = BOT; cap.location = (0, 0, BH + 0.5); cap.scale = (1, 1, 1.45)
noshadow(shell, shoulder)

def wrap_text(name, body, font, size, z, mat, space=0.0, ext=0.004):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.font = font; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.extrude = ext; cu.space_character = 1 + space
    t = bpy.data.objects.new(name, cu); sc.collection.objects.link(t); cu.materials.append(mat)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(t.evaluated_get(dg)); bpy.data.objects.remove(t)
    me.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
    rr = BR + 0.006
    me.transform(Matrix.Translation((math.pi * rr, 0, z)))
    o = obj(name, me, None); o.parent = BOT
    crv = bpy.data.curves.new(name + '_path', 'CURVE'); crv.dimensions = '3D'
    sp = crv.splines.new('POLY'); N = 96; sp.points.add(N - 1)
    for k in range(N):
        a = -math.pi / 2 - math.pi + 2 * math.pi * k / (N - 1)
        sp.points[k].co = (math.cos(a) * rr, math.sin(a) * rr, 0, 1)
    pth = bpy.data.objects.new(name + '_path', crv); sc.collection.objects.link(pth); pth.parent = BOT
    m = o.modifiers.new('wrap', 'CURVE'); m.object = pth; m.deform_axis = 'POS_X'
    return o
wrap_text('LBL_brand', 'ÉCLAT', fB, 0.2, 0.74, M_label, 0.12, 0.006)
wrap_text('LBL_line', 'SÉRUM ÉCLAT', fI, 0.05, 0.56, M_label, 0.5)
wrap_text('LBL_sub', 'vitamine C · 30 ml', fBi, 0.062, 0.46, M_label, 0.05)

key(BOT, 1, (0, 0, -2.2), Euler((0, 0, -0.5))); key(BOT, 206, (0, 0, -2.2), Euler((0, 0, -0.5)))
key(BOT, 238, (0, 0, -0.04), Euler((0, 0, -0.08)))
key(BOT, FR, (0, 0, -0.04), Euler((0, 0, 0.12)))
ease_keys(BOT, {206: ('CUBIC', 'EASE_OUT'), 238: ('SINE', 'EASE_IN_OUT')})

# ------------------------------------------------------------------ effets : couronnes, gouttelettes, ruban de sérum
M_splash = sss(pmat('MAT_splash', base=(1.0, 0.48, 0.12), rough=0.04, coat=1.0), 0.35, (1, 0.5, 0.15), 0.08)
def crown(name, spikes=12):
    def fn(bm):
        N, Mr = 72, 10; rows = []
        for j in range(Mr + 1):
            t = j / Mr; row = []
            for k in range(N):
                a = 2 * math.pi * k / N; sp_ = 0.5 + 0.5 * math.cos(a * spikes)
                r = 0.55 + 0.35 * t + 0.08 * t * sp_; z = t * (0.18 + 0.32 * sp_ ** 3)
                row.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z)))
            rows.append(row)
        for j in range(Mr):
            for k in range(N): bm.faces.new((rows[j][k], rows[j][(k + 1) % N], rows[j + 1][(k + 1) % N], rows[j + 1][k]))
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.025)
    o = obj(name, mesh_from(fn, name), M_splash)
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = 1; m.render_levels = 1
    return o

def burst(prefix, f0, n, r0, sc_, vmin, vmax, hmin, hmax, life, size):
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi); v = rnd.uniform(vmin, vmax)
        d = sphere('%s%d' % (prefix, i), rnd.uniform(*size), M_serum, 16, 10); noshadow(d)
        p0 = Vector((math.cos(a) * r0, math.sin(a) * r0, 0.05)); h = rnd.uniform(hmin, hmax)
        p1 = Vector((math.cos(a) * (r0 + v * 0.55), math.sin(a) * (r0 + v * 0.55), h))
        p2 = Vector((math.cos(a) * (r0 + v), math.sin(a) * (r0 + v), -0.05))
        fl = f0 + int(life * rnd.uniform(0.75, 1.1))
        key(d, 1, p0, s=0.001); key(d, f0, p0, s=0.001); key(d, f0 + 2, p0, s=(1, 1, 1.4))
        key(d, f0 + (fl - f0) // 2, p1, s=1); key(d, fl, p2, s=(1.2, 1.2, 0.8)); key(d, fl + 2, p2, s=0.001)
        ease_keys(d, {f0 + 2: ('QUAD', 'EASE_OUT'), f0 + (fl - f0) // 2: ('QUAD', 'EASE_IN')})

# impact de la goutte (f70)
c1 = crown('FX_crown1', 14)
key(c1, 1, (0, 0, -0.01), s=0.001); key(c1, 70, (0, 0, -0.01), s=(0.12, 0.12, 0.001))
key(c1, 79, (0, 0, -0.01), s=(0.3, 0.3, 0.6)); key(c1, 92, (0, 0, -0.03), s=(0.36, 0.36, 0.15)); key(c1, 97, (0, 0, -0.05), s=0.001)
ease_keys(c1, {70: ('QUAD', 'EASE_OUT'), 79: ('SINE', 'EASE_IN')})
burst('FX_impact', 71, 14, 0.18, 1, 0.25, 0.6, 0.12, 0.35, 18, (0.012, 0.025))
# le flacon émerge (f210) : grande couronne + gerbe de gouttes
c2 = crown('FX_crown2', 18)
key(c2, 1, (0, 0, -0.02), s=0.001); key(c2, 208, (0, 0, -0.02), s=(0.7, 0.7, 0.001))
key(c2, 222, (0, 0, -0.02), s=(0.95, 0.95, 1.5)); key(c2, 244, (0, 0, -0.05), s=(1.05, 1.05, 0.3)); key(c2, 252, (0, 0, -0.08), s=0.001)
ease_keys(c2, {208: ('QUAD', 'EASE_OUT'), 222: ('SINE', 'EASE_IN')})
burst('FX_spray', 210, 34, 0.55, 1, 0.6, 1.6, 0.4, 1.3, 32, (0.02, 0.05))
# ruban de sérum qui s'enroule autour du flacon
rc = bpy.data.curves.new('FX_ribbon', 'CURVE'); rc.dimensions = '3D'
spl = rc.splines.new('BEZIER'); npt = 16; spl.bezier_points.add(npt - 1)
for k in range(npt):
    t = k / (npt - 1); a = -2.2 + t * 2.4 * 2 * math.pi; r = 0.66 + 0.1 * math.sin(t * 6)
    bp_ = spl.bezier_points[k]; bp_.co = (math.cos(a) * r, math.sin(a) * r, 0.08 + t * 1.75)
    bp_.handle_left_type = bp_.handle_right_type = 'AUTO'
rc.bevel_depth = 0.035; rc.bevel_resolution = 6; rc.resolution_u = 24
rib = bpy.data.objects.new('FX_ribbon', rc); sc.collection.objects.link(rib); rc.materials.append(M_splash)
rib.scale = (1, 1, 0.85)
rc.bevel_factor_start = 0.0; rc.bevel_factor_end = 0.0
rc.keyframe_insert('bevel_factor_end', frame=236); rc.keyframe_insert('bevel_factor_start', frame=236)
rc.bevel_factor_end = 1.0; rc.keyframe_insert('bevel_factor_end', frame=272)
rc.keyframe_insert('bevel_factor_start', frame=300); rc.bevel_factor_start = 1.0; rc.keyframe_insert('bevel_factor_start', frame=330)
key(rib, 236, rot=Euler((0, 0, 0))); key(rib, FR, rot=Euler((0, 0, 1.2)))

# ------------------------------------------------------------------ caméra
cd = bpy.data.cameras.new('CAM'); cd.lens = 50; cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.0
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt); cd.dof.focus_object = tgt
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
def ck(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
ck(1, (0, -1.9, 2.28), (0, 0, TIP - 0.02))
ck(42, (0, -1.85, 2.2), (0, 0, TIP - 0.12))
for f in range(46, 68, 3):   # la caméra accompagne la goutte dans sa chute
    u = (f - 44) / 26; z = (TIP - 0.14) + (0.06 - (TIP - 0.14)) * u * u
    ck(f, (0.0, -1.2 + 0.05 * u, z + 0.1 - 0.02 * u), (0, 0, z - 0.05))
ck(70, (0, -1.15, 0.2), (0, 0, 0.06))          # plongée avec la goutte jusqu'à l'impact
ck(96, (0.25, -0.95, 0.17), (0, 0, 0.2))        # au ras du bain : jet et gouttelette
ck(130, (0.7, -1.35, 0.33), (1.2, -0.2, 0.5))   # glisse vers les ingrédients qui remontent
ck(165, (1.5, -0.95, 0.62), (1.2, 0.9, 0.8))    # traverse les agrumes et les feuilles
ck(198, (2.0, -1.5, 0.9), (0, 0, 0.6))
ck(240, (0.6, -3.6, 0.5), (0, 0, 0.62))         # le flacon émerge, caméra au ras de la surface
ck(FR, (-0.2, -4.3, 0.75), (0, 0, 0.6))
ease_keys(cam, {1: ('SINE', 'EASE_IN_OUT'), 42: ('QUAD', 'EASE_IN'), 70: ('SINE', 'EASE_OUT'), 96: ('SINE', 'EASE_IN_OUT'), 130: ('SINE', 'EASE_IN_OUT'), 165: ('SINE', 'EASE_IN_OUT'), 198: ('SINE', 'EASE_IN_OUT'), 240: ('SINE', 'EASE_IN_OUT')})
