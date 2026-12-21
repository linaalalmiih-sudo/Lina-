"""MAISON OLIVE (restaurant inventé) — « La table se dresse ». Vertical 9:16, 24 i/s, 312 images (13 s).
Vue du dessus : le chemin de table se déroule, assiettes, couverts, verres, bougie qui s'allume, cloches posées
puis levées sur le plat du soir ; la caméra bascule en vue de trois quarts. Rendu : python render.py table.py <dossier> [images] [pct]"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Euler, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import reset, pmat, light, ease_keys

FR = 312
sc = reset(FR, fps=24, res=(720, 1280))
c = sc.cycles
c.samples = 16; c.adaptive_threshold = 0.04
c.max_bounces = 8; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 8; c.transparent_max_bounces = 8
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.45
sc.view_settings.look = 'AgX - Medium High Contrast'
rnd = random.Random(1987)

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
wn, wl = w.node_tree.nodes, w.node_tree.links
bgA = wn['Background']; bgA.inputs['Color'].default_value = (0.42, 0.33, 0.24, 1); bgA.inputs['Strength'].default_value = 1.0
bgC = wn.new('ShaderNodeBackground'); bgC.inputs['Color'].default_value = (0.03, 0.028, 0.02, 1)
lp = wn.new('ShaderNodeLightPath'); mx = wn.new('ShaderNodeMixShader')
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

def lathe(name, prof, mat, seg=72, cap_bottom=True):
    """prof : liste (r, z) de bas en haut ; r=0 ferme l'axe."""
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
    o = obj(name, mesh_from(fn, name), mat)
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = 1; m.render_levels = 2
    return o

def box(name, sx, sy, sz, mat, bev=0.0):
    def fn(bm):
        bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    o = obj(name, mesh_from(fn, name), mat, smooth=False)
    if bev:
        m = o.modifiers.new('bev', 'BEVEL'); m.width = bev; m.segments = 3
    return o

def sphere(name, r, mat, u=32, v=16):
    def fn(bm): bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
    return obj(name, mesh_from(fn, name), mat)

def key(o, f, loc=None, rot=None, s=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if s is not None:
        o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.keyframe_insert('scale', frame=f)

def bump(m, scale, strength, detail=4):
    n, l = m.node_tree.nodes, m.node_tree.links
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength
    l.new(nz.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], n['Principled BSDF'].inputs['Normal']); return m

def noshadow(*os_):
    for o in os_: o.visible_shadow = False

