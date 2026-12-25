"""South half of the living room and the couch strip. living_s.py [preview view ...] [draft]"""
import sys, pathlib, hashlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kit import *
import living_s_art as A, drape as D
start("living_s"); pi = math.pi; rng = np.random.default_rng(7); CACHE = BUILD.parent / "w_house" / "living_s"; ARGS = sys.argv[1:]; LEDGE = 1.162; E, S, W = 6.53, 3.33, .07   # inner faces of the east, south and west wall

# ---------------------------------------------------------------- materials
lin = lambda *c: tuple(((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in c)
def img(name, a, linear=False, size=None):
    if size: a = A.arr(A.pil(a).resize(size, A.Image.LANCZOS))
    return image(name, a[::-1], linear)
def tiled(name, ah, scale, k=2., rough=.8, metal=0, nsize=None, two=False): a, h = ah; return mat(name, rough=rough, metal=metal, image=img(name, a), normal=img(name + "_n", A.normal(h, k), True, nsize), scale=scale, two=two)
orange = tiled("orange", A.fabric(A.rgb(220, 70, 0), 256, 1, .05), 5.5, 1.1, .86); mink = tiled("mink", A.mink(), 3.1, .30, .95, nsize=(256, 256), two=True); STRAW = A.straw(); straw = tiled("straw", (STRAW[0], STRAW[1] * 5.), 3.2, 1.0, .85, nsize=(512, 512)); table = mat("table", rough=.42, image=img("table", A.wood(A.rgb(188, 118, 58), A.rgb(140, 78, 36), (512, 1024))[0]), scale=.8); walnut = mat("walnut", rough=.38, image=img("walnut", A.wood(A.rgb(116, 58, 34), A.rgb(62, 26, 16), (256, 512), 12)[0]), scale=1.7)
floral = mat("floral", rough=.92, image=img("floral", A.floral(), size=(768, 768)), two=True); knit = tiled("knit", A.knit(256), 5, .8, .95, two=True); a, h = A.plush_mat(); plush = mat("plush", rough=.97, image=img("plush", a)); a, h = A.rug(); rugm = mat("rug", rough=.95, image=img("rug", a), normal=img("rug_n", A.normal(h, 1.3), True, (256, 640))); art = mat("art", rough=.6, image=img("art", A.atlas())); weave = mat("weave", rough=.95, image=img("weave", A.textile()), two=True); leafm = mat("leaf", rough=.5, image=img("leaf", A.leaf()), two=True); SC, SN = A.garments(D); scarf = mat("scarf", rough=.88, image=img("scarf", SC[::-1]), normal=img("scarf_n", SN[::-1], True), two=True)
paint = vcol("paint", .42); matte = vcol("matte", .85, True); gold = mat("gold", lin(214, 168, 78), .28, 1.); glass = mat("clear", (.94, .97, 1), .04, alpha=.07, two=True); steel = mat("steel", (.55, .54, .52), .3, 1.)
def furmat():
    a = A.fur_cards(448)[::-1]; h, w = a.shape[:2]; im = bpy.data.images.new("fur", w, h, alpha=True); im.pixels.foreach_set(np.ascontiguousarray(a, np.float32).ravel()); im.update(); im.pack(); m = mat("fur", rough=.95, image=im, two=True); nt = m.node_tree; t = next(n for n in nt.nodes if n.type == "TEX_IMAGE"); r = nt.nodes.new("ShaderNodeMath"); r.operation = "ROUND"; nt.links.new(t.outputs["Alpha"], r.inputs[0]); nt.links.new(r.outputs[0], nt.nodes["Principled BSDF"].inputs["Alpha"]); return m
fur = furmat(); glaze = vcol("glaze", .13)
def glazed(o):
    for k in range(len(o.data.materials)): o.data.materials[k] = glaze
    return o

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
def cloth(name, o, solids, frames=60, pin=None, bend=.6, stretch=20, mass=.25, selfhit=False, dist=.008, ver=0, damp=8, friction=25, shrink=0, press=0):
    """lets a sheet fall over solids and keeps the result (cached)"""
    v = verts(o); key = hashlib.md5(repr((*((press, shrink) if press else ()), ver, frames, bend, stretch, mass, dist, v.shape, np.round(v, 3).tobytes(), [np.round(np.array(s.matrix_world @ s.data.vertices[0].co), 3).tolist() + [len(s.data.vertices)] for s in solids])).encode()).hexdigest()[:10]; f = CACHE / f"cloth_{name}_{key}.npy"
    if f.exists(): return setv(o, np.load(f))
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames; mods = []
    for s in solids: mods.append((s, s.modifiers.new("hit", "COLLISION"))); s.collision.thickness_outer = dist; s.collision.cloth_friction = friction; s.collision.use_culling = False
    if pin is not None: g = o.vertex_groups.new(name="pin"); g.add([int(i) for i in pin], 1., "REPLACE")
    m = o.modifiers.new("c", "CLOTH"); q = m.settings; q.quality = 5; q.mass = mass; q.tension_stiffness = q.compression_stiffness = stretch; q.shear_stiffness = stretch * .5; q.bending_stiffness = bend; q.tension_damping = q.compression_damping = damp; q.air_damping = 2; q.shrink_min = shrink; q.use_pressure = press > 0; q.uniform_pressure_force = press; m.collision_settings.distance_min = dist; m.collision_settings.collision_quality = 2; m.collision_settings.use_self_collision = selfhit; m.collision_settings.self_distance_min = dist; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    if pin is not None: q.vertex_group_mass = "pin"
    for k in range(1, frames + 1): sc.frame_set(k); k % 10 == 0 and log(name, k)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); a = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", a); o.modifiers.clear(); [s.modifiers.remove(k) for s, k in mods]; sc.frame_set(1); a = a.reshape(-1, 3); np.save(f, a); log("cloth", name); return setv(o, a)
def normals(o):
    me = o.data; a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("normal", a); return a.reshape(-1, 3)
def cards(base, count, length, width, seed=1, lift=.5, comb=(0, 0), segs=2, keep=None, jitter=.55, grav=.35):
    """fur as strips of painted strands standing on a mesh, lit like the skin beneath them"""
    r = np.random.default_rng(seed); me = base.data; me.calc_loop_triangles(); M = np.array(base.matrix_world); T = np.array([t.vertices for t in me.loop_triangles]); v = verts(base) @ M[:3, :3].T + M[:3, 3]; N = normals(base) @ M[:3, :3].T; t = v[T]; ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    if keep is not None: c = t.mean(1); ar = ar * keep(np.stack([c[:, 0], c[:, 2], -c[:, 1]], 1))
    k = r.choice(len(T), count, p=ar / ar.sum()); b = r.dirichlet((1, 1, 1), count); p = np.einsum("ij,ijk->ik", b, t[k]); n = np.einsum("ij,ijk->ik", b, N[T[k]]); n /= np.linalg.norm(n, axis=1)[:, None]; flow = np.array([comb[0], -comb[1], 0]) + r.normal(0, jitter, (count, 3)); flow -= (flow * n).sum(1)[:, None] * n; flow /= np.linalg.norm(flow, axis=1)[:, None] + 1e-9; side = np.cross(n, flow); L = length * r.uniform(.65, 1.25, count)[:, None]; wd = width * r.uniform(.75, 1.25, count)[:, None]; V, UV, F = [], [], []; cell = r.integers(0, 4, count); q = p - n * length * .05; d = n * lift + flow
    d /= np.linalg.norm(d, axis=1)[:, None]
    for j in range(segs + 1):
        w = wd * (1 + .25 * j / segs) / 2; V += [q - side * w, q + side * w]; f = j / segs; UV += [np.stack([.2 + .2 * cell, np.full(count, f)], 1), np.stack([.4 + .2 * cell, np.full(count, f)], 1)]; q = q + d * L / segs; d = d - n * lift * .4 / segs - np.array([0, 0, grav * .5]) / segs; k_ = (d * n).sum(1)[:, None]; d += n * np.maximum(0, .10 - k_); d /= np.linalg.norm(d, axis=1)[:, None]
    m = 2 * (segs + 1); V = np.stack(V, 1).reshape(-1, 3); UV = np.stack(UV, 1).reshape(-1, 2); i = np.arange(count) * m; F = np.concatenate([np.stack([i + 2 * j, i + 2 * j + 2, i + 2 * j + 3, i + 2 * j + 1], 1) for j in range(segs)]); me2 = bpy.data.meshes.new("fur"); me2.from_pydata(V.tolist(), [], F.tolist()); u = me2.uv_layers.new(name="UVMap"); li = np.empty(len(me2.loops), np.int32); me2.loops.foreach_get("vertex_index", li); u.data.foreach_set("uv", UV[li].astype(np.float32).ravel()); me2.shade_smooth(); nn = np.repeat(n + .16 * flow + r.normal(0, .05, n.shape), m, 0); nn /= np.linalg.norm(nn, axis=1)[:, None]; me2.normals_split_custom_set_from_vertices(nn.tolist()); o = bpy.data.objects.new("fur", me2); bpy.context.collection.objects.link(o); me2.materials.append(fur); return o
def skin(o):   # the pile under the cards: the solid strip of the fur picture
    uv = o.data.uv_layers.active.data; a = np.empty(len(uv) * 2, np.float32); uv.foreach_get("uv", a); a = a.reshape(-1, 2); a[:, 0] = .02 + .15 * (np.abs(((a[:, 0] * 3) % 2) - 1)); a[:, 1] = .05 + .9 * np.abs(((a[:, 1] * 3) % 2) - 1); uv.foreach_set("uv", a.ravel()); bpy.context.view_layer.update(); o.data.normals_split_custom_set_from_vertices(normals(o).tolist()); return setm(o, fur)
def pic(cell, w, h, at, ry=0, rx=0, frame=None, fw=.015, fd=.02, col=None):
    x, y, a, b = A.ATLAS[cell]; n = len(bpy.data.objects); o = picture(cell, w, h, art, at, ry, rx); uv = o.data.uv_layers.active.data
    for l, (p, q) in zip(uv, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = ((x + 1.5 + p * (a - 3)) / 1024, 1 - (y + b - 1.5 - q * (b - 3)) / 1024)
    out = [o]
    if col is not None:   # canvas or frame body behind and around it
        for sx, sy, ww, hh in ((0, 1, w + 2 * fw, fw), (0, -1, w + 2 * fw, fw), (1, 0, fw, h), (-1, 0, fw, h)): q = tint(box("fr", ww, hh, fd, (0, 0, 0), paint, bevel=.002, base=False), col, paint); q.matrix_world = o.matrix_world @ Matrix.Translation((sx * (w + fw) / 2, fd * .2, sy * (h + fw) / 2)); out.append(q)
        q = tint(box("fb", w + fw, h + fw, fd * .4, (0, 0, 0), paint, bevel=0, base=False), (.25, .2, .15), paint); q.matrix_world = o.matrix_world @ Matrix.Translation((0, fd * .55, 0)); out.append(q)
    return out
tb = lambda c, *a, m=paint, **k: tint(box("b", *a, m, **k), c, m)
tc = lambda c, *a, m=paint, **k: tint(cyl("c", *a, m, **k), c, m)
white, black, cream = lin(236, 234, 228), lin(20, 20, 22), lin(228, 216, 188)

ONLY = next((a[5:].split(",") for a in ARGS if a.startswith("only=")), None)
def part(f):
    if ONLY is None or f.__name__ in ONLY:
        try: f(); log("built", f.__name__)
        except Exception:
            if "export" in ARGS: raise
            import traceback; traceback.print_exc()
    return f

FILLED = D.Atlas("filled", .86)   # comforter and floor cushion share one picture
def comforter(ver=1, sd=5):
    WD, LN = 1.30, 1.62; nu, nv = 118, 147; CH = 9; U, V_ = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); n1, n2, n3_ = (D.slow(nv + 1, nu + 1, q, sd + k) for k, q in enumerate((15, 20, 11))); a, b = U - .5, V_ - .5
    x = 5.40 + b * 1.15 + .06 * n1 + .10 * a; z = -.72 - a * 1.0 + .06 * n2; y = np.maximum(.16, .50 + .08 * (1.1 * n1 + .56 * n3_ + .5 * np.sin(2 * pi * (b * 2.3 + .4 * a + .3 * n2))) + .10 * np.exp(-((x - 5.55) / .2) ** 2))
    k = D.Cloth(); t, u, seam = D.pouch(k, np.stack([x, y, z], -1), (WD, LN), ([round(q * nv / CH) for q in range(1, CH)], ()), .12, press=3., bend=.022, shear=.35, squash=.5); rest = [D.plane_s((0, 1, 0), .026, 1.), D.box_s((6.065, .23, -.79), (.418, .196, 1.72), .055), D.ball_s((5.36, .0, -.74), (.24, .30, .24)), D.ball_s((5.08, .0, -.68), (.18, .20, .18)), D.plane_s((1, 0, 0), 4.70, .3)]
    r_, R, push = np.random.default_rng(sd), .16, []
    for x_, z_, dx, dz in ((4.98, -1.08, 0, -1), (5.32, -1.16, .1, -1), (5.72, -1.12, 0, -1), (4.96, -.32, 0, 1), (5.30, -.28, 0, 1), (5.66, -.32, 0, 1), (4.80, -.68, -1, 0), (6.02, -.72, 1, 0)): q = r_.uniform(0, .25); push.append(D.rod_s((x_ + R * dx, -.1, z_ + R * dz), (x_ + R * dx, 1.2, z_ + R * dz), R, .35, (dx * .42, 0, dz * .42), (q, q + .75)))
    kw = dict(thick=.0105, dist=.004, dt=1 / 800, ver=ver); V = k.run(rest + push, 1.25, CACHE, "comforter_in", mu=.6, damp=2.5, **kw); k.P = [q.reshape(-1, 3) for q in V]; Vt, Vb = k.run(rest, .9, CACHE, "comforter", mu=.95, damp=3., **kw); log("comforter", Vt.reshape(-1, 3).min(0).round(3), Vt.reshape(-1, 3).max(0).round(3))
    h, w = 1024, 704; size = (WD, LN); Y_ = (np.arange(h) + .5) / h * LN; X_ = (np.arange(w) + .5) / w * WD; f = D.creases(h, w, size, 520, (.02, .085), (.0014, .0040), .34, 8, turn=lambda x, y: pi / 2, jitter=.45, bend=8, keep=lambda x, y: .25 + .75 * np.exp(-((((y / LN * CH + .5) % 1) - .5) * LN / CH / .035) ** 2)) + D.hem(h, w, size, "lrbt", .009, .0014, .0012, 5)   # little puckers that run out from every seam
    for q in range(1, CH): e = Y_ - round(q * nv / CH) / nv * LN; f -= .0016 * np.exp(-(e / .0022) ** 2)[:, None] * (1 + .35 * np.sign(np.sin(X_ * 2 * pi / .0045)))[None]   # the stitched line, stitch by stitch
    o = D.filled("comforter", Vt, Vb, FILLED, (45, 57), (1024, 1024), size, A.rgb(158, 14, 86), f, share=.66, thread=lambda h, w, s_: D.threads(h, w, s_, .0016, .010, .2, 6, .010), deep=.85, warm=(.15, .95, .70), to=(.55, .6, .5), lean=.16)
    return o

# ---------------------------------------------------------------- the couch strip
@part
def couch():
    xb, xf = 6.47, 5.66; cx = (xb + xf) / 2; w = xb - xf
    box("base", w - .06, .17, 3.44, (cx, .07, -.79), orange, bevel=.02, seg=3); [tb(black, .05, .08, .05, (x, 0, z), bevel=.004) for x in (xf + .09, xb - .09) for z in (-2.4, -1.35, -.25, .8)]
    solid = [soft(f"seat{k}", w, .175, L - .012, (cx, .235, z), orange, r=.045, n=(14, 4, 20), bulge=.022, wr=.0018, wf=13, seed=k + 3, sag=.004) for k, (z, L) in enumerate(((-1.945, 1.15), (-.795, 1.15), (.395, 1.20)))]
    for k, (z, L) in enumerate(((-1.945, 1.15), (-.795, 1.15), (.395, 1.20))): y, a, b, x0, x1 = .392, z - L / 2 + .022, z + L / 2 - .022, xf + .014, xb - .014; tube("pipe", [(x0, y, a + .03), (x0, y + .006, z), (x0, y, b - .03), (x0 + .03, y, b), (cx, y + .006, b), (x1 - .03, y, b), (x1, y, b - .03), (x1, y, a + .03), (x1 - .03, y, a), (cx, y + .006, a), (x0 + .03, y, a)], .0045, orange, 4, True, res=3)
    arm = soft("arm", w + .02, .60, .13, (cx, .16, -2.60), orange, r=.04, n=(12, 9, 4), bulge=.012, wr=.003, seed=9); tilt([arm], cx, .2, -2.60, rx=-7)
    tilt([pillow("lean", .66, .46, .17, (cx + .02, .43, -2.44), orange, 18, 4, rx=78)], cx, .43, -2.44, rx=0)
    back = soft("back", .10, .40, .80, (6.455, .40, .40), orange, r=.035, n=(4, 9, 18), bulge=.014, wr=.0004, wf=9, seed=12); tilt([back], 6.455, .4, .4, rz=-4)
    # washed floral throw over the south seat, hanging down the front
    th = sheet("throw", lambda u, v: (6.36 - 1.22 * v + .012 * np.sin(u * 40 + v * 5), .50 + .02 * np.sin(u * 23 + v * 9) + .015 * np.sin(v * 31), -.12 + 1.02 * u + .02 * np.sin(v * 9)), 58, 70, floral, (0, 0, .86, 1.05)); cloth("throw", th, solid + [bpy.data.objects["base"]], 46, bend=.35, mass=.3, dist=.006, friction=60, ver=2); normals(th)[:, 2].mean() < 0 and th.data.flip_normals(); setv(th, verts(th) + np.array((-.005, 0, .006)))   # upwards: the light bake takes the side a face looks to
    ix("pillow", pillow("pil", .52, .34, .15, (6.02, .425, .36), orange, 24, 21, ry=62, rz=-4))
    # magenta down comforter, half off the couch: two sheets of thin nylon sewn in nine channels, filled, pushed together from all sides and let go (drape.Cloth). Its creases are in its own pictures
    comforter(ver=1)
    # a striped summer dress dropped over a plum jersey: both really fall, gathered, and lie in their own soft folds
    g2 = lambda nx, nz: (lambda U, V_: (U - .5, V_ - .5))(*np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(1, 0, nz + 1))); wv = lambda t, ph=0: np.sin(2 * pi * t + ph) + .2 * np.sin(4 * pi * t + 2 * ph); fl = [D.sd_floor(.026)]
    a, b = g2(50, 46); n1, n2 = D.slow(47, 51, 7, 5), D.slow(47, 51, 7, 6); J = D.drop(np.stack([5.17 + a * .42 + .03 * n1, .13 + .042 * wv(a * 3.2 + b + .3 * n2) + .025 * wv(b * 3 + .3 * n1, 1), .13 + b * .40 + .03 * n2], -1), (.60, .56), fl, CACHE, "jersey", steps=150, bend=.12, thick=.014, dist=.006, mu=.8, damp=.965)
    a, b = g2(50, 84); n1, n2 = D.slow(85, 51, 8, 7), D.slow(85, 51, 8, 8); S_ = D.drop(np.stack([5.20 + a * .36 + .05 * np.sin(b * 5) + .03 * n1, .26 + .050 * wv(b * 5.2 + .7 * a + .25 * n1) + .024 * wv(a * 3.4 + .3 * n2, 2), .04 + b * .50 + .02 * n2], -1), (.58, 1.02), fl + [D.sd_height(J, base=.02, lift=.012)], CACHE, "dress", steps=190, bend=.08, thick=.013, dist=.007, mu=.8, damp=.965)
    for nm, V_, bx_, n_ in (("jersey", J, (.68, .02, .985, .98), (30, 28)), ("dress", S_, (.01, .01, .65, .99), (38, 66))): D.sheet(nm, D.B(D.resample(V_, *n_)), scarf, bx_, thick=.006, lip=1, back=.02)

