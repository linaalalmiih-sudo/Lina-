"""Helpers shared by the Blender shots (Blender 5.2, Cycles)."""
import bpy, bmesh, math
from mathutils import Vector


def reset(frames, fps=15, res=(720, 1280)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = fps
    sc.frame_start, sc.frame_end = 1, frames
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.device = 'CPU'; c.samples = 64; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.015
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 12; c.transmission_bounces = 12; c.glossy_bounces = 6; c.diffuse_bounces = 2; c.transparent_max_bounces = 6
    c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = 1.0
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    w = bpy.data.worlds.new('WORLD_studio'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.003, 0.0035, 0.005, 1); bg.inputs[1].default_value = 1.0
    return sc


def pmat(name, base=(0.8, 0.8, 0.8), metal=0.0, rough=0.5, trans=0.0, ior=1.5, emit=None, estr=0.0, disp=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['IOR'].default_value = ior
    if 'Dispersion' in b.inputs:
        b.inputs['Dispersion'].default_value = disp
    if coat:
        b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    return m


def emit_mat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    return m


def card(name, size, loc, target, color=(1, 1, 1), strength=8.0, camera_visible=False, glossy=False):
    """Softbox seen by the crystal and metal (reflections/refraction) but not by the camera."""
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = (size[0], size[1], 1)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('Z', 'Y').to_euler()
    o.data.materials.append(emit_mat('MAT_' + name, color, strength))
    o.visible_camera = camera_visible; o.visible_shadow = False; o.visible_glossy = glossy
    return o


def light(kind, name, loc, energy, target=(0, 0, 0), size=0.002, angle=30, color=(1, 1, 1), size_y=None):
    sc = bpy.context.scene
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    if kind == 'SPOT':
        d.spot_size = math.radians(angle); d.shadow_soft_size = size; d.spot_blend = 0.3
    elif kind == 'AREA':
        d.shape = 'RECTANGLE'; d.size = size; d.size_y = size_y or size
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def brilliant_mesh(mat):
    def ring(n, r, z, off):
        return [Vector((math.cos((i + off) / n * 2 * math.pi) * r, math.sin((i + off) / n * 2 * math.pi) * r, z)) for i in range(n)]
    table = ring(8, 0.54, 0.36, 0); star = ring(8, 0.80, 0.2, 0.5); gir = ring(16, 1.0, 0.0, 0); girB = ring(16, 1.0, -0.035, 0)
    pav = ring(8, 0.55, -0.4, 0.5); culet = Vector((0, 0, -0.9))
    tris = []
    for i in range(8):
        a, b, s = table[i], table[(i + 1) % 8], star[i]
        tris.append((a, b, s))
        g0, gP, gN = gir[2 * i + 1], gir[2 * i], gir[(2 * i + 2) % 16]
        tris += [(b, star[(i + 1) % 8], gN), (s, b, gN), (s, gN, g0), (s, g0, gP), (s, gP, a)]
    for i in range(16):
        j = (i + 1) % 16
        tris += [(gir[i], gir[j], girB[j]), (gir[i], girB[j], girB[i])]
    for i in range(8):
        p, g0, gP, gN = pav[i], girB[2 * i + 1], girB[2 * i], girB[(2 * i + 2) % 16]
        q = pav[(i + 7) % 8]
        tris += [(gN, g0, p), (g0, gP, p), (p, culet, pav[(i + 1) % 8]), (gN, p, pav[(i + 1) % 8]), (gP, q, p), (q, culet, p)]
    bm = bmesh.new(); cache = {}
    def V(v):
        k = (round(v.x, 5), round(v.y, 5), round(v.z, 5))
        if k not in cache:
            cache[k] = bm.verts.new(v)
        return cache[k]
    for t in tris:
        try:
            bm.faces.new([V(v) for v in t])
        except ValueError:
            pass
    try:
        bm.faces.new([V(v) for v in table])
    except ValueError:
        pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('MESH_brilliant'); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    return me


def ease_keys(obj, spec):
    """spec: {frame: (interp, easing)}"""
    ad = obj.animation_data
    act = ad.action
    fcs = getattr(act, 'fcurves', None)
    if fcs is None:
        fcs = [fc for l in act.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points:
            f = int(round(kp.co.x))
            if f in spec:
                kp.interpolation, kp.easing = spec[f]
