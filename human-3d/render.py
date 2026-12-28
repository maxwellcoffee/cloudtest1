"""python render.py <shot> <out.png> [scale%] [samples]"""
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
SHOTS = {  # name: (camera azimuth, distance, height offset, target z, lens, (w,h), fstop, sun azimuth)
    "portrait": (-20, 1.45, .0, 1.650, 85, (2560, 1440), 2.8, 118),
    "face": (0, 1.0, .0, 1.665, 100, (2560, 1440), 5.6, 118),
    "half": (-28, 2.5, .05, 1.36, 70, (1440, 1920), 3.2, 125),
    "full": (-22, 5.2, .10, .93, 85, (1440, 2560), 4.0, 135),
    "wide": (-30, 5.4, .12, .93, 50, (2560, 1440), 4.0, 140),
    "hands": (-30, 1.9, .1, .93, 85, (2560, 1440), 5.6, 125),
    "back": (150, 3.6, .15, 1.10, 50, (2560, 1440), 4.0, -40),
}
def setup(name):
    az, d, dz, tz, lens, wh, fs, sun = SHOTS[name]; sc = bpy.context.scene
    cam = bpy.data.objects.get("Cam") or bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera = cam; a = math.radians(az); y0 = sc["eye"][1] if tz > 1.5 else 0; t = Vector((0, y0 + (.05 if tz > 1.5 else 0), tz))
    cam.location = t + Vector((math.sin(a) * d, -math.cos(a) * d, dz)); cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    c = cam.data; c.lens = lens; c.clip_start = .02; c.dof.use_dof = True; c.dof.aperture_fstop = fs
    c.dof.focus_distance = (Vector(sc["eye"]) + Vector((0, -.015, 0)) - cam.location).length if tz > 1.2 else d - .1
    set_sun(sun); sc.render.resolution_x, sc.render.resolution_y = wh; return cam
def set_sun(az, el=11):
    """azimuth measured like the camera's: 0 = behind the camera at the front, 180 = directly behind him"""
    a = math.radians(az); d = Vector((math.sin(a) * math.cos(math.radians(el)), -math.cos(a) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    bpy.data.objects["Sun"].rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    # rotate the sky so its own sun glow (u = 2459/4096) sits at the lamp's azimuth
    sky = math.pi - (2459 / 4096) * 2 * math.pi       # atan2(y, x) of the HDRI sun in Blender's mapping
    bpy.context.scene.world.node_tree.nodes["sky_rotation"].inputs["Rotation"].default_value[2] = sky - math.atan2(d.y, d.x)
if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=os.environ.get("HUMAN_OUT", str(CACHE / "human.blend")))
    sc = bpy.context.scene; setup(sys.argv[1]); sc.render.resolution_percentage = int(sys.argv[3]) if len(sys.argv) > 3 else 100
    sc.cycles.samples = int(sys.argv[4]) if len(sys.argv) > 4 else 256
    sc.render.filepath = str(pathlib.Path(sys.argv[2]).resolve()); bpy.ops.render.render(write_still=True)