@part
def lounge():   # purple mat, the pale quilted pad and the shaggy cushion
    o = box("mat", 1.22, .022, 1.86, (4.98, .002, -.18), plush, ry=5, bevel=.010, seg=2); w = o.data.uv_layers.active.data; v = verts(o)
    for p in o.data.polygons:
        for l in p.loop_indices: c = v[o.data.loops[l].vertex_index]; w[l].uv = (c[0] / 1.22 + .5, c[1] / 1.86 + .5)
    PW, PL = .60, .84; U, V_ = np.meshgrid(np.linspace(-.5, .5, 57), np.linspace(.5, -.5, 79)); c_, s_ = math.cos(math.radians(8)), math.sin(math.radians(8)); a, b = U * PW * .97, V_ * PL * .97   # a floor cushion in pale mint sateen with a white cord round its seam: filled, sat on, dented where the shaggy one lies
    k = D.Cloth(); D.pouch(k, np.stack([5.30 + a * c_ + b * s_, .12 + .012 * D.slow(79, 57, 9, 3), .62 - a * s_ + b * c_], -1), (PW, PL), None, .05, press=2.3, bend=.05, shear=.4, squash=.5); Vt, Vb = k.run([D.plane_s((0, 1, 0), .024, 1.), D.ball_s((5.26, .40, .48), (.30, .255, .30)), D.ball_s((5.42, .36, .98), (.10, .20, .16))], 1.6, CACHE, "pad", thick=.008, dist=.003, mu=.8, damp=3., ver=2); dy = Vt[..., 1].min() * 0 + Vb[..., 1].min() - .027; Vt, Vb = Vt - [0, dy, 0], Vb - [0, dy, 0]; log("pad", Vt.reshape(-1, 3).min(0).round(3), Vt.reshape(-1, 3).max(0).round(3))
    f = D.creases(512, 720, (PW, PL), 90, (.05, .22), (.004, .011), .26, 5, bend=4) + D.folds_at_corners(512, 720, (PW, PL), 8, .12, 4, .30); o = D.filled("pad", Vt, Vb, FILLED, (22, 32), (512, 1024), (PW, PL), A.rgb(214, 227, 216), f, share=.70, thread=lambda h, w, s_: D.threads(h, w, s_, .0016, .012, .3, 3, .012), deep=.65, warm=(.75, .45, .60), to=(.4, .5, .7), lean=.12)
    R_ = D.gsmooth(((Vt + Vb) / 2)[None], 0)[0]; cd = tube("pipe", [tuple(q) for q in D.rim_of(R_, 9)], .0055, matte, 4, True, res=1); tint(cd, lin(240, 240, 232), matte)
    SW = .47; U, V_ = np.meshgrid(np.linspace(-.5, .5, 33), np.linspace(.5, -.5, 33)); c_, s_ = math.cos(math.radians(24)), math.sin(math.radians(24)); a, b = U * SW, V_ * SW; top = np.max(Vt[..., 1])
    k = D.Cloth(); D.pouch(k, np.stack([5.26 + a * c_ + b * s_, .33 + 0 * a, .48 - a * s_ + b * c_], -1), (SW, SW), None, .04, press=3.2, bend=.10, shear=.4, squash=.6); St, Sb = k.run([D.plane_s((0, 1, 0), .04, 1.), D.ball_s((5.27, .045, .52), (.33, top - .045, .40))], 1.3, CACHE, "shag", thick=.012, dist=.003, mu=.9, damp=3., ver=2)
    q = [D.sheet("sh", D.B(D.resample(D.gsmooth(g_, 2), 20, 20, 0)), fur, under=False) for g_ in (St, Sb[:, ::-1])]; bpy.ops.object.select_all(action="DESELECT"); [i.select_set(True) for i in q]; bpy.context.view_layer.objects.active = q[0]; bpy.ops.object.join(); p = q[0]; FILLED.done(); bm = bmesh.new(); bm.from_mesh(p.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.004); bm.to_mesh(p.data); bm.free(); p.data.shade_smooth(); skin(p); ix("shag", p)
    tube("cord", [(5.25, .03, 1.03), (5.2, .012, 1.12), (5.02, .010, 1.02), (4.85, .010, 1.12), (4.62, .010, .98), (4.52, .012, .82)], .0035, matte, 6).data.update(); tint(bpy.data.objects["cord"], white, matte); c = put(4.47, .004, .70, 24, [soft("ctl", .075, .028, .14, (0, 0, 0), paint, r=.012, n=(6, 3, 8), bulge=.004, wr=0), tc(lin(120, 170, 160), .020, .005, (0, .029, -.02), bevel=.001), tc(lin(150, 190, 180), .010, .005, (0, .029, .035), bevel=.001)]); tint(c[0], lin(226, 232, 226), paint)
    # the little plush fox asleep on the carpet
    F, G = lin(176, 96, 48), lin(226, 206, 172); fox = [ball("f", .075, (0, .05, 0), matte, 2, (1.5, .62, .85)), ball("f", .048, (.135, .045, .03), matte, 2, (1, .85, .9)), ball("f", .022, (.185, .034, .04), matte, 2, (1.2, .8, .8)), ball("f", .05, (-.15, .035, .05), matte, 2, (1.7, .6, .7)), ball("f", .024, (-.235, .034, .075), matte, 2, (1.3, .8, .8)), *[ball("f", .02, (.06 * s, .02, .085), matte, 2, (1, .7, 1.9)) for s in (-1, 1)], *[cyl("e", .017, .036, (.128, .08, .03 + s * .027), matte, r2=.002, n=10, bevel=0) for s in (-1, 1)]]
    [tint(o, G if k in (2, 4) else F, matte) for k, o in enumerate(fox)]; put(5.55, .002, 1.42, 200, fox)

