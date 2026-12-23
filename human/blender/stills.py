"""High-resolution stills: python stills.py <out-dir> <portrait,hands,eye,figure> [scale] [spp] [blend-to-save]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import human, scene

out, names = sys.argv[1], sys.argv[2].split(',')
Z = float(sys.argv[3]) if len(sys.argv) > 3 else 1.; SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 160
h = human.build(1.25); a = scene.setup(h, (100, 100), SPP); sc = bpy.context.scene
sc.cycles.adaptive_threshold = .025; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .35
h['body'].modifiers['Subdivide'].render_levels = 3
bounce = bpy.data.objects['Bounce']
w = human.link(bpy.data.objects.new('Witness', bpy.data.cameras.new('Witness'))); sc.camera = w
w.data.clip_start = .02; w.data.dof.use_dof = True
rim = human.link(bpy.data.objects.new('Rim', bpy.data.lights.new('Rim', 'AREA'))); rim.data.energy = 20; rim.data.size = .5; rim.data.color = (1, .80, .6)
e = Vector(h['ec']); P = h['rig'].pose.bones
#            time  size          lens  target                                    offset             f-stop
SHOTS = dict(portrait=(10.9, (1200, 1500), 85, lambda: e + Vector((0, 0, -.055)), (.26, -1.18, .02), 2.8),
             eye=(8.75, (1500, 1000), 120, lambda: e + Vector((.031, -.03, .004)), (.045, -.34, .005), 7.),
             hands=(3.3, (1500, 1200), 60, lambda: (P['finger3-1.L'].head + P['finger3-1.R'].head) / 2 + Vector((0, 0, .0)), (.02, .30, .36), 7.),
             figure=(.4, (1000, 1500), 40, lambda: Vector((0, 0, .93)), (.45, -2.6, .35), 5.6))
os.makedirs(out, exist_ok=True)
for n in names:
    t, res, lens, tgt, off, stop = SHOTS[n]
    if n == 'figure':  # awake, hands down
        lid = scene.lid; scene.lid = lambda _: 1.
    a.pose(t, hands=n != 'portrait')
    if n == 'figure': scene.lid = lid
    T, O = tgt(), Vector(off)
    for o in h['front']: o.hide_render = n == 'hands' and o.name != 'WallFront'; o.visible_camera = n == 'hands'
    bounce.data.energy = 12 if n == 'hands' else 3.5
    # the hands are seen from between the eyes, so the head must not block that lens
    for o in bpy.data.objects:
        if o.type == 'CURVES' and o.name != 'ArmHair' or o.name.startswith(('Eye.', 'Cornea')): o.visible_camera = n != 'hands'
    w.data.clip_start = .22 if n == 'hands' else .02
    w.data.lens = lens; w.location = T + O; w.rotation_euler = (-O).to_track_quat('-Z', 'Y').to_euler()
    w.data.dof.focus_distance = O.length - (.075 if n == 'portrait' else .0); w.data.dof.aperture_fstop = stop
    rim.location = T + Vector((-.55, .75, .45)); rim.rotation_euler = (T - rim.location).to_track_quat('-Z', 'Y').to_euler(); rim.hide_render = n == 'hands'
    sc.render.resolution_x, sc.render.resolution_y = (int(v * Z) for v in res)
    sc.render.filepath = f'{out}/{n}.png'; bpy.ops.render.render(write_still=True)
