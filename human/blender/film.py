"""Render frames of the film: python film.py <out-dir> <frames: a:b:step or list> [w h spp]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import human, scene

out, fr = sys.argv[1], sys.argv[2]
W, H, SPP = (int(x) for x in sys.argv[3:6]) if len(sys.argv) > 5 else (960, 540, 32)
frames = range(*(int(x) for x in fr.split(':'))) if ':' in fr else [int(x) for x in fr.split(',')]
h = human.build(.8); a = scene.setup(h, (W, H), SPP)
sc = bpy.context.scene; vl = bpy.context.view_layer; vl.use_pass_z = True
im = sc.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA'
os.makedirs(out, exist_ok=True)
for f in frames:
    p = f'{out}/{f:04d}'
    if os.path.exists(p + '.exr'): continue
    t0 = time.time(); a.pose(f / scene.FPS)
    if scene.lid(f / scene.FPS) < .01:      # eyes shut: nothing to render
        continue
    c = h['pov']; np.savez(p + '.npz', M=np.array(c.matrix_world), lens=c.data.lens, focus=c.data.dof.focus_distance, my=h['mirror_y'], ez=h['ec'][2])
    sc.render.filepath = p + '.tmp.exr'; bpy.ops.render.render(write_still=True); os.rename(p + '.tmp.exr', p + '.exr')
    print('FRAME', f, round(time.time() - t0, 1), flush=True)