@part
def table_():
    c, hw, hl = (3.72, -.55), .27, .635; t = np.linspace(0, 2 * np.pi, 72, endpoint=False); ex = 2 / 2.7; X = hw * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** ex; Z = hl * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** ex; X = X + .05 * np.cos(Z / hl * np.pi) * (X > 0) * -1 + .02 * np.cos(Z / hl * 1.4)   # a soft kidney
    bm = bmesh.new(); top = [bm.verts.new((x, -z, 0)) for x, z in zip(X, Z)]; f = bm.faces.new(top[::-1]); r = bmesh.ops.extrude_face_region(bm, geom=[f]); [setattr(v.co, "z", .024) for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6], offset=.008, segments=3, affect="EDGES", profile=.6); uv = bm.loops.layers.uv.new("UVMap"); [setattr(l[uv], "uv", (l.vert.co.y, l.vert.co.x + l.vert.co.z)) for f in bm.faces for l in f.loops]; o = from_bm("top", bm, table); sharp(o); H = .345; legs = [cyl("leg", .017, H + .005, (x, 0, z), table, r2=.026, n=16, rz=-5 * np.sign(x), rx=5 * np.sign(z)) for x, z in ((-.15, -.44), (.13, -.44), (-.15, .44), (.13, .44))]; rail = [box("rail", .05, .035, .8, (0, H - .036, 0), table)]; o.matrix_world = Matrix.Translation(P(0, H, 0)); put(c[0], 0, c[1], -3, [o] + legs + rail); Y = H + .0245
    def deck(cell, x, z, ry, h=.035, col=(.16, .13, .26)): b = tb(col, .088, h, .132, (x, Y, z), ry=ry, bevel=.002); return [b] + pic(cell, .086, .130, (x, Y + h + .0008, z), ry, -90)
    deck("card0", 3.79, -1.03, 12, .038); deck("card1", 3.62, -1.07, -18, .032, lin(70, 100, 82)); deck("card2", 3.56, -.86, 24, .010, lin(120, 130, 96)); [pic(f"card{k}", .070, .105, (x, Y + .002 + .0012 * i, z), ry, -90) for i, (k, x, z, ry) in enumerate(((2, 3.90, -.62, 30), (0, 3.86, -.55, -14), (2, 3.84, -.68, 62)))]
    note = [tb(lin(240, 238, 230), .105, .011, .165, (3.68, Y, -.80), ry=-9, bevel=.002), tb(lin(92, 96, 120), .107, .003, .167, (3.68, Y - .0005, -.80), ry=-9, bevel=.001)]
    glas = lathe("gl", [(.001, .006), (.030, .006), (.036, .02), (.041, .08), (.043, .125), (.041, .125), (.038, .08), (.033, .024), (.001, .016)], (3.60, Y, -.50), glass, 24); tint(lathe("ring", [(.040, 0), (.046, .003), (.047, .010), (.044, .015), (.040, .012), (.040, 0)], (3.76, Y, -.42), paint, 28), lin(34, 22, 26), paint)
    tint(lathe("cup", [(.001, .003), (.028, .003), (.033, .01), (.036, .17), (.034, .172), (.031, .162), (.001, .160)], (3.80, Y, .02), paint, 28), lin(240, 232, 170), paint); tc(lin(214, 172, 140), .042, .005, (3.72, Y, -.03)); tb(lin(24, 24, 40), .10, .004, .10, (3.88, Y, -.92), ry=20, m=matte, bevel=.001)
    pic("holo", .10, .072, (3.66, Y + .002, .03), 40, -90)
    for x, z, ry, cc in ((3.58, -.34, 14, (60, 60, 70)), (3.88, -.32, -65, (190, 60, 130))): put(x, Y + .006, z, ry, [tilt([tc(lin(238, 238, 236), .0055, .105, (0, 0, -.05), bevel=.001)], 0, 0, -.05, rx=90), tilt([tc(lin(*cc), .0062, .035, (0, 0, .05), bevel=.001)], 0, 0, .05, rx=90)])
    mug = lambda x, z, ry, col, inside: put(x, Y, z, ry, [tint(lathe("mug", [(.001, .004), (.033, .004), (.038, .012), (.041, .05), (.041, .086), (.039, .089), (.0365, .086), (.036, .03), (.030, .013), (.001, .012)], (0, 0, 0), paint, 28), col, paint), tint(tube("hd", [(.038, .070, 0), (.062, .072, 0), (.068, .048, 0), (.058, .024, 0), (.038, .022, 0)], .0058, paint, 8), col, paint), tc(inside, .0362, .002, (0, .066, 0), bevel=0)]); ix("mug_a", *mug(3.60, -.17, 200, lin(206, 116, 70), lin(70, 38, 20))); mug(3.87, -.13, 40, lin(92, 126, 136), lin(158, 116, 62))
    ix("cardpick", *deck("card0", 3.70, -.63, 80, .018))                                              # the deck you can draw from
    for k in range(3, 8): o = ix(f"face{k}", *pic(f"card{k}", .10, .15, (3.70, Y + .024 + (k - 3) * .0004, -.63), 0, 0, col=lin(236, 210, 140), fw=.004, fd=.002)); o["hide"] = 1; o.location = P(3.70, .0, -.63); o.scale = (.01,) * 3
    book = [tb(lin(92, 44, 34), .15, .024, .21, (0, .002, 0), m=paint, bevel=.004), tb(lin(228, 220, 200), .142, .016, .204, (.005, .006, 0), bevel=.001), tb(lin(60, 26, 20), .018, .030, .21, (-.05, .001, 0), bevel=.003)]; put(3.60, .001, -1.42, 34, book)

@part
def rug():
    o = grid("rug", .76, 1.95, 14, 36, rugm, (2.66, .013, -.58), 2, lambda x, z: (0, .002 * math.sin(x * 9 + z * 5), 0), thick=.012)

