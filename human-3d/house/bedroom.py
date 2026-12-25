"""The bedroom: the bed under its crimson blanket, the drawing on the nightstand, the arched mirror in the corner, the tall gold mirror and the closet.
   bedroom_art.py paints the cloth and pictures. x -9.4..-5, z -7..-1.6; the door is in the south wall at x -7.35..-6.5.
   bedroom.py [export] [only=name,name] [preview view ...]"""
import sys, pathlib, hashlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kit import *
import drape as D
import bedroom_art as A
start("bedroom"); rng = np.random.default_rng(11); CACHE = BUILD.parent / "w_house" / "bedroom"; CACHE.mkdir(parents=True, exist_ok=True); ARGS = sys.argv[1:]; F = room("bedroom")["y"]; CEIL = F + 2.4 - .16
W, N, E, S = -9.33, -6.93, -5.07, -1.67            # inner faces of the walls
sin, cos, pi = math.sin, math.cos, math.pi

# ---------------------------------------------------------------- materials
lin = lambda *c: tuple(((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in c)
def img(name, a, linear=False): return image(name, a[::-1], linear)
def soften(m, k): [setattr(n.inputs["Strength"], "default_value", k) for n in m.node_tree.nodes if n.type == "NORMAL_MAP"]; return m
def bumped(name, rough, nrm, scale, k=.6, two=True):   # vertex colours with a woven surface
    m = vcol(name, rough, two); nt = m.node_tree; t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(name + "_n", nrm, True); t.image.colorspace_settings.name = "Non-Color"; mp = nt.nodes.new("ShaderNodeMapping"); uv = nt.nodes.new("ShaderNodeTexCoord"); mp.inputs["Scale"].default_value = (scale, scale, 1); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = k
    for a, b in ((uv.outputs["UV"], mp.inputs["Vector"]), (mp.outputs["Vector"], t.inputs["Vector"]), (t.outputs["Color"], nm.inputs["Color"]), (nm.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])): nt.links.new(a, b)
    return m
linen = bumped("linen", .88, A.linen_n(), 5, .55); quilt = bumped("quilt", .80, A.quilt_n(), 3.2, .55)
def crimson(a): a = a.copy(); a[..., 2] = np.clip(a[..., 2] + .03 * np.clip(a[..., 0] - a[..., 1], 0, 1), 0, 1); return a   # a breath of raspberry in the crimson
fleece = soften(mat("fleece", rough=.97, image=img("fleece", crimson(A.blanket())), normal=img("fleece_n", A.fleece_n(), True), two=True), .5); a, n = A.sweater(); knit = soften(mat("knit", rough=.95, image=img("knit", a), normal=img("knit_n", n, True), two=True), .8); art = mat("art", rough=.62, image=img("art", A.atlas()))
paint = vcol("paint", .40); matte = vcol("matte", .85, True); gold = mat("gold", lin(206, 160, 78), .30, 1.); brass = mat("dark_brass", lin(74, 58, 40), .42, 1.); mirror = mat("mirror_fake", (.72, .72, .70), .09, 1.); screen = mat("screen", (.006, .006, .008), .10); glass = mat("clear", (.94, .97, 1), .04, alpha=.12, two=True); wall = mat("closet_wall", lin(226, 218, 204), .92)
# the bed linen: every small fold of the big pieces in one picture, almost white, so the points of each piece give it its own colour
BL_D, BL_P = (0, .36, 1, 1), (0, 0, .72, .345); DUV = (1.72, 2.02)
def bedlinen(W=1024, H=1024):
    col, nor = np.ones((H, W, 3), np.float32), np.zeros((H, W, 3), np.float32); nor[...] = (.5, .5, 1)
    def put_(box, h, size, seed, sun):
        x0, y0, x1, y1 = [int(round(q * n)) for q, n in zip(box, (W, H, W, H))]; t = .02 * D.slow(*h.shape, 80, seed) + .012 * D.slow(*h.shape, 7, seed + 1); col[y0:y1, x0:x1] = D.shade(h, size, (254, 253, 251), sun, k=.46, deep=.15, tone=t); nor[y0:y1, x0:x1] = D.normal(h - D.blur(h, 5) * .3 + D.weave(*h.shape, size), size)
    n = int(round(.64 * H)), W; put_(BL_D, bed_folds(*n), DUV, 3, (.5, .85)); n = int(round(.345 * H)), int(round(.72 * W)); size = (.68, .47); put_(BL_P, D.folds_at_corners(*n, size, 10, .17, 31, .46) + D.creases(*n, size, 40, (.05, .24), (.0036, .011), .26, 33, bend=4) + D.hem(*n, size, inset=.020, depth=.0022, pucker=.0012, seed=6), size, 9, (.3, -.95))
    return np.concatenate([col, nor], -1)
def bed_folds(h, w):
    turn = lambda x, y: pi / 2 + .7 * sin(2.3 * x + 1.1 * y) + .5 * cos(3.7 * y - .6)
    return D.creases(h, w, DUV, 60, (.22, .75), (.015, .032), .42, 51, turn, .35, 1.6) + D.creases(h, w, DUV, 260, (.06, .30), (.0045, .011), .34, 52, turn, .6, 3) + D.creases(h, w, DUV, 420, (.03, .10), (.0022, .0045), .22, 53, turn, .9, 5) + D.hem(h, w, DUV, inset=.030, depth=.004, pucker=.0020)
def once(name, ver, f):
    q = CACHE / f"tex_{name}_{ver}.npy"
    if q.exists(): return np.load(q)
    a = np.asarray(f(), np.float32); np.save(q, a); return a
bl_ = once("bedlinen", 4, bedlinen); washed = vcol("bedlinen", .92, True)
def _washed():
    nt = washed.node_tree; b = nt.nodes["Principled BSDF"]; vc_ = next(n for n in nt.nodes if n.type == "VERTEX_COLOR"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = image("bedlinen_c", bl_[..., :3]); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
    nt.links.new(vc_.outputs["Color"], mx.inputs[6]); nt.links.new(t.outputs["Color"], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs["Base Color"]); q = nt.nodes.new("ShaderNodeTexImage"); q.image = image("bedlinen_n", bl_[..., 3:], True); q.image.colorspace_settings.name = "Non-Color"; nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(q.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
_washed()
WHITE, IVORY, CREAM, PINK, BLACK, GREY = lin(238, 235, 228), lin(234, 227, 210), lin(236, 220, 200), lin(243, 197, 182), lin(18, 18, 20), lin(92, 98, 108)

# ---------------------------------------------------------------- modelling helpers
def n3(p, f, seed, k=14):   # soft 3D noise, about -1..1
    r = np.random.default_rng(seed); d = r.normal(0, 1, (k, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; return np.sin(p @ d.T * f * r.uniform(.6, 1.5, k) + r.uniform(0, 6.28, k)).sum(1) / k ** .5
def verts(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def setv(o, v): o.data.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); o.data.update(); return o
def bent(o, fn):   # fn(points in the object's own axes as x, y up, z) -> same
    v = verts(o); q = fn(np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)); return setv(o, np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1))
flat = lambda L: [o for q in L for o in (flat(q) if isinstance(q, list) else [q])]
def put(x, y, z, ry, objs):   # carries a group built around the origin to its place
    M = Matrix.Translation(P(x, y, z)) @ Matrix.Rotation(math.radians(ry), 4, "Z"); objs = flat(objs)
    for o in objs: o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update(); return objs
def tilt(objs, x, y, z, rx=0, rz=0):   # turn a group about a point: rx tips it back, rz sideways
    M = Matrix.Translation(P(x, y, z)) @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(-rz), 4, "Y") @ Matrix.Translation(-P(x, y, z)); objs = flat(objs)
    for o in objs: o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update(); return objs
def sheet(name, fn, nx, ny, m, uvs=(0, 0, 1, 1), wrap=False, smooth=True):
    """fn(u, v) arrays -> house points; the face normal is d/du x d/dv"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); g, w = np.meshgrid(np.arange(nx + 1) / nx, np.arange(ny + 1) / ny); q = np.stack(np.broadcast_arrays(*fn(g.ravel(), w.ravel()), g.ravel()), 1)[:, :3]; V = [bm.verts.new((a, -c, b)) for a, b, c in q]; u0, v0, u1, v1 = uvs
    for j in range(ny):
        for i in range(nx):
            k = j * (nx + 1) + i; f = bm.faces.new((V[k], V[k + 1], V[k + nx + 2], V[k + nx + 1]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (u0 + (u1 - u0) * a / nx, v0 + (v1 - v0) * b / ny)
    if wrap: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return from_bm(name, bm, m, smooth=smooth)
def soft(name, w, h, d, at, m, r=.05, n=(20, 6, 14), bulge=.02, wr=.003, wf=26, seed=1, ry=0, rx=0, rz=0, sag=0, seam=True):
    """an upholstered block: rounded, plump, with a few creases. at = centre of its base"""
    bm = bmesh.new(); G = {}
    def vert(i, j, k): return G.get((i, j, k)) or G.setdefault((i, j, k), bm.verts.new((0, 0, 0)))
    nx, ny, nz = n
    for a, b, f in ((nx, nz, lambda i, k: (i, ny, nz - k)), (nx, nz, lambda i, k: (i, 0, k)), (nx, ny, lambda i, j: (i, j, nz)), (nx, ny, lambda i, j: (nx - i, j, 0)), (nz, ny, lambda k, j: (nx, j, nz - k)), (nz, ny, lambda k, j: (0, j, k))):
        for i in range(a):
            for j in range(b): bm.faces.new([vert(*f(*q)) for q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
    sp = lambda t: np.sign(t) * np.abs(t) ** .82; q = np.array([(sp(2 * i / nx - 1), sp(2 * j / ny - 1), sp(2 * k / nz - 1)) for i, j, k in G]); H = np.array([w, h, d]) / 2; p = q * H; rr = min(r, *(H * .98)); c = np.clip(p, -(H - rr), H - rr); e = p - c; L = np.linalg.norm(e, axis=1); p = np.where(L[:, None] > 1e-6, c + e / np.maximum(L, 1e-6)[:, None] * rr, p)
    f = [np.clip(1 - np.abs(q[:, i]) ** 2.4, 0, 1) for i in range(3)]; p[:, 1] += bulge * np.sign(q[:, 1]) * np.abs(q[:, 1]) ** 3 * f[0] * f[2] * np.where(q[:, 1] < 0, .25, 1); p[:, 2] += bulge * .6 * q[:, 2] ** 3 * f[0] * f[1]; p[:, 0] += bulge * .6 * q[:, 0] ** 3 * f[2] * f[1]; p[:, 1] -= sag * f[0] * f[2] * (q[:, 1] > 0)
    s = p + np.array(at) * 3; rid = 1 - 2 * np.abs(n3(s * np.array([1, 1.4, 1]), wf, seed)) ; out = p / np.maximum(np.linalg.norm(p / H, axis=1), 1e-6)[:, None] / H; out /= np.linalg.norm(out, axis=1)[:, None] + 1e-9; p += out * (wr * np.clip(rid, -1, 1) + wr * 1.3 * n3(s, wf * .35, seed + 1))[:, None]; p[:, 1] += h / 2
    for v, a in zip(G.values(), p): v.co = (a[0], -a[2], a[1])
    uvbox(bm); return from_bm(name, bm, m, at, ry, rx, rz)
def pillow(name, w, d, t, at, m, n=26, seed=1, ry=0, rx=0, rz=0, wr=.006, pinch=.10):
    """a filled cushion with a seam round the middle and pulled-in sides"""
    def fn(sg):
        def f(u, v):
            a, b = (2 * u - 1), (2 * v - 1); a, b = np.sin(a * np.pi / 2) * .35 + a * .65, np.sin(b * np.pi / 2) * .35 + b * .65; k = np.clip((1 - np.abs(a) ** 2.6), 0, 1) ** .55 * np.clip((1 - np.abs(b) ** 2.6), 0, 1) ** .55; x = a * w / 2 * (1 - pinch * (1 - b * b) * np.abs(a) ** 3); z = b * d / 2 * (1 - pinch * (1 - a * a) * np.abs(b) ** 3); p = np.stack([x, 0 * x, z], 1); cr = n3(p + sg * .3, 30, seed) * k + (1 - k) * k * 3 * np.sin(np.arctan2(b, a) * 22 + seed) * .5; return x, t / 2 + sg * (k * t / 2 + wr * cr * np.clip(k * 2, 0, 1)), z
        return f
    a = sheet(name, lambda u, v: fn(1)(u, 1 - v), n, n, m, (0, 0, w, d)); b = sheet(name, fn(-1), n, n, m, (0, 0, w, d)); o = [a, b]; edge = [(x, y, z) for u, v in [(i / 12, 0) for i in range(12)] + [(1, i / 12) for i in range(12)] + [(1 - i / 12, 1) for i in range(12)] + [(0, 1 - i / 12) for i in range(12)] for x, y, z in [[float(q[0]) for q in fn(1)(np.array([u]), np.array([v]))]]]; c = tube(name, edge, .0045, m, 6, True, res=2); uv = c.data.uv_layers.get("UVMap") or c.data.uv_layers.new(name="UVMap"); bpy.ops.object.select_all(action="DESELECT"); [q.select_set(True) for q in (a, b, c)]; bpy.context.view_layer.objects.active = a; bpy.ops.object.join(); a.matrix_world = Matrix.Translation(P(*at)) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(-rz), 4, "Y"); return a
def cushion_(name, w, d, t, at, seed, dent, col, turn=0, ry=0, rx=0, rz=0):
    """a pillow in its case: ears at the corners, sides drawn in, a dent where the head lay, folds running in from the seam (their picture is shared; turn=1 lays it on the other way)"""
    top, low = D.cushion(w, d, t, (30, 22), seed=seed, dent=dent); out = []
    for q, up_ in ((top, 1), (low, 0)):
        q = q[::-1] + np.array([0, t / 2, 0]); G = D.B(q); G = G if up_ else G[:, ::-1]; o = D.sheet(name, G, washed, BL_P, under=False); a = np.empty(len(o.data.uv_layers.active.data) * 2, np.float32); uv = o.data.uv_layers.active.data; uv.foreach_get("uv", a); a = a.reshape(-1, 2)
        if turn: a = np.array([BL_P[0] + BL_P[2], BL_P[1] + BL_P[3]]) - a
        uv.foreach_set("uv", a.astype(np.float32).ravel()); tint(o, col, washed); out.append(o)
    c = tint(tube(name + "_seam", [tuple(top[j, i] + (0, t / 2, 0)) for j, i in [(0, i) for i in range(0, 30, 3)] + [(j, 30) for j in range(0, 22, 3)] + [(22, i) for i in range(30, 0, -3)] + [(j, 0) for j in range(22, 0, -3)]], .0035, washed, 5, True, res=2), col, washed); u_ = c.data.uv_layers.get("UVMap") or c.data.uv_layers.new(name="UVMap"); u_.data.foreach_set("uv", np.tile([.9, .1], len(u_.data)).astype(np.float32)); out.append(c)
    M = Matrix.Translation(P(*at)) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(-rz), 4, "Y")
    for o in out: o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update(); return out
def cloth(name, o, solids, frames=60, pin=None, bend=.6, stretch=20, mass=.25, selfhit=False, dist=.008, ver=0, damp=8, friction=25, shrink=0, air=0):
    """lets a sheet fall over solids and keeps the result (cached)"""
    v = verts(o); key = hashlib.md5(repr((ver, frames, bend, stretch, mass, dist, v.shape, np.round(v, 3).tobytes(), [np.round(np.array(s.matrix_world @ s.data.vertices[0].co), 3).tolist() + [len(s.data.vertices)] for s in solids])).encode()).hexdigest()[:10]; f = CACHE / f"cloth_{name}_{key}.npy"
    if f.exists(): return setv(o, np.load(f))
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames; mods = []
    for s in solids: mods.append((s, s.modifiers.new("hit", "COLLISION"))); s.collision.thickness_outer = dist; s.collision.cloth_friction = friction; s.collision.use_culling = False
    if pin is not None: g = o.vertex_groups.new(name="pin"); g.add([int(i) for i in pin], 1., "REPLACE")
    m = o.modifiers.new("c", "CLOTH"); q = m.settings; q.quality = 5; q.mass = mass; q.tension_stiffness = q.compression_stiffness = stretch; q.shear_stiffness = stretch * .5; q.bending_stiffness = bend; q.tension_damping = q.compression_damping = damp; q.air_damping = 2; q.shrink_min = shrink; q.use_pressure = air > 0; q.uniform_pressure_force = air; m.collision_settings.distance_min = dist; m.collision_settings.collision_quality = 2; m.collision_settings.use_self_collision = selfhit; m.collision_settings.self_distance_min = dist; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    if pin is not None: q.vertex_group_mass = "pin"
    for k in range(1, frames + 1): sc.frame_set(k); k % 10 == 0 and log(name, k)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); a = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", a); o.modifiers.clear(); [s.modifiers.remove(k) for s, k in mods]; sc.frame_set(1); a = a.reshape(-1, 3); np.save(f, a); log("cloth", name); return setv(o, a)
def up(o):   # a single sheet shows its lit side to the sky: the bake looks along the normals
    M = o.matrix_world.to_3x3(); s = sum((M @ p.normal).z * p.area for p in o.data.polygons)
    if s < 0: o.data.flip_normals()
    return o
def arcuv(o, nx, ny):   # the pattern follows the cloth over its folds, edge to edge, instead of being stretched on the steep sides
    v = verts(o).reshape(ny + 1, nx + 1, 3); c = lambda ax: np.concatenate([np.zeros_like(v[:1, :, 0] if ax == 0 else v[:, :1, 0]), np.cumsum(np.linalg.norm(np.diff(v, axis=ax), axis=2), axis=ax)], ax); a, b = c(1), c(0); a = a / a[:, -1:]; b = b / b[-1:, :]; sm = lambda q, ax: sum(np.roll(np.pad(q, [(6, 6) if k == ax else (0, 0) for k in (0, 1)], mode="edge"), r, ax) for r in range(-6, 7)) / 13; a = sm(a, 0)[6:-6]; b = sm(b, 1)[:, 6:-6]; q = np.stack([a, b], 2).reshape(-1, 2); L = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", L); o.data.uv_layers.active.data.foreach_set("uv", q[L].astype(np.float32).ravel()); return o
def plush(o, n=1, sm=.5):   # a finer skin over a simulated cloth, its sharp little peaks rubbed off
    if sm: mod(o, "SMOOTH", factor=sm, iterations=2)
    return subsurf(o, n) if n else o
def normals(o):
    me = o.data; a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("normal", a); return a.reshape(-1, 3)
tb = lambda c, *a, m=paint, **k: tint(box("b", *a, m, **k), c, m)
tc = lambda c, *a, m=paint, **k: tint(cyl("c", *a, m, **k), c, m)
tl = lambda c, pts, at=(0, 0, 0), m=paint, n=28: tint(lathe("l", pts, at, m, n), c, m)
tt = lambda c, pts, r, n=8, closed=False, m=paint, res=4: tint(tube("t", pts, r, m, n, closed, res=res), c, m)
def loft(name, C, R, m, n=14, cap=True, uvs=None, power=1., twist=None, wrinkle=None):
    """a body through ring centres C (x, y, z) with half sizes R (rx, rz), rings flat in x,z"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); rows = []; t = np.linspace(0, 2 * pi, n, endpoint=False)
    for j, (c, r) in enumerate(zip(C, R)):
        rx, rz = r if hasattr(r, "__len__") else (r, r); x = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** power * rx; z = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** power * rz
        if twist: a = twist[j]; x, z = x * cos(a) - z * sin(a), x * sin(a) + z * cos(a)
        p = np.stack([c[0] + x, np.full(n, c[1]), c[2] + z], 1)
        if wrinkle: p = p + wrinkle(p, np.stack([np.cos(t), 0 * t, np.sin(t)], 1))
        rows.append([bm.verts.new((q[0], -q[2], q[1])) for q in p])
    H = len(rows) - 1; u0, v0, u1, v1 = uvs or (0, 0, 1, 1)
    for j in range(H):
        for i in range(n):
            f = bm.faces.new((rows[j][i], rows[j][(i + 1) % n], rows[j + 1][(i + 1) % n], rows[j + 1][i]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (u0 + (u1 - u0) * a / n, v0 + (v1 - v0) * b / H)
    if cap: bm.faces.new(rows[0]); bm.faces.new(rows[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return from_bm(name, bm, m)
def slab(name, out, h, at, m, ry=0, bevel=.004, seg=2):
    """a board with any outline [(x, z)], h thick, standing on at"""
    bm = bmesh.new(); V = [bm.verts.new((x, -z, 0)) for x, z in out]; f = bm.faces.new(V); r = bmesh.ops.extrude_face_region(bm, geom=[f]); [setattr(v.co, "z", h) for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6], offset=bevel, segments=seg, affect="EDGES", profile=.6)
    uvbox(bm); o = from_bm(name, bm, m, at, ry); return sharp(o, 40)
def pic(cell, w, h, at, ry=0, rx=0, frame=None, fw=.015, fd=.02, mount=0):
    x, y, a, b = A.CELLS[cell]; o = picture(cell, w, h, art, at, ry, rx)
    for l, (p, q) in zip(o.data.uv_layers.active.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = ((x + 2 + p * (a - 4)) / 1024, 1 - (y + b - 2 - q * (b - 4)) / 1024)
    out = [o]
    if frame:
        for sx, sy, ww, hh in ((0, 1, w + 2 * fw, fw), (0, -1, w + 2 * fw, fw), (1, 0, fw, h), (-1, 0, fw, h)): q = tb(frame, ww, hh, fd, (0, 0, 0), bevel=.003, base=False); q.matrix_world = o.matrix_world @ Matrix.Translation((sx * (w + fw) / 2, fd * .2, sy * (h + fw) / 2)); out.append(q)
        q = tb(lin(70, 58, 46), w + fw, h + fw, fd * .4, (0, 0, 0), bevel=0, base=False); q.matrix_world = o.matrix_world @ Matrix.Translation((0, fd * .55, 0)); out.append(q)
    return out
def drop(name, col, x, y, z, w, d, solids, seed, n=(26, 26), squeeze=.62, frames=34, m=None, uvs=None, bend=.35, ver=0, turn=0, thin=.55, rim=True, **k):
    """a garment or towel falls in a heap: gathered a little first, so it lands in folds"""
    r = np.random.default_rng(seed); f1, f2, p1, p2 = r.uniform(13, 19), r.uniform(9, 14), r.uniform(0, 6), r.uniform(0, 6); ca, sa = cos(math.radians(turn)), sin(math.radians(turn))
    def fn(u, v):
        a, b = (u - .5) * w * squeeze, (v - .5) * d * squeeze; h = y + .07 * np.sin(u * f1 + p1 + v * 3) + .05 * np.sin(v * f2 + p2 + u * 4) + .02 * np.sin((u + v) * 31); a = a + .02 * np.sin(v * 17 + p1); b = b + .02 * np.sin(u * 15 + p2); return x + a * ca + b * sa, h, z - a * sa + b * ca
    o = sheet(name, fn, *n, m or linen, uvs or (0, 0, w, d)); cloth(name, o, solids, frames, bend=bend, ver=ver, dist=.006, friction=40, **k)
    if rim: v = verts(o); q = v * np.array([1.3, 1.3, 1]); setv(o, v + normals(o) * (.004 * np.clip(1 - 2 * np.abs(n3(q, 26, seed)), -1, 1))[:, None])
    up(o); plush(o, 1, .5); rim and mod(o, "SOLIDIFY", thickness=.007, offset=-1, use_rim_only=True)
    if col is not None: tint(o, col, m or linen)
    LIGHT.append((o, thin * .30))
    return o
LIGHT = []   # cloth is thinned out at the end: a fold needs few triangles, its shadow side fewer
def slim():
    for o, k in LIGHT:
        if o.name in bpy.data.objects: mod(o, "DECIMATE", ratio=k)
def hide(o, x, y, z): o["hide"] = 1; o.location = P(x, y, z); o.scale = (.01,) * 3; return o   # waits out of sight; bedroom.js brings it out

ONLY = next((a[5:].split(",") for a in ARGS if a.startswith("only=")), None); BUILTL = []
def part(f):
    if ONLY is None or f.__name__ in ONLY:
        try: f(); log("built", f.__name__)
        except Exception:
            if "export" in ARGS: raise
            import traceback; traceback.print_exc()
    return f
floor_ = lambda: box("fl_tmp", 5, .04, 6, (-7.2, F - .04, -4.3), matte, bevel=0)
def gone(*o): [bpy.data.objects.remove(q) for q in o]

# ---------------------------------------------------------------- the bed
BX0, BX1, BZ0, BZ1, TOP = -9.22, -7.27, -5.18, -3.66, F + .64; BZ = (BZ0 + BZ1) / 2; BX = (BX0 + BX1) / 2; SLEEP = (-4.80, -4.05); BED_DZ = -.20   # the bed's edges, its top, and where each of the two lies
def dim(objs, others, floor, reach=.045, low=.74):   # where one pillow lies against another, or on the bed, no light gets in
    from scipy.spatial import cKDTree
    wv = lambda o: verts(o) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]; bpy.context.view_layer.update(); t = cKDTree(np.concatenate([wv(o) for o in others]))
    for o in objs:
        v = wv(o); d = np.minimum(np.maximum(t.query(v)[0] - .012, 0), np.maximum(v[:, 2] - floor, 0) * 1.3 + .004); k = np.clip(d / reach, 0, 1); f = low + (1 - low) * k * k * (3 - 2 * k); L = np.empty(len(o.data.loops), int); o.data.loops.foreach_get("vertex_index", L)
        a = o.data.color_attributes["Col"].data; c = np.empty(len(L) * 4, np.float32); a.foreach_get("color", c); c = c.reshape(-1, 4); c[:, :3] *= f[L][:, None]; a.foreach_set("color", c.ravel())
def quarter(o):   # the picture holds one quarter of the blanket: the other three are its mirror images
    uv = o.data.uv_layers.active.data; a = np.empty(len(uv) * 2, np.float32); uv.foreach_get("uv", a); a = a.reshape(-1, 2); a = np.stack([1 - np.abs(2 * a[:, 0] - 1), np.abs(2 * a[:, 1] - 1)], 1); uv.foreach_set("uv", np.clip(a, .001, .999).astype(np.float32).ravel()); return o
@part
def bed():
    had = set(bpy.data.objects)
    L = BX1 - BX0; D_ = BZ1 - BZ0
    [tc(BLACK, .018, .22, (x, F, z), n=10, bevel=.002) for x in (BX0 + .12, BX, BX1 - .10) for z in (BZ0 + .10, BZ1 - .10)]; tb(BLACK, L - .1, .03, D_ - .1, (BX, F + .19, BZ), bevel=.004)
    base = tint(soft("spring", L, .20, D_, (BX, F + .215, BZ), linen, r=.03, n=(10, 3, 8), bulge=.006, wr=.001, wf=10, seed=2), lin(226, 214, 196), linen); mt = tint(soft("mattress", L, .235, D_, (BX, F + .41, BZ), quilt, r=.055, n=(22, 5, 18), bulge=.010, wr=.0025, wf=14, seed=3), lin(240, 240, 238), quilt)
    # headboard: padded frame round a padded panel
    H = 1.14; hc = lin(204, 194, 170); hw = D_ + .10; hb = [soft("hb", hw - .22, H - .34, .055, (0, F + .23, .004), linen, r=.02, n=(14, 8, 3), bulge=.012, wr=.0006, wf=9, seed=4), soft("ht", hw, .125, .085, (0, F + H - .125, 0), linen, r=.028, n=(16, 4, 3), bulge=.006, wr=.0005, seed=5)] + [soft("hs", .125, H - .13, .085, (s * (hw / 2 - .0625), F + .0, 0), linen, r=.028, n=(4, 12, 3), bulge=.006, wr=.0005, seed=6) for s in (-1, 1)]
    a, b, y0, y1 = -hw / 2 + .128, hw / 2 - .128, F + .30, F + H - .128; hb.append(tube("pipe", [(a, y0, .046), (a, y1 - .01, .046), (a + .01, y1, .046), (b - .01, y1, .046), (b, y1 - .01, .046), (b, y0, .046)], .006, linen, 6, res=2)); [tint(o, hc, linen) for o in hb]; put(W + .055, 0, BZ, 90, hb)
    hbx = box("hb_tmp", .10, 1.1, D_ + .1, (W + .055, F, BZ), matte, bevel=0); fl = floor_()
    # the bottom sheet, pulled off the far corner of the foot
    sh = sheet("sheet", lambda u, v: (BX0 + .02 + (BX1 - BX0 + .30 - .62 * (1 - v) ** 1.6) * u, TOP + .035 + .012 * np.sin(u * 21 + v * 9) + .010 * np.sin(v * 26 + u * 5), BZ0 + .03 + (D_ + .42) * v + .03 * np.sin(u * 13)), 50, 54, linen, (0, 0, 2.2, 1.95)); cloth("sheet", sh, [mt, base, hbx, fl], 46, bend=.25, mass=.25, dist=.006, friction=30, ver=1); tint(sh, lin(226, 206, 188), washed); uv_ = sh.data.uv_layers.active.data; a_ = np.empty(len(uv_) * 2, np.float32); uv_.foreach_get("uv", a_); a_ = a_.reshape(-1, 2) / (2.2, 1.95); uv_.foreach_set("uv", np.stack([.05 + .9 * a_[:, 1], BL_D[1] + (BL_D[3] - BL_D[1]) * (.05 + .9 * (1 - a_[:, 0]))], 1).astype(np.float32).ravel()); LIGHT.append((sh, .5))
    PINK, PEACH, BLUSH = lin(232, 196, 178), lin(230, 196, 177), lin(228, 200, 183)   # washed linen as it looks in the room: rose, a little deeper than new
    # pillows: two on her side... whoever gets there first
    T = TOP + .015; case = lambda name, w, d, t, at, seed, dent, col, turn=0, **k: cushion_(name, w, d, t, at, seed, dent, col, turn, **k)
    q1 = case("p1", .64, .45, .16, (-9.045, T + .088, SLEEP[0] + .175), 5, (.03, -.02, .034, .13), PEACH, 0, ry=95, rx=33); q4 = case("p4", .68, .47, .16, (-9.150, T + .125, SLEEP[0] - .090), 21, (.04, -.02, .030, .13), BLUSH, 1, ry=86, rx=47, rz=2); q2 = case("p2", .66, .46, .16, (-9.13, T + .21, SLEEP[1] + .06), 8, (-.05, .03, .022, .12), BLUSH, 1, ry=88, rx=74); q3 = case("p3", .70, .48, .16, (-8.93, T + .035, SLEEP[1] + .03), 13, (.02, .0, .036, .14), PINK, 0, ry=97, rx=15)
    for a_, near_ in ((q1, q4 + q3), (q4, q1), (q3, q2 + q1), (q2, q3)): dim(a_, near_, T)
    # the duvet, shoved into the middle of the bed, and the crimson fleece over the far side and the foot: both fall and come to rest in their own folds
    bedbox = [D.sd_box((BX, TOP - .24, BZ), (L / 2, .25, D_ / 2), .055), D.sd_box((W + .02, F + .55, BZ), (.085, .6, D_ / 2 + .06), .03), D.sd_floor(F)] + [D.sd_ball(c_, r_) for c_, r_ in (((-8.99, T + .105, SLEEP[0] - .02), (.24, .085, .32)), ((-8.95, T + .10, SLEEP[1] + .03), (.25, .085, .34)))]
    lump = [D.sd_ball(c_, r_) for c_, r_ in (((-8.66, TOP - .01, -5.10), (.17, .17, .15)), ((-8.28, TOP - .01, -4.90), (.22, .27, .17)), ((-7.98, TOP - .01, -5.16), (.15, .20, .13)), ((-7.92, TOP - .01, -4.62), (.17, .21, .14)), ((-8.20, TOP - .01, -4.28), (.20, .19, .16)))]      # what is bunched up underneath
    nx, nz = 100, 108; U, V_ = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(1, 0, nz + 1)); a_, b_ = U - .5, V_ - .5      # u to the east, v to the north
    wig = lambda t, ph, w: np.sin(2 * pi * t + ph) + .25 * np.sin(4 * pi * t + 2 * ph) * w                                       # a fold: broad back, narrower valley
    n1, n2, n3s = [D.slow(nz + 1, nx + 1, q_, sd_) for q_, sd_ in ((14, 61), (14, 62), (9, 63))]
    z = BZ + .02 + b_ * 1.58 + .03 * n2; west = 1 / (1 + np.exp((z + 5.0) / .09)); x = -8.72 - .24 * west + (a_ + .5) * (1.10 + .2 * west) + .02 * n1; y = TOP + .15 + .068 * wig(a_ * 4.4 + .9 * b_ + .35 * n1, 0, 1) * (.95 + .5 * n2) + .020 * wig(b_ * 5 + a_ + .4 * n2, 1, 0) + .10 * np.exp(-((a_ + .40) / .12) ** 2)
    dv_ = D.drop(np.stack([x, np.maximum(y, TOP + .045), z], -1), DUV, bedbox + lump, CACHE, "duvet", steps=170, bend=.16, thick=.036, dist=.030, mu=.92, damp=.96, ver=4)
    nx, nz = 100, 116; U, V_ = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(1, 0, nz + 1)); a_, b_ = U - .5, V_ - .5; FLC = (1.42, 1.80); on = D.sd_height(dv_, base=TOP + .01, lift=.022)
    n1, n2, n3s = [D.slow(nz + 1, nx + 1, q_, sd_) for q_, sd_ in ((13, 71), (13, 72), (7, 73))]; g1 = (a_ * .80 - b_ * .75)
    z = BZ - .10 + b_ * 1.27 + .03 * n2; west = 1 / (1 + np.exp((z + 5.0) / .09)); x = -8.52 - .34 * west + (a_ + .5) * (.98 + .15 * west) + .02 * n1; y = TOP + .32 + .088 * wig(g1 * 4.7 + .50 * n1, .4, 1) * (.95 + .5 * n2) + .030 * wig(b_ * 4.5 + 1.8 * a_ + .5 * n2, 0, 1) + .018 * n3s
    fl_ = D.drop(np.stack([x, y, z], -1), FLC, bedbox[:3] + lump + [on], CACHE, "fleece", steps=170, bend=.17, thick=.022, dist=.012, mu=.92, damp=.96, ver=4)
    g_ = D.resample(dv_, 74, 86); n_ = D.gnormal(D.B(g_)); q_ = np.meshgrid(np.linspace(0, 1, 75), np.linspace(0, 1, 87)); dv = D.sheet("duvet", D.B(g_) + n_ * (1.15 * D.sample(D.blur(bed_folds(655, 1024), 5), *q_) + .008)[..., None], washed, BL_D, thick=.034, lip=2, back=.06); tint(dv, PINK, washed)
    dV = D.B(g_) + n_ * (1.15 * D.sample(D.blur(bed_folds(655, 1024), 5), *q_) + .008)[..., None]; fg_ = D.resample(fl_, 80, 100); fg_ = D.above(fg_, [np.stack([dV[..., 0], dV[..., 2], -dV[..., 1]], -1)], gap=.013, reach=.09, steps=5); bl = quarter(D.sheet("blanket", D.B(fg_), fleece, (0, 0, 1, 1), thick=.014, lip=2, back=.05))
    # the same two, drawn up neatly over a pair of sleepers (hidden until they lie down)
    def cover(x, z, lift):
        prof = np.interp(x, [-8.56, -8.36, -8.22, -8.10, -8.00, -7.88, -7.76, -7.62, -7.46, -7.34, -7.22, -7.12, -7.06], [.325, .340, .390, .440, .468, .468, .425, .300, .262, .275, .258, .16, .06]); wd = np.interp(x, [-8.5, -8.1, -7.75, -7.3], [.335, .315, .275, .25]); h = 0
        for c in SLEEP: q = np.clip(1 - np.abs((z - c) / (wd * 1.42)) ** 2.6, 0, 1) ** .85; h = np.maximum(h, prof * q)
        mid = np.exp(-((z - sum(SLEEP) / 2) / .20) ** 2) * .56 * prof; h = np.maximum(h, mid); w_ = .014 * n3(np.stack([x * 1.3, 0 * x, z], 1), 15, 3) * (h > .02) + .006 * n3(np.stack([x, 0 * x, z * 1.5], 1), 34, 4); return TOP + .022 + lift + h + w_
    def over(x, z, lift, BXF=BX1 + .13):   # folds over the sides and the foot of the bed
        out = np.maximum(z - BZ1, 0) + np.maximum(BZ0 - z, 0) * 1.0; ft = np.maximum(x - BXF, 0); zz = np.clip(z, BZ0 - .03, BZ1 + .03); xx = np.minimum(x, BXF + .03); y = cover(xx, zz, lift); f = np.maximum(out, 0) + np.maximum(ft, 0); s = np.clip(f / .06, 0, 1); y = y - np.maximum(f - .02, 0) * .97; wv = .018 * s * np.sin((x * 1. + z * 1.) * 26 + 1.5 * np.sin(x * 9)); return xx + ft.clip(0, .03) + wv * (ft > 0), y, zz + np.sign(z - BZ) * (np.minimum(out, .03) + wv * (out > 0))
    up(sh); ct = sheet("ct", lambda u, v: over(-8.42 + 1.50 * u, BZ0 - .20 + (D_ + .44) * v, .012), 50, 60, fleece); cb = sheet("cb", lambda u, v: over(-8.52 + .24 * u, BZ0 - .16 + (D_ + .36) * v, .030 + .020 * np.sin(u * pi)), 12, 56, linen, (0, 0, .3, 1.9)); tint(cb, PINK, linen); tint(quarter(ct), (1, 1, 1), fleece); up(ct); up(cb); mod(ct, "DECIMATE", ratio=.7); q = ix("cover_tucked", ct, cb); pivot(q, BX, TOP, BZ); hide(q, BX, F + .5, BZ)
    v = verts(sh); k_ = np.clip((TOP - .02 - v[:, 2]) / .28, 0, 1) * (v[:, 1] < -BZ); v[:, 1] -= k_ * (.016 * np.sin(v[:, 0] * 23 + 2.2 * np.sin(v[:, 0] * 6.1)) + .007 * np.sin(v[:, 0] * 51 + 1) + .010); setv(sh, v)   # the hanging side falls in soft pleats
    v = verts(sh); q = v * np.array([1.2, 1.2, .35]); setv(sh, v + normals(sh) * (.0055 * np.clip(1 - 2 * np.abs(n3(q, 17, 81)), -1, 1) + .0025 * (1 - 2 * np.abs(n3(q, 43, 82))))[:, None])
    v = verts(sh); on_ = (v[:, 0] > BX0 + .03) & (v[:, 0] < BX1 - .03) & (-v[:, 1] > BZ0 + .03) & (-v[:, 1] < BZ1 - .03); v[on_, 2] = np.maximum(v[on_, 2], F + .664);    # the mattress never looks through the sheet, nor the sheet through the duvet
    from mathutils.bvhtree import BVHTree
    ts_ = [BVHTree.FromPolygons([o.matrix_world @ v_.co for v_ in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]) for o in [dv] + q1 + q3]
    for i_ in np.flatnonzero(on_):
        for t_ in ts_:
            h_ = t_.ray_cast(Vector((float(v[i_, 0]), float(v[i_, 1]), TOP - .12)), Vector((0, 0, 1)), .6)[0]
            if h_ is not None: v[i_, 2] = min(v[i_, 2], h_.z - .012)
    setv(sh, v)
    tint(bl, (1, 1, 1), fleece); D.hollows(bl, fg_, gain=.78, depth=.020, k=34, low=.36, rim=.66); D.hollows(dv, g_, gain=.34, depth=.020, k=24, low=.62, rim=.74)   # less light down between the folds
    from mathutils.bvhtree import BVHTree   # the duvet never shows through the fleece: what would come through is pressed down
    for k_ in range(6):
        t_ = BVHTree.FromPolygons([v.co.copy() for v in bl.data.vertices], [tuple(p.vertices) for p in bl.data.polygons]); n_bad = 0
        for v in dv.data.vertices:
            h_ = t_.ray_cast(v.co + Vector((0, 0, -.10)), Vector((0, 0, 1)), .10)
            if v.co.z > TOP - .02 and h_[0] is not None and h_[1].z != 0 and t_.ray_cast(v.co + Vector((0, 0, .001)), Vector((0, 0, 1)), .5)[0] is None: v.co.z = h_[0].z - .012; n_bad += 1
        # and the middles of its faces
        for p in dv.data.polygons:
            c = p.center; h_ = t_.ray_cast(c + Vector((0, 0, -.06)), Vector((0, 0, 1)), .06)
            if c.z > TOP - .02 and h_[0] is not None and t_.ray_cast(c + Vector((0, 0, .001)), Vector((0, 0, 1)), .5)[0] is None:
                for i_ in p.vertices: dv.data.vertices[i_].co.z -= c.z - h_[0].z + .008
                n_bad += 1
        dv.data.update(); log("duvet through the fleece", n_bad)
        if not n_bad: break
    ix("cover", bl, dv); pivot(bpy.data.objects["cover"], BX, TOP, BZ); gone(hbx, fl)
    # beside it: a notebook, slippers
    b = tb(lin(232, 230, 222), .175, .014, .245, (0, .001, 0), bevel=.002); put(-8.02, F + .002, -3.30, 28, [b] + pic("teal", .178, .248, (0, .0165, 0), 0, -90))
    for s, ry in ((0, 8), (1, -14)): put(-8.72 + .15 * s, F + .003, -3.22 + .05 * s, ry + 180, [tint(soft("sole", .092, .022, .25, (0, 0, 0), linen, r=.012, n=(6, 2, 12), bulge=.003, wr=0), lin(222, 206, 192), linen), tint(sheet("toe", lambda u, v: (.050 * np.cos(pi * (1 - u)) * (1 - .25 * v ** 2), .018 + .052 * np.sin(pi * u) ** .8 * (1 - .55 * v ** 2), .005 + .115 * v), 12, 8, linen, (0, 0, .15, .12)), lin(206, 120, 128), linen)])
    for o in set(bpy.data.objects) - had:   # the whole bed stands a little nearer the window than it was made
        o.location.y -= BED_DZ
    bpy.context.view_layer.update()

# ---------------------------------------------------------------- the white french furniture
def stand(rx=0):
    """a small table with a bowed front, one drawer, an open shelf and curved legs. Built round the origin, front to +z. Returns its parts."""
    w, d, h = .50, .36, .62; o = []; t = np.linspace(-1, 1, 23); front = lambda x, g=0: d / 2 - .030 + g + .030 * np.cos(np.clip(x / (w / 2), -1, 1) * pi * 1.0) * 1. + .012 * np.cos(x / (w / 2) * pi * 3) * .5
    out = [(x * w / 2, front(x * w / 2, .012)) for x in t] + [(w / 2 + .004, 0), (w / 2 + .010, -d / 2)] + [(-w / 2 - .010, -d / 2), (-w / 2 - .004, 0)]; o.append(slab("top", out, .022, (0, h - .022, 0), paint, bevel=.007, seg=3)); o.append(slab("lip", [(x * .965, z * .955) for x, z in out], .012, (0, h - .034, 0), paint, bevel=.004))
    low = [(x * w * .47, front(x * w / 2, -.010)) for x in t] + [(w * .47, -d / 2 + .012), (-w * .47, -d / 2 + .012)]; o.append(slab("shelf", low, .018, (0, .175, 0), paint, bevel=.004)); o.append(slab("mid", low, .012, (0, .415, 0), paint, bevel=.003))
    for s in (-1, 1): o.append(box("side", .014, h - .21, d - .06, (s * (w / 2 - .022), .18, -.012), paint, bevel=.003))
    o.append(box("back", w - .05, h - .21, .010, (0, .18, -d / 2 + .016), paint, bevel=.002))
    dr = [(x * w * .41, front(x * w / 2, .002)) for x in t] + [(w * .41, .0), (-w * .41, .0)]; o.append(slab("drawer", dr, .135, (0, .438, 0), paint, bevel=.004)); o.append(slab("panel", [(x * .88, z + .0045 * (z > .02)) for x, z in dr], .100, (0, .4555, 0), paint, bevel=.004))
    ap = []; o.append(slab("apron", [(x * .92, z) for x, z in low], .030, (0, .147, 0), paint, bevel=.010))
    for sx in (-1, 1):
        for sz in (-1, 1): X, Z = sx * (w / 2 - .024), (front(w / 2 - .02) - .012 if sz > 0 else -d / 2 + .024); o.append(loft("leg", [(X + sx * a, y, Z + sz * a) for y, a in ((0, .010), (.012, .014), (.035, .006), (.08, -.004), (.13, .001), (.17, .006), (.24, .004), (h - .034, .0))], [(r, r) for r in (.012, .020, .015, .013, .018, .024, .020, .020)], paint, 10, power=.8))
    [tint(q, IVORY, paint) for q in o]; z = front(0, .008) + .005; pl = [cyl("pb", .014, .004, (0, .505, z), brass, rx=0, n=14, bevel=.001), tube("ring", [(.020 * cos(a), .490 + .020 * sin(a), z + .010) for a in np.linspace(0, 2 * pi, 9)[:-1]], .0028, brass, 6, True, res=3)]; tilt([pl[0]], 0, .505, z, rx=90); return o + pl, h, front

@part
def nightstand():
    o, h, fr = stand(); X, Z, R = -9.08, -6.02, 78; o += [tb(c, ww, hh, dd, (x, .194 + y, z), ry=r, bevel=.003) for c, ww, hh, dd, x, y, z, r in ((lin(196, 40, 66), .15, .022, .20, -.10, 0, .02, 8), (lin(60, 74, 110), .14, .026, .19, -.10, .023, .015, -6), (lin(222, 214, 196), .13, .016, .18, -.095, .050, .02, 14))]
    o += [tc(lin(30, 30, 34), .018, .085, (.11, .194, .05), n=14), tl(lin(206, 188, 160), [(.001, 0), (.034, 0), (.040, .02), (.040, .05), (.036, .052), (.034, .02), (.001, .008)], (.03, .194, .06), n=20)]
    bk = [tb(lin(196, 184, 160), .135, .020, .19, (0, 0, 0), bevel=.002)] + pic("cover", .137, .192, (0, .0208, 0), 0, -90); o += put(.115, h, -.035, -20, bk); o += put(.02, h, -.02, 34, [tb(lin(26, 26, 28), .040, .014, .13, (0, 0, 0), bevel=.005)] + [tb(lin(90, 92, 96), .006, .002, .006, (x, .0135, -.045 + .02 * k), bevel=0) for k in range(4) for x in (-.010, .010)])
    o += [tint(ball("bud", .019, (-.045, h + .018, -.06), paint, 2, (1, .95, 1)), lin(190, 150, 70), paint), tint(ball("bud", .012, (-.045, h + .044, -.058), paint, 2), lin(190, 150, 70), paint), tl(lin(244, 242, 238), [(.001, 0), (.024, 0), (.025, .012), (.022, .015), (.001, .015)], (.17, h, .085), n=20)]; put(X, F, Z, R, o)
    # the drawing leans on the wall; the clock keeps it company
    dr = pic("drawing", .20, .322, (0, .0, 0), 0, 0, WHITE, .018, .022); tilt(dr, 0, 0, 0, rx=-13); g = put(-9.205, F + h + .181, -6.145, 78, dr); ix("drawing", *g); pivot(bpy.data.objects["drawing"], -9.16, F + h, -6.145)
    ck = [tint(lathe("body", [(.001, -.030), (.036, -.030), (.046, -.022), (.050, .0), (.050, .010), (.046, .016), (.041, .014), (.040, .008)], (0, 0, 0), paint, 32), lin(196, 24, 40), paint)]; tilt(ck, 0, 0, 0, rx=90); ck += [tl(WHITE, [(.001, .044), (.018, .046), (.019, .058), (.014, .062), (.001, .062)], (0, 0, -.008), n=20)] + [tint(ball("ft", .008, (s * .026, -.046, 0), paint, 2), lin(150, 16, 30), paint) for s in (-1, 1)]; put(-8.925, F + h + .053, -5.855, 60, ck); ix("clock", *ck)
    dl = pic("dial", .080, .080, (0, 0, .0085), 0, 0); 
    # a round face from the square picture
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); x, y, a, b = A.CELLS["dial"]; V = [bm.verts.new((.040 * cos(t), 0, .040 * sin(t))) for t in np.linspace(0, 2 * pi, 28, endpoint=False)]; f = bm.faces.new(V); [setattr(l[uv], "uv", ((x + a * (.5 + .49 * l.vert.co.x / .040)) / 1024, 1 - (y + b * (.5 - .49 * l.vert.co.z / .040)) / 1024)) for l in f.loops]; f.normal_update(); f.normal.y > 0 and f.normal_flip(); gone(*dl); q = from_bm("clock_face", bm, art, (0, 0, .0105), smooth=False); put(-8.925, F + h + .053, -5.855, 60, [q]); ix("clock_face", q)
    # ironing board waiting behind, and the flex on the floor
    pts = [(x, .87 * y) for x, y in ((-.15, 0), (-.15, .62), (-.145, .75), (-.12, .88), (-.075, .97), (0, 1.0), (.075, .97), (.12, .88), (.145, .75), (.15, .62), (.15, 0))]; bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, 0, y)) for x, y in pts]); r = bmesh.ops.extrude_face_region(bm, geom=[f]); [setattr(v.co, "y", .035) for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6], offset=.012, segments=3, affect="EDGES"); uvbox(bm)
    ib = [tint(from_bm("iron", bm, quilt, (0, .06, 0)), lin(226, 232, 236), quilt)]; ib += [tc(lin(236, 236, 234), .008, .84, (s * .19, .02, -.05), n=8) for s in (-1, 1)] + [tc(BLACK, .011, .05, (s * .19, .86, -.05), n=8) for s in (-1, 1)]; tilt(ib, 0, 0, 0, rx=-5); put(-8.80, F, N + .16, 40, ib)
    tt(BLACK, [(-8.90, F + .30, N + .02), (-8.86, F + .05, N + .06), (-8.7, F + .006, -6.55), (-8.3, F + .006, -6.62), (-7.9, F + .006, -6.80), (-7.3, F + .006, -6.86), (-6.75, F + .008, -6.88)], .004, 6)

