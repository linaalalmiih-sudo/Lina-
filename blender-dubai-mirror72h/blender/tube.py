"""Le vrai tube MIRROR 72H (forme, impression, bouchon clapet noir, soudure striée), repris du rendu Bouclier.
build_tube(sc, scale) renvoie l'objet racine (axe du tube = Z local, bouchon en bas, face imprimée vers -Y local)."""
import bpy, bmesh, math, os
from common import pmat

HERE = os.path.dirname(os.path.abspath(__file__))


def _bsdf(m): return m.node_tree.nodes['Principled BSDF']


def _mesh(fn, name):
    bm = bmesh.new(); fn(bm); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me


def tube_material(name, ribs=False):
    m = pmat(name, base=(0.3, 0.165, 0.14), metal=0.85, rough=0.3, coat=1.0)
    nt = m.node_tree; b = _bsdf(m); b.inputs['Coat Roughness'].default_value = 0.06
    if not ribs:
        col = nt.nodes.new('ShaderNodeTexImage'); col.image = bpy.data.images.load(os.path.join(HERE, 'tex', 'tube_col.png')); col.extension = 'EXTEND'
        rm = nt.nodes.new('ShaderNodeTexImage'); rm.image = bpy.data.images.load(os.path.join(HERE, 'tex', 'tube_rm.png')); rm.extension = 'EXTEND'
        rm.image.colorspace_settings.name = 'Non-Color'
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(col.outputs['Color'], b.inputs['Base Color']); nt.links.new(rm.outputs['Color'], sep.inputs[0])
        nt.links.new(sep.outputs[0], b.inputs['Metallic']); nt.links.new(sep.outputs[1], b.inputs['Roughness'])
    tc = nt.nodes.new('ShaderNodeTexCoord'); bump = nt.nodes.new('ShaderNodeBump')
    if ribs:
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 60
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector']); nt.links.new(wv.outputs['Fac'], bump.inputs['Height'])
        bump.inputs['Strength'].default_value = 0.6
    else:
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 1
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], bump.inputs['Height'])
        bump.inputs['Strength'].default_value = 0.04
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def build_tube(sc, scale=1.0, coll=None):
    coll = coll or sc.collection
    def link(o): coll.objects.link(o); return o
    M_tube = tube_material('MAT_tube'); M_seal = tube_material('MAT_seal', ribs=True)
    _bsdf(M_seal).inputs['Base Color'].default_value = (0.11, 0.06, 0.05, 1); _bsdf(M_seal).inputs['Roughness'].default_value = 0.42
    _bsdf(M_seal).inputs['Coat Weight'].default_value = 0.0
    M_cap = pmat('MAT_cap', base=(0.012, 0.011, 0.01), rough=0.2, coat=0.4)
    CAPH, SH, TH = 0.3, 0.07, 1.7
    def rx(t): return 0.29 + 0.125 * t
    def rz(t): return 0.27 * (1 - t) ** 0.85 + 0.014
    def ftube(bm):
        R = 96; prof = []
        for i in range(10):
            a = i / 9; r = 0.245 + 0.045 * math.sin(a * math.pi / 2); prof.append((SH * a, r, r * (1 - 0.02 * a), 0.0))
        for i in range(1, 90):
            t = i / 89; prof.append((SH + t * TH, rx(t), rz(t), t))
        uv = bm.loops.layers.uv.new('UVMap'); rings = []
        for (y, ax, az, v) in prof:
            rings.append([bm.verts.new((ax * math.cos(-math.pi / 2 + 2 * math.pi * k / R), y, az * math.sin(-math.pi / 2 + 2 * math.pi * k / R))) for k in range(R)])
        for j, (a, b) in enumerate(zip(rings[:-1], rings[1:])):
            va, vb = prof[j][3], prof[j + 1][3]
            for k in range(R):
                f = bm.faces.new((a[k], a[(k + 1) % R], b[(k + 1) % R], b[k]))
                u0, u1 = k / R, (k + 1) / R
                for lp, (u, v) in zip(f.loops, ((u0, va), (u1, va), (u1, vb), (u0, vb))): lp[uv].uv = (u, v)
        for ring_, yy in ((rings[0], 0), (rings[-1], prof[-1][0])):
            cen = bm.verts.new((0, yy, 0))
            for k in range(R): bm.faces.new((ring_[k], ring_[(k + 1) % R], cen))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    root = link(bpy.data.objects.new('MIRROR72H', None))
    pivot = link(bpy.data.objects.new('MIRROR72H_pivot', None)); pivot.parent = root
    L = CAPH + SH + TH + 0.12
    pivot.location = (0, 0, -L / 2 * scale); pivot.scale = (scale, scale, scale)   # racine au centre du tube
    def obj(name, me, mat, loc=(0, 0, 0), smooth=True):
        o = link(bpy.data.objects.new(name, me)); o.location = loc; me.materials.append(mat); o.parent = pivot
        if smooth:
            for p in me.polygons: p.use_smooth = True
        return o
    body = obj('TUBE_body', _mesh(ftube, 'tube'), M_tube); body.rotation_euler = (math.pi / 2, 0, 0); body.location = (0, 0, CAPH)
    def fcap(bm): bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=0.25, radius2=0.245, depth=CAPH)
    cap = obj('CAP', _mesh(fcap, 'cap'), M_cap, loc=(0, 0, CAPH / 2))
    cb = cap.modifiers.new('bev', 'BEVEL'); cb.width = 0.035; cb.segments = 5
    top = SH + TH + CAPH
    def fseal(bm):
        bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(2 * rx(1) + 0.03, 0.034, 0.13), verts=bm.verts)
    seal = obj('SEAL', _mesh(fseal, 'seal'), M_seal, loc=(0, 0, top + 0.055), smooth=False)
    sb = seal.modifiers.new('bev', 'BEVEL'); sb.width = 0.012; sb.segments = 3
    return root, L * scale
