"""Plan 3 — cristal taille brillant du final, sur noir, au-dessus du logo (2,6 s)."""
import bpy, math, sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import reset, pmat, card, light, brilliant_mesh, ease_keys

FR = 39
sc = reset(FR)
M_crystal = pmat('MAT_crystal', base=(1, 1, 1), rough=0.0, trans=1.0, ior=1.6, disp=0.5)
cry = bpy.data.objects.new('HERO_crystal', brilliant_mesh(M_crystal)); sc.collection.objects.link(cry)
HERO = bpy.data.collections.new('HERO_jewel'); sc.collection.children.link(HERO); HERO.objects.link(cry)

T = (0, 0, 0)
rnd = random.Random(1895)
for i in range(46):
    th = i * 2.39996; zf = 1 - 2 * ((i + 0.5) / 46); rr = math.sqrt(1 - zf * zf); r = 4.0
    card('CARD_tent_%02d' % i, (0.6 + (i % 3) * 0.25, 0.6 + (i % 4) * 0.2), (r * rr * math.cos(th), r * rr * math.sin(th), r * zf), T, strength=5 + (i % 5) * 3)
for i in range(80):
    th = rnd.random() * 2 * math.pi; ph = math.acos(2 * rnd.random() - 1); r = 4.4
    card('CARD_sp_%02d' % i, (0.1 + rnd.random() * 0.2, 0.1 + rnd.random() * 0.2), (r * math.sin(ph) * math.cos(th), r * math.sin(ph) * math.sin(th), r * math.cos(ph)), T, strength=150 + rnd.random() * 300)
for o in bpy.data.objects:
    if o.name.startswith('CARD_'):
        o.visible_glossy = True
        o.light_linking.receiver_collection = HERO

cd = bpy.data.cameras.new('CAM_main'); cd.lens = 85
cam = bpy.data.objects.new('CAM_main', cd); sc.collection.objects.link(cam); sc.camera = cam
# cadrage : le cristal dans le tiers haut (le logo HTML vient dessous)
cam.location = (0, -14.5, 1.6); cam.rotation_euler = (math.radians(90 - 6.3), 0, 0)
cam.location.z = 1.6 - 1.9  # décale le sujet vers le haut de l'image

def key(f, s, rz, rx):
    cry.scale = (s, s, s); cry.rotation_euler = (rx, 0, rz)
    cry.keyframe_insert('scale', frame=f); cry.keyframe_insert('rotation_euler', frame=f)
key(1, 0.02, 0.0, math.radians(14))
key(14, 1.0, math.radians(300), math.radians(20))
key(FR, 1.0, math.radians(360), math.radians(20))
ease_keys(cry, {1: ('QUINT', 'EASE_OUT'), 14: ('SINE', 'EASE_OUT')})