@part
def vanity():
    o, h, fr = stand(); o += [tint(tube("roll", [(-.13, .215, -.10), (-.11, .215, .10)], .026, matte, 12), lin(238, 236, 230), matte), tint(tube("roll", [(-.07, .212, -.10), (-.045, .212, .11)], .022, matte, 12), lin(220, 190, 170), matte), tl(lin(90, 60, 50), [(.001, 0), (.022, 0), (.024, .06), (.012, .08), (.012, .10), (.001, .10)], (.06, .193, .04), n=16), tl(lin(180, 200, 206), [(.001, 0), (.018, 0), (.020, .09), (.010, .10), (.001, .115)], (.12, .193, .02), n=16), tl(lin(60, 60, 66), [(.001, 0), (.016, 0), (.016, .12), (.001, .125)], (.10, .193, -.05), n=14)]
    # the arched mirror: a rope of leaves round it and a crest on top
    R_, y0 = .37, h + .004; ys = .46; arch = [(-R_, 0), (-R_, ys * .5), (-R_, ys)] + [(-R_ * cos(a), ys + R_ * 1.02 * sin(a)) for a in np.linspace(0, pi, 17)[1:-1]] + [(R_, ys), (R_, ys * .5), (R_, 0)]
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, 0, y)) for x, y in arch]); f.normal_update(); f.normal.y > 0 and f.normal_flip(); g = from_bm("glass", bm, mirror, (0, 0, .004), smooth=False); hc = lin(226, 220, 204); mr = [g]
    fr2 = [tube("fr", [(x, y, 0) for x, y in arch], .024, paint, 8, res=2), tube("fr", [(x * .945, y * .975 if y > ys else y, .016) for x, y in arch], .007, paint, 4, res=2), tube("fr", [(x * 1.055, ys + (y - ys) * 1.05 if y > ys else y, .004) for x, y in arch], .009, paint, 4, res=2)]
    P_ = np.array(arch); seg = np.r_[0, np.cumsum(np.hypot(*np.diff(P_, axis=0).T))]; k = 0
    for s in np.arange(.05, seg[-1] - .04, .048):   # little leaves laid along the rope
        x, y = np.interp(s, seg, P_[:, 0]), np.interp(s, seg, P_[:, 1]); x2, y2 = np.interp(s + .02, seg, P_[:, 0]), np.interp(s + .02, seg, P_[:, 1]); a = math.degrees(math.atan2(y2 - y, x2 - x)); l = ball("lf", .020, (0, 0, 0), paint, 1, (1.15, .42, .55)); l.matrix_world = Matrix.Translation(P(x, y, .020)) @ Matrix.Rotation(-math.radians(a + (24 if k % 2 else -24)), 4, "Y"); fr2.append(l); k += 1
    fr2.append(box("base", 2 * R_ + .10, .03, .05, (0, -.004, 0), paint, bevel=.008)); top = ys + R_ * 1.02
    def scroll(x, y, r, s, turns=1.35, a0=pi / 2, w0=.015):   # a curl that tapers inwards
        t = np.linspace(0, 1, 11); a = a0 - s * t * turns * 2 * pi; q = r * (1 - .78 * t); cx, cy = x, y - r; return [ball("sc", w0 * (1 - .45 * u), (cx + c * math.cos(b), cy + c * math.sin(b), .012 + .004 * u), paint, 1, (1.2, 1.2, .8)) for u, b, c in zip(t, a, q)]
    for s in (-1, 1):
        fr2 += scroll(s * .075, top + .070, .034, -s); fr2 += scroll(s * .155, top + .008, .026, -s); fr2.append(tube("br", [(s * .015, top + .02, .01), (s * .06, top + .075, .012), (s * .12, top + .040, .012), (s * .17, top + .004, .010), (s * .235, top - .075, .008)], .010, paint, 8, res=4))
        for q, (a, L) in enumerate(((20, .062), (48, .052), (74, .040))): l = ball("pl", L / 2, (0, 0, 0), paint, 2, (.42, 1.15, .32)); l.matrix_world = Matrix.Translation(P(s * (.012 + .018 * q), top + .078 - .010 * q, .016)) @ Matrix.Rotation(math.radians(s * a), 4, "Y") @ Matrix.Translation((0, 0, L * .42)); fr2.append(l)
    l = ball("pl", .036, (0, top + .108, .018), paint, 2, (.42, 1.2, .35)); fr2 += [l, ball("bd", .015, (0, top + .055, .026), paint, 2), ball("bd", .022, (0, top + .030, .016), paint, 2, (1.5, .8, .7))]; [tint(q, hc, paint) for q in fr2]; mr += fr2; tilt(mr, 0, 0, 0, rx=-10); put(0, y0, -.158, 0, mr)
    tv = [box("tv", .74, .44, .022, (0, .004, 0), screen, bevel=.004), tb(lin(16, 16, 18), .75, .45, .020, (0, 0, -.010), bevel=.006), tb(lin(30, 30, 32), .20, .012, .10, (0, -.002, -.02), bevel=.003)]; tilt(tv, 0, 0, 0, rx=-9); put(.035, h + .004, -.055, 0, tv)
    o += mr + tv; put(-5.555, F, -6.445, -45, o); ix("arch_mirror", g)   # bedroom.js lays a live reflection over it
    # white bin with a dark lid, the little projector on it
    b = [tint(soft("bin", .33, .56, .29, (0, .02, 0), paint, r=.05, n=(10, 8, 10), bulge=.002, wr=0), WHITE, paint), tint(soft("lid", .345, .045, .305, (0, .575, 0), paint, r=.02, n=(10, 3, 10), bulge=.004, wr=0), lin(34, 32, 34), paint), *[tint(ball("w", .012, (x, .012, z), paint, 1), BLACK, paint) for x in (-.11, .11) for z in (-.09, .09)]]; put(-6.17, F, N + .19, -8, b)
    p = [tint(soft("proj", .25, .19, .20, (0, 0, 0), paint, r=.018, n=(8, 5, 6), bulge=.002, wr=0), lin(232, 232, 230), paint), tb(lin(172, 172, 174), .252, .110, .150, (-.002, .012, .0), bevel=.012), tint(cyl("lens", .030, .010, (.126, .10, 0), paint, rz=-90, n=20), lin(20, 20, 26), paint), tb(lin(40, 40, 44), .05, .012, .003, (.05, .150, .1), bevel=.001)]; put(-6.15, F + .622, N + .19, 24, p)

