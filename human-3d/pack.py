"""python pack.py: writes human.blend here, the animated character with a compact sky, small enough for git."""
from common import *
bpy.ops.wm.open_mainfile(filepath=str(CACHE / "human_animated.blend")); sc = bpy.context.scene
sky = bpy.data.images["sky.hdr"]; p = str(CACHE / "sky.exr"); s2 = bpy.data.scenes.new("tmp"); f = s2.render.image_settings
f.file_format = "OPEN_EXR"; f.color_mode = "RGB"; f.color_depth = "16"; f.exr_codec = "DWAA";
sky.save_render(p, scene=s2); bpy.data.scenes.remove(s2)
new = bpy.data.images.load(p); new.colorspace_settings.name = sky.colorspace_settings.name; new.pack(); sky.user_remap(new)
bpy.ops.outliner.orphans_purge(do_recursive=True)
a, b = np.empty(4096 * 2048 * 4, np.float32), np.empty(4096 * 2048 * 4, np.float32)
src = bpy.data.images.load(str(CACHE / "dl/sky.hdr")); src.pixels.foreach_get(a); new.pixels.foreach_get(b); print("sky median ratio", np.median(b.reshape(-1, 4)[:, :3] / np.maximum(a.reshape(-1, 4)[:, :3], 1e-4))); bpy.data.images.remove(src)
sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "human.blend"), compress=True)
