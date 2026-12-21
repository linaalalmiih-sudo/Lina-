"""ICON LUXURY — la flotte. Vertical 9:16, 24 i/s, 360 images (15 s).
Showroom chocolat et or : cinq véhicules imaginaires (aucune marque, aucun logo de constructeur) tournent
chacun sur un plateau lumineux. La caméra glisse de l'un à l'autre (arrêt ~2 s sur chacun pour la carte prix
ajoutée dans HyperFrames), puis s'élève pour montrer toute la flotte.
Rendu : python render.py flotte.py <dossier> [images] [pct]"""
import bpy, bmesh, math, os, sys
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import reset, pmat, light, ease_keys, card

FR = 360
sc = reset(FR, fps=24, res=(720, 1280))
c = sc.cycles
c.samples = 12; c.adaptive_threshold = 0.05
c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 2; c.transparent_max_bounces = 4
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.4
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.006, 0.003, 0.002, 1)

# ------------------------------------------------------------------ outils
def obj(name, me, mat=None, loc=(0, 0, 0), smooth=True):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = loc
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o

def mesh_from(fn, name):
    bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me

def box(name, sx, sy, sz, mat, loc=(0, 0, 0), bev=0.0):
    def fn(bm):
        bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    o = obj(name, mesh_from(fn, name), mat, loc, smooth=False)
    if bev:
        m = o.modifiers.new('bev', 'BEVEL'); m.width = bev; m.segments = 3; m.limit_method = 'NONE'
    return o

def lathe_x(name, prof, mat, seg=48):
    def fn(bm):
        rings = []
        for r, x in prof:
            if r < 1e-6: rings.append([bm.verts.new((x, 0, 0))])
            else: rings.append([bm.verts.new((x, r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg))) for k in range(seg)])
        for a, b in zip(rings[:-1], rings[1:]):
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1:
                for k in range(seg): bm.faces.new((a[0], b[k], b[(k + 1) % seg]))
            elif len(b) == 1:
                for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[0]))
            else:
                for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return obj(name, mesh_from(fn, name), mat)

def cyl(name, r, h, mat, loc, seg=96):
    def fn(bm):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    return obj(name, mesh_from(fn, name), mat, loc, smooth=True)

def key(o, f, loc=None, rot=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)

def interp(pts, y):
    if y <= pts[0][0]: return pts[0][1]
    for (y0, v0), (y1, v1) in zip(pts[:-1], pts[1:]):
        if y <= y1:
            t = (y - y0) / (y1 - y0); t = t * t * (3 - 2 * t); return v0 + (v1 - v0) * t
    return pts[-1][1]

def emis_key(m, frames_vals):
    s = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f, v in frames_vals: s.default_value = v; s.keyframe_insert('default_value', frame=f)

# ------------------------------------------------------------------ matières communes
M_glass = pmat('MAT_glass', base=(0.01, 0.009, 0.008), rough=0.04, coat=1.0)
M_matte = pmat('MAT_matte', base=(0.002, 0.002, 0.002), rough=0.9)
M_tire = pmat('MAT_tire', base=(0.007, 0.007, 0.007), rough=0.7)
M_rim = pmat('MAT_rim', base=(0.55, 0.53, 0.5), metal=1.0, rough=0.2)
M_dark_rim = pmat('MAT_rim_dark', base=(0.04, 0.04, 0.045), metal=1.0, rough=0.25)
M_gold = pmat('MAT_gold', base=(0.95, 0.72, 0.38), metal=1.0, rough=0.25)
M_drl = pmat('MAT_drl', base=(1, 1, 1), emit=(1.0, 0.94, 0.85), estr=0.0)
M_tail = pmat('MAT_tail', base=(0.3, 0.0, 0.0), emit=(1.0, 0.05, 0.02), estr=0.0)
M_floor = pmat('MAT_floor', base=(0.028, 0.017, 0.012), rough=0.12, coat=0.4)
M_wall = pmat('MAT_wall', base=(0.045, 0.022, 0.013), rough=0.75)
M_plinth = pmat('MAT_plinth', base=(0.02, 0.012, 0.009), rough=0.2, coat=0.8)
M_ring = pmat('MAT_ring', base=(1, 0.8, 0.5), emit=(1.0, 0.72, 0.38), estr=0.0)
emis_key(M_drl, [(1, 0), (10, 0), (16, 30)])
emis_key(M_tail, [(1, 0), (10, 0), (16, 12)])