@part
def tall_mirror():
    m = next(q for q in PLAN["mirrors"] if q["id"] == "m_bed"); w, h = m["w"], m["h"]; o = [box("fr", w + .024, .012, .022, (0, s * (h / 2 + .006), -.004), gold, bevel=.003, base=False) for s in (-1, 1)] + [box("fr", .012, h, .022, (s * (w / 2 + .006), 0, -.004), gold, bevel=.003, base=False) for s in (-1, 1)] + [tb(lin(150, 130, 100), w, h, .006, (0, 0, -.012), bevel=0, base=False)]
    o += pic("kaleido", .165, .2175, (.012, h / 2 - .150, .005), 0, 0); r = o[-1]; tilt([r], .012, h / 2 - .12, 0, rz=-3)
    M = Matrix.Translation(P(*m["at"])) @ Matrix.Rotation(math.radians(m["yaw"]), 4, "Z") @ Matrix.Rotation(-math.radians(m["tilt"]), 4, "X")
    for q in o: q.matrix_world = M @ q.matrix_world
    bpy.context.view_layer.update()

@part
def pink_table():
    c, w, d, h = lin(228, 160, 142), .64, .335, .50; t = np.linspace(-pi / 2, pi / 2, 13); st = lambda k: [(w / 2 - d / 2 + d / 2 * cos(a) * k, d / 2 * sin(a) * k) for a in t] + [(-w / 2 + d / 2 - d / 2 * cos(a) * k, -d / 2 * sin(a) * k) for a in t]
    o = [slab("top", st(1), .026, (0, h - .026, 0), paint, bevel=.007, seg=3), slab("low", st(.86), .018, (0, .20, 0), paint, bevel=.005), *[loft("leg", [(sx * (w / 2 - .115 + .020 * (1 - y / h)), y, sz * (d / 2 - .055 + .016 * (1 - y / h))) for y in (-.006, .012, .16, .19, .23, .26, .36, .385, .40, .42, h - .024)], [.012, .013, .020, .024, .024, .019, .024, .017, .025, .020, .024], paint, 12, cap=False) for sx in (-1, 1) for sz in (-1, 1)]]
    [tint(q, c, paint) for q in o]
    b = [tl(lin(22, 20, 22), [(.001, 0), (.024, 0), (.026, .01), (.026, .075), (.013, .092), (.013, .100), (.016, .101), (.016, .122), (.001, .124)], (-.075, h, .07), n=20), tint(lathe("lb", [(.0265, .018), (.0265, .062)], (-.075, h, .07), paint, 20), lin(120, 118, 116), paint), tl(lin(162, 206, 200), [(.001, .004), (.026, .003), (.030, .012), (.031, .068), (.029, .071), (.027, .066), (.026, .014), (.001, .010)], (.005, h, .085), n=26), tl(lin(240, 238, 232), [(.001, 0), (.023, 0), (.025, .006), (.025, .068), (.018, .078), (.019, .080), (.019, .100), (.001, .102)], (.235, h, -.02), n=22),
         tl(lin(56, 66, 74), [(.001, 0), (.022, 0), (.024, .01), (.024, .07), (.010, .09), (.010, .13), (.001, .132)], (-.15, h, -.03), n=18), lathe("gb", [(.001, .002), (.018, .002), (.020, .01), (.020, .04), (.009, .052), (.009, .062)], (-.195, h, .03), glass, 16), tc(gold and lin(214, 170, 90), .010, .012, (-.195, h + .062, .03), n=12), tint(ball("st", .012, (-.215, h + .009, .085), paint, 2, (1.2, .7, 1)), lin(236, 190, 120), paint), tc(lin(202, 180, 140), .030, .004, (.11, h, .065), n=20), tint(tube("ch", [(.09, h + .006, .055), (.115, h + .007, .07), (.135, h + .006, .05), (.15, h + .003, .075), (.175, h + .003, .06)], .0022, paint, 5), lin(200, 196, 188), paint)]
    f1 = pic("photo", .105, .135, (0, .075, 0), 0, 0, lin(206, 164, 122), .013, .014); tilt(f1, 0, 0, 0, rx=-14); f2 = pic("photo2", .075, .095, (0, .055, 0), 0, 0, lin(232, 222, 206), .010, .012); tilt(f2, 0, 0, 0, rx=-14); b += put(.03, h + .004, -.055, 6, f1) + put(.145, h + .003, -.075, -16, f2)
    bk = [tb(cc, ww, hh, dd, (x, y, 0), ry=r, bevel=.003) for cc, ww, hh, dd, x, y, r in ((lin(222, 206, 190), .20, .024, .15, -.06, .218, 5), (lin(150, 70, 84), .19, .020, .14, -.06, .243, -7))] + [tint(tube("tw", [(.10, .245, -.05), (.10, .245, .05)], .030, linen, 12), lin(214, 226, 222), linen), tint(tube("tw", [(.165, .243, -.045), (.165, .243, .05)], .027, linen, 12), lin(238, 224, 212), linen)]
    put(-5.425, F, -3.33, -90, o + b + bk)
    # the tall white bin by the wall, with a sketch pad of red marks left on it to dry
    q = loft("pail", [(0, y, 0) for y in (-.006, .008, .03, .30, .50, .525, .53)], [(.124, .098), (.128, .102), (.130, .104), (.142, .114), (.150, .122), (.150, .122), (.142, .114)], paint, 28, cap=False, power=.42); tint(q, WHITE, paint); sl = [tb(lin(190, 190, 192), .07, .004, .002, (0, .33 + .018 * k, .1165 + .0006 * k), bevel=0) for k in range(5)]
    pad = [tb(lin(228, 220, 204), .40, .018, .295, (0, .535, .02), bevel=.002, ry=0), tb(lin(120, 96, 74), .402, .003, .297, (0, .532, .02), bevel=0)] + pic("ink", .387, .291, (0, .5545, .02), 0, -90) + [tint(tube("sp", [(.196 + .010 * cos(a), .545 + .011 * sin(a), -.115 + .0145 * k) for a in np.linspace(0, 2 * pi, 6)[:-1]], .0012, brass, 2, True, res=1), BLACK, paint) for k in range(20)]; tilt(pad, 0, .53, 0, rz=2); put(-5.27, F, -3.99, -84, [q] + sl + pad)