# ------------------------------------------------------------------ matières
M_wood = pmat('MAT_wood', rough=0.38, coat=0.25)
n, l = M_wood.node_tree.nodes, M_wood.node_tree.links
tco = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 0.12, 1)
wv = n.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 3.0; wv.inputs['Distortion'].default_value = 10; wv.inputs['Detail'].default_value = 4
nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40
cr = n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.1, 0.045, 0.02, 1); cr.color_ramp.elements[1].color = (0.25, 0.12, 0.055, 1)
mxw = n.new('ShaderNodeMix'); mxw.data_type = 'FLOAT'; mxw.inputs[0].default_value = 0.25
l.new(tco.outputs['Object'], mp.inputs['Vector']); l.new(mp.outputs['Vector'], wv.inputs['Vector']); l.new(mp.outputs['Vector'], nz.inputs['Vector'])
l.new(wv.outputs['Fac'], mxw.inputs[2]); l.new(nz.outputs['Fac'], mxw.inputs[3]); l.new(mxw.outputs[0], cr.inputs[0])
l.new(cr.outputs[0], n['Principled BSDF'].inputs['Base Color'])
M_floor = bump(pmat('MAT_floor', base=(0.025, 0.027, 0.018), rough=0.85), 6, 0.2)
M_linen = bump(pmat('MAT_linen', base=(0.72, 0.65, 0.52), rough=0.9), 220, 0.25)
M_napkin = bump(pmat('MAT_napkin', base=(0.28, 0.33, 0.14), rough=0.85), 200, 0.3)
M_plate = pmat('MAT_plate', rough=0.12, coat=0.6)
n, l = M_plate.node_tree.nodes, M_plate.node_tree.links
tco = n.new('ShaderNodeTexCoord'); ln_ = n.new('ShaderNodeVectorMath'); ln_.operation = 'LENGTH'
cr = n.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
cr.color_ramp.elements[0].color = (0.95, 0.93, 0.88, 1); cr.color_ramp.elements[1].position = 0.43; cr.color_ramp.elements[1].color = (0.33, 0.4, 0.16, 1)
cr.color_ramp.elements.new(0.45).color = (0.95, 0.93, 0.88, 1)
l.new(tco.outputs['Object'], ln_.inputs[0]); l.new(ln_.outputs['Value'], cr.inputs[0]); l.new(cr.outputs[0], n['Principled BSDF'].inputs['Base Color'])
M_brass = pmat('MAT_brass', base=(1.0, 0.76, 0.45), metal=1.0, rough=0.22)
M_silver = pmat('MAT_silver', base=(0.95, 0.94, 0.92), metal=1.0, rough=0.16)
M_glass = pmat('MAT_glass', base=(1, 1, 1), rough=0.01, trans=1.0, ior=1.5)
M_wine = pmat('MAT_wine', base=(0.55, 0.03, 0.06), rough=0.02, trans=1.0, ior=1.34)
M_wax = pmat('MAT_wax', base=(0.95, 0.9, 0.8), rough=0.5)
b = M_wax.node_tree.nodes['Principled BSDF']; b.inputs['Subsurface Weight'].default_value = 0.6; b.inputs['Subsurface Radius'].default_value = (1, 0.6, 0.3)
M_flame = pmat('MAT_flame', base=(1, 0.6, 0.2), emit=(1.0, 0.55, 0.15), estr=40.0)
M_bowl = pmat('MAT_bowl', base=(0.2, 0.26, 0.12), rough=0.15, coat=0.7)
M_olive = pmat('MAT_olive', base=(0.25, 0.32, 0.06), rough=0.2, coat=0.8)
M_oliveB = pmat('MAT_olive_black', base=(0.06, 0.04, 0.05), rough=0.2, coat=0.8)
M_risotto = bump(pmat('MAT_risotto', base=(0.85, 0.55, 0.2), rough=0.35, coat=0.4), 90, 0.5)
b = M_risotto.node_tree.nodes['Principled BSDF']; b.inputs['Subsurface Weight'].default_value = 0.3; b.inputs['Subsurface Radius'].default_value = (1, 0.8, 0.5)
M_herb = pmat('MAT_herb', base=(0.12, 0.38, 0.06), rough=0.35, coat=0.3)
M_tomato = pmat('MAT_tomato', base=(0.85, 0.08, 0.04), rough=0.15, coat=0.8)
M_parm = pmat('MAT_parm', base=(0.98, 0.93, 0.78), rough=0.6)

# ------------------------------------------------------------------ lumières
key_l = light('AREA', 'LGT_window', (-3.5, 2.5, 5.5), 650, (0, 0, 0), size=3.0, color=(1.0, 0.9, 0.78))
light('AREA', 'LGT_fill', (3.5, -3.0, 4.0), 140, (0, 0, 0), size=4.0, color=(1.0, 0.86, 0.7))
rim = light('AREA', 'LGT_rim', (0.5, 4.5, 1.4), 300, (0, 0, 0.2), size=2.5, color=(1.0, 0.8, 0.6))
key_l.data.keyframe_insert('energy', frame=150); key_l.data.energy = 300; key_l.data.keyframe_insert('energy', frame=210)

# ------------------------------------------------------------------ table + sol
tbl = obj('TABLE', mesh_from(lambda bm: (bmesh.ops.create_cone(bm, cap_ends=True, segments=128, radius1=1.72, radius2=1.72, depth=0.08),
                                          bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -0.04))), 'table'), M_wood)
mb = tbl.modifiers.new('bev', 'BEVEL'); mb.width = 0.02; mb.segments = 3; mb.limit_method = 'ANGLE'
floor = box('FLOOR', 30, 30, 0.1, M_floor); floor.location = (0, 0, -0.9)

# chemin de table : se déroule du bas vers le haut
def frun(bm):
    bmesh.ops.create_grid(bm, x_segments=4, y_segments=60, size=0.5)
    bmesh.ops.scale(bm, vec=(0.56, 3.1, 1), verts=bm.verts)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 1.55, 0.003))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.006)
runner = obj('RUNNER', mesh_from(frun, 'runner'), M_linen, loc=(0, -1.55, 0))
key(runner, 1, s=(1, 0.001, 1)); key(runner, 8, s=(1, 0.001, 1)); key(runner, 40, s=(1, 1, 1))
ease_keys(runner, {8: ('CUBIC', 'EASE_OUT')})
roll = lathe('RUNNER_roll', [(0, -0.3), (0.035, -0.3), (0.035, 0.3), (0, 0.3)], M_linen, 32)
roll.rotation_euler = (0, math.pi / 2, 0)
key(roll, 1, (0, -1.55, 0.04), s=0.001); key(roll, 7, (0, -1.55, 0.04), s=1); key(roll, 40, (0, 1.55, 0.04), s=1); key(roll, 44, (0, 1.6, 0.04), s=0.001)
ease_keys(roll, {7: ('CUBIC', 'EASE_OUT')})

