"""MIRROR 72H — Dubaï sur les vraies photos du Burj Khalifa (photos de la cliente en fond, tube 3D par-dessus).
SHOT=A : photo du soir (palmiers, fontaine), chaleur qui ondule, poussée vers la tour ; le tube arrive au premier plan,
         flotte face caméra puis décolle vers le Burj.
SHOT=B : photo de nuit en contre-plongée ; la caméra remonte le long de la tour, le tube monte en virevoltant,
         l'écran LED de la façade s'allume (la mannequin), puis le tube plonge dans l'écran et la caméra entre dedans.
Rendu : SHOT=A python render.py photo.py <dossier> [images|all] [pct]"""
import bpy, math, os, sys
from mathutils import Vector, Quaternion, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import reset, pmat
from tube import build_tube

SHOT = os.environ.get('SHOT', 'A')
IMG = os.path.join(HERE, '..', '..', 'hyperframes-dubai-mirror72h', 'assets', 'img')
FOOT = os.path.join(HERE, '..', 'footage')
FR = 180 if SHOT == 'A' else 264
sc = reset(FR, fps=24, res=(1080, 1920))
c = sc.cycles; c.samples = int(os.environ.get('SPP', 32)); c.adaptive_threshold = 0.02
c.max_bounces = 8; c.glossy_bounces = 4
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.view_settings.view_transform = 'Standard'          # la photo doit ressortir telle quelle
def coll(n):
    cl = bpy.data.collections.new(n); sc.collection.children.link(cl); return cl
C_ENV, C_CHAR, C_PROD, C_CAM, C_LIGHT = [coll(n) for n in ('01_DUBAI_PHOTO', '03_CHARACTER_SCREEN', '04_MIRROR_72H_PRODUCT', '05_CAMERA_SYSTEM', '06_LIGHTING')]
def link(o, cl): cl.objects.link(o); return o

def spline(keys):
    ks = sorted(keys.items()); T = [k for k, _ in ks]; P = [Vector(p) for _, p in ks]
    def tan(i):
        if i == 0: return (P[1] - P[0]) / (T[1] - T[0])
        if i == len(P) - 1: return (P[-1] - P[-2]) / (T[-1] - T[-2])
        return (P[i + 1] - P[i - 1]) / (T[i + 1] - T[i - 1])
    M = [tan(i) for i in range(len(P))]
    def f(t):
        if t <= T[0]: return P[0].copy()
        if t >= T[-1]: return P[-1].copy()
        i = max(j for j in range(len(T) - 1) if T[j] <= t); h = T[i + 1] - T[i]; s = (t - T[i]) / h
        return P[i] * (2*s**3 - 3*s**2 + 1) + M[i] * h * (s**3 - 2*s**2 + s) + P[i + 1] * (-2*s**3 + 3*s**2) + M[i + 1] * h * (s**3 - s**2)
    return f
def sstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)
def piece(f, pts):
    ks = sorted(pts.items())
    if f <= ks[0][0]: return ks[0][1]
    for (a, va), (b, vb) in zip(ks[:-1], ks[1:]):
        if f <= b: return va + (vb - va) * sstep(a, b, f)
    return ks[-1][1]

# ------------------------------------------------------------------ la photo, plan émissif (avec ondulation de chaleur)
if SHOT == 'A':
    PW, PH = 9.0, 16.0; img_path = os.path.join(IMG, 'burj_soir.jpg'); crop = (60 / 1200, 960 / 1200)   # recadrage 9:16
else:
    PW, PH = 10.8, 19.2; img_path = os.path.join(IMG, 'burj_nuit.jpg'); crop = (0.0, 1.0)
bpy.ops.mesh.primitive_plane_add(size=1); bp = bpy.context.active_object; bp.name = 'PHOTO_backplate'
for cl in bp.users_collection: cl.objects.unlink(bp)
C_ENV.objects.link(bp); bp.scale = (PW, PH, 1); bp.rotation_euler = (math.pi / 2, 0, 0)
m = bpy.data.materials.new('MAT_photo'); m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links; N.clear()
tx = N.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(img_path); tx.extension = 'EXTEND'; tx.interpolation = 'Cubic'
uv = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs['UV'], sep.inputs[0])
# u recadré + ondulation de chaleur (bruit 4D animé, plus fort en bas de l'image)
nz = N.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 26.0; nz.inputs['Detail'].default_value = 1.0
mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 0.35, 1.0); L.new(uv.outputs['UV'], mp.inputs['Vector']); L.new(mp.outputs[0], nz.inputs['Vector'])
w = nz.inputs['W']
for f, v in ((1, 0.0), (FR, FR / 24 * 1.6)):
    w.default_value = v; w.keyframe_insert('default_value', frame=f)