@part
def garland():
    """threads of cream paper butterflies and dark beads, turning by the door"""
    o = []; r = np.random.default_rng(6); wing = np.array([(0, 0), (.012, .016), (.030, .026), (.042, .020), (.038, .004), (.026, -.004), (.034, -.014), (.028, -.028), (.014, -.022), (0, -.006)])
    for i, (x, z, L) in enumerate(((-7.60, -1.80, 1.00), (-7.68, -1.86, .74), (-7.76, -1.79, 1.14), (-7.85, -1.87, .60), (-7.92, -1.80, .88))):
        o.append(tt(lin(206, 196, 176), [(x, CEIL, z), (x + .003, CEIL - L / 2, z), (x, CEIL - L, z)], .0009, 4, res=1, m=matte)); y = CEIL - .10 - .05 * (i % 2)
        while y > CEIL - L:
            if r.random() < .24: o.append(tint(ball("bd", r.uniform(.006, .010), (x, y, z), matte, 1), lin(*(((44, 36, 34), (150, 104, 60), (196, 170, 120))[int(r.integers(3))])), matte)); y -= .055; continue
            k = r.uniform(.95, 1.45); fold, turn, lean = r.uniform(.35, 1.0), r.uniform(0, 2 * pi), r.uniform(-.5, .5); bm = bmesh.new()
            for s in (-1, 1): q = [Vector((s * a * k * cos(fold), a * k * sin(fold), b * k)) for a, b in wing]; bm.faces.new([bm.verts.new(p) for p in (q if s > 0 else q[::-1])])
            b = from_bm("bf", bm, matte, smooth=False); b.matrix_world = Matrix.Translation(P(x, y, z)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(lean, 4, "X"); tint(b, lin(*(((246, 238, 218), (240, 226, 196), (250, 244, 232))[int(r.integers(3))])), matte); o.append(b); y -= r.uniform(.085, .125)
    o.append(tt(lin(150, 112, 74), [(-7.96, CEIL - .02, -1.83), (-7.75, CEIL - .012, -1.83), (-7.56, CEIL - .02, -1.83)], .006, 6, m=matte)); g = ix("garland", *o); pivot(g, -7.76, CEIL, -1.83)

# ---------------------------------------------------------------- the closet: x -6.35..-5.07, z -2.3..-1.67, open to the north
def garment(name, col, m=None, L=.66, hw=.205, th=.020, sl=.52, seed=1, neck=.070, flare=1.0, open_=.0, wave=1.):
    """a top on a hanger, its neck at the origin: flat cloth, front and back moving as one in long vertical folds, sleeves hanging from the shoulder ends"""
    m = m or linen; r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, 8)
    def fall(p):   # the folds: nothing at the shoulders, deep at the hem; the whole thing also turns a little
        x, y = p[:, 0], p[:, 1]; g = np.clip(-(y + .07) / .40, 0, 1) ** .9 * wave; z = g * (.017 * np.sin(x * 31 + ph[0] + .8 * np.sin(y * 5 + ph[1])) + .010 * np.sin(x * 57 + ph[2] - y * 4) + .008 * np.sin(y * 8 + ph[3])); q = p.copy(); q[:, 2] += z + .0035 * np.sin(y * 38 + x * 24 + ph[4]) * np.clip(-y / .1, 0, 1); q[:, 0] += .008 * g * np.sin(y * 13 + ph[5]); q[:, 1] += .006 * g * np.sin(x * 22 + ph[6]); return q
    ys = [0, -.010, -.028, -.050, -.080, -.12, -.17] + list(np.linspace(-.23, -L, 9)); d = [-y for y in ys]; half = np.interp(d, [0, .010, .05, .085, .13, .24, L], [neck, neck + .012, hw * .70, hw * .93, hw * .98, hw * .92, hw * .95 * flare]); dep = np.interp(d, [0, .03, .10, .22, L], [.034, .020, th * .9, th, th * .75])
    out = [loft("g", [(0, y, 0) for y in ys], list(zip(half, dep)), m, 40, cap=False, power=.72)]
    if m is not knit: out.append(loft("co", [(0, y, 0) for y in (-.004, .010, .024, .020, .004)], [(neck * k, .036 * k) for k in (1.02, .98, .90, 1.06, 1.18)], m, 24, cap=False, power=.85))
    for s in (-1, 1):
        if not sl: break
        k = np.linspace(0, 1, 13); X = np.interp(k, [0, .10, .35, 1], [hw * .80, hw * .97, hw * 1.03, hw * .98]); Y = np.interp(k, [0, .10, 1], [-.060, -.105, -.105 - sl]); R = np.interp(k, [0, .10, .5, .90, .93, 1], [.030, .056, .050, .036, .042, .040]); out.append(loft("s", [(s * x, y, .016 * s * k_ ) for x, y, k_ in zip(X, Y, k)], [(q, .017 + .004 * sin(9 * k_ + ph[7])) for q, k_ in zip(R, k)], m, 14, cap=False, power=.85))
    for o in out:
        bent(o, fall)
        for p in o.data.polygons:
            for l in p.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; o.data.uv_layers.active.data[l].uv = ((c.x * 1.3 + .5, 1 + c.z / .68 * .98) if m is knit else (c.x, c.z))
        tint(o, col if m is not knit else (1, 1, 1), m)
        if m is not knit: mod(o, "DECIMATE", ratio=.48)   # the stripes need every ring
    return out