@part
def floor_cushion():
    p = pillow("floorc", .78, .78, .20, (4.42, .004, -2.42), orange, 20, 14, ry=33, wr=.007); fl = box("fl", 2, .04, 2, (4.4, -.035, -2.4), matte, bevel=0); a = math.radians(-26); ca, sa = math.cos(a), math.sin(a)
    f = lambda u, v: ((u - .5) * .92, .27 + .012 * np.sin(u * 30 + v * 4), (v - .5) * -.44); s = sheet("cthrow", lambda u, v: (4.46 + f(u, v)[0] * ca + f(u, v)[2] * sa, f(u, v)[1], -2.40 - f(u, v)[0] * sa + f(u, v)[2] * ca), 46, 24, knit, (0, 0, .92, .44)); cloth("cthrow", s, [p, fl], 36, bend=.8, mass=.35, dist=.006, friction=60, ver=3); bpy.data.objects.remove(fl); v = verts(s) * np.array([1, 1, 1]); n = 47
    for side in (0, n - 1):   # twisted fringe at both ends
        row = v[side::n]; inn = v[(side + 1 if side == 0 else side - 1)::n]
        for i in range(0, 24):
            for q in (0, .5): a0 = row[i] * (1 - q) + row[i + 1] * q; b0 = inn[i] * (1 - q) + inn[i + 1] * q; d = a0 - b0; d = d / (np.linalg.norm(d) + 1e-6); e = a0 + d * rng.uniform(.045, .065) + np.array([rng.normal(0, .010), rng.normal(0, .010), -.012]); e[2] = max(e[2], .008); mid = (a0 + e) / 2 + np.array([rng.normal(0, .004), rng.normal(0, .004), .002]); tube("fr", [(k[0], k[2], -k[1]) for k in (a0, mid, e)], .0020, knit, 4, res=1)

@part
def basket():
    def bk(x, z, r, h, m): return lathe("bk", [(.001, .008), (r * .86, .004), (r * .92, .02), (r, h * .6), (r * .98, h), (r * .93, h + .004), (r * .91, h * .6), (r * .84, .03), (.001, .026)], (x, .002, z), m, 26)
    b = bk(5.30, -2.42, .17, .22, matte); tint(b, lin(206, 192, 170), matte); [tint(tube("rib", [(5.30 + .172 * (.93 + .07 * h / .13) * math.cos(a), h, -2.42 + .172 * (.93 + .07 * h / .13) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)], .0065, matte, 4, True, res=2), lin(190, 172, 148), matte) for h in np.linspace(.03, .215, 8)]
    cols = [(236, 232, 222), (206, 60, 70), (222, 214, 196), (120, 150, 160), (240, 236, 228), (180, 50, 66), (228, 180, 90)]
    for k in range(9): tilt([tb(lin(*cols[k % 7]), .20 - .01 * (k % 3), .27 - .015 * (k % 4), .007 + .003 * (k % 3), (5.30, .03, -2.52 + k * .023), ry=(k * 7) % 11 - 5, m=matte, bevel=.001)], 5.3, .03, -2.52 + k * .023, rx=10 + k)
    pic("card6", .13, .17, (5.29, .225, -2.292), 4, -18, col=lin(236, 232, 222), fw=.004, fd=.006)

# ---------------------------------------------------------------- door and east wall
@part
def door_and_wall():
    pic("dog", .28, .355, (6.507, 1.52, .72), -90, col=lin(40, 150, 184), fw=.001, fd=.036)
    w, zc, y0, y1 = .42, 1.68, .56, 1.80   # the sagging edge and the tassels are in the picture of the real piece
    # cut to the outline of the real piece: the top edge sags between its two corners, so the shadow on the door does too. It lies close to the door, a finger's breadth further out where the folds stand
    top = lambda u: .047 * np.clip(1 - ((u - .5) / .45) ** 2, 0, 1) ** .72; low = lambda u: .020 * np.clip(np.sin(np.pi * u) * 3, 0, 1); lf = lambda v: .034 * np.sin(np.pi * np.clip(v, 0, 1)) ** .6; rt = lambda v: .012 * np.sin(np.pi * np.clip(v, 0, 1)) ** .6
    def hang(u, v): q = low(u) + (1 - low(u) - top(u)) * v; a = lf(q) + (1 - lf(q) - rt(q)) * u; return 6.5752 - .0014 * np.sin(q * 9 + a * 3) - .0050 * np.abs(np.sin(a * np.pi * 3)) * (1 - q) ** 2 - .0022 * np.sin(a * 15 + 2 * q), y0 + (y1 - y0) * q, zc + (a - .5) * w
    t = sheet("tex", hang, 22, 48, weave); c_ = verts(t); L = np.empty(len(t.data.loops), np.int32); t.data.loops.foreach_get("vertex_index", L); t.data.uv_layers.active.data.foreach_set("uv", np.stack([np.clip((-c_[L, 1] - zc) / w + .5, 0, 1), np.clip((c_[L, 2] - y0) / (y1 - y0), 0, 1)], 1).astype(np.float32).ravel()); ix("door_textile", mod(t, "SOLIDIFY", thickness=.003, offset=-1))
    for y in (.20, 1.02, 1.74):   # three hinges, painted over with the frame
        for o in (cyl("hg", .0068, .088, (6.5515, y, 2.0655), paint, n=10, bevel=.0015), cyl("hg", .0045, .100, (6.5515, y - .006, 2.0655), paint, n=8, bevel=0), box("hl", .0028, .086, .024, (6.5552, y + .001, 2.0805), paint, bevel=.0008, seg=1), *[cyl("hs", .0032, .0012, (6.5532, y + .043 + d, 2.083 + .004 * (d == 0)), paint, n=7, rz=90, bevel=0) for d in (-.028, 0, .028)]): tint(o, lin(226, 226, 222), paint)

# ---------------------------------------------------------------- south-east corner
@part
def yellow_chair():
    Y = lin(228, 192, 0); prof = np.array([(.25, .425), (.22, .445), (.10, .435), (-.06, .425), (-.16, .435), (-.215, .49), (-.245, .60), (-.265, .72), (-.285, .84), (-.30, .87)]); T = np.linspace(0, 1, len(prof))
    def f(u, v): a = 2 * u - 1; z = np.interp(v, T, prof[:, 0]); y = np.interp(v, T, prof[:, 1]); b = np.clip((v - .5) * 3, 0, 1); hw = np.interp(v, (0, .04, .10, .28, .45, .58, .70, .82, .92, 1), (.170, .205, .228, .250, .246, .212, .196, .206, .190, .120)); return a * hw, y + .085 * np.abs(a) ** 2.6 * (1 - b) - .030 * np.abs(a) ** 3 * np.clip(v - .72, 0, 1) / .28, z + .10 * np.abs(a) ** 2.4 * b
    s = sheet("shell", lambda u, v: f(u, v), 22, 30, paint); flip = s.data.flip_normals(); s = mod(s, "SOLIDIFY", thickness=.012, offset=0); tint(s, Y, paint)
    legs = [tint(tube("lg", [(.06 * sx, .425, .05 * sz), (.17 * sx, .40, .15 * sz), (.215 * sx, .045, .20 * sz)], .0095, paint, 8), black, paint) for sx in (-1, 1) for sz in (-1, 1)] + [tint(ball("cs", .024, (.215 * sx, .024, .20 * sz), paint, 2, (.6, 1, 1)), black, paint) for sx in (-1, 1) for sz in (-1, 1)]
    # thick plush throw over one side of the back: gathered at the top, wide and heavy below, a third of the yellow stays bare. The pile itself grows in the browser
    ang = 38; sh = pillow("seatfur", .40, .38, .10, (0, .437, .015), fur, 14, 9, ry=4); skin(sh); nx, ny, cr = 46, 62, .05
    def lay(u, v):
        s_ = 1 - u; D = -.36 + 1.18 * v; dn, f_ = np.clip(D / .82, 0, 1), np.clip(-D / .36, 0, 1); g = 1 - .80 * np.clip(dn * 1.5, 0, 1) ** .8 - .5 * f_
        mid = .092 - .020 * dn; W_ = .32 + .30 * np.clip(dn * 1.3, 0, 1) ** .9 + .03 * f_; X = mid + (.5 - s_) * W_ + .010 * np.sin(D * 9 + s_ * 4) * dn
        ph = s_ + .07 * np.sin(s_ * 5.1 + 1) + .16 * dn * (s_ - .35); vl = lambda q: np.abs(np.sin(np.pi * q)) ** .85; k1 = .95 - .58 * np.clip(dn * 1.35, 0, 1) ** .9 - .5 * f_; w_ = .078 * vl(ph * 2.15 + .30) * (.45 + .8 * s_) + .024 * vl(ph * 4.7 + .4 + 1.1 * dn) * (.3 + s_ * (1.6 - s_)) - .035; g = k1; q3 = np.stack([X, D, 0 * X], 1); big = .042 * n3(q3, 5.5, 41) * np.clip(dn * 2, 0, 1) + .008 * n3(q3, 15, 42)
        c0 = .30 + .56 * dn; c1 = np.abs(s_ - c0) / (.11 + .09 * dn); rl = (.075 + .080 * dn) * np.exp(-c1 ** 2.6) * np.clip(dn * 4, 0, 1) * (.5 - .5 * np.tanh((dn - .56 + .10 * (s_ - c0) + .10 * c1 ** 2) / .045)) + .062 * np.clip(1 - ((s_ - .86 - .04 * dn) / .085) ** 2, 0, 1) ** .6 * np.clip(dn * 3 - .6, 0, 1) + big
        out = (w_ + .035) * g + rl + .06 * dn; ta = np.clip((D + cr) / (2 * cr), 0, 1) * np.pi; hd = D > cr; fd_ = D < -cr; L = D + (.05 * s_ + .03 * np.sin(s_ * 6) - .11 * np.abs(2 * s_ - 1) ** 7) * dn ** 3
        y = np.where(hd, .905 - (L - cr), np.where(fd_, np.interp(-D - cr, (0, .15, .27, .40), (.905, .760, .650, .58)), .905 + .034 * np.sin(ta) + out * .6)) - (.045 * np.abs(2 * s_ - 1) ** 3 + .075 * (1 - s_) ** 1.6) * (1 - f_) * (1 - .8 * dn)
        z = np.where(hd, -.352 - out - .10 * dn, np.where(fd_, np.interp(-D - cr, (0, .15, .27, .40), (-.232, -.200, -.160, -.09)) + .4 * out, -.292 + .06 * np.cos(ta) - out * np.where(D > 0, .6, -.2))); return X, y, z
    c = sheet("fthrow", lay, nx, ny, mink, (0, 0, .74, 1.18)); v = verts(c)
    me = c.data; ed = {}
    for pl in me.polygons:
        for e in pl.edge_keys: ed[e] = ed.get(e, 0) + 1
    rim = {i for e, k in ed.items() if k == 1 for i in e}; near = set(rim); [near.update(i for e in ed if e[0] in near or e[1] in near for i in e) for _ in range(1)]; vg = c.vertex_groups.new(name="th"); vg.add([i for i in range(len(v)) if i not in near], 1., "REPLACE"); vg.add(list(near - rim), .74, "REPLACE"); vg.add(list(rim), .22, "REPLACE")
    normals(c)[(v[:, 1] > .3) & (v[:, 2] < .6), 1].mean() < 0 and me.flip_normals(); c = mod(c, "SOLIDIFY", thickness=.030, offset=0, vertex_group="th"); c.vertex_groups.clear(); v = verts(c); v[:, 2] = np.maximum(v[:, 2], .006); setv(c, v); [setattr(q, "use_smooth", True) for q in c.data.polygons]; put(3.57, 0, 2.42, ang, [s, *legs, sh]); put(3.57, 0, 2.42, ang, [c]); ix("chairthrow", c); ix("seatfur", sh)