# ------------------------------------------------------------------ couverts (deux convives : bas = 0, haut = π)
PL = [(Vector((0, -0.98, 0)), 0.0), (Vector((0, 0.98, 0)), math.pi)]
plate_prof = [(0, 0.008), (0.3, 0.008), (0.33, 0.012), (0.36, 0.03), (0.5, 0.045), (0.515, 0.05), (0.5, 0.058), (0.36, 0.04), (0.33, 0.022), (0, 0.018)]
plates, cloches, dishes = [], [], []
def place(o, home, rot, f_land, frm, spin=0.0, drop=False):
    """glisse depuis frm (ou tombe d'en haut) et se pose à f_land"""
    r1 = Euler((0, 0, rot)); r0 = Euler((0, 0, rot + spin))
    key(o, 1, frm, r0); key(o, f_land - 16, frm, r0); key(o, f_land, home, r1)
    if drop:
        key(o, f_land + 3, home + Vector((0, 0, 0.03)), r1); key(o, f_land + 7, home, r1)
        ease_keys(o, {f_land - 16: ('QUAD', 'EASE_IN'), f_land: ('QUAD', 'EASE_OUT')})
    else:
        ease_keys(o, {f_land - 16: ('CUBIC', 'EASE_OUT')})

for i, (p, rz) in enumerate(PL):
    d = Vector((0, -1, 0)) if i == 0 else Vector((0, 1, 0))
    pl = lathe('PLATE%d' % i, plate_prof, M_plate, 96); plates.append(pl)
    place(pl, p, rz, 62 + i * 6, p + Vector((3.4 * (1 if i else -1), 0, 0.3)), spin=1.4 * (1 if i else -1))
    # serviette + fourchette à gauche, couteau à droite (dans le repère du convive)
    side = lambda x, y, rz=rz: p + Vector((x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz), 0))
    nap = box('NAPKIN%d' % i, 0.3, 0.46, 0.022, M_napkin, 0.006)
    place(nap, side(-0.72, 0, ) + Vector((0, 0, 0.011)), rz, 80 + i * 4, side(-3.6, 0) + Vector((0, 0, 0.3)), spin=0.8)
    fork = box('FORK%d' % i, 0.04, 0.44, 0.012, M_brass, 0.005)
    for k in range(4):
        tine = box('FORK%d_tine%d' % (i, k), 0.008, 0.11, 0.01, M_brass, 0.003); tine.parent = fork; tine.location = (-0.015 + k * 0.01, 0.27, 0)
    place(fork, side(-0.72, 0) + Vector((0, 0, 0.03)), rz, 88 + i * 4, side(-3.6, 0.3) + Vector((0, 0, 0.35)), spin=1.2)
    knife = box('KNIFE%d' % i, 0.035, 0.5, 0.01, M_silver, 0.006)
    place(knife, side(0.66, 0.02) + Vector((0, 0, 0.006)), rz, 94 + i * 4, side(3.6, 0.2) + Vector((0, 0, 0.3)), spin=-1.2)
    # verre à vin + vin
    gprof = [(0, 0.0), (0.085, 0.0), (0.09, 0.006), (0.02, 0.018), (0.011, 0.04), (0.011, 0.2), (0.05, 0.225), (0.095, 0.29), (0.1, 0.36), (0.093, 0.42),
             (0.088, 0.42), (0.095, 0.36), (0.09, 0.29), (0.047, 0.23), (0.0, 0.215)]
    gl = lathe('GLASS%d' % i, gprof, M_glass, 64); noshadow(gl)
    wine = lathe('WINE%d' % i, [(0, 0.0), (0.045, 0.014), (0.085, 0.067), (0.088, 0.082), (0, 0.082)], M_wine, 48); wine.parent = gl; noshadow(wine)
    wine.location = (0, 0, 0.218)
    if i == 0:   # le vin est versé en gros plan
        key(wine, 1, s=(0.35, 0.35, 0.001)); key(wine, 118, s=(0.35, 0.35, 0.001)); key(wine, 140, s=(1, 1, 1))
        ease_keys(wine, {118: ('SINE', 'EASE_OUT')})
        stc = lathe('POUR', [(0, 0.0), (0.009, 0.0), (0.012, -1.0), (0.013, -2.0), (0, -2.0)], M_wine, 24); noshadow(stc)
        stc.parent = gl; stc.location = (0.01, 0, 2.3)
        key(stc, 1, s=(1, 1, 0.001)); key(stc, 112, s=(1, 1, 0.001)); key(stc, 119, s=(1, 1, 1.0)); key(stc, 136, s=(1, 1, 1.0))
        key(stc, 1, (0.01, 0, 2.3)); key(stc, 136, (0.01, 0, 2.3)); key(stc, 142, (0.01, 0, 4.4))
        ease_keys(stc, {112: ('QUAD', 'EASE_IN'), 136: ('QUAD', 'EASE_IN')})
    gp = side(0.55, 0.5)
    key(gl, 1, gp, s=0.001); key(gl, 108 + i * 5, gp, s=0.001); key(gl, 118 + i * 5, gp, s=(1.08, 1.08, 1.12)); key(gl, 124 + i * 5, gp, s=1)
    ease_keys(gl, {108 + i * 5: ('BACK', 'EASE_OUT')})
    # plat : risotto + herbes + tomates + parmesan, caché sous la cloche
    dish = bpy.data.objects.new('DISH%d' % i, None); sc.collection.objects.link(dish); dish.location = p
    mound = sphere('DISH%d_mound' % i, 0.27, M_risotto, 48, 24); mound.parent = dish; mound.location = (0, 0, 0.02); mound.scale = (1, 1, 0.24)
    dsp = mound.modifiers.new('disp', 'DISPLACE'); tx = bpy.data.textures.new('rice%d' % i, 'CLOUDS'); tx.noise_scale = 0.03; dsp.texture = tx; dsp.strength = 0.03
    for k in range(34):
        a = rnd.uniform(0, 6.28); r = rnd.uniform(0, 0.2)
        h = sphere('DISH%d_herb%d' % (i, k), 0.03, M_herb, 12, 6); h.parent = dish; h.location = (math.cos(a) * r, math.sin(a) * r, 0.028 + 0.065 * math.sqrt(max(0.0, 1 - (r / 0.27) ** 2))); h.scale = (1, 0.5, 0.15)
        h.rotation_euler = (0, 0, rnd.uniform(0, 6))
    for k in range(3):
        a = k * 2.1 + 0.4
        t = sphere('DISH%d_tom%d' % (i, k), 0.045, M_tomato); t.parent = dish; t.location = (math.cos(a) * 0.12, math.sin(a) * 0.12, 0.07)
    for k in range(5):
        a = rnd.uniform(0, 6.28); r = rnd.uniform(0.03, 0.15)
        s_ = box('DISH%d_parm%d' % (i, k), 0.07, 0.03, 0.004, M_parm); s_.parent = dish; s_.location = (math.cos(a) * r, math.sin(a) * r, 0.1); s_.rotation_euler = (0.3, 0.2, rnd.uniform(0, 6))
    key(dish, 1, s=0.001); key(dish, 176, s=0.001); key(dish, 177, s=1)
    # cloche
    cprof = [(0.4, 0.0), (0.41, 0.012), (0.39, 0.05), (0.34, 0.17), (0.24, 0.27), (0.12, 0.32), (0.0, 0.33)]
    cl = lathe('CLOCHE%d' % i, cprof, M_silver, 96)
    sl = cl.modifiers.new('sol', 'SOLIDIFY'); sl.thickness = 0.01
    knob = sphere('CLOCHE%d_knob' % i, 0.04, M_silver); knob.parent = cl; knob.location = (0, 0, 0.35); knob.scale = (1, 1, 0.8)
    top = p + Vector((3.8 * (1 if i else -1), 0, 0.5)); home = p + Vector((0, 0, 0.012))
    out = p + Vector((3.8 * (1 if i else -1), 0.3 * (1 if i else -1), 0.9))
    key(cl, 1, top); key(cl, 158 + i * 6, top); key(cl, 174 + i * 6, home); key(cl, 177 + i * 6, home + Vector((0, 0, 0.02))); key(cl, 181 + i * 6, home)
    key(cl, 214 + i * 4, home, Euler((0, 0, 0))); key(cl, 222 + i * 4, home + Vector((0, 0, 0.35)), Euler((0, 0, 0)))
    key(cl, 246 + i * 4, out, Euler((0.4 * (1 if i else -1), 0, 0)))
    ease_keys(cl, {158 + i * 6: ('CUBIC', 'EASE_OUT'), 174 + i * 6: ('QUAD', 'EASE_OUT'), 214 + i * 4: ('SINE', 'EASE_OUT'), 222 + i * 4: ('CUBIC', 'EASE_IN')})
    cloches.append(cl)