def hanger(col=lin(224, 164, 150)): return [tt(col, [(-.19, -.075, 0), (-.10, -.030, 0), (-.012, .008, 0), (.012, .008, 0), (.10, -.030, 0), (.19, -.075, 0), (.186, -.088, 0), (0, -.092, 0), (-.186, -.088, 0)], .0065, 5, True, res=1), tube("hk", [(0, .008, 0), (0, .035, 0), (.016, .050, 0), (.018, .075, 0), (0, .088, 0), (-.017, .076, 0)], .0022, brass, 4, res=1)]
def hung(x, objs, ry, h=None, z=None): put(x, RY - .072, RZ if z is None else z, ry, hanger() + objs)
RY, RZ, SH = F + 1.66, -1.96, F + 1.74; CX0, CX1, CZ = -6.35, -5.07, -2.30; DIV = -5.56
def basket_wire(x, y, z, w, d, h):
    o = []; c = lin(228, 228, 226)
    for k in np.linspace(0, 1, 4): e = .92 + .08 * k; o.append(tt(c, [(x + a * w / 2 * e, y + .005 + k * h, z + b * d / 2 * e) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .0022, 4, True, res=1))
    for a in np.linspace(-1, 1, 7): [o.append(tt(c, [(x + a * w / 2 * .92, y + .005, z + s * d / 2 * .92), (x + a * w / 2, y + h, z + s * d / 2)], .0016, 4, res=1)) for s in (-1, 1)]
    for a in np.linspace(-1, 1, 6): [o.append(tt(c, [(x + s * w / 2 * .92, y + .005, z + a * d / 2 * .92), (x + s * w / 2, y + h, z + a * d / 2)], .0016, 4, res=1)) for s in (-1, 1)]
    return o
@part
def closet():
    top = CEIL - .004; w = CX1 - CX0
    box("wa", .035, top - F, -1.675 - CZ, (CX0 + .0175, F, (CZ - 1.675) / 2), wall, bevel=.003); box("wb", w, top - F - 2.08, .035, ((CX0 + CX1) / 2, F + 2.08, CZ + .0175), wall, bevel=.003); [tb(WHITE, .06, 2.11, .012, (x, F, CZ - .005), bevel=.003) for x in (CX0 + .030, CX1 - .032)]; tb(WHITE, w, .065, .012, ((CX0 + CX1) / 2, F + 2.075, CZ - .005), bevel=.003); tb(WHITE, w - .08, .012, .05, ((CX0 + CX1) / 2, F + 2.066, CZ + .04), bevel=.002)
    box("dv", .024, 1.74, .56, (DIV, F, -1.955), wall, bevel=.002); D = .40; zs = S - D / 2 - .004; tb(WHITE, w - .04, .020, D, ((CX0 + CX1) / 2 + .01, SH, zs), bevel=.003); tb(WHITE, .02, .07, D, (CX0 + .047, SH - .07, zs), bevel=.002)
    ex, ew = (DIV + CX1) / 2 + .005, CX1 - DIV - .03; Y1, Y2, Y3 = F + .40, F + .84, F + 1.28; [tb(WHITE, ew, .018, D + .06, (ex, y, zs - .03), bevel=.003) for y in (Y1, Y2, Y3)]
    tint(cyl("rod", .016, DIV - CX0 - .04, (CX0 + .035, RY, RZ), paint, rz=-90, n=14), lin(150, 146, 140), paint)
    fl = floor_(); bk = box("bk", 2, 2.4, .04, (-5.7, F, S + .018), matte, bevel=0); xw = box("xw", .04, 1.7, .6, (DIV - .004, F, -1.96), matte, bevel=0)
    # east side: baskets of bright things and a hen on the top shelf
    for (y, cs, sd) in ((Y1 + .018, ((112, 52, 150), (214, 44, 120), (240, 232, 90)), 1), (Y2 + .018, ((226, 208, 60), (228, 54, 140), (110, 28, 58)), 4)):
        basket_wire(ex, y, zs - .02, ew - .05, .34, .16); hb = box("hb", ew - .06, .012, .33, (ex, y, zs - .02), matte, bevel=0); wl = [box("wl", .01, .30, .34, (ex + s * (ew - .055) / 2, y, zs - .02), matte, bevel=0) for s in (-1, 1)] + [box("wl", ew, .30, .01, (ex, y, zs - .02 + s * .17), matte, bevel=0) for s in (-1, 1)]; prev = [hb] + wl + [bk]
        for k, c in enumerate(cs): o = drop(f"bright{sd}{k}", lin(*c), ex + (.05, -.05, .02)[k], y + .15 + .10 * k, zs - .03 + (0, -.02, -.06)[k], .58, .62, prev, sd * 7 + k, (22, 22), .50, 30, ver=1, thin=.5); prev.append(o)
        gone(hb, *wl)
    [tint(soft("fo", ew - .10, .035, .26, (ex + .01 * s, Y3 + .018 + .037 * k, zs - .02), linen, r=.016, n=(6, 2, 6), bulge=.004, wr=.003, seed=k + 3, ry=2 * s), lin(*c), linen) for k, (c, s) in enumerate((((60, 84, 120), 1), ((226, 214, 196), -1), ((178, 92, 74), 1), ((120, 150, 140), -1), ((236, 228, 216), 1)))]
    [tint(soft("fo", ew - .11, .032, .24, (ex, F + .004 + .034 * k, zs - .04), linen, r=.015, n=(6, 2, 6), bulge=.004, wr=.003, seed=k + 13), lin(*c), linen) for k, c in enumerate(((40, 44, 58), (92, 70, 90), (206, 190, 176), (150, 50, 66)))]; tint(soft("bg", ew - .09, .13, .30, (ex, F + .15, zs - .03), linen, r=.04, n=(9, 5, 9), bulge=.012, wr=.006, seed=22), lin(30, 30, 34), linen)
    hx, hy, hz = ex, SH + .020, -1.88; T0, T1 = lin(196, 160, 106), lin(140, 100, 58); hen = [loft("hen", [(0, y, z) for y, z in ((.0, 0), (.02, 0), (.06, -.004), (.10, -.002), (.135, .010), (.165, .034), (.20, .050), (.235, .058), (.262, .060), (.275, .060))], [(a, b) for a, b in ((.075, .095), (.092, .122), (.104, .142), (.102, .140), (.084, .112), (.052, .066), (.036, .044), (.034, .040), (.026, .030), (.008, .010))], matte, 20)]; tint(hen[0], T0, matte)
    for k, y in enumerate(np.linspace(.012, .150, 9)): rx, rz = np.interp(y, [0, .02, .06, .10, .135, .165], [.075, .092, .104, .102, .084, .052]) + .002, np.interp(y, [0, .02, .06, .10, .135, .165], [.095, .122, .142, .140, .112, .066]) + .002; cz = np.interp(y, [.06, .10, .135, .165], [-.004, -.002, .010, .034]); hen.append(tt(T1 if k % 2 else lin(220, 190, 140), [(rx * cos(a), y, cz + rz * sin(a)) for a in np.linspace(0, 2 * pi, 11)[:-1]], .0055, 4, True, m=matte, res=2))
    hen += [tint(ball("cm", .020, (0, .275 + .012 * (k == 1), .040 + .020 * k), matte, 1, (.35, 1.1, .8)), lin(206, 30, 34), matte) for k in range(3)] + [tint(ball("wt", .012, (0, .215, .102), matte, 1, (.5, 1.4, .6)), lin(206, 30, 34), matte), tint(cyl("bk", .010, .032, (0, .240, .092), matte, r2=.001, rx=90, n=8, bevel=0), lin(226, 170, 60), matte)] + [tint(ball("ey", .005, (s * .030, .250, .074), matte, 1), BLACK, matte) for s in (-1, 1)] + [tint(ball("tl", .05, (.012 * k, .15 + .02 * abs(k), -.135), matte, 1, (.22, 1.2, .7)), T1 if k else T0, matte) for k in (-1, 0, 1)]
    put(hx, hy, hz, 180 - 28, hen)
    # top shelf, west side: a jersey, something pink, a sun cap, two shaped plywood boards
    sb = box("sb", 1, .012, D, (-5.95, SH + .008, zs), matte, bevel=0); hu = ball("hu", .07, (-5.76, SH + .04, zs), matte, 2, (1, .8, 1)); drop("navy", lin(20, 20, 34), -5.755, SH + .16, zs - .02, .40, .44, [sb, hu, bk], 41, (22, 22), .55, 28); hu2 = ball("hu", .045, (-5.95, SH + .04, zs - .06), matte, 2, (1, 1, 1)); drop("pinkcap", lin(226, 40, 118), -5.95, SH + .13, zs - .07, .26, .28, [sb, hu2, bk], 43, (16, 16), .62, 26); gone(hu, hu2); vz = [tint(ball("cap", .075, (0, .020, 0), linen, 3, (1, .62, 1)), lin(236, 196, 120), linen), tint(sheet("peak", lambda u, v: ((.078 + .075 * v) * np.cos(pi * (.08 + .84 * u)) * (1 - .10 * v), .030 - .020 * v + .012 * np.sin(pi * u), (.078 + .075 * v) * np.sin(pi * (.08 + .84 * u))), 14, 5, linen, (0, 0, .2, .1)), lin(238, 170, 176), linen)]; put(-6.075, SH + .018, zs - .055, 196, vz)
    bn = lin(226, 196, 160)
    for k, (x, z, ry) in enumerate(((-6.165, -1.845, 24), (-6.185, -1.785, 30))): q = [(-.105, 0), (-.125, .05), (-.12, .14), (-.085, .22), (-.085, .30), (-.05, .37), (0, .385), (.05, .37), (.085, .30), (.085, .22), (.12, .14), (.125, .05), (.105, 0)]; bm = bmesh.new(); f = bm.faces.new([bm.verts.new((a, 0, b)) for a, b in q]); r = bmesh.ops.extrude_face_region(bm, geom=[f]); [setattr(v.co, "y", .012) for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6], offset=.004, segments=2, affect="EDGES"); uvbox(bm); o = tint(from_bm("ply", bm, paint), bn, paint); tilt([o], 0, 0, 0, rx=-9); put(x, SH + .021, z, 180 + ry, [o])
    # on the rail
    e = hanger(); put(-5.68, RY - .072, RZ, 106, e)
    sw = put(-5.90, RY - .072, RZ, 180 - 64, hanger() + garment("sw", None, knit, .60, .20, .034, .50, 3, neck=.07, wave=.6)); ix("sweater", *sw); pivot(bpy.data.objects["sweater"], -5.90, RY + .016, RZ)
    [put(-5.985 - .021 * k, RY - .072, RZ + .004 * (k % 2), 90 + 5 * (k % 3), hanger()) for k in range(6)]
    for x, c, kw, ry in ((-6.020, (240, 240, 240), dict(L=.66, sl=.50, seed=5), 97), (-6.128, (206, 212, 228), dict(L=.72, sl=.54, seed=7, flare=1.10), 80), (-6.186, (222, 226, 234), dict(L=.80, sl=.0, seed=9, flare=1.2, hw=.17), 94), (-6.246, (230, 200, 194), dict(L=.64, sl=.46, seed=11), 87)): put(x, RY - .072, RZ, ry, hanger() + garment("g", lin(*c), **kw))
    # white chest of drawers with its pile, a dark suitcase beside it
    dx, dz, dw, dd, dh = -5.862, -1.905, .52, .40, .46; ch = [box("c", dw, dh - .09, dd, (0, .07, 0), paint, bevel=.004), box("ct", dw + .030, .020, dd + .025, (0, dh - .020, .006), paint, bevel=.007, seg=3), box("cb", dw + .022, .030, dd + .020, (0, .062, .005), paint, bevel=.008)] + [box("dr", dw - .06, .140, .014, (0, .105 + .158 * k, dd / 2 + .004), paint, bevel=.005) for k in (0, 1)] + [box("dp", dw - .11, .098, .010, (0, .126 + .158 * k, dd / 2 + .011), paint, bevel=.005) for k in (0, 1)] + [loft("ft", [(s * (dw / 2 - .035 + a), y, dd / 2 - .035 + a) for y, a in ((0, .012), (.02, .014), (.045, .004), (.075, 0))], [(.022, .022), (.028, .028), (.024, .024), (.036, .036)], paint, 10, power=.7) for s in (-1, 1)]; [tint(q, WHITE, paint) for q in ch]
    for k in (0, 1):
        y = .176 + .158 * k; z = dd / 2 + .022; ch += [ball("bw", .017, (s * .034, y + .004, z), brass, 1, (1.5, .75, .25)) for s in (-1, 1)] + [ball("bw", .017, (0, y + .008, z), brass, 1, (1.1, 1.0, .25)), tube("bh", [(-.036, y + .004, z + .004), (-.030, y - .016, z + .014), (0, y - .022, z + .018), (.030, y - .016, z + .014), (.036, y + .004, z + .004)], .0032, brass, 6, res=2)]
    ch += [ball("bw", .009, (0, .255, dd / 2 + .010), brass, 1, (1.4, .8, .4))]; put(dx, F, dz, 180, ch); db = box("db", dw + .03, .06, dd + .03, (dx, F + dh - .06, dz), matte, bevel=0); hu = ball("hu", 1, (dx, F + dh + .02, dz + .05), matte, 2, (.17, .16, .12)); xs = box("xs", .04, .70, .5, (-6.135, F, -1.90), matte, bevel=0); prev = [db, hu, bk, xw, xs, fl]
    for k, (nm, c, x, z, w_, d_, sd) in enumerate((("plum", (112, 48, 58), dx - .06, dz + .02, .76, .72, 51), ("print", (206, 186, 172), dx + .08, dz - .06, .54, .56, 53), ("greyknit", (74, 88, 96), dx - .06, dz + .03, .60, .62, 55), ("tealtop", (12, 132, 136), dx + .05, dz + .04, .64, .62, 57), ("maroon", (128, 62, 70), dx - .07, dz - .05, .42, .58, 59))): o = drop(nm, lin(*c), x, F + dh + .28 + .05 * k, z, w_, d_, prev, sd, (24, 24), .55, 32); prev.append(o)
    gone(hu, sb, xs); cs = [tint(soft("case", .15, .60, .40, (0, .03, 0), linen, r=.04, n=(5, 12, 9), bulge=.006, wr=.002, seed=61), lin(26, 30, 40), linen), tint(tube("zip", [(.078, .08, .16), (.078, .58, .16), (.078, .58, -.16), (.078, .08, -.16)], .004, paint, 5, res=1), lin(90, 92, 98), paint), tt(lin(20, 20, 22), [(0, .62, -.08), (0, .665, -.07), (0, .665, .07), (0, .62, .08)], .009, 8, res=2)]; put(-6.228, F, -1.90, 0, cs)
    # a jumper dropped on the way out; and the same one folded (hidden until someone picks it up)
    hu = ball("hu", 1, (-5.90, F, -2.52), matte, 2, (.11, .06, .10)); o = drop("jumper", lin(214, 132, 64), -5.90, F + .20, -2.52, .60, .66, [fl, hu], 71, (30, 30), .50, 34, ver=1); LIGHT.pop(); mod(o, "DECIMATE", ratio=.22); ix("jumper_heap", o); gone(hu)
    fo = [tint(soft("jf", ew - .12, .030, .25, (ex, Y3 + .018 + .037 * 5 + .032 * k, zs - .03), linen, r=.014, n=(6, 2, 6), bulge=.004, wr=.003, seed=80 + k), lin(214, 132, 64), linen) for k in range(2)]; ix("jumper_fold", *fo); bpy.data.objects["jumper_fold"]["hide"] = 1
    # a scarf on a hook at the closet's side, and the same scarf worn
    sx, sz, sy = CX0 - .022, -2.06, F + 1.50; SC = lin(40, 128, 134); a = lambda s: sheet("sc", lambda u, v: (sx - .012 - .008 * np.sin(u * 14 + v * 6 + s) - .012 * (v < .1), sy + .03 - .012 * np.abs(u - .5) - (.60 + .10 * s) * v, sz + s * .035 + (u - .5) * (.05 + .075 * np.sqrt(v))), 10, 22, linen, (0, 0, .4, 1.4)); q = [a(-.6), a(.7)]; [tint(k, SC, linen) for k in q]; q += [tc(lin(170, 160, 150), .006, .05, (sx + .012, sy + .03, sz), rz=90, n=8, bevel=.001)]; ix("scarf_hung", *q)
    t = np.linspace(0, 2 * pi, 27)[:-1]; ring = lambda rr, y0, ww, ph: sheet("rg", lambda u, v: ((rr + ww * np.cos(v * 2 * pi) * (1 + .22 * np.sin(u * 2 * pi * 5 + ph))) * np.sin(u * 2 * pi), y0 + .012 * np.sin(u * 2 * pi + ph) + .026 * np.sin(v * 2 * pi), (rr * 1.05 + ww * np.cos(v * 2 * pi) * (1 + .22 * np.sin(u * 2 * pi * 5 + ph))) * np.cos(u * 2 * pi)), 36, 8, linen, (0, 0, .9, .3)); wn = [ring(.088, .012, .020, .5), ring(.094, -.020, .022, 2.4)]
    for s in (-1, 1): wn.append(sheet("tl", lambda u, v: (s * .030 + (u - .5) * (.045 + .05 * v) + .006 * np.sin(v * 9 + s), -.03 - (.26 + .05 * s) * v, .118 + .022 * np.sin(np.minimum(v * 2.2, 1) * pi * .5) + .005 * np.sin(u * 16 + v * 5)), 8, 16, linen, (0, 0, .2, .4)))
    [tint(k, SC, linen) for k in wn]; w_ = ix("scarf_worn", *wn); pivot(w_, 0, 0, 0); w_["hide"] = 1; w_.location = P(-5.70, F + .02, -1.80); w_.scale = (.01,) * 3; gone(db, bk, xw, fl)

