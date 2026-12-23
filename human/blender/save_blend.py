"""Save an animated, self-contained .blend: python save_blend.py <file.blend>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import human, scene

h = human.build(.8); a = scene.setup(h, (1280, 720), 64)
for f in range(0, scene.FRAMES, 2): a.pose(f / scene.FPS, frame=f)
bpy.context.scene.frame_set(96)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[1]), compress=True)