# ------------------------------------------------------------------ finition : herbes et parmesan qui tombent sur le plat
P0 = PL[0][0]
for k in range(26):
    a = rnd.uniform(0, 6.28); r = rnd.uniform(0.0, 0.22)
    land = P0 + Vector((math.cos(a) * r, math.sin(a) * r, 0.032 + 0.065 * math.sqrt(max(0.0, 1 - (r / 0.27) ** 2))))
    if k % 4 == 3:
        o = box('GARN%d' % k, 0.06, 0.025, 0.004, M_parm)
    else:
        o = sphere('GARN%d' % k, 0.028, M_herb, 12, 6); o.scale = (1, 0.5, 0.15)
    f0 = 236 + rnd.randint(0, 20)
    top = land + Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), rnd.uniform(0.9, 1.4)))
    r0 = Euler((rnd.uniform(0, 6), rnd.uniform(0, 6), rnd.uniform(0, 6))); r1 = Euler((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 6)))
    sc0 = tuple(o.scale)
    key(o, 1, top, r0, s=0.001); key(o, f0 - 1, top, r0, s=0.001); key(o, f0, top, r0, s=sc0); key(o, f0 + 16, land, r1)
    ease_keys(o, {f0: ('QUAD', 'EASE_IN')})
# ------------------------------------------------------------------ centre : bougie + bol d'olives
CEN = Vector((0.0, 0.0, 0))
holder = lathe('CANDLE_holder', [(0, 0), (0.12, 0), (0.125, 0.01), (0.05, 0.03), (0.035, 0.09), (0.07, 0.11), (0.07, 0.125), (0, 0.125)], M_brass, 64)
candle = lathe('CANDLE', [(0, 0), (0.042, 0), (0.042, 0.3), (0.03, 0.31), (0, 0.305)], M_wax, 48); candle.parent = holder; candle.location = (0, 0, 0.12)
def fflame(bm):
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.022)
    for v in bm.verts:
        if v.co.z > 0: k = v.co.z / 0.022; v.co.z *= 1 + 1.8 * k; s = 1 - 0.7 * k ** 2; v.co.x *= s; v.co.y *= s
