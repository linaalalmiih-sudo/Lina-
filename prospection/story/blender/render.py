"""Rend un plan : python render.py <shot.py> <out_dir> [frames: 'a,b,c' ou 'all'] [pct]"""
import bpy, sys, os, runpy, time
shot, out = sys.argv[1], sys.argv[2]
frames = sys.argv[3] if len(sys.argv) > 3 else 'all'
pct = int(sys.argv[4]) if len(sys.argv) > 4 else 100
sub = int(sys.argv[5]) if len(sys.argv) > 5 else 1  # sous-images par image (2 = 30 i/s pour un plan à 15 i/s)
runpy.run_path(shot, run_name='shot')
sc = bpy.context.scene
sc.render.resolution_percentage = pct
os.makedirs(out, exist_ok=True)
fl = range(sc.frame_start, sc.frame_end + 1) if frames == 'all' else [int(x) for x in frames.split(',')]
jobs = [(f, k) for f in fl for k in range(sub) if not (f == sc.frame_end and k)]
for i, (f, k) in enumerate(jobs, 1):
    p = os.path.join(out, 'f%04d.png' % (i if sub > 1 else f))
    if os.path.exists(p):
        continue
    sc.frame_set(f, subframe=k / sub); sc.render.filepath = p
    t0 = time.time(); bpy.ops.render.render(write_still=True); print('FRAME', f, round(time.time() - t0, 1), flush=True)
