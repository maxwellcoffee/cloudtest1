"""Look development: python look.py <out-dir> <shot,...> [samples] [scale]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import human

out, shots = sys.argv[1], sys.argv[2].split(',')
spp = int(sys.argv[3]) if len(sys.argv) > 3 else 40
Z = float(sys.argv[4]) if len(sys.argv) > 4 else 1.
h = human.build(1.)
bpy.ops.wm.save_as_mainfile(filepath=out + '/look.blend') if 'save' in shots else 0
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = spp; sc.cycles.use_denoising = True
sc.cycles_curves.shape = 'RIBBONS'
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .055, .07, 1)
cam = human.link(bpy.data.objects.new('c', bpy.data.cameras.new('c'))); sc.camera = cam
def area(e, s, c):
    l = human.link(bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA'))); l.data.energy = e; l.data.size = s; l.data.color = c; return l
key, rim = area(16, .5, (1, .93, .84)), area(14, .4, (.75, .87, 1))
bn = h['rig'].data.bones
f = Vector(h['ec']); hd = bn['finger3-1.L'].head_local
S = dict(face=(f + Vector((0, 0, -.025)), (.42, -1, .02), 105), front=(f + Vector((0, 0, -.025)), (0, -1.1, 0), 105), eye=(f + Vector((.03, 0, 0)), (.08, -.4, .0), 130),
         hand=(hd, (.1, -.35, .45), 85), bust=(f + Vector((0, 0, -.14)), (.35, -1.6, .02), 75), side=(f + Vector((0, .05, -.02)), (1.1, -.2, .05), 100), mouth=(f+Vector((0,-.02,-.075)),(.12,-.4,0),100))
sc.render.resolution_x, sc.render.resolution_y = int(700*Z), int(800*Z)
for n in shots:
    if n not in S: continue
    t, off, lens = S[n]; off = Vector(off)
    cam.data.lens = lens; cam.data.clip_start = .01; cam.location = t + off; cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
    for l, p in ((key, (-.8, -1, .7)), (rim, (.8, .8, .5))):
        l.location = t + Vector(p); l.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{out}/{n}.png'; bpy.ops.render.render(write_still=True)