@part
def bits():
    # the rainbow-topped toy bag by the east wall, under the window
    b = [tint(soft("bag", .34, .26, .30, (0, 0, 0), linen, r=.06, n=(12, 7, 11), bulge=.020, wr=.007, seed=91), lin(24, 26, 52), linen)]; cs = ((226, 40, 44), (244, 140, 30), (248, 220, 50), (60, 180, 80), (40, 120, 220), (130, 60, 170)); 
    for k in range(6):
        a0, a1 = k * pi / 3, (k + 1) * pi / 3; b.append(tint(sheet("ln", lambda u, v, a0=a0, a1=a1: ((.175 * v) * np.cos(a1 + (a0 - a1) * u), .262 + .055 * np.cos(v * pi / 2) + .004 * np.sin(u * 9 + v * 11), (.155 * v) * np.sin(a1 + (a0 - a1) * u)), 6, 6, linen, (0, 0, .2, .2)), lin(*cs[k]), linen))
    b += [tint(tube("hd", [(-.10, .22, .15), (-.07, .30, .19), (.07, .30, .19), (.10, .22, .15)], .009, linen, 8), lin(206, 40, 50), linen)]; put(-5.33, F + .003, -5.10, -78, b)
    tb(WHITE, .075, .115, .006, (-6.95, F + .30, N + .003), bevel=.003); tb(WHITE, .026, .026, .024, (E - .022, .434, -4.60), bevel=.005); tt(lin(236, 234, 228), [(E - .034, .447, -4.60), (E - .050, .43, -4.602), (E - .052, F + .20, -4.615), (E - .062, F + .075, -4.635), (E - .085, F + .022, -4.645), (E - .125, F + .0105, -4.652), (E - .20, F + .0095, -4.640), (E - .34, F + .0095, -4.585), (E - .50, F + .0095, -4.525), (E - .72, F + .0095, -4.500), (E - .98, F + .0095, -4.462), (-6.32, F + .0095, -4.385), (-6.56, F + .0095, -4.342), (-6.80, F + .0095, -4.262), (-6.98, F + .0095, -4.165), (-7.09, F + .0105, -4.05), (-7.12, F + .013, -3.99)], .0035, 6); put(-7.10, F + .002, -3.93, 12, [tb(WHITE, .05, .032, .20, (0, 0, 0), bevel=.006)])