flame = obj('FLAME', mesh_from(fflame, 'flame'), M_flame); flame.parent = holder; flame.location = (0, 0, 0.455); noshadow(flame)
wick = box('WICK', 0.006, 0.006, 0.03, M_oliveB); wick.parent = holder; wick.location = (0, 0, 0.435)
hp = CEN + Vector((0.32, -0.06, 0))
key(holder, 1, hp + Vector((0, 0, -0.6)), s=0.001); key(holder, 128, hp + Vector((0, 0, -0.6)), s=0.001); key(holder, 140, hp, s=1)
ease_keys(holder, {128: ('BACK', 'EASE_OUT')})
key(flame, 1, s=0.001); key(flame, 148, s=0.001); key(flame, 152, s=(1.3, 1.3, 1.5)); key(flame, 156, s=1)
for f in range(160, FR + 1, 6):
    flame.scale = (1, 1, 1 + 0.08 * math.sin(f * 1.7)); flame.keyframe_insert('scale', frame=f)
M_spark = pmat('MAT_spark', base=(1, 0.6, 0.2), emit=(1.0, 0.5, 0.12), estr=22.0)
for k in range(14):
    sp_ = sphere('SPARK%d' % k, 0.006, M_spark, 8, 6); sp_.parent = holder; noshadow(sp_)
    a = rnd.uniform(0, 6.28); v = rnd.uniform(0.08, 0.22); f0 = 147 + rnd.randint(0, 3)
    p0 = Vector((0, 0, 0.46)); p1 = p0 + Vector((math.cos(a) * v, math.sin(a) * v, rnd.uniform(0.1, 0.3)))
    key(sp_, 1, p0, s=0.001); key(sp_, f0, p0, s=0.001); key(sp_, f0 + 1, p0, s=1); key(sp_, f0 + 12, p1, s=0.6); key(sp_, f0 + 16, p1 + Vector((0, 0, -0.04)), s=0.001)
    ease_keys(sp_, {f0 + 1: ('QUAD', 'EASE_OUT')})