@part
def plant():
    HS = D.blur(STRAW[1][::-1], 5, True)
    def braid(name, w, d, at, bulge=.006):                                                       # the woven face itself: every cord stands up out of the one beside it
        def fn(u, v):
            R = .016; sx, sz = (u - .5) * (w + .055), (.5 - v) * (d + .055); q = lambda s_, L: (np.sign(s_) * (np.minimum(np.abs(s_), L / 2 - R) + R * np.sin(np.clip((np.abs(s_) - L / 2 + R) / R, 0, pi / 2))), R * (1 - np.cos(np.clip((np.abs(s_) - L / 2 + R) / R, 0, pi / 2))) + np.maximum(np.abs(s_) - L / 2 + R - R * pi / 2, 0)); (x, dx_), (z, dz_) = q(sx, w), q(sz, d)
            i, j = ((u * (w + .055) * 3.2) % 1 * 1024).astype(int) % 1024, ((v * (d + .055) * 3.2) % 1 * 1024).astype(int) % 1024; h = HS[j, i] * .0085; return at[0] + x, at[1] + .050 - np.minimum(dx_ + dz_, .046) + h + bulge * np.cos(np.clip(sx / w * pi, -1.57, 1.57)) * np.cos(np.clip(sz / d * pi, -1.57, 1.57)), at[2] + z
        return sheet(name, fn, 48, 86, straw, (0, 0, w + .055, d + .055))
    def seat(ry): return put(6.16, 0, 2.62, ry, [soft("ws", .485, .046, .485, (0, .004, .03), straw, r=.02, n=(6, 3, 6), bulge=.003, wr=.001), braid("ws2", .50, .50, (0, .004, .03)), *tilt([soft("wb", .485, .046, .445, (0, .02, -.45), straw, r=.02, n=(6, 3, 6), bulge=.004, wr=.001), braid("wb2", .50, .46, (0, .02, -.45), .010)], 0, .03, -.22, rx=70)])
    seat(-90); px, pz, y0 = 6.06, 2.60, .062; tint(lathe("pot", [(.001, 0), (.062, 0), (.068, .005), (.082, .135), (.079, .138), (.073, .134), (.070, .11), (.001, .108)], (px, y0, pz), paint, 32), white, paint); tint(ball("soil", .071, (px, y0 + .108, pz), matte, 2, (1, .10, 1)), lin(58, 40, 28), matte); blades = []
    for k in range(15):
        a = k * 2.399; r = .012 + .030 * (k / 15) ** .5; L = rng.uniform(.26, .52) * (1.15 if k < 5 else .9); out = (.05 + .5 * (k / 15) ** 1.6) * rng.uniform(.6, 1.3); w = rng.uniform(.036, .052); tw = rng.uniform(-1.2, 1.2); ca, sa = math.cos(a), math.sin(a); arch = rng.uniform(.0, .5) * (k / 15)
        def f(u, v, L=L, out=out, w=w, tw=tw, ca=ca, sa=sa, r=r, arch=arch): h = L * (v - arch * v ** 3 * .6); d = r + L * out * v ** 1.8; ww = w * (.55 + .9 * np.sin(np.clip(v * 1.15 + .12, 0, 1) * np.pi) ** .7 * .5) * np.clip((1 - v) * 7, 0, 1) ** .7; t = tw * v; q = (2 * u - 1) * ww / 2; cup = .25 * np.abs(2 * u - 1) ** 2 * ww; sx, sz = -sa * np.cos(t) + ca * np.sin(t), ca * np.cos(t) + sa * np.sin(t); return px + ca * (d + cup) + sx * q, y0 + .10 + h, pz + sa * (d + cup) + sz * q
        blades.append(sheet("bl", f, 4, 12, leafm))
    ix("leaves", *blades)

@part
def sheepskin():
    # four pelts sewn into one: long and low, with deep rounded lobes. The wool itself grows in the browser
    cx, cz, hx_, hz_ = 4.98, 2.545, .93, .50
    def lobes(a): q = np.mod(a / (2 * np.pi), 1); k = np.array([0, .085, .20, .315, .43, .52, .605, .715, .83, .93, 1.0]); amp = np.array([.05, .12, .13, .15, .14, .17, .12, .13, .15, .05]); i = np.clip(np.searchsorted(k, q, "right") - 1, 0, 9); t = (q - k[i]) / (k[i + 1] - k[i]); return 1.13 - 1.75 * amp[i] * (1 - np.sin(np.pi * t) ** .50)
    def f(u, v): a = -u * 2 * np.pi; c, s = np.cos(a), np.sin(a); e = (np.abs(c) ** 2.7 + np.abs(s) ** 2.7) ** (-1 / 2.7); w = v ** .85; r = e * w * (1 + (lobes(a) - 1) * np.clip(w * 1.6 - .6, 0, 1)); x, z = hx_ * r * c, -hz_ * r * s; p = np.stack([x, 0 * x, z], 1); seam = np.exp(-(z / .05) ** 2) + np.exp(-((x - .06) / .05) ** 2); return cx + x, .008 + (.042 + .012 * n3(p, 9, 4) + .007 * n3(p, 30, 5) - .010 * seam) * (1 - w ** 6), cz + z + .05 * x
    o = sheet("skin", f, 110, 13, fur, wrap=True); skin(o); log("skin normals up:", normals(o)[:, 2].mean().round(2)); ix("sheepskin", o)

@part
def harp():
    # lies on its sound box along the south wall: the wide end to the east, strings in an upright plane
    M = []; L = .66
    def body(u, v): a = u * 2 * np.pi; w, h = .105 - .062 * v, .085 - .040 * v; c, s = np.cos(a), np.sin(a); ex = .62; return -v * L, h + h * np.sign(s) * np.abs(s) ** ex * np.where(s > 0, .55, 1), w * np.sign(c) * np.abs(c) ** ex
    M.append(sheet("bx", body, 32, 14, walnut, (0, 0, .5, .66), wrap=True)); ends = []
    for v in (0, 1): p = np.array([[float(q[0]) for q in body(np.array([u]), np.array([float(v)]))] for u in np.linspace(0, 1, 32, endpoint=False)]); bm = bmesh.new(); vs = [bm.verts.new((a, -c, b)) for a, b, c in p]; fc = bm.faces.new(vs if v else vs[::-1]); uvbox(bm); M.append(from_bm("cap", bm, walnut, smooth=False))
    top = lambda x: (.085 - .040 * x) * 1.55; M.append(sheet("face", lambda u, v: (-.012 - v * (L - .03), top(v) + .0025, (1 - 2 * u) * (.084 - .052 * v)), 6, 12, table, (0, 0, .17, .64))); [M.append(sheet("stripe", lambda u, v, q=q: (-.012 - v * (L - .03), top(v) + .0036, q * (.084 - .052 * v) + (.5 - u) * .008), 1, 12, walnut, (0, 0, .01, .6))) for q in (-.55, 0, .55)]
    def limb(pts, r0, r1, flat=1.35):   # carved limb with a varying section
        c = np.array(pts, float); t = np.linspace(0, 1, 40); s = np.linspace(0, 1, len(c)); from_ = lambda k: np.interp(t, s, c[:, k]); P_ = np.stack([from_(k) for k in range(3)], 1)
        for _ in range(10): P_[1:-1] = (P_[:-2] + 2 * P_[1:-1] + P_[2:]) / 4
        D = np.gradient(P_, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; R = np.interp(t, *zip(*[(i / (len(r0) - 1), q) for i, q in enumerate(r0)]))
        def f(u, v): i = np.clip(np.round(v * 39).astype(int), 0, 39); a = u * 2 * np.pi; nn = np.stack([-D[i, 1], D[i, 0], 0 * D[i, 0]], 1); q = P_[i] + nn * (np.cos(a) * R[i] * flat)[:, None] + np.array([0, 0, 1]) * (np.sin(a) * R[i] * r1)[:, None]; return q[:, 0], q[:, 1], q[:, 2]
        return sheet("limb", f, 12, 39, walnut, (0, 0, .15, .8), wrap=True), P_
    neck, N = limb([(.02, .16, 0), (-.06, .215, 0), (-.20, .285, 0), (-.36, .335, 0), (-.50, .350, 0), (-.60, .335, 0), (-.645, .30, 0)], (.020, .015, .014, .0145, .016, .019, .021), .85); arm, H = limb([(-.645, .305, 0), (-.655, .25, 0), (-.625, .20, 0), (-.615, .15, 0), (-.645, .10, 0), (-.67, .055, 0), (-.64, .02, 0)], (.022, .020, .021, .022, .022, .020, .016), .85); M += [neck, arm, ball("scroll", .027, (.025, .15, 0), walnut, 3, (1, 1.1, .9))]
    st, pins = [], []
    for k in range(15): t = k / 14; i = int(6 + t * 27); a = N[i]; x = -.06 - .53 * t; b = (x, top(-x / L) + .003, 0); st.append(tint(tube("s", [tuple(a - np.array([0, .012, -.012])), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .006), b], .0010, paint, 4, res=1), lin(238, 226, 190) if k % 7 else lin(200, 60, 50), paint)); pins.append(tint(cyl("pin", .0030, .034, (a[0], a[1], -.017), paint, n=8, rx=-90, bevel=0), lin(206, 190, 150), paint)); st.append(tint(ball("pg", .0042, b, paint, 1), lin(240, 232, 214), paint))
    put(5.02, .0, 3.19, 4, M + st + pins); ix("harp", *M, *pins); o = ix("harp_strings", *st)