def paint(name, base, metal, rough, flake=True):
    m = pmat(name, base=base, metal=metal, rough=rough, coat=1.0)
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Coat Roughness'].default_value = 0.02
    if flake:
        n, l = m.node_tree.nodes, m.node_tree.links
        v = n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 900
        bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.06
        l.new(v.outputs['Distance'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

# ------------------------------------------------------------------ véhicules (loft de sections super-ellipse)
VEH = [
    dict(name='SUV', paint=paint('MAT_p_suv', (0.012, 0.012, 0.013), 0.6, 0.22), L=2.45, nx=(7.0, 9.0),
         H=[(-2.45, 0.72), (-2.42, 1.5), (-2.3, 1.84), (-1.5, 1.9), (0.55, 1.88), (1.25, 1.22), (2.1, 1.14), (2.38, 1.0), (2.45, 0.74)],
         W=[(-2.45, 0.86), (-2.35, 0.99), (2.3, 1.0), (2.45, 0.88)], B=[(-2.45, 0.5), (2.45, 0.5)],
         K=[(-2.45, 0.06), (2.45, 0.08)], belt=1.2, win=(1.3, -2.25, 1.05), R=0.42, wy=(1.6, -1.55), wx=0.93,
         drl=1.0, tail=1.35, rim=M_dark_rim),
    dict(name='SUPER', paint=paint('MAT_p_super', (0.95, 0.6, 0.02), 0.35, 0.25), L=2.3, nx=(3.6, 6.0),
         H=[(-2.3, 0.6), (-2.12, 0.84), (-1.6, 0.9), (-0.9, 1.0), (-0.3, 1.13), (0.3, 1.1), (0.9, 0.8), (1.6, 0.64), (2.2, 0.5), (2.3, 0.38)],
         W=[(-2.3, 0.62), (-2.15, 0.98), (-1.3, 1.04), (0.0, 0.96), (1.5, 1.0), (2.15, 0.88), (2.3, 0.5)], B=[(-2.3, 0.36), (2.3, 0.28)],
         K=[(-2.3, 0.1), (-1.4, 0.12), (-0.9, 0.5), (0.75, 0.5), (1.15, 0.1), (2.3, 0.1)], belt=0.8, win=(0.92, -0.9, 0.78), R=0.35,
         wy=(1.38, -1.35), wx=0.9, drl=0.55, tail=0.78, rim=M_dark_rim),
    dict(name='BERLINE', paint=paint('MAT_p_berline', (0.82, 0.81, 0.79), 0.15, 0.2), L=2.45, nx=(4.5, 7.0),
         H=[(-2.45, 0.72), (-2.3, 0.97), (-1.8, 1.02), (-1.25, 1.06), (-0.6, 1.44), (0.35, 1.46), (1.1, 1.02), (1.6, 0.96), (2.3, 0.82), (2.45, 0.6)],
         W=[(-2.45, 0.7), (-2.3, 0.92), (-1.4, 0.96), (1.4, 0.96), (2.3, 0.88), (2.45, 0.62)], B=[(-2.45, 0.42), (2.45, 0.36)],
         K=[(-2.45, 0.1), (-1.35, 0.1), (-0.9, 0.3), (0.65, 0.3), (1.1, 0.1), (2.45, 0.1)], belt=1.0, win=(1.07, -1.2, 1.05), R=0.37,
         wy=(1.5, -1.5), wx=0.89, drl=0.72, tail=0.92, rim=M_rim),
    dict(name='GT', paint=paint('MAT_p_gt', (0.62, 0.46, 0.28), 0.85, 0.3), L=2.36, nx=(4.0, 6.0),
         H=[(-2.36, 0.64), (-2.25, 0.84), (-2.0, 0.93), (-1.4, 0.98), (-0.95, 1.05), (-0.35, 1.2), (0.25, 1.19), (0.9, 0.88), (1.4, 0.76), (2.0, 0.66), (2.28, 0.56), (2.36, 0.46)],
         W=[(-2.36, 0.6), (-2.25, 0.86), (-2.0, 0.97), (-1.4, 1.0), (-0.2, 0.95), (1.4, 0.99), (2.05, 0.9), (2.28, 0.74), (2.36, 0.5)],
         B=[(-2.36, 0.42), (-2.2, 0.32), (2.15, 0.3), (2.36, 0.36)],
         K=[(-2.36, 0.08), (-1.6, 0.1), (-1.05, 0.44), (0.85, 0.44), (1.25, 0.1), (2.36, 0.08)], belt=0.82, win=(0.9, -1.25, 0.88), R=0.36,
         wy=(1.42, -1.4), wx=0.9, drl=0.6, tail=0.8, rim=M_rim),
    dict(name='VAN', paint=paint('MAT_p_van', (0.06, 0.06, 0.065), 0.7, 0.25), L=2.65, nx=(8.0, 9.0),
         H=[(-2.65, 0.62), (-2.62, 1.9), (-2.45, 2.04), (1.1, 2.02), (1.95, 1.42), (2.45, 1.16), (2.65, 0.72)],
         W=[(-2.65, 0.9), (-2.55, 1.0), (2.45, 1.0), (2.65, 0.9)], B=[(-2.65, 0.42), (2.65, 0.42)],
         K=[(-2.65, 0.05), (2.65, 0.06)], belt=1.2, win=(1.32, -2.35, 1.9), R=0.38, wy=(1.8, -1.7), wx=0.93,
         drl=0.95, tail=1.5, rim=M_rim),
]

NS, NR = 90, 64
def build_vehicle(v, loc, yaw0):
    L, H, W, B, K, belt = v['L'], v['H'], v['W'], v['B'], v['K'], v['belt']
    nxu, nxd = v['nx']
    def section_pt(y, th):
        Wd, Ht, zb = interp(W, y), interp(H, y), interp(B, y)
        zc, hh = (Ht + zb) / 2, (Ht - zb) / 2
        cth, sth = math.cos(th), math.sin(th)
        nx = nxu if sth > 0 else nxd
        x = Wd * math.copysign(abs(cth) ** (2 / nx), cth)
        z = zc + hh * math.copysign(abs(sth) ** (2 / nx), sth)
        if z > belt:
            k = interp(K, y); t = (z - belt) / max(1e-3, Ht - belt); x *= 1 - k * t ** 1.4
        return (x, y, z)
    def fbody(bm):
        ys = [-L + 2 * L * i / (NS - 1) for i in range(NS)]
        rings = [[bm.verts.new(section_pt(y, 2 * math.pi * k / NR)) for k in range(NR)] for y in ys]
        for a, b in zip(rings[:-1], rings[1:]):
            for k in range(NR): bm.faces.new((a[k], a[(k + 1) % NR], b[(k + 1) % NR], b[k]))
        for ring, yy in ((rings[0], ys[0]), (rings[-1], ys[-1])):
            cen = bm.verts.new((0, yy, sum(p.co.z for p in ring) / NR))
            for k in range(NR): bm.faces.new((ring[k], ring[(k + 1) % NR], cen))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    n = v['name']
    root = bpy.data.objects.new('VEH_' + n, None); sc.collection.objects.link(root)
    root.location = loc; root.rotation_euler = (0, 0, yaw0)
    body = obj('BODY_' + n, mesh_from(fbody, 'body_' + n), v['paint']); body.parent = root
    body.data.materials.append(M_glass); body.data.materials.append(M_matte)
    wz, wy0, wy1 = v['win']
    for p in body.data.polygons:
        cy, cz = p.center.y, p.center.z
        if cz > wz and wy0 < cy < wy1 and abs(p.center.x) < 0.97: p.material_index = 1
        elif cz < interp(B, cy) + 0.06: p.material_index = 2
    sub = body.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
    R, wx = v['R'], v['wx']
    for k, (x, y) in enumerate([(wx, v['wy'][0]), (-wx, v['wy'][0]), (wx, v['wy'][1]), (-wx, v['wy'][1])]):
        sgn = 1 if x > 0 else -1
        arch = lathe_x('ARCH_%s%d' % (n, k), [(0, 0), (R + 0.08, 0), (R + 0.08, 0.24), (0, 0.24)], M_matte, 40)
        arch.location = (wx - 0.18 if sgn > 0 else -wx - 0.06, y, R); arch.parent = root
        wh = bpy.data.objects.new('WH_%s%d' % (n, k), None); sc.collection.objects.link(wh); wh.parent = root; wh.location = (x, y, R)
        t = lathe_x('TIRE_%s%d' % (n, k), [(R * 0.66, -0.125), (R * 0.92, -0.13), (R * 0.98, -0.11), (R, -0.06), (R, 0.06), (R * 0.98, 0.11), (R * 0.92, 0.13), (R * 0.66, 0.125)], M_tire, 48)
        t.parent = wh
        rr = R * 0.7
        rim = lathe_x('RIM_%s%d' % (n, k), [(0.0, 0.1 * sgn), (0.06, 0.1 * sgn), (0.07, 0.115 * sgn), (rr, 0.1 * sgn), (rr + 0.005, 0.07 * sgn), (rr, -0.1 * sgn), (0, -0.1 * sgn)], v['rim'], 48)
        rim.parent = wh
        for s in range(6):
            a = 2 * math.pi * s / 6
            sp_ = box('SPK_%s%d_%d' % (n, k, s), 0.035, 0.035, rr * 0.8, v['rim'] if v['rim'] is not M_rim else M_rim, bev=0.006)
            sp_.parent = wh; sp_.location = (0.11 * sgn, rr * 0.42 * math.sin(a), rr * 0.42 * math.cos(a)); sp_.rotation_euler = (-a, 0, 0)
        cal = box('CAL_%s%d' % (n, k), 0.05, 0.16, 0.1, M_gold, bev=0.01); cal.parent = root; cal.location = ((wx - 0.1) * sgn, y - 0.12, R + R * 0.45)
    # phares et feux posés sur la carrosserie par lancer de rayons (dans le repère local, avant que la voiture tourne)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    Wf = interp(W, L * 0.9)
    def surface_curve(name, pts_from, direction, mat, depth):
        pts = []
        mw = body.matrix_world; mwi = mw.inverted()
        for o in pts_from:
            hit, lc, nor, idx = body.ray_cast(Vector(o), Vector(direction), depsgraph=dg)
            if hit: pts.append(lc + nor * 0.006)
        if len(pts) < 2: return None
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = depth; cu.bevel_resolution = 3
        s_ = cu.splines.new('POLY'); s_.points.add(len(pts) - 1)
        for i, p in enumerate(pts): s_.points[i].co = (p.x, p.y, p.z, 1)
        o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); o.parent = body; cu.materials.append(mat); return o
    dz = v['drl']
    for sgn in (1, -1):
        surface_curve('DRL_%s%d' % (n, sgn), [(sgn * Wf * (0.32 + 0.5 * t), 6.0, dz + 0.04 * t - 0.05 * t * t) for t in [i / 20 for i in range(21)]], (0, -1, 0), M_drl, 0.011)
    surface_curve('TAIL_' + n, [(-0.88 + 1.76 * i / 50, -6.0, v['tail']) for i in range(51)], (0, 1, 0), M_tail, 0.013)
    surface_curve('GL_R' + n, [(6.0, -L * 0.8 + 1.6 * L * i / 50, interp(B, 0) + 0.18) for i in range(51)], (-1, 0, 0), M_gold, 0.005)
    surface_curve('GL_L' + n, [(-6.0, -L * 0.8 + 1.6 * L * i / 50, interp(B, 0) + 0.18) for i in range(51)], (1, 0, 0), M_gold, 0.005)
    return root

# ------------------------------------------------------------------ showroom : une rangée de plateaux tournants
SP = 7.0
XS = [i * SP for i in range(5)]
box('FLOOR', 80, 40, 0.1, M_floor, loc=(14, 0, -0.05))
box('BACKWALL', 80, 0.2, 9, M_wall, loc=(14, -7.5, 4.5))
box('CEIL', 80, 40, 0.1, M_wall, loc=(14, 0, 6.0))
# lames verticales dorées sur le mur du fond, allumées de gauche à droite
for i in range(26):
    x = -8 + i * 1.8
    m = pmat('MAT_slat%d' % i, base=(1, 0.85, 0.6), emit=(1.0, 0.7, 0.36), estr=0.0)
    box('SLAT%d' % i, 0.06, 0.06, 5.0, m, loc=(x, -7.35, 2.9))
    f0 = 4 + int(i * 1.2)
    emis_key(m, [(1, 0), (f0, 0), (f0 + 2, 14), (f0 + 4, 5)])
vehicles = []
for i, (v, x) in enumerate(zip(VEH, XS)):
    pl = cyl('PLINTH%d' % i, 3.0, 0.16, M_plinth, (x, 0, 0.08))
    ring = cyl('RING%d' % i, 3.03, 0.03, M_ring, (x, 0, 0.13))
    rv = build_vehicle(v, (x, 0, 0.16), 0)
    # le plateau tourne en continu (un peu moins d'un demi-tour sur le film)
    # orienté trois quarts avant au milieu de son arrêt caméra, rotation lente et constante
    fmid = 26 + i * 62 + 23; rate = math.radians(22) / 24
    key(rv, 1, rot=(0, 0, math.radians(-28) + rate * (1 - fmid))); key(rv, FR, rot=(0, 0, math.radians(-28) + rate * (FR - fmid)))
    for fc_owner in (rv,):
        ad = fc_owner.animation_data.action
        fcs = getattr(ad, 'fcurves', None) or [fc for l in ad.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
        for fc in fcs:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    emis_key(M_ring, [(1, 0), (6, 0), (14, 9)])
    # une douche de lumière au-dessus de chaque plateau
    k_ = light('AREA', 'KEY%d' % i, (x, 0.6, 5.4), 0, target=(x, 0, 0), size=3.2, color=(1.0, 0.87, 0.72), size_y=5.5)
    k_.visible_glossy = False
    f0 = 4 + i * 3
    for f, e in ((1, 0), (f0, 0), (f0 + 8, 520)): k_.data.energy = e; k_.data.keyframe_insert('energy', frame=f)
    for sgn in (1, -1):
        cd_ = card('STRIP%d_%d' % (i, sgn), (0.35, 6.0), (x + sgn * 1.1, 0, 4.6), (x + sgn * 1.1, 0, 0), color=(1.0, 0.92, 0.8), strength=0.0, glossy=True)
        s_ = cd_.data.materials[0].node_tree.nodes['Emission'].inputs[1]
        for f, e in ((1, 0), (f0 + 2, 0), (f0 + 10, 5.0)): s_.default_value = e; s_.keyframe_insert('default_value', frame=f)
    vehicles.append(rv)
fill = light('AREA', 'FILL', (14, 12, 3.0), 0, target=(14, 0, 0.8), size=30, color=(1.0, 0.8, 0.62), size_y=4)
fill.visible_glossy = True
for f, e in ((1, 0), (8, 0), (24, 900)): fill.data.energy = e; fill.data.keyframe_insert('energy', frame=f)

# ------------------------------------------------------------------ caméra
cd = bpy.data.cameras.new('CAM'); cd.lens = 32; cd.dof.use_dof = True; cd.dof.aperture_fstop = 4.0
cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('CAM_target', None); sc.collection.objects.link(tgt); cd.dof.focus_object = tgt
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
def ck(f, cl, tl):
    cam.location = cl; cam.keyframe_insert('location', frame=f); tgt.location = tl; tgt.keyframe_insert('location', frame=f)
keys = []
ck(1, (-3.2, 3.2, 0.45), (-0.3, 0.6, 0.6)); keys.append(1)               # au ras du sol, la lumière s'allume
# arrêts sur chaque véhicule : 46 images (arrivée + léger travelling avant), 16 images de transition
STOP0, STOP, MOVE = 26, 46, 16
for i, x in enumerate(XS):
    a = STOP0 + i * (STOP + MOVE); b = a + STOP
    ck(a, (x + 1.1, 6.9, 1.4), (x, 0, 0.85)); keys.append(a)
    ck(b, (x + 0.5, 6.2, 1.3), (x + 0.15, 0, 0.8)); keys.append(b)
# la caméra s'élève et recule : toute la flotte
ck(FR - 34, (32.0, 8.0, 3.0), (19.0, 0, 0.8)); keys.append(FR - 34)
ck(FR, (37.0, 10.5, 4.6), (13.0, 0, 0.4))
for f in (FR - 34, FR):
    cd.dof.aperture_fstop = 4.0 if f < FR else 11.0; cd.dof.keyframe_insert('aperture_fstop', frame=f)
ease_keys(cam, {k: ('SINE', 'EASE_IN_OUT') for k in keys})
ease_keys(tgt, {k: ('SINE', 'EASE_IN_OUT') for k in keys})
