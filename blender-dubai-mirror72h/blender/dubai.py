"""MIRROR 72H — Dubaï. Un seul plan continu (24 i/s, 624 images = 26 s), vertical 9:16, Cycles.
Drone FPV entre les tours sous la chaleur -> le tube géant apparaît, flotte, décolle -> poursuite (frôlement d'une tour
de verre, orbite 360°, plongée entre deux tours et remontée) -> révélation du Burj Khalifa -> arc autour de la tour ->
le tube plonge dans l'écran LED géant de la façade où marche la mannequin.
Unités : mètres. Burj Khalifa à l'origine, écran sur l'aile sud (face -Y).
Rendu : python render.py dubai.py <dossier> [images|all] [pct]"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Quaternion, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import reset, pmat, emit_mat
from tube import build_tube

FR = 624
sc = reset(FR, fps=24, res=(1080, 1920))
c = sc.cycles
c.samples = int(os.environ.get('DUBAI_SPP', 28)); c.adaptive_threshold = 0.03
c.max_bounces = 6; c.glossy_bounces = 3; c.diffuse_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 4
c.blur_glossy = 1.0
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.45
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get('DUBAI_EXP', -0.9))

def coll(name):
    cl = bpy.data.collections.new(name); sc.collection.children.link(cl); return cl
C_ENV, C_BURJ, C_CHAR, C_PROD, C_CAM, C_LIGHT, C_WX, C_TYPE, C_VFX, C_COMP = [coll(n) for n in (
    '01_DUBAI_ENVIRONMENT', '02_BURJ_KHALIFA', '03_CHARACTER', '04_MIRROR_72H_PRODUCT', '05_CAMERA_SYSTEM',
    '06_LIGHTING', '07_WEATHER_EFFECTS', '08_TYPOGRAPHY', '09_VFX', '10_FINAL_COMPOSITING')]

def link(o, cl): cl.objects.link(o); return o
def mesh_from(fn, name):
    bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me
def bsdf(m): return m.node_tree.nodes['Principled BSDF']

# ======================================================================= ciel, soleil, chaleur
SUN_EL, SUN_AZ = math.radians(34), math.radians(28)          # soleil devant-droite de la course (vers +Y +X) : contre-jour chaud
w = sc.world; nt = w.node_tree; nt.nodes.clear()
sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
sky.sun_elevation = SUN_EL; sky.sun_rotation = SUN_AZ; sky.altitude = 50
sky.air_density = 1.0; sky.aerosol_density = 1.6; sky.ozone_density = 1.0; sky.sun_disc = True; sky.sun_size = math.radians(1.2)
sky.sun_intensity = 0.6
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = float(os.environ.get('DUBAI_SKY', 0.22))
out = nt.nodes.new('ShaderNodeOutputWorld'); nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
sun_dir = Vector((math.sin(SUN_AZ) * math.cos(SUN_EL), math.cos(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_EL)))
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = float(os.environ.get('DUBAI_SUN', 5.5)); sd.angle = math.radians(0.6)
sd.color = (1.0, 0.88, 0.72)
sun = link(bpy.data.objects.new('SUN', sd), C_LIGHT); sun.rotation_euler = (-sun_dir).to_track_quat('-Z', 'Y').to_euler()
w.mist_settings.start = 250; w.mist_settings.depth = 4200; w.mist_settings.falloff = 'QUADRATIC'

# ======================================================================= matières
def glass_mat(name, tint, metal=0.7, rough=0.05, panel=3.2, floor=4.0, fin=0.0):
    """Mur-rideau : verre réfléchissant teinté, meneaux alu, variation par panneau, ondulation des reflets."""
    m = pmat(name, base=tint, metal=metal, rough=rough)
    t = m.node_tree; b = bsdf(m); N = t.nodes; Lk = t.links
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Position'], sep.inputs[0])
    def math_(op, a, bval=None, clamp=False):
        n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        Lk.new(a, n.inputs[0]) if not isinstance(a, (int, float)) else n.inputs.__getitem__(0).__setattr__('default_value', a)
        if bval is not None:
            Lk.new(bval, n.inputs[1]) if not isinstance(bval, (int, float)) else n.inputs.__getitem__(1).__setattr__('default_value', bval)
        return n.outputs[0]
    xy = math_('ADD', sep.outputs[0], sep.outputs[1])
    zf = math_('DIVIDE', sep.outputs[2], floor); hz = math_('FRACT', zf)
    vf = math_('DIVIDE', xy, panel); vt = math_('FRACT', vf)
    mul = math_('MAXIMUM', math_('LESS_THAN', hz, 0.09), math_('LESS_THAN', vt, 0.05 + fin))
    # identifiant de panneau -> bruit blanc : chaque vitre un peu différente
    cmb = N.new('ShaderNodeCombineXYZ'); Lk.new(math_('FLOOR', zf), cmb.inputs[0]); Lk.new(math_('FLOOR', vf), cmb.inputs[1])
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; Lk.new(cmb.outputs[0], wn.inputs['Vector'])
    rr = math_('ADD', math_('MULTIPLY', wn.outputs['Value'], 0.03), rough)
    mixr = N.new('ShaderNodeMix'); mixr.data_type = 'FLOAT'; Lk.new(mul, mixr.inputs['Factor']); Lk.new(rr, mixr.inputs[2]); mixr.inputs[3].default_value = 0.32
    Lk.new(mixr.outputs[0], b.inputs['Roughness'])
    mixc = N.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; Lk.new(mul, mixc.inputs['Factor'])
    hsv = N.new('ShaderNodeHueSaturation'); hsv.inputs['Color'].default_value = (*tint, 1)
    Lk.new(math_('ADD', math_('MULTIPLY', wn.outputs['Value'], 0.16), 0.92), hsv.inputs['Value'])
    Lk.new(hsv.outputs[0], mixc.inputs[6]); mixc.inputs[7].default_value = (0.5, 0.5, 0.52, 1)
    Lk.new(mixc.outputs[2], b.inputs['Base Color'])
    mixm = N.new('ShaderNodeMix'); mixm.data_type = 'FLOAT'; Lk.new(mul, mixm.inputs['Factor']); mixm.inputs[2].default_value = metal; mixm.inputs[3].default_value = 0.9
    Lk.new(mixm.outputs[0], b.inputs['Metallic'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.08; nz.inputs['Detail'].default_value = 2
    Lk.new(geo.outputs['Position'], nz.inputs['Vector'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.06; Lk.new(nz.outputs['Fac'], bump.inputs['Height'])
    bump2 = N.new('ShaderNodeBump'); bump2.inputs['Strength'].default_value = 0.35; Lk.new(mul, bump2.inputs['Height']); Lk.new(bump.outputs[0], bump2.inputs['Normal'])
    Lk.new(bump2.outputs[0], b.inputs['Normal'])
    return m

GLASS = [glass_mat('MAT_glass_blue', (0.16, 0.26, 0.34)), glass_mat('MAT_glass_teal', (0.12, 0.27, 0.27)),
         glass_mat('MAT_glass_silver', (0.42, 0.45, 0.48), metal=0.8), glass_mat('MAT_glass_bronze', (0.36, 0.26, 0.17)),
         glass_mat('MAT_glass_dark', (0.07, 0.09, 0.12), metal=0.6), glass_mat('MAT_glass_gold', (0.55, 0.43, 0.24), metal=0.85)]
M_HERO = glass_mat('MAT_glass_hero', (0.30, 0.38, 0.44), metal=0.92, rough=0.015, panel=4.0)          # la tour qui reflète le tube
M_BURJ = glass_mat('MAT_burj', (0.5, 0.55, 0.6), metal=0.85, rough=0.04, panel=1.6, floor=3.8, fin=0.12)
def stone_mat(name, col, rough=0.75):
    m = pmat(name, base=col, rough=rough); t = m.node_tree; N = t.nodes
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6
    geo = N.new('ShaderNodeNewGeometry'); t.links.new(geo.outputs['Position'], nz.inputs['Vector'])
    hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Color'].default_value = (*col, 1)
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.8; mr.inputs['To Max'].default_value = 1.15
    t.links.new(nz.outputs['Fac'], mr.inputs[0]); t.links.new(mr.outputs[0], hs.inputs['Value']); t.links.new(hs.outputs[0], bsdf(m).inputs['Base Color'])
    return m
STONE = [stone_mat('MAT_stone_sand', (0.62, 0.52, 0.38)), stone_mat('MAT_stone_white', (0.7, 0.68, 0.64)), stone_mat('MAT_stone_beige', (0.55, 0.45, 0.34))]

def ground_mat():
    m = pmat('MAT_ground', base=(0.55, 0.43, 0.3), rough=0.9); t = m.node_tree; N = t.nodes; Lk = t.links; b = bsdf(m)
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Position'], sep.inputs[0])
    def road(ax, period, width):
        d = N.new('ShaderNodeMath'); d.operation = 'PINGPONG'; Lk.new(ax, d.inputs[0]); d.inputs[1].default_value = period / 2
        lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; Lk.new(d.outputs[0], lt.inputs[0]); lt.inputs[1].default_value = width
        return lt.outputs[0]
    r1 = road(sep.outputs[0], 260, 16); r2 = road(sep.outputs[1], 340, 14)
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; Lk.new(r1, mx.inputs[0]); Lk.new(r2, mx.inputs[1])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.01; nz.inputs['Detail'].default_value = 6; Lk.new(geo.outputs['Position'], nz.inputs['Vector'])
    sand = N.new('ShaderNodeMix'); sand.data_type = 'RGBA'; Lk.new(nz.outputs['Fac'], sand.inputs['Factor'])
    sand.inputs[6].default_value = (0.5, 0.38, 0.26, 1); sand.inputs[7].default_value = (0.66, 0.53, 0.37, 1)
    col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'; Lk.new(mx.outputs[0], col.inputs['Factor'])
    Lk.new(sand.outputs[2], col.inputs[6]); col.inputs[7].default_value = (0.07, 0.07, 0.075, 1)
    Lk.new(col.outputs[2], b.inputs['Base Color'])
    rr = N.new('ShaderNodeMix'); rr.data_type = 'FLOAT'; Lk.new(mx.outputs[0], rr.inputs['Factor']); rr.inputs[2].default_value = 0.92; rr.inputs[3].default_value = 0.45
    Lk.new(rr.outputs[0], b.inputs['Roughness'])
    return m
M_GROUND = ground_mat()
M_WATER = pmat('MAT_water', base=(0.02, 0.07, 0.08), rough=0.03, coat=0.0)
nzw = M_WATER.node_tree.nodes.new('ShaderNodeTexNoise'); nzw.inputs['Scale'].default_value = 0.3
bw = M_WATER.node_tree.nodes.new('ShaderNodeBump'); bw.inputs['Strength'].default_value = 0.08
gw = M_WATER.node_tree.nodes.new('ShaderNodeNewGeometry'); M_WATER.node_tree.links.new(gw.outputs['Position'], nzw.inputs['Vector'])
M_WATER.node_tree.links.new(nzw.outputs['Fac'], bw.inputs['Height']); M_WATER.node_tree.links.new(bw.outputs[0], bsdf(M_WATER).inputs['Normal'])
M_GOLD = pmat('MAT_type_gold', base=(1.0, 0.74, 0.42), metal=1.0, rough=0.18)
M_HOT = pmat('MAT_type_hot', base=(1.0, 0.62, 0.3), metal=1.0, rough=0.22, emit=(1.0, 0.45, 0.15), estr=1.6)
M_WHITE = pmat('MAT_type_white', base=(0.95, 0.9, 0.82), metal=0.6, rough=0.3, emit=(1.0, 0.9, 0.75), estr=0.7)
M_DARKMETAL = pmat('MAT_dark_metal', base=(0.04, 0.04, 0.045), metal=0.9, rough=0.35)

# ======================================================================= trajectoires (images -> positions)
def spline(keys):
    ks = sorted(keys.items())
    T = [k for k, _ in ks]; P = [Vector(p) for _, p in ks]
    def tan(i):
        if i == 0: return (P[1] - P[0]) / (T[1] - T[0])
        if i == len(P) - 1: return (P[-1] - P[-2]) / (T[-1] - T[-2])
        return (P[i + 1] - P[i - 1]) / (T[i + 1] - T[i - 1])
    M = [tan(i) for i in range(len(P))]
    def f(t):
        if t <= T[0]: return P[0].copy()
        if t >= T[-1]: return P[-1].copy()
        i = max(j for j in range(len(T) - 1) if T[j] <= t)
        h = T[i + 1] - T[i]; s = (t - T[i]) / h
        h00 = 2 * s**3 - 3 * s**2 + 1; h10 = s**3 - 2 * s**2 + s; h01 = -2 * s**3 + 3 * s**2; h11 = s**3 - s**2
        return P[i] * h00 + M[i] * h * h10 + P[i + 1] * h01 + M[i + 1] * h * h11
    return f
def sstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)

CAM1 = spline({1: (-22, -2900, 150), 40: (8, -2615, 126), 80: (-12, -2360, 100), 118: (0, -2135, 104),
               150: (0, -2012, 110), 172: (0, -1962, 112), 190: (0, -1952, 113.5)})
TUBE = spline({120: (95, -1850, 152), 150: (26, -1912, 121), 168: (0, -1934, 112), 180: (0, -1935, 112.6), 190: (0, -1935, 112),
               205: (0, -1895, 113.5), 230: (11, -1755, 118), 255: (23, -1565, 121), 280: (10, -1425, 125),
               300: (2, -1385, 128), 320: (-2, -1352, 128), 340: (0, -1310, 127),
               360: (0, -1222, 108), 380: (-4, -1142, 60), 395: (0, -1082, 33), 410: (2, -1012, 46), 430: (0, -932, 118),
               455: (0, -832, 248), 480: (-6, -700, 330), 510: (-40, -520, 392), 540: (-160, -335, 410), 565: (-135, -205, 410),
               585: (-45, -132, 407), 597: (0, -106, 406), 606: (0, -97, 406), 612: (0, -72, 406), 617: (0, -44, 406)})
CAM_END = spline({585: (-60, -152, 409), 600: (-6, -134, 405), 624: (0, -80, 406)})
SCREEN_C = Vector((0, -43.3, 406))

def tube_pos(f): return TUBE(f)
def tube_fwd(f):
    v = tube_pos(f + 4) - tube_pos(f - 4); return (v + Vector((0, 3.0, 0))).normalized()
def piece(f, pts):
    """valeur interpolée (douce) entre paliers {image: valeur}"""
    ks = sorted(pts.items())
    if f <= ks[0][0]: return ks[0][1]
    for (a, va), (b, vb) in zip(ks[:-1], ks[1:]):
        if f <= b: return va + (vb - va) * sstep(a, b, f)
    return ks[-1][1]
UP = Vector((0, 0, 1))
def cam_chase(f):
    fw = tube_fwd(f); flat = Vector((fw.x, fw.y, fw.z * 0.6)).normalized()
    D = piece(f, {190: 15.0, 280: 14.0, 340: 16.0, 440: 16.0, 470: 38.0, 530: 30.0, 575: 19.0})
    H = piece(f, {190: 2.2, 440: 2.5, 470: -1.0, 530: 0.0, 565: 3.0})
    side = flat.cross(UP).normalized()
    off = -flat * D + side * piece(f, {440: 0.0, 470: 12.0, 530: 9.0, 575: 0.0})
    th = 2 * math.pi * sstep(282, 342, f)          # orbite 360° autour du tube : la ville tourne derrière
    off = Quaternion(UP, th) @ off
    return tube_pos(f) + off + UP * H
def cam_pos(f):
    a = CAM1(f); b = cam_chase(max(f, 150))
    p = a.lerp(b, sstep(168, 196, f))
    return p.lerp(CAM_END(f), sstep(586, 600, f))
def cam_target(f):
    ahead = CAM1(f + 8) + (CAM1(f + 8) - CAM1(f)).normalized() * 60 + Vector((0, 0, -6))
    t = tube_pos(f) + tube_fwd(f) * 2.0
    t = t.lerp(Vector((0, 0, 470)), piece(f, {440: 0.0, 470: 0.3, 525: 0.25, 572: 0.0}))   # la tour entière dans le cadre
    p = ahead.lerp(t, sstep(112, 150, f))
    return p.lerp(SCREEN_C + Vector((0, 0, -1.0)), sstep(596, 618, f))

# ======================================================================= ville procédurale (déterministe)
R = random.Random(7272)
def m_box(bm, w0=1.0, top=1.0, segs=4):
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co.z += 0.5
        if v.co.z > 0.9: v.co.x *= top; v.co.y *= top
def m_cyl(bm, segs=24, top=1.0):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=0.5, radius2=0.5 * top, depth=1)
    for v in bm.verts: v.co.z += 0.5
def m_crown(bm):
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co.z = 0.0 if v.co.z < 0 else 0.86
    r = bmesh.ops.create_cube(bm, size=1)
    for v in r['verts']:
        v.co.x *= 0.7; v.co.y *= 0.7; v.co.z = 0.86 if v.co.z < 0 else 1.0
MESHES = {'box': mesh_from(m_box, 'B_box'), 'taper': mesh_from(lambda bm: m_box(bm, top=0.72), 'B_taper'),
          'oct': mesh_from(lambda bm: m_cyl(bm, 8), 'B_oct'), 'cyl': mesh_from(lambda bm: m_cyl(bm, 28), 'B_cyl'),
          'cylt': mesh_from(lambda bm: m_cyl(bm, 28, 0.75), 'B_cylt'), 'crown': mesh_from(m_crown, 'B_crown')}
for me in MESHES.values():
    me.materials.append(GLASS[0])
    for p in me.polygons: p.use_smooth = me.name in ('B_cyl', 'B_cylt')
PATH_PTS = [tube_pos(f) for f in range(120, 618, 3)] + [cam_pos(f) for f in range(1, 625, 3)]
def clear_of_path(x, y, h, rad):
    for p in PATH_PTS:
        if p.z < h + 12 and (p.x - x) ** 2 + (p.y - y) ** 2 < (rad + 16) ** 2: return False
    return True
N_TOWERS = [0]
def tower(x, y, w, d, h, kind=None, mat=None, rot=0.0, force=False):
    rad = math.hypot(w, d) / 2
    if not force and abs(x) < 52 + rad and y < -900: return None
    if not force and not clear_of_path(x, y, h, rad): return None
    kind = kind or R.choice(['box', 'box', 'taper', 'oct', 'cyl', 'crown', 'box', 'cylt'])
    o = link(bpy.data.objects.new('TWR_%d' % N_TOWERS[0], MESHES[kind]), C_ENV); N_TOWERS[0] += 1
    o.location = (x, y, 0); o.scale = (w, d, h); o.rotation_euler = (0, 0, rot)
    o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mat or R.choice(GLASS)
    if h > 120 and R.random() < 0.6:     # flèche / antenne sur les grandes tours
        sp = link(bpy.data.objects.new('SPIRE_%d' % N_TOWERS[0], MESHES['cylt']), C_ENV)
        sp.location = (x, y, h); sp.scale = (w * 0.12, w * 0.12, h * R.uniform(0.08, 0.2))
        sp.material_slots[0].link = 'OBJECT'; sp.material_slots[0].material = GLASS[2]
    return o

# 1) l'avenue (façon Sheikh Zayed Road) : le couloir du vol
y = -3200.0
while y < -960:
    for side in (-1, 1):
        w_ = R.uniform(34, 62); d_ = R.uniform(30, 55); h_ = R.uniform(110, 330)
        x_ = side * (52 + w_ / 2 + R.uniform(0, 30))
        tower(x_, y + R.uniform(-12, 12), w_, d_, h_)
        tower(side * R.uniform(170, 330), y + R.uniform(-30, 30), R.uniform(30, 60), R.uniform(30, 60), R.uniform(70, 260))
    y += R.uniform(68, 92)
# tours « décor » spéciales : la tour miroir frôlée, les deux tours de la plongée
tower(62, -1560, 60, 200, 340, kind='box', mat=M_HERO, force=True)
tower(-48, -1100, 52, 70, 250, kind='box', mat=GLASS[2], force=True)
tower(48, -1090, 52, 70, 230, kind='crown', mat=GLASS[3], force=True)
# 2) Downtown autour du Burj (en laissant le lac et la trajectoire libres)
for i in range(170):
    a = R.uniform(0, 2 * math.pi); r = R.uniform(260, 1100)
    x_, y_ = r * math.cos(a), r * math.sin(a)
    if y_ < 0 and abs(x_) < 260: continue
    tower(x_, y_, R.uniform(30, 60), R.uniform(30, 60), R.uniform(70, 330) * (1.2 - r / 2400))
# 3) ville lointaine (horizon), tours plus basses
for i in range(520):
    a = R.uniform(0, 2 * math.pi); r = R.uniform(1100, 5200)
    tower(r * math.cos(a), r * math.sin(a), R.uniform(25, 70), R.uniform(25, 70), R.uniform(30, 220) * (1.25 - r / 7000))
# 4) bâti bas (pierre claire) qui remplit le sol
lowme = MESHES['box']
for i in range(900):
    x_ = R.uniform(-3200, 3200); y_ = R.uniform(-3600, 3000)
    if abs(x_) < 46 and y_ < -900: continue
    if (x_ / 230) ** 2 + ((y_ + 430) / 190) ** 2 < 1: continue
    o = tower(x_, y_, R.uniform(25, 80), R.uniform(25, 80), R.uniform(8, 34), kind='box', mat=R.choice(STONE))
# sol, lac, mer
bpy.ops.mesh.primitive_plane_add(size=16000); g = bpy.context.active_object; g.name = 'GROUND'
for cl in g.users_collection: cl.objects.unlink(g)
C_ENV.objects.link(g); g.data.materials.append(M_GROUND)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1, depth=1, location=(0, -430, 0.0))
lake = bpy.context.active_object; lake.name = 'LAKE'; lake.scale = (225, 185, 0.8)
for cl in lake.users_collection: cl.objects.unlink(lake)
C_ENV.objects.link(lake); lake.data.materials.append(M_WATER)
bpy.ops.mesh.primitive_plane_add(size=1, location=(-9000, 6000, 0.2)); sea = bpy.context.active_object; sea.name = 'SEA'
sea.scale = (12000, 9000, 1); sea.rotation_euler = (0, 0, math.radians(35))
for cl in sea.users_collection: cl.objects.unlink(sea)
C_ENV.objects.link(sea); sea.data.materials.append(M_WATER)

# ======================================================================= Burj Khalifa (plan en Y, retraits en spirale)
WINGS = [-90.0, 30.0, 150.0]       # l'aile 0 pointe vers -Y (l'écran)
WW = 30.0                          # largeur d'une aile
def wing_len(wi, z):
    k = 0 if z < 160 + wi * 10 else int((z - 160 - wi * 10) // 30) + 1
    return max(70.0 - 3.5 * k, 19.0)
def burj():
    bm = bmesh.new()
    def prism(cx, cy, ang, length, z0, z1):
        # boîte de l'aile (du centre vers le bout) + bout arrondi
        ca, sa = math.cos(ang), math.sin(ang)
        r = bmesh.ops.create_cube(bm, size=1)
        for v in r['verts']:
            lx = (v.co.x + 0.5) * (length - WW / 2); ly = v.co.y * WW; lz = z0 + (v.co.z + 0.5) * (z1 - z0)
            v.co = Vector((lx * ca - ly * sa, lx * sa + ly * ca, lz))
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=WW / 2, radius2=WW / 2, depth=z1 - z0)
        tip = length - WW / 2
        for v in r['verts']:
            v.co = Vector((v.co.x + tip * ca, v.co.y + tip * sa, v.co.z + (z0 + z1) / 2))
    for wi, ad in enumerate(WINGS):
        ang = math.radians(ad); zs = [0.0] + [160 + wi * 10 + 30 * k for k in range(16)] + [600.0]
        zs = sorted(set(z for z in zs if z <= 600))
        for z0, z1 in zip(zs[:-1], zs[1:]):
            prism(0, 0, ang, wing_len(wi, z0 + 0.1), z0, z1)
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=20, radius2=17, depth=640)
    for v in r['verts']: v.co.z += 320
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=13, radius2=9, depth=60)
    for v in r['verts']: v.co.z += 670
    me = bpy.data.meshes.new('BURJ'); bm.to_mesh(me); bm.free(); me.materials.append(M_BURJ)
    o = link(bpy.data.objects.new('BURJ_KHALIFA', me), C_BURJ)
    sp = mesh_from(lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=16, radius1=8, radius2=0.6, depth=128), 'SPIRE')
    s = link(bpy.data.objects.new('BURJ_SPIRE', sp), C_BURJ); s.location = (0, 0, 764); sp.materials.append(GLASS[2])
    for p in sp.polygons: p.use_smooth = True
    pod = link(bpy.data.objects.new('BURJ_PODIUM', MESHES['oct']), C_BURJ); pod.scale = (170, 170, 9)
    pod.material_slots[0].link = 'OBJECT'; pod.material_slots[0].material = STONE[1]
    return o
burj()

# ======================================================================= écran LED géant sur l'aile sud
SW, SH_ = 30.0, 53.2
bpy.ops.mesh.primitive_plane_add(size=1, location=SCREEN_C); scr = bpy.context.active_object; scr.name = 'LED_SCREEN'
for cl in scr.users_collection: cl.objects.unlink(scr)
C_CHAR.objects.link(scr); scr.scale = (SW, SH_, 1); scr.rotation_euler = (math.pi / 2, 0, 0)
ms = bpy.data.materials.new('MAT_led_screen'); ms.use_nodes = True; t = ms.node_tree; t.nodes.clear()
img = t.nodes.new('ShaderNodeTexImage')
FOOT = os.path.join(HERE, '..', 'footage')
im = bpy.data.images.load(os.path.join(FOOT, 'screen_0001.jpg')); im.source = 'SEQUENCE'; img.image = im
iu = img.image_user; iu.frame_start = 452; iu.frame_duration = 173; iu.frame_offset = 0; iu.use_auto_refresh = True; iu.use_cyclic = False
uvn = t.nodes.new('ShaderNodeTexCoord')
# grille de LED (pas 25 cm) : visible seulement de très près
mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (SW / 0.25, SH_ / 0.25, 1)
t.links.new(uvn.outputs['UV'], mp.inputs['Vector']); t.links.new(uvn.outputs['UV'], img.inputs['Vector'])
br = t.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = 0.12
br.offset = 0.0; br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (1, 1, 1, 1)
br.inputs['Mortar'].default_value = (0.55, 0.55, 0.55, 1); br.inputs['Brick Width'].default_value = 1.0; br.inputs['Row Height'].default_value = 1.0
t.links.new(mp.outputs[0], br.inputs['Vector'])
mul = t.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
t.links.new(img.outputs['Color'], mul.inputs[6]); t.links.new(br.outputs['Color'], mul.inputs[7])
em = t.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = float(os.environ.get('DUBAI_LED', 3.2))
t.links.new(mul.outputs[2], em.inputs['Color'])
o_ = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(em.outputs[0], o_.inputs[0])
scr.data.materials.append(ms)
bez = link(bpy.data.objects.new('LED_BEZEL', MESHES['box']), C_CHAR); bez.location = (0, -42.3, 406 - SH_ / 2 - 0.8)
bez.scale = (SW + 1.6, 1.6, SH_ + 1.6); bez.material_slots[0].link = 'OBJECT'; bez.material_slots[0].material = M_DARKMETAL

# ======================================================================= typographie 3D intégrée
FONT_S = os.path.join(HERE, 'tex', 'bodoni-moda-latin-500-normal.ttf')
FONT_M = os.path.join(HERE, 'tex', 'Montserrat-500.ttf'); FONT_L = os.path.join(HERE, 'tex', 'Montserrat-300.ttf')
def text3d(name, body, font, size, extrude, mat, loc, rz=0.0, spacing=1.0):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.font = bpy.data.fonts.load(font)
    cu.size = size; cu.extrude = extrude; cu.bevel_depth = extrude * 0.3; cu.bevel_resolution = 2
    cu.align_x = 'CENTER'; cu.align_y = 'BOTTOM'; cu.space_character = spacing
    o = link(bpy.data.objects.new(name, cu), C_TYPE); cu.materials.append(mat)
    o.rotation_euler = (math.pi / 2, 0, math.radians(rz)); o.location = loc
    return o
text3d('TXT_DUBAI', 'DUBAI', FONT_S, 64, 3.2, M_GOLD, (0, -2520, 178), spacing=1.12)
text3d('TXT_45C', '45°C', FONT_M, 34, 2.0, M_HOT, (40, -2290, 92), rz=-18)
text3d('TXT_HUMID', 'HIGH HUMIDITY', FONT_L, 11, 0.9, M_WHITE, (-112, -2120, 112), rz=30, spacing=1.2)
text3d('TXT_HEAT', 'EXTREME HEAT', FONT_L, 11, 0.9, M_WHITE, (112, -2010, 104), rz=-30, spacing=1.2)

# ======================================================================= le tube (géant, 5,2 m) : position et attitude image par image
tube, TL = build_tube(sc, scale=2.4, coll=C_PROD)
def tube_quat(f):
    p = tube_pos(f); fw = tube_fwd(f)
    z = (UP + fw * 0.45).normalized()
    tocam = (cam_pos(f) - p); tocam -= z * tocam.dot(z)
    y = (-tocam).normalized(); x = y.cross(z).normalized(); y = z.cross(x)
    base = Matrix((x, y, z)).transposed().to_quaternion()
    spin = 0.32 * math.sin(f / 17.0) - 3 * math.pi * (1 - sstep(120, 170, f)) + 2 * math.pi * sstep(282, 342, f)
    spin += 0.5 * math.sin(math.pi * sstep(597, 612, f))          # petit pivot élégant devant l'écran
    return base @ Quaternion(UP, spin)
tube.rotation_mode = 'QUATERNION'; prev = None
for f in range(1, FR + 1):
    vis = 1.0 if 118 <= f <= 616 else 0.0
    tube.location = tube_pos(f) if vis else Vector((0, 0, -500)); tube.keyframe_insert('location', frame=f)
    q = tube_quat(f)
    if prev is not None and prev.dot(q) < 0: q.negate()
    prev = q; tube.rotation_quaternion = q; tube.keyframe_insert('rotation_quaternion', frame=f)
    s = 1.0 if f < 612 else max(0.02, 1 - (f - 612) / 5.0)
    tube.scale = (s, s, s); tube.keyframe_insert('scale', frame=f)

# ======================================================================= caméra FPV (un seul plan, inclinaison dans les virages)
cd = bpy.data.cameras.new('CAM_FPV'); cd.lens = 24; cd.sensor_width = 36; cd.sensor_fit = 'AUTO'; cd.clip_end = 20000; cd.clip_start = 0.5
cd.dof.use_dof = True; cd.dof.aperture_fstop = 4.0
cam = link(bpy.data.objects.new('CAM_FPV', cd), C_CAM); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
foc = link(bpy.data.objects.new('CAM_focus', None), C_CAM); cd.dof.focus_object = foc
def yaw(f):
    d = cam_target(f) - cam_pos(f); return math.atan2(d.y, d.x)
rolls = {}
for f in range(1, FR + 1):
    dy = yaw(min(f + 3, FR)) - yaw(max(f - 3, 1)); dy = (dy + math.pi) % (2 * math.pi) - math.pi
    rolls[f] = max(-0.42, min(0.42, dy * 1.6))
prev = None
for f in range(1, FR + 1):
    r = sum(rolls[min(max(k, 1), FR)] for k in range(f - 6, f + 7)) / 13 * (1 - sstep(590, 606, f))
    p = cam_pos(f); tg = cam_target(f)
    q = (tg - p).to_track_quat('-Z', 'Y') @ Quaternion(Vector((0, 0, 1)), r)
    if prev is not None and prev.dot(q) < 0: q.negate()
    prev = q
    cam.location = p; cam.keyframe_insert('location', frame=f); cam.rotation_quaternion = q; cam.keyframe_insert('rotation_quaternion', frame=f)
    foc.location = tube_pos(f) if 140 <= f <= 612 else (tg if f < 140 else SCREEN_C); foc.keyframe_insert('location', frame=f)
# lumière produit qui suit la caméra (n'éclaire que le tube : liaison de lumière) -> étiquette toujours lisible
_pl = bpy.data.collections.new('LL_product')
for o in C_PROD.all_objects: _pl.objects.link(o)
for nm, loc, en, col, sz in (('KEY_product', (-5.0, 4.0, 1.0), float(os.environ.get('DUBAI_KEY', 4800)), (1.0, 0.9, 0.8), 7.0),
                             ('FILL_product', (6.0, -2.0, 0.0), 900, (1.0, 0.85, 0.7), 5.0)):
    ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = en; ld.color = col; ld.size = sz
    lo = link(bpy.data.objects.new(nm, ld), C_LIGHT); lo.parent = cam; lo.location = loc
    lo.rotation_euler = (Vector((0, 0, -15)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    lo.light_linking.receiver_collection = _pl
for ob in (cam, foc, tube):
    act = ob.animation_data.action
    fcs = getattr(act, 'fcurves', None)
    if fcs is None: fcs = [fc for l in act.layers for s_ in l.strips for cb in s_.channelbags for fc in cb.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ======================================================================= compositing : voile de chaleur (brume), halo du soleil
vl = sc.view_layers[0]; vl.use_pass_mist = True
try:
    ng = bpy.data.node_groups.new('COMP_dubai', 'CompositorNodeTree'); sc.compositing_node_group = ng
    N = ng.nodes; Lk = ng.links
    rl = N.new('CompositorNodeRLayers')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    go = N.new('NodeGroupOutput')
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Max'].default_value = float(os.environ.get('DUBAI_HAZE', 0.5))
    Lk.new(rl.outputs['Mist'], mr.inputs[0])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MIX'
    Lk.new(mr.outputs[0], mix.inputs['Factor']); Lk.new(rl.outputs['Image'], mix.inputs[6]); mix.inputs[7].default_value = (0.95, 0.74, 0.5, 1)
    gl = N.new('CompositorNodeGlare');
    try:
        gl.inputs['Type'].default_value = 'Bloom'
    except Exception:
        pass
    Lk.new(mix.outputs[2], gl.inputs['Image']); Lk.new(gl.outputs['Image'], go.inputs[0])
    print('COMPOSITOR OK')
except Exception as e:
    print('COMPOSITOR FAIL', e)
print('TOWERS', N_TOWERS[0])