@part
def south_wall():
    fr = lin(232, 196, 160); tilt(pic("portrait", .575, .565, (4.07, .35, 3.255), 180, col=fr, fw=.009, fd=.032), 4.07, .06, 3.22, rx=5); tb(white, .30, .026, .07, (4.07, .0, 3.215))
    tilt(pic("landscape", .22, .27, (3.56, .175, 3.24), 180, col=lin(240, 238, 232), fw=.018, fd=.02), 3.56, .02, 3.22, rx=7)
    # white easel stand: triangle foot, post, small tilted tray
    st = [tb(white, .42, .035, .035, (0, 0, .20), bevel=.003)] + [tilt([tb(white, .035, .034, .46, (s * .105, .0005, 0), ry=s * 26, bevel=.003)], 0, 0, 0)[0] for s in (-1, 1)] + [tb(white, .26, .03, .035, (0, .001, .02), bevel=.003), tb(white, .035, .80, .035, (0, .03, .02), bevel=.003), tb(white, .028, .34, .028, (0, .78, .02), bevel=.003), tb(black, .045, .05, .045, (0, .77, .02), bevel=.006), tc(black, .008, .06, (.02, .795, .02), rz=90)]; tray = tilt([tb(white, .27, .012, .19, (0, 1.11, .02), bevel=.003), tb(white, .27, .02, .012, (0, 1.12, .11), bevel=.003)], 0, 1.11, .02, rx=16); put(3.12, 0, 2.86, 170, st + tray)
    # the flat black case with its wooden lid, and the pale basket with a cable
    tilt([tb(black, .34, .25, .06, (2.16, .01, 3.25), ry=4, bevel=.008)], 2.16, .01, 3.25, rx=9); tilt([box("lid", .30, .13, .035, (2.14, .005, 3.14), table, ry=-6, bevel=.004)], 2.14, .005, 3.14, rx=12)
    b = soft("bk2", .22, .24, .20, (1.74, .002, 3.18), matte, r=.03, n=(10, 8, 9), bulge=.01, wr=.002); tint(b, lin(170, 158, 142), matte); tc(lin(110, 100, 88), .08, .002, (1.74, .247, 3.18), m=matte, bevel=0); tint(tube("cb", [(1.74, .24, 3.18), (1.70, .34, 3.20), (1.60, .30, 3.24), (1.62, .12, 3.27), (1.72, .02, 3.05), (1.86, .012, 2.98)], .004, paint, 6), black, paint); tint(tube("cb", [(1.78, .24, 3.16), (1.80, .42, 3.22), (1.70, .52, 3.28), (1.66, .46, 3.30)], .0045, paint, 6), lin(150, 146, 140), paint)

# ---------------------------------------------------------------- south-west corner
@part
def recliner():   # a slim black zero-gravity chair: stretched panels of soft leather, sewn across, creased where somebody sits
    Q = (.98, 0, 2.62, 132); hide = D.Atlas("hide", .36); BLK = np.array((33, 34, 39)) / 255; side = []; grainy = lambda h, w, size, sd: D.slow(h, w, .8, sd) * .00005 + D.slow(h, w, 1.8, sd + 1) * .00006
    def worn(op, f, size, sd): h, w = f.shape; k = D.slow(h, w, 46, sd) * .5 + .5; return D.dyed(np.clip(BLK * (1 + .16 * np.clip(k, 0, 1) ** 2 + .04 * D.slow(h, w, 2, sd + 5))[..., None], 0, 1), op, 1 - .25 * D.cavity(f, size, (.003, .010), (.0005, .0015)), .55, (1., 1., .95))
    PH, PWD = 512, 1024; pf = D.creases(PH, PWD, (1., .5), 120, (.03, .16), (.0018, .0050), .30, 5, bend=6) + grainy(PH, PWD, (1., .5), 3); plain = hide(worn(np.ones((PH, PWD)), pf, (1., .5), 9), D.normal(pf, (1., .5)))
    def panel(name, fn, size, n, rows, lo, h, sd, press=2., full=1.016, dent=None, thick=.075):
        """fn(u, v): the frame it is stretched on (v up or back to front), sewn down round the rim and along rows (0..1)"""
        nu, nv = n; U, V_ = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); P0 = np.stack(np.broadcast_arrays(*fn(U, V_)), -1).astype(float); N = D.gnormal(P0); S_ = np.zeros((nv + 1, nu + 1), bool); S_[[0, nv]] = True; S_[:, [0, nu]] = True; rw = [int(round(r * nv)) for r in rows]; S_[rw] = True
        P1 = P0 + N * (np.where(S_, 0, .006 + .003 * D.slow(nv + 1, nu + 1, 7, sd)))[..., None]; k = D.Cloth(); k.add(P1, (size[0] * 1.003, size[1] * full), bend=.10, shear=.5, squash=.6, pins=np.flatnonzero(S_.ravel()), press=press); k.L = [np.linalg.norm(P0.reshape(-1, 3)[c[:, 0]] - P0.reshape(-1, 3)[c[:, 1]], axis=1) * (1.003 if i in (0, 4, 6, 8) else full if i in (1, 5, 7, 9) else (1.003 + full) / 2) for i, c in enumerate(k.c)];   # cut to fit the frame, a little long from seam to seam
        V = k.run([D.ball_s(*q) for q in (dent or ())], .8, CACHE, name, g=0., damp=6., thick=0, mu=.3, ver=7)[0]
        w = 1024; f = D.creases(h, w, size, int(40 + 240 * size[0] * size[1]), (.02, .14), (.0016, .0046), .34, sd, turn=lambda x, y: .1 * np.sin(y * 20), jitter=.55, bend=8, keep=lambda x, y: .35 + .65 * np.exp(-((x / size[0] - .5) / .30) ** 2)) + grainy(h, w, size, sd)
        for r in [0.012, *rows, .988]: e = ((np.arange(h) + .5) / h - r) * size[1]; f -= (.0022 * np.exp(-(e / .0030) ** 2))[:, None]; f += .0009 * (np.exp(-((np.abs(e) - .0075) / .0012) ** 2))[:, None] * (np.sin(np.arange(w) / w * size[0] * 2 * pi / .0060) > -.35)[None]    # the seam and its double row of stitches
        G = D.resample(V, *lo, 0); op = D.up(D.seen(V, reach=.05, rays=30), h, w); m = hide(worn(op, f, size, sd + 20), D.folds_down(V, G, (h, w), f, size)); return D.sheet(name, D.B(G), m, thick=thick, lip=3, back=.03, crisp=True)
    rnd = lambda u, c=.12: np.sign(u - .5) * (np.abs(2 * u - 1)) * .5
    for s in (-1, 1): side += [tb(black, .045, .13, .70, (s * .30, .0, -.02), bevel=.008), tb(black, .04, .40, .07, (s * .30, .10, -.20), bevel=.008), tb(black, .04, .34, .07, (s * .30, .10, .22), bevel=.008), soft("armp", .092, .080, .60, (s * .338, .50, -.02), plain, r=.030, n=(5, 4, 12), bulge=.008, wr=.0016, wf=14, seed=40 + s, rx=-4), soft("arms", .055, .30, .50, (s * .328, .20, -.02), plain, r=.024, n=(5, 7, 14), bulge=.006, wr=.0016, seed=44 + s)]
    side += [box("ubase", .56, .16, .56, (0, .14, 0), matte, bevel=.02)]; tint(side[-1], black, matte)
    side += [soft("sbox", .552, .125, .565, (0, .300, .032), plain, r=.035, n=(12, 4, 12), bulge=.004, wr=.001, seed=50), panel("recl_sit", lambda u, v: ((u - .5) * .545, .435 - .022 * np.sin(np.pi * np.clip(v * 1.1, 0, 1)) * np.sin(np.pi * u) - .050 * np.clip((v - .84) / .16, 0, 1) ** 2, -.235 + .545 * v), (.545, .553), (54, 56), (.80,), (22, 24), 560, 11, press=1.1, thick=.012)]
    # the back: one long panel with three seams, slimmer towards the head, a small pillow buttoned over the top
    wd = lambda v: (.55 - .020 * v) * (1 - .16 * np.clip((v - .88) / .12, 0, 1) ** 2.6)
    back = [soft("shell", .545, .775, .105, (0, .375, -.272), plain, r=.045, n=(8, 10, 4), bulge=.002, wr=.001, seed=52), panel("recl_b", lambda u, v: ((u - .5) * wd(v), .385 + .775 * v, -.215 + .030 * np.exp(-((v - .22) / .16) ** 2) + .030 * np.clip((v - .72) / .28, 0, 1) + .012 * (2 * u - 1) ** 2), (.55, .78), (54, 76), (.36, .62), (22, 34), 720, 12, press=2., thick=.014)]
    back += [panel("recl_h", lambda u, v: ((u - .5) * .37, .925 + .150 * v, -.128 + .004 * v + .004 * (2 * u - 1) ** 2), (.37, .15), (38, 18), (), (20, 9), 256, 13, press=3., full=1.03, thick=.045)]
    tilt(back, 0, .38, -.24, rx=-17); foot = [panel("recl_f", lambda u, v: ((u - .5) * .54, .065 + .285 * v, .435 - .085 * v + .015 * np.sin(np.pi * v)), (.54, .30), (54, 32), (), (18, 12), 420, 14, press=2., thick=.012), soft("fr", .54, .285, .075, (0, .070, .352), plain, r=.032, n=(8, 5, 3), bulge=.002, wr=.001, seed=80, rx=-14), tb(black, .44, .03, .04, (0, .10, .28), bevel=.004)]
    M_ = hide.done(); v0, v1 = hide.at[0]
    for o in [q for q in flat(side + back + foot) if q.name.split(".")[0] in ("armp", "arms", "sbox", "shell", "fr")]: uv = o.data.uv_layers.active.data; a = np.empty(len(uv) * 2, np.float32); uv.foreach_get("uv", a); a = a.reshape(-1, 2); a = a - (a.max(0) + a.min(0)) / 2; a[:, 0] = np.clip(.5 + a[:, 0], .01, .99); y_ = (a[:, 1]); a[:, 1] = v0 + (v1 - v0) * (.02 + .96 * np.abs(((y_ * 2 + .5) % 2) - 1) * 1.); uv.foreach_set("uv", a.ravel())
    put(*Q, side + back + foot); a = math.radians(Q[3]); loc = lambda x, y, z: (Q[0] + x * math.cos(a) + z * math.sin(a), y, Q[2] - x * math.sin(a) + z * math.cos(a))
    b = ix("recl_back", *back); pivot(b, *loc(0, .40, -.22)); f = ix("recl_foot", *foot); pivot(f, *loc(0, .35, .30)); ix("recl_seat", *side)

def veneer(o, y0, zc, shelves):   # the stained board at the back of the cabinet: long grain, darker under each shelf and into the corners
    v = verts(o); L = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", L); y, z = v[:, 2], -v[:, 1]; g = n3(np.stack([y * .5, z * 9, 0 * y], 1), 6, 3) * .10 + n3(np.stack([y * 1.2, z * 26, 0 * y], 1), 6, 4) * .07; f = 1 + g; f = f * (1 - .16 * np.clip(np.abs(z - zc) / .8, 0, 1) ** 3)
    for s_ in shelves: f = f * (1 - .42 * np.exp(-np.clip(s_ - y, 0, 9) / .055) * (y < s_ + .002))
    a = o.data.color_attributes["Col"].data; c = np.empty(len(L) * 4, np.float32); a.foreach_get("color", c); c = c.reshape(-1, 4); c[:, :3] *= f[L][:, None]; a.foreach_set("color", np.clip(c, 0, 1).ravel())
