"""Keys a 5 s, 60 fps idle performance and a spring-damped camera into the .blend.
   python animate.py bake               -> human_animated.blend
   python animate.py render <dir> <scale%> <samples> <step> [first last]"""
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *
from mathutils import Matrix, Vector
import render as RD
SRC, DST = (os.environ.get("HUMAN_OUT", str(CACHE / "human.blend"))), str(CACHE / "human_animated.blend")
FPS, N = 60, 300
def ease(t, a, b): return float(smooth(a, b, t))
def blink(t, t0):   # fast close, slower open
    return float(smooth(t0, t0 + .07, t) * (1 - smooth(t0 + .10, t0 + .26, t)))
def bake():
    bpy.ops.wm.open_mainfile(filepath=SRC); sc = bpy.context.scene; rig = bpy.data.objects["Traveller.rig"]
    sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N; cam = RD.setup("portrait"); RD.set_sun(122)
    sc.render.resolution_x, sc.render.resolution_y = 2560, 1440
    B = rig.pose.bones; base = {b.name: b.matrix_basis.copy() for b in B}; used = {}
    for b in B: b.rotation_mode = "QUATERNION"
    def turn(name, axis, deg):   # world-axis rotation added on top of the base pose, parents first
        b = B[name]; R = b.matrix.to_3x3().normalized(); ax = R.inverted() @ Vector({"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[axis])
        b.matrix_basis = b.matrix_basis @ Matrix.Rotation(math.radians(deg), 4, ax); used[name] = 1
    p = v = None
    for f in range(1, N + 1):
        t = (f - 1) / FPS; bpy.context.view_layer.update()
        for n in used: B[n].matrix_basis = base[n]
        bpy.context.view_layer.update()
        br = math.sin(2 * math.pi * t / 3.6 - .6); sway = math.sin(2 * math.pi * t / 5.0)
        h = ease(t, 1.55, 2.55); e = ease(t, 1.42, 1.62) - h * .72; H = -19 * h
        turn("spine03", "X", -.45 * br); turn("spine03", "Y", .35 * sway); turn("spine01", "X", -.55 * br)
        for s, sg in (("L", 1), ("R", -1)): turn(f"clavicle.{s}", "Y", -sg * .9 * br)
        turn("neck02", "Z", H * .35 + .5 * sway); turn("neck02", "X", .5 * br); turn("head", "Z", H * .65 + .4 * math.sin(t * 1.9)); turn("head", "X", 1.2 * h + .3 * math.sin(t * 2.3)); turn("head", "Y", 1.2 * h)
        c = min(1, blink(t, .55) + .9 * blink(t, 1.50) + blink(t, 3.75)); sac = .5 * math.copysign(1, math.sin(t * 5.1)) * (abs(math.sin(t * 5.1)) > .4)
        for s in "LR":
            turn(f"eye.{s}", "Z", -13 * e + sac * .5); turn(f"orbicularis03.{s}", "X", BLINK_UP * c); turn(f"orbicularis04.{s}", "X", -BLINK_LOW * c)
        for n in used:
            B[n].keyframe_insert("rotation_quaternion", frame=f)
        # camera: a spring-damper chases a slow orbit + push-in, with a breath of handheld drift
        k = t / 5; az = math.radians(-36 + 20 * k); d = 2.05 - .62 * k; tz = 1.625 + .035 * k
        goal = Vector((math.sin(az) * d, -math.cos(az) * d - .08, tz + .02)); a_ = None
        if p is None: p, v = goal.copy(), Vector((0, 0, 0))
        for _ in range(4): a_ = (goal - p) * 22 - v * 9.4; v += a_ / FPS / 4; p += v / FPS / 4
        jit = Vector((math.sin(t * 2.1) + .5 * math.sin(t * 4.7 + 1), 0, math.sin(t * 1.7 + 2) + .4 * math.sin(t * 5.3))) * .0022
        cam.location = p + jit; tgt = Vector((0, -.09, tz)); q = (tgt - cam.location).to_track_quat("-Z", "Y"); cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = q
        bpy.context.view_layer.update(); hb = B["head"]; foc = hb.matrix @ hb.bone.matrix_local.inverted() @ Vector(sc["eye"])
        cam.data.dof.focus_distance = (foc - cam.location).length - .012
        for path in ("location", "rotation_quaternion"): cam.keyframe_insert(path, frame=f)
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .5
    bpy.ops.wm.save_as_mainfile(filepath=DST, compress=True); print("saved", DST)
BLINK_UP, BLINK_LOW = float(os.environ.get("BU", 15)), 3
if __name__ == "__main__":
    if sys.argv[1] == "bake": bake()
    else:
        out, scale, spp, step = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); bpy.ops.wm.open_mainfile(filepath=DST); sc = bpy.context.scene
        a, b = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 7 else (1, N)
        sc.render.resolution_percentage = scale; sc.cycles.samples = spp; sc.render.use_persistent_data = True; sc.cycles.adaptive_threshold = .04
        for f in range(a, b + 1, step):
            fp = pathlib.Path(out).resolve() / f"f{f:04d}.png"
            if fp.exists(): continue
            sc.frame_set(f); sc.render.filepath = str(fp); bpy.ops.render.render(write_still=True)