heat_amp = 0.0042 if SHOT == 'A' else 0.0012
amp = N.new('ShaderNodeMath'); amp.operation = 'SUBTRACT'; L.new(nz.outputs['Fac'], amp.inputs[0]); amp.inputs[1].default_value = 0.5
low = N.new('ShaderNodeMapRange'); L.new(sep.outputs[1], low.inputs[0]); low.inputs['From Min'].default_value = 0.75; low.inputs['From Max'].default_value = 0.0
low.inputs['To Min'].default_value = 0.25; low.inputs['To Max'].default_value = 1.0
a2 = N.new('ShaderNodeMath'); a2.operation = 'MULTIPLY'; L.new(amp.outputs[0], a2.inputs[0]); L.new(low.outputs[0], a2.inputs[1])
a3 = N.new('ShaderNodeMath'); a3.operation = 'MULTIPLY'; L.new(a2.outputs[0], a3.inputs[0]); a3.inputs[1].default_value = heat_amp
ux = N.new('ShaderNodeMapRange'); L.new(sep.outputs[0], ux.inputs[0]); ux.inputs['To Min'].default_value = crop[0]; ux.inputs['To Max'].default_value = crop[1]
ua = N.new('ShaderNodeMath'); ua.operation = 'ADD'; L.new(ux.outputs[0], ua.inputs[0]); L.new(a3.outputs[0], ua.inputs[1])
va = N.new('ShaderNodeMath'); va.operation = 'ADD'; L.new(sep.outputs[1], va.inputs[0]); L.new(a3.outputs[0], va.inputs[1])
cmb = N.new('ShaderNodeCombineXYZ'); L.new(ua.outputs[0], cmb.inputs[0]); L.new(va.outputs[0], cmb.inputs[1]); L.new(cmb.outputs[0], tx.inputs['Vector'])
em = N.new('ShaderNodeEmission'); L.new(tx.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = 1.0
lp = N.new('ShaderNodeLightPath'); tr = N.new('ShaderNodeBsdfTransparent')
mx = N.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
# vu par les reflets du tube : la photo l'éclaire un peu (cohérence des couleurs)
emr = N.new('ShaderNodeEmission'); L.new(tx.outputs['Color'], emr.inputs['Color']); emr.inputs['Strength'].default_value = 0.6
L.new(emr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
o = N.new('ShaderNodeOutputMaterial'); L.new(mx.outputs[0], o.inputs[0])
bp.data.materials.append(m); bp.visible_shadow = False

# monde : la photo en environnement pour les reflets du tube
wd = sc.world; wt = wd.node_tree; wt.nodes.clear()
wimg = wt.nodes.new('ShaderNodeTexEnvironment'); wimg.image = tx.image
wbg = wt.nodes.new('ShaderNodeBackground'); wbg.inputs[1].default_value = 0.55 if SHOT == 'A' else 0.35
wo = wt.nodes.new('ShaderNodeOutputWorld'); wt.links.new(wimg.outputs[0], wbg.inputs[0]); wt.links.new(wbg.outputs[0], wo.inputs[0])

# ------------------------------------------------------------------ écran LED sur la façade (photo de nuit)
if SHOT == 'B':
    SC_C = Vector((1.1, -0.01, 1.69)); SW, SH = 1.70, 3.02
    bpy.ops.mesh.primitive_plane_add(size=1, location=SC_C); s = bpy.context.active_object; s.name = 'LED_FACADE'
    for cl in s.users_collection: cl.objects.unlink(s)
    C_CHAR.objects.link(s); s.scale = (SW, SH, 1); s.rotation_euler = (math.pi / 2, 0, 0)
    ms = bpy.data.materials.new('MAT_led'); ms.use_nodes = True; t = ms.node_tree; N = t.nodes; L = t.links; N.clear()
    im = bpy.data.images.load(os.path.join(FOOT, 'screen_0001.jpg')); im.source = 'SEQUENCE'
    ti = N.new('ShaderNodeTexImage'); ti.image = im; iu = ti.image_user; iu.frame_start = 92; iu.frame_duration = 173; iu.use_auto_refresh = True
    # pas de LED (grille fine) + bords adoucis pour se fondre dans la façade
    tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['UV'], ti.inputs['Vector'])
    mpg = N.new('ShaderNodeMapping'); mpg.inputs['Scale'].default_value = (120, 212, 1); L.new(tc.outputs['UV'], mpg.inputs['Vector'])
    br = N.new('ShaderNodeTexBrick'); br.offset = 0.0; br.inputs['Mortar Size'].default_value = 0.14
    for k in ('Color1', 'Color2'): br.inputs[k].default_value = (1, 1, 1, 1)
    br.inputs['Mortar'].default_value = (0.5, 0.5, 0.5, 1); br.inputs['Brick Width'].default_value = 1.0; br.inputs['Row Height'].default_value = 1.0
    L.new(mpg.outputs[0], br.inputs['Vector'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    L.new(ti.outputs['Color'], mul.inputs[6]); L.new(br.outputs['Color'], mul.inputs[7])
    e = N.new('ShaderNodeEmission'); L.new(mul.outputs[2], e.inputs['Color'])
    es = e.inputs['Strength']
    for f, v in ((1, 0.0), (90, 0.0), (92, 2.2), (94, 0.3), (97, 1.8), (100, 0.6), (106, 1.5), (FR, 1.5)):   # allumage qui clignote
        es.default_value = v; es.keyframe_insert('default_value', frame=f)
    gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'QUADRATIC_SPHERE'
    mpe = N.new('ShaderNodeMapping'); mpe.inputs['Location'].default_value = (0.5, 0.5, 0); mpe.inputs['Scale'].default_value = (1.85, 1.08, 1)
    sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; L.new(tc.outputs['UV'], sub.inputs[0]); sub.inputs[1].default_value = (0.5, 0.5, 0)
    sc2 = N.new('ShaderNodeVectorMath'); sc2.operation = 'MULTIPLY'; L.new(sub.outputs[0], sc2.inputs[0]); sc2.inputs[1].default_value = (2.0, 2.0, 1)
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'MAXIMUM'
    ab = N.new('ShaderNodeVectorMath'); ab.operation = 'ABSOLUTE'; L.new(sc2.outputs[0], ab.inputs[0])
    sx = N.new('ShaderNodeSeparateXYZ'); L.new(ab.outputs[0], sx.inputs[0])
    mxx = N.new('ShaderNodeMath'); mxx.operation = 'MAXIMUM'; L.new(sx.outputs[0], mxx.inputs[0]); L.new(sx.outputs[1], mxx.inputs[1])
    edge = N.new('ShaderNodeMapRange'); L.new(mxx.outputs[0], edge.inputs[0]); edge.inputs['From Min'].default_value = 0.9; edge.inputs['From Max'].default_value = 1.0
    edge.inputs['To Min'].default_value = 0.0; edge.inputs['To Max'].default_value = 1.0   # 0 au centre -> 1 au bord
    sy = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['UV'], sy.inputs[0])
    bot = N.new('ShaderNodeMapRange'); L.new(sy.outputs[1], bot.inputs[0]); bot.inputs['From Min'].default_value = 0.0; bot.inputs['From Max'].default_value = 0.2
    bot.inputs['To Min'].default_value = 1.0; bot.inputs['To Max'].default_value = 0.0      # le sol blanc du studio se fond dans la façade
    em2 = N.new('ShaderNodeMath'); em2.operation = 'MAXIMUM'; L.new(edge.outputs[0], em2.inputs[0]); L.new(bot.outputs[0], em2.inputs[1])
    trs = N.new('ShaderNodeBsdfTransparent'); mix = N.new('ShaderNodeMixShader')
    L.new(em2.outputs[0], mix.inputs[0]); L.new(e.outputs[0], mix.inputs[1]); L.new(trs.outputs[0], mix.inputs[2])
    ad = N.new('ShaderNodeAddShader')   # léger voile : la façade se devine à travers
    tr2 = N.new('ShaderNodeBsdfTransparent'); mx2 = N.new('ShaderNodeMixShader')
    for f, v in ((1, 1.0), (90, 1.0), (92, 0.1), (94, 0.7), (97, 0.15), (100, 0.5), (106, 0.1)):   # éteint = invisible
        mx2.inputs[0].default_value = v; mx2.inputs[0].keyframe_insert('default_value', frame=f)
    L.new(mix.outputs[0], mx2.inputs[1]); L.new(tr2.outputs[0], mx2.inputs[2])
    oo = N.new('ShaderNodeOutputMaterial'); L.new(mx2.outputs[0], oo.inputs[0]); s.data.materials.append(ms)
    s.visible_shadow = False
    # halo de l'écran sur le tube (lumière)
    ld = bpy.data.lights.new('SCREEN_glow', 'AREA'); ld.size = 1.7; ld.size_y = 3.0; ld.shape = 'RECTANGLE'; ld.color = (1.0, 0.75, 0.55)
    lo = link(bpy.data.objects.new('SCREEN_glow', ld), C_LIGHT); lo.location = SC_C + Vector((0, -0.2, 0)); lo.rotation_euler = (math.pi / 2, 0, 0); lo.visible_camera = False; lo.visible_glossy = False
    for f, v in ((1, 0.0), (91, 0.0), (106, 260.0)):
        ld.energy = v; ld.keyframe_insert('energy', frame=f)

# ------------------------------------------------------------------ caméra (le cadre glisse sur la photo)
cd = bpy.data.cameras.new('CAM'); cd.lens = 50; cd.sensor_width = 36; cd.sensor_fit = 'AUTO'; cd.clip_end = 500
cam = link(bpy.data.objects.new('CAM', cd), C_CAM); sc.camera = cam; cam.rotation_euler = (math.pi / 2, 0, 0)
cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
foc = link(bpy.data.objects.new('CAM_focus', None), C_CAM); cd.dof.focus_object = foc
if SHOT == 'A':
    ZOOM = {1: 1.0, 70: 1.06, 180: 1.32}; CEN = {1: (0, 0), 70: (-0.15, 0.3), 180: (-0.98, 1.75)}
else:
    ZOOM = {1: 1.75, 95: 1.0, 150: 1.08, 205: 1.2, 226: 1.35, 264: 6.6}
    CEN = {1: (0.9, -3.9), 95: (0.15, 0.0), 150: (0.7, 0.8), 205: (0.95, 1.4), 226: (1.05, 1.6), 264: (1.1, 1.69)}
def cam_at(f):
    z = piece(f, ZOOM); cx = piece(f, {k: v[0] for k, v in CEN.items()}); cz = piece(f, {k: v[1] for k, v in CEN.items()})
    if SHOT == 'B' and f > 226:   # plongée exponentielle dans l'écran
        a = sstep(226, 264, f); z = 1.35 * (6.6 / 1.35) ** (a ** 1.6)
    z = max(z, 1.0)
    mx_, mz_ = (PW / 2) * (1 - 1 / z), (PH / 2) * (1 - 1 / z)      # jamais au-delà du bord de la photo
    cx = min(max(cx, -mx_), mx_); cz = min(max(cz, -mz_), mz_)
    D = (PH / z) * cd.lens / 36.0
    return Vector((cx, -D, cz))
for f in range(1, FR + 1):
    cam.location = cam_at(f); cam.keyframe_insert('location', frame=f)

# ------------------------------------------------------------------ le tube
tube, TL = build_tube(sc, scale=1.0, coll=C_PROD)
if SHOT == 'A':
    TP = spline({56: (3.6, -16.5, -5.2), 72: (1.1, -14.6, -1.4), 84: (0.55, -14.2, -0.7), 100: (0.45, -14.0, -0.55), 112: (0.4, -13.7, -0.4),
                 128: (0.1, -11.5, 0.3), 150: (-0.55, -6.5, 1.5), 178: (-0.98, -0.8, 2.15), 180: (-1.0, -0.4, 2.2)})
    VIS = (56, 180)
else:
    TP = spline({1: (2.0, -9.5, -9.6), 30: (0.1, -8.5, -5.5), 62: (2.3, -7.5, -1.9), 92: (2.75, -6.6, 1.2), 112: (2.6, -6.2, 2.5),
                 150: (2.5, -5.8, 2.25), 190: (2.35, -5.5, 2.05), 212: (2.0, -4.2, 1.9), 232: (1.3, -1.4, 1.74), 242: (1.1, -0.2, 1.7)})
    VIS = (1, 241)
UP = Vector((0, 0, 1))
tube.rotation_mode = 'QUATERNION'; prev = None
for f in range(1, FR + 1):
    p = TP(f); v = TP(f + 2) - TP(f - 2); fw = (v + Vector((0, 0.15, 0))).normalized()
    zax = (UP + Vector((fw.x, 0, 0)) * 0.6).normalized()
    tocam = cam_at(f) - p; tocam -= zax * tocam.dot(zax); y = (-tocam).normalized(); x = y.cross(zax).normalized(); y = zax.cross(x)
    q = Matrix((x, y, zax)).transposed().to_quaternion()
    if SHOT == 'A':
        spin = -4 * math.pi * (1 - sstep(56, 84, f)) + 0.28 * math.sin(f / 15) + 2 * math.pi * sstep(118, 160, f)
    else:
        spin = 3 * math.pi * (1 - sstep(1, 92, f)) + 0.3 * math.sin(f / 16) + 0.6 * math.sin(math.pi * sstep(190, 230, f))
    q = q @ Quaternion(UP, spin)
    if prev is not None and prev.dot(q) < 0: q.negate()
    prev = q
    vis = VIS[0] <= f <= VIS[1]
    tube.location = p if vis else Vector((0, 50, 0)); tube.keyframe_insert('location', frame=f)
    tube.rotation_quaternion = q; tube.keyframe_insert('rotation_quaternion', frame=f)
    s = 1.0 if SHOT == 'A' or f < 234 else max(0.02, 1 - (f - 234) / 7.0)
    tube.scale = (s, s, s); tube.keyframe_insert('scale', frame=f)
    foc.location = p if vis else cam_at(f) + Vector((0, 20, 0)); foc.keyframe_insert('location', frame=f)
for ob in (cam, tube, foc):
    act = ob.animation_data.action; fcs = getattr(act, 'fcurves', None)
    if fcs is None: fcs = [fc for l in act.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ------------------------------------------------------------------ éclairage du tube, calé sur la photo
_pl = bpy.data.collections.new('LL_product')
for ob in C_PROD.all_objects: _pl.objects.link(ob)
def area(name, loc, target, energy, color, size, size_y=None):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.color = color; ld.size = size
    if size_y: ld.shape = 'RECTANGLE'; ld.size_y = size_y
    lo = link(bpy.data.objects.new(name, ld), C_LIGHT); lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    lo.light_linking.receiver_collection = _pl; lo.visible_camera = False
    return lo
if SHOT == 'A':     # crépuscule : guirlandes dorées à droite, ciel bleu-gris en haut à gauche
    area('KEY_gold', (6, -16, -1), (0.5, -13, 0), 520, (1.0, 0.72, 0.4), 4)
    area('FILL_sky', (-6, -15, 6), (0.5, -13, 0), 220, (0.7, 0.8, 1.0), 6)
    area('RIM', (2, -8, 4), (0.5, -13, 0), 260, (1.0, 0.85, 0.65), 2, 5)
    area('FRONT', (0, -24, 0), (0, -12, 0), 900, (1.0, 0.92, 0.82), 6)
else:               # nuit : la tour éclairée en or par le bas, ciel bleu nuit
    area('KEY_uplight', (5, -9, -6), (2, -6, 0), 900, (1.0, 0.75, 0.42), 4)
    area('FILL_night', (-6, -12, 6), (2, -6, 0), 260, (0.6, 0.7, 0.95), 6)
    area('FRONT', (1, -24, 1), (2, -6, 1), 1400, (1.0, 0.9, 0.8), 6)
    area('RIM', (3, -2, 4), (2, -6, 1), 300, (1.0, 0.8, 0.6), 2, 5)

# halo léger (bloom) sur les brillances
try:
    ng = bpy.data.node_groups.new('COMP', 'CompositorNodeTree'); sc.compositing_node_group = ng
    rl = ng.nodes.new('CompositorNodeRLayers'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    go = ng.nodes.new('NodeGroupOutput'); gl = ng.nodes.new('CompositorNodeGlare')
    try: gl.inputs['Type'].default_value = 'Bloom'
    except Exception: pass
    try: gl.inputs['Strength'].default_value = 0.35
    except Exception: pass
    ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs['Image'], go.inputs[0])
except Exception as e:
    print('COMP FAIL', e)