cl_d = bpy.data.lights.new('LGT_candle', 'POINT'); cl_d.color = (1.0, 0.55, 0.2); cl_d.shadow_soft_size = 0.03
cl_o = bpy.data.objects.new('LGT_candle', cl_d); sc.collection.objects.link(cl_o); cl_o.parent = holder; cl_o.location = (0, 0, 0.5)
cl_d.energy = 0; cl_d.keyframe_insert('energy', frame=148)
for f in range(154, FR + 1, 5):
    cl_d.energy = 26 + 4 * math.sin(f * 2.3) + 2 * math.sin(f * 0.7); cl_d.keyframe_insert('energy', frame=f)

bowl = lathe('BOWL', [(0, 0), (0.08, 0), (0.15, 0.04), (0.17, 0.08), (0.16, 0.085), (0.14, 0.05), (0.07, 0.02), (0, 0.02)], M_bowl, 64)
bp_ = CEN + Vector((-0.3, 0.12, 0))
key(bowl, 1, bp_ + Vector((-3.4, 0, 0.3))); key(bowl, 120, bp_ + Vector((-3.4, 0, 0.3))); key(bowl, 134, bp_); key(bowl, 137, bp_ + Vector((0, 0, 0.02))); key(bowl, 140, bp_)
ease_keys(bowl, {120: ('CUBIC', 'EASE_OUT'), 134: ('QUAD', 'EASE_OUT')})
for k in range(11):
    a = k * 2.4; r = 0.03 + 0.09 * ((k * 37) % 10) / 10
    ol = sphere('OLIVE%d' % k, 0.03, M_olive if k % 3 else M_oliveB); ol.parent = bowl; ol.scale = (1, 0.75, 0.75)
    ol.location = (math.cos(a) * r, math.sin(a) * r, 0.05 + (0.02 if k > 6 else 0)); ol.rotation_euler = (0, 0.3, a)

# ------------------------------------------------------------------ salle : lumières floues au loin (bokeh)
M_bulb = pmat('MAT_bokeh', base=(1, 0.7, 0.4), emit=(1.0, 0.55, 0.22), estr=7.0)
for k in range(46):
    a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(5.5, 10.0)
    bl = sphere('BOKEH%d' % k, rnd.uniform(0.05, 0.11), M_bulb, 12, 8)
    bl.location = (math.cos(a) * r, math.sin(a) * r, rnd.uniform(0.3, 2.8)); bl.visible_shadow = False
    bl.visible_diffuse = False; bl.visible_glossy = False
# ------------------------------------------------------------------ caméra immersive : au ras de la table, puis gros plans
cd = bpy.data.cameras.new('CAM'); cd.lens = 35; cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt); cd.dof.focus_object = tgt
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
def ck(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
ck(1, (0, -2.3, 0.22), (0, -0.6, 0.05))          # au ras du bois, le chemin de table se déroule
ck(40, (0, -1.6, 0.3), (0, 0.6, 0.05))
ck(58, (-0.9, -1.9, 0.55), (0, -0.98, 0.03))     # l'assiette glisse dans le champ
ck(80, (-1.2, -1.5, 0.45), (-0.72, -0.98, 0.02)) # serviette et fourchette
ck(102, (0.3, -1.4, 0.32), (0.6, -0.55, 0.18))   # le verre de vin apparaît
ck(132, (0.38, -1.0, 0.4), (0.55, -0.48, 0.3))
ck(148, (0.6, -0.72, 0.52), (0.32, -0.06, 0.44)) # la bougie s'allume
ck(166, (0.58, -0.58, 0.5), (0.32, -0.06, 0.45))
ck(188, (0, -2.4, 2.2), (0, -0.1, 0.0))           # vue large : les cloches arrivent
ck(212, (0.0, -1.95, 0.5), (0, -0.98, 0.12))      # plongée vers l'assiette
ck(246, (0.15, -1.72, 0.52), (0, -0.98, 0.08))    # la cloche se lève : le plat
ck(FR, (0.1, -2.6, 1.42), (0, -0.55, 0.08))       # plan final trois quarts
ease_keys(cam, {k: ('SINE', 'EASE_IN_OUT') for k in (1, 40, 58, 80, 102, 132, 148, 166, 188, 212, 246)})
ease_keys(tgt, {k: ('SINE', 'EASE_IN_OUT') for k in (1, 40, 58, 80, 102, 132, 148, 166, 188, 212, 246)})