@part
def west_wall():
    # white cabinet with two glass doors over the ledge
    z0, z1, y0, y1, D = 1.72, 3.32, LEDGE + .002, 2.30, .115; zc, w = (z0 + z1) / 2, z1 - z0; X = W + D; in_ = lin(150, 88, 46)
    back_ = sheet("cin", lambda u, v: (W + .024 + 0 * u, y0 + .02 + (y1 - y0 - .04) * v, z1 - .02 - (w - .04) * u), 40, 28, matte); tint(back_, lin(118, 76, 46), matte); veneer(back_, y0, zc, (y0 + .36, y0 + .70, y1 - .03)); [tb(white, D, .03, w, (W + D / 2, y, zc), bevel=.002) for y in (y0, y1 - .03)]; [tb(white, D, y1 - y0, .025, (W + D / 2, y0, z), bevel=.002) for z in (z0 + .0125, z1 - .0125)]; tb(white, D - .02, y1 - y0, .02, (W + D / 2 - .004, y0, zc), bevel=.002)
    [box("shelf", D - .035, .016, w - .05, (W + D / 2 - .004, y, zc), table, bevel=.002) for y in (y0 + .36, y0 + .70)]; tb(white, .019, y1 - y0 - .11, .07, (X + .008, y0 + .057, zc), bevel=.002); [tb(white, .0195, .06, w - .118, (X + .008, y, zc), bevel=.002) for y in (y0, y1 - .06)]; [tb(white, .02, y1 - y0, .06, (X + .008, y0, z), bevel=.002) for z in (z0 + .03, z1 - .03)]
    for nm, a, b, hinge in (("cab_door", z0 + .055, zc - .030, z0 + .055), ("cab_door2", zc + .030, z1 - .055, z1 - .055)):
        c, dw, lo, hi, fw = (a + b) / 2, b - a, y0 + .05, y1 - .045, .062; x = X + .026; d = [tb(white, .024, hi - lo, fw, (x, lo, z), bevel=.004) for z in (a + fw / 2, b - fw / 2)] + [tb(white, .0235, fw, dw - 2 * fw + .004, (x, y, c), bevel=.004) for y in (lo, hi - fw)] + [box("gl", .003, hi - lo - 2 * fw + .01, dw - 2 * fw + .01, (x, lo + fw - .005, c), glass, bevel=0)]; kz = zc - .030 - .030 if nm == "cab_door" else zc + .030 + .030; d += [ball("kn", .0135, (x + .026, lo + .20, kz), steel, 2), cyl("ks", .005, .02, (x + .008, lo + .20, kz), steel, rz=-90, n=10)]; o = ix(nm, *d); pivot(o, x, lo, hinge)
    s1, s2, bx = y0 + .376, y0 + .716, W + .064; zr, zl = zc - .37, zc + .37
    pic("bearded", .28, .30, (W + .045, y0 + .195, zr), 90, -5, col=lin(60, 170, 170), fw=.004, fd=.02); tb(lin(236, 232, 226), .10, .24, .018, (bx, y0 + .03, zr + .22), bevel=.002); tb(lin(120, 110, 150), .10, .23, .015, (bx, y0 + .03, zr + .245), bevel=.002)
    R = lambda pts, col, x, y, z, n=28: tint(lathe("fig", pts, (x, y, z), paint, n), col, paint); por = lin(222, 216, 206)   # porcelain lady on a lotus
    lz = zr; fig = [R([(.001, 0), (.050, 0), (.054, .010), (.040, .022), (.036, .030), (.044, .038), (.047, .060), (.042, .105), (.033, .140), (.026, .158), (.031, .182), (.036, .200), (.030, .216), (.014, .224), (.011, .236), (.001, .238)], por, bx, s1, lz, 32), tint(ball("hd", .0195, (bx + .006, s1 + .250, lz), paint, 3, (1, 1.22, .95)), por, paint), tint(ball("bun", .013, (bx - .003, s1 + .284, lz), paint, 2, (1, 1.1, 1)), por, paint), tint(sheet("veil", lambda u, v: (bx - .004 - np.cos((u - .5) * 3.6) * (.021 + .020 * v), s1 + .278 - .155 * v, lz + np.sin((u - .5) * 3.6) * (.021 + .022 * v)), 14, 10, matte), por, matte), *[tint(ball("hn", .0085, (bx + .036, s1 + .178, lz + s * .006), paint, 2, (.9, 1.9, .6)), por, paint) for s in (-1, 1)], *[tint(tube("sl", [(bx + .004, s1 + .200, lz + s * .033), (bx + .018, s1 + .166, lz + s * .034), (bx + .034, s1 + .172, lz + s * .010)], .0098, paint, 8, res=5), por, paint) for s in (-1, 1)], *[tint(tube("cuff", [(bx + .018, s1 + .160, lz + s * .032), (bx + .026, s1 + .120, lz + s * .036), (bx + .024, s1 + .085, lz + s * .038)], .0060, paint, 6, res=4), por, paint) for s in (-1, 1)], *[tint(ball("pt", .014, (bx + .046 * math.cos(a), s1 + .022, lz + .046 * math.sin(a)), paint, 2, (.8, 1.2, .8)), lin(232, 190, 194), paint) for a in np.linspace(0, 6.283, 11, endpoint=False)]]; glazed(ix("lady", *fig))
    for zz, c1, c2, sd in ((zr, (186, 34, 44), (226, 190, 90), 1), (zl, (40, 110, 70), (210, 60, 60), 2)):   # bright little folk ornaments with candle arms
        k = .85 if sd == 2 else 1; o = [R([(.001, 0), (.030, 0), (.034, .006), (.014, .016), (.012, .05), (.030, .065), (.026, .10), (.010, .112), (.001, .114)], lin(*c1), bx, s2, zz, 20)]
        for i in range(-3, 4):
            if i == 0: continue
            e = (bx + .01 * (-1) ** i, s2 + .10 + .012 * (3 - abs(i)), zz + i * .028 * k); o += [tint(tube("br", [(bx, s2 + .07, zz), (bx, s2 + .075, zz + i * .016 * k), e], .0032, paint, 6, res=4), lin(*c1), paint), tint(ball("bd", .0085, e, paint, 2), lin(*c2), paint), tint(cyl("cn", .0036, .026, (e[0], e[1] + .006, e[2]), paint, n=8, bevel=0), white, paint)]
        for i, cc in enumerate(((50, 130, 80), (240, 236, 224), (222, 60, 90), (250, 200, 70))): o.append(tint(ball("fl", .011, (bx + .024, s2 + .055 + .014 * i, zz + (-1) ** i * .013), paint, 2, (.7, 1, 1)), lin(*cc), paint))
        glazed(ix("orn_a" if sd == 1 else "orn_b", *o))
    pic("riders", .27, .165, (W + .045, s1 + .115, zl - .02), 90, -6, col=lin(26, 24, 24), fw=.022, fd=.018)
    fan = []   # pink folding fan
    for i in range(17): a0, a1 = [math.radians(12 + 156 * q / 17) for q in (i, i + 1)]; dx = .0045 * (-1) ** i; r0, r1 = .055, .155; fz, fy = zl, y0 + .045; bm = bmesh.new(); pts = [(bx + .02 + s * dx, fy + r * math.sin(a), fz - r * math.cos(a)) for r, a, s in ((r0, a0, -1), (r1, a0, -1), (r1, a1, 1), (r0, a1, 1))]; bm.faces.new([bm.verts.new((p[0], -p[2], p[1])) for p in pts]); fan.append(tint(from_bm("fn", bm, matte, smooth=False), lin(226, 84, 150) if i % 5 else lin(246, 150, 190), matte)); am = (a0 + a1) / 2; fan.append(tint(tube("rb", [(bx + .02, fy, fz), (bx + .02, fy + .058 * math.sin(am), fz - .058 * math.cos(am))], .002, matte, 4, res=1), lin(214, 170, 110), matte))
    o = ix("fan", *fan); pivot(o, bx + .02, y0 + .045, zl)
    # dried flowers in a bud vase and small stones on the ledge
    Y, vz, vx = LEDGE + .001, 1.56, W + .038; lathe("vase", [(.001, .002), (.020, .002), (.024, .01), (.022, .05), (.012, .075), (.013, .092), (.011, .092), (.010, .075), (.019, .05), (.020, .012), (.001, .008)], (vx, Y, vz), glass, 22); tc(lin(196, 168, 90), .016, .035, (vx, Y + .009, vz), r2=.016)
    for k in range(9):
        a = rng.uniform(-.5, .5); h = rng.uniform(.20, .36); e = (vx + rng.uniform(-.02, .045), Y + h, vz + a * .22); c = (vx, Y + .09, vz); mid = ((c[0] + e[0]) / 2, (c[1] + e[1]) / 2 + .03, (c[2] * 1.3 + e[2] * .7) / 2); tint(tube("st", [(vx, Y + .02, vz), c, mid, e], .0013, matte, 4, res=4), lin(140, 116, 80), matte)
        for q in range(4): t = q / 4; p = [mid[i] + (e[i] - mid[i]) * (1 - t * .9) + rng.normal(0, .006) for i in range(3)]; tint(ball("bl", rng.uniform(.007, .014), p, matte, 1, (1, .8, 1)), lin(*[(176, 60, 70), (220, 190, 186), (206, 150, 160), (120, 60, 66)][(k + q) % 4]), matte)
    [tint(ball("sto", r, (W + .045, Y + r * .4, z), matte, 2, (1, .6, 1.3)), lin(*c), matte) for z, r, c in ((1.64, .014, (176, 70, 66)), (1.47, .012, (190, 160, 140)), (1.445, .017, (150, 60, 60)))]
    # woven trunk under the ledge
    T = [soft("tr", .44, .36, .80, (0, .006, 0), straw, r=.018, n=(6, 5, 11), bulge=.008, wr=.004, wf=14, seed=90)] + [soft("tl", .455, .06, .405, (0, .352, s * .206), straw, r=.02, n=(10, 3, 10), bulge=.010, wr=.003, wf=16, seed=91 + s) for s in (-1, 1)]; put(W + .245, 0, 2.02, 0, T)
    pz = 2.02; [tint(q, c, matte) for q, c in ((soft("fold1", .30, .035, .26, (W + .25, .415, pz + .16), matte, r=.014, n=(10, 3, 8), bulge=.006, wr=.004), lin(150, 70, 60)), (soft("fold2", .28, .03, .25, (W + .25, .449, pz + .16), matte, r=.013, n=(10, 3, 8), bulge=.008, wr=.004), lin(206, 180, 140)))]