def lean():   # no picture, no texture coordinates to store
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and not o.get("context") and o.data.uv_layers and not any(n.type == "TEX_IMAGE" for m in o.data.materials if m for n in m.node_tree.nodes): [o.data.uv_layers.remove(u) for u in list(o.data.uv_layers)]
VIEWS = {"door": ((-7.0, 1.62, -1.55), (-7.25, .95, -5.6), 74, "h313"), "bed": ((-8.05, 1.80, -2.75), (-7.85, .72, -5.3), 80, "f157"), "bed2": ((-7.65, 1.65, -3.35), (-7.05, .82, -5.6), 74, "f159"), "stand": ((-7.75, 1.68, -4.1), (-8.75, .92, -5.9), 68, "f163"), "vanity": ((-7.75, 1.68, -3.95), (-6.35, 1.0, -5.85), 74, "f165"), "table": ((-6.95, 1.6, -4.15), (-5.4, .72, -3.45), 72, "f169"), "closet": ((-6.12, 1.55, -3.25), (-5.88, 1.02, -1.9), 76, "f173"), "closet2": ((-5.75, 1.4, -3.35), (-5.55, .95, -1.9), 76, "f170"), "low": ((-6.5, 1.55, -3.2), (-8.6, .75, -4.7), 60, "f162")}
if __name__ == "__main__":
    slim()
    if "export" in ARGS:
        from contact import contact
        lean(); contact([("pink", F + .50, -5.425 - .17, -5.425 + .17, -3.33 - .33, -3.33 + .33), ("stand", F + .62, -9.08 - .22, -9.08 + .24, -6.02 - .27, -6.02 + .27), ("vanity", F + .62, -5.555 - .32, -5.555 + .32, -6.445 - .32, -6.445 + .32)], window=(1, -.2), static=("arch_mirror", "clock", "clock_face"), size=512); finish(quality=74)
    if "preview" in ARGS:
        context("shell"); [o.hide_set(False) for o in bpy.data.objects]
        for o in bpy.data.objects:
            if o.get("hide") and "tucked" not in ARGS: o.hide_render = True
            if "tucked" in ARGS and o.name == "cover_tucked": o.location = P(BX, TOP, BZ); o.scale = (1,) * 3
            if "tucked" in ARGS and o.name == "cover": o.hide_render = True
        if "lamp" in ARGS:   # a soft light from the two windows, to judge shapes by
            for k_, (x, y, z, rx, ry, w_) in enumerate(((-7.4, 1.65, -6.85, 90, 0, 2.2), (-5.12, 1.65, -6.0, 90, -90, 1.1))): l_ = bpy.data.lights.new("w", "AREA"); l_.energy = 11 if k_ else 8; l_.size = w_; l_.color = (1, .93, .84) if k_ else (.9, .95, 1); o_ = bpy.data.objects.new("w", l_); bpy.context.collection.objects.link(o_); o_.location = P(x, y, z); o_.rotation_euler = (P(-7.9, .7, -4.4) - P(x, y, z)).to_track_quat("-Z", "Y").to_euler()
        q = "fine" in ARGS; quick = "quick" in ARGS
        for v in [a for a in ARGS if a in VIEWS] or VIEWS: e, t, f, _ = VIEWS[v]; preview(CACHE / f"p_{v}{'_t' if 'tucked' in ARGS else ''}.png", e, t, f, (420, 746) if q else (300, 533), 40 if q else 5 if quick else 12, exposure=2.1)