@part
def keyboard():
    L, D, T = 1.24, .235, .06; k = [tb(white, L, T, D, (0, 0, 0), bevel=.010, seg=3), tb(lin(40, 40, 44), L - .06, .004, .008, (0, T - .001, -.010), bevel=0)]; wk = (L - .07) / 52
    k.append(tb(lin(246, 245, 240), wk * 52, .010, .118, (0, T - .002, .054), bevel=0)); k += [tint(picture('gap', .0014, .117, paint, (-L / 2 + .035 + wk * i, T + .0085, .054), 0, -90), lin(96, 96, 98), paint) for i in range(1, 52)]
    for i in range(51):
        if (i + 5) % 7 in (0, 1, 3, 4, 5): k.append(tb(black, wk * .56, .020, .074, (-L / 2 + .035 + wk * (i + 1), T - .001, .031), bevel=0))
    k += [tb(lin(24, 30, 40), .085, .003, .038, (.02, T - .0005, -.065), bevel=.001), tc(lin(60, 60, 64), .013, .010, (.11, T - .001, -.065)), tc(lin(60, 60, 64), .010, .010, (-.42, T - .001, -.065))] + [tb(lin(150, 152, 156), .012, .003, .006, (x, T - .001, z), bevel=0) for x in np.linspace(-.30, -.06, 9) for z in (-.085, -.060, -.040)] + [tb(lin(150, 152, 156), .012, .003, .006, (x, T - .001, z), bevel=0) for x in np.linspace(.17, .36, 7) for z in (-.085, -.060)]
    R = Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))   # stand it on its end, keys to the room, then lean it on the wall
    for o in k: o.matrix_world = Matrix.Rotation(math.radians(90), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(-90), 4, "Z") @ o.matrix_world
    for o in k: o.matrix_world = Matrix.Translation(P(.22, L / 2 + .012, .13)) @ Matrix.Rotation(math.radians(-4.5), 4, "Y") @ Matrix.Rotation(math.radians(5), 4, "X") @ o.matrix_world
    bpy.context.view_layer.update(); ix("keyboard", *k)

@part
def mirror():
    m = next(q for q in PLAN["mirrors"] if q["id"] == "m_living"); w, h, fw = m["w"], m["h"], .016; M = Matrix.Translation(P(*m["at"])) @ Matrix.Rotation(math.radians(m["yaw"]), 4, "Z") @ Matrix.Rotation(math.radians(-m["tilt"]), 4, "X"); o = []
    for sx, sy, a, b in ((0, 1, w + 2 * fw, fw), (0, -1, w + 2 * fw, fw), (1, 0, fw, h), (-1, 0, fw, h)): q = box("mf", a, b, .034, (0, 0, 0), gold, bevel=.004, base=False); q.matrix_world = M @ Matrix.Translation((sx * (w + fw) / 2, .005, sy * (h + fw) / 2)); o.append(q)
    q = tint(box("mb", w, h, .008, (0, 0, 0), matte, bevel=0, base=False), lin(60, 52, 44), matte); q.matrix_world = M @ Matrix.Translation((0, .014, 0))

VIEWS = dict(plant=((4.7, 1.45, 1.5), (6.2, .35, 2.7), 50), shagv=((4.6, .9, 1.0), (5.3, .2, .65), 45), lady=((.95, 1.75, 2.15), (.1, 1.72, 2.15), 40), chair=((5.5, 1.5, .9), (3.95, .5, 2.5), 62), chair2=((2.3, 1.5, 3.0), (4.0, .5, 2.3), 62), couch=((2.55, 1.62, -1.75), (5.4, .75, -.55), 62), down=((2.35, 1.6, -.35), (4.55, .35, -.15), 62), door=((3.0, 1.6, .2), (6.2, .75, 1.35), 62), wall=((4.0, 1.55, .3), (6.6, 1.35, .75), 60), tex=((5.6, 1.45, 1.55), (6.6, 1.2, 1.68), 62), south=((5.9, 1.55, 1.75), (4.9, .35, 3.1), 62), port=((4.6, 1.5, 1.5), (4.0, .75, 3.4), 62), throw=((2.7, 1.45, 1.35), (3.75, .45, 2.35), 48), heap=((3.5, 1.45, -1.3), (5.2, .25, -.6), 50), skin=((5.9, 1.55, 1.0), (4.9, .1, 2.7), 62), swc=((3.1, 1.6, 1.1), (.75, .95, 2.75), 62), cab=((1.75, 1.6, 1.75), (.05, 1.5, 2.15), 62), keys=((1.75, 1.6, 1.75), (.55, .95, -1.4), 62), north=((4.0, 1.6, -1.2), (5.2, .4, -2.7), 62), harp=((4.9, 1.1, 2.3), (4.7, .15, 3.25), 55), trunk=((1.5, 1.3, 1.6), (.3, .6, 2.3), 60))
def squeeze(path):
    """rewrites the glb with 16-bit positions, 8-bit normals and no unused UVs (KHR_mesh_quantization, which three.js reads as it is)"""
    import struct
    b = path.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); D = b[28 + n:]; A, V = j["accessors"], j["bufferViews"]; out, views, acc, seen = bytearray(), [], [], {}; T = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; C = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    def read(i): a = A[i]; k = C[a["type"]]; o = V[a["bufferView"]].get("byteOffset", 0) + a.get("byteOffset", 0); return np.frombuffer(D, T[a["componentType"]], a["count"] * k, o).reshape(-1, k)
    def add(raw, target=None, stride=None): out.extend(b"\0" * (-len(out) % 4)); v = dict(buffer=0, byteOffset=len(out), byteLength=len(raw)); target and v.update(target=target); stride and v.update(byteStride=stride); out.extend(raw); views.append(v); return len(views) - 1
    def attr(a, ct, typ, norm, **k): a = np.pad(a, ((0, 0), (0, -a.shape[1] * a.itemsize % 4 // a.itemsize))); acc.append(dict(bufferView=add(a.tobytes(), 34962, a.shape[1] * a.itemsize), componentType=ct, count=len(a), type=typ, **({"normalized": True} if norm else {}), **k)); return len(acc) - 1
    mats = [json.dumps(m) for m in j["materials"]]; used = {}
    for nd in j["nodes"]: "mesh" in nd and used.setdefault(nd["mesh"], []).append(nd)
    for mi, m in enumerate(j["meshes"]):
        ps = [read(p["attributes"]["POSITION"]) for p in m["primitives"]]; lo, hi = np.min([p.min(0) for p in ps], 0), np.max([p.max(0) for p in ps], 0); c, s = (lo + hi) / 2, float((hi - lo).max() / 2 * 1.0001)
        for p, x in zip(m["primitives"], ps):
            at = p["attributes"]; q = np.round((x - c) / s * 32767).astype(np.int16); K = [q.astype(np.int64), np.round(read(at["NORMAL"]) * 127).astype(np.int64)] + ([np.round(read(at["TEXCOORD_0"]).astype(np.float64) * 65535).astype(np.int64)] if "Texture" in mats[p["material"]] and "TEXCOORD_0" in at else []) + ([np.round(read(at["COLOR_0"]).astype(np.float64) / (np.iinfo(read(at["COLOR_0"]).dtype).max if read(at["COLOR_0"]).dtype != np.float32 else 1) * 255).astype(np.int64)] if "COLOR_0" in at and "Texture" not in mats[p["material"]] else [])
            _, first, inv = np.unique(np.concatenate(K, 1), axis=0, return_index=True, return_inverse=True); o_ = np.argsort(first); rk = np.empty_like(o_); rk[o_] = np.arange(len(o_)); first = first[o_]; inv = rk[inv.ravel()]; q = q[first]; full = read; read_ = lambda i, first=first: full(i)[first]      # equal corners become one
            new = dict(POSITION=attr(q, 5122, "VEC3", True, min=q.min(0).tolist(), max=q.max(0).tolist()), NORMAL=attr(np.round(read_(at["NORMAL"]) * 127).astype(np.int8), 5120, "VEC3", True))
            if "Texture" in mats[p["material"]]: w = read_(at["TEXCOORD_0"]); unit = w.min() >= 0 and w.max() <= 1; new["TEXCOORD_0"] = attr(np.round(w * 65535).astype(np.uint16), 5123, "VEC2", True) if unit else attr(w.astype(np.float32), 5126, "VEC2", False)
            if "COLOR_0" in at and "Texture" not in mats[p["material"]]: k = read_(at["COLOR_0"]); k = k.astype(np.float32) / (np.iinfo(k.dtype).max if k.dtype != np.float32 else 1); new["COLOR_0"] = attr(np.round(k * 255).astype(np.uint8), 5121, f"VEC{k.shape[1]}", True)
            i = inv[full(p["indices"]).ravel()]; small = i.max() < 65535; acc.append(dict(bufferView=add(i.astype(np.uint16 if small else np.uint32).tobytes(), 34963), componentType=5123 if small else 5125, count=len(i), type="SCALAR")); p["attributes"], p["indices"] = new, len(acc) - 1
        for nd in used[mi]: nd["_q"] = (c.tolist(), s)
    for nd in [q for q in j["nodes"] if "_q" in q]:   # the mesh hangs under its node, so the node keeps its own origin and turn
        c, s = nd.pop("_q"); j["nodes"].append(dict(mesh=nd.pop("mesh"), translation=c, scale=[s] * 3, name=nd["name"] + "_m")); nd["children"] = nd.get("children", []) + [len(j["nodes"]) - 1]
    for im in j["images"]: v = V[im["bufferView"]]; im["bufferView"] = add(D[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]])
    j.update(accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(out))]); [j.setdefault(k, []).append("KHR_mesh_quantization") for k in ("extensionsUsed", "extensionsRequired")]; js = json.dumps(j, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4); out.extend(b"\0" * (-len(out) % 4)); path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(out)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(out), b"BIN\0") + bytes(out)); log("squeezed", round(path.stat().st_size / 1e6, 2), "MB")
if "export" in ARGS: finish(quality=62, small=False); squeeze(PLAY / "living_s.glb")
if "preview" in ARGS:
    import os; context("shell"); bpy.context.scene.cycles.transparent_max_bounces = 48; size = (360, 480) if "draft" in ARGS else (540, 720)
    for a in ARGS:
        if a in VIEWS: e, t, fv = VIEWS[a]; preview(CACHE / f"p_{a}.png", e, t, fv, size, 14 if "draft" in ARGS else 32, 2.4)
log("tris", sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH" and not o.get("context")))
