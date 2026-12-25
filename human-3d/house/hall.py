"""The little hall: the altar with the two mermaids and the open shell, the blue scroll, the basket, a robe on a hook.
hall.py [export] [draft] [preview view ...]"""
import sys, pathlib, hashlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kit import *
import clutter as X
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, zoom
import drape as D; start("hall"); ARGS = sys.argv[1:]; CACHE = BUILD.parent / "w_house" / "hall"; Y = .16; W, E, N, S = -7.53, -5.07, -1.53, .53   # floor and the inner faces of the walls
ALTAR = (-7.275, -.375); TOP = Y + .64; TW, TD = .51, .49   # table: centre, top height, width along the wall, depth

# ---------------------------------------------------------------- small tools
lin = lambda *c: tuple(((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in c)
rgb = lambda *c: np.array(c, np.float32) / 255
arr = lambda im: np.asarray(im.convert("RGB"), np.float32) / 255
img = lambda name, a, linear=False: image(name, a[::-1], linear)      # pictures here are painted with row 0 at the top
def noise(h, w, cell, seed, octaves=4):   # tiles, about -1..1
    r = np.random.default_rng(seed); cy, cx = cell if hasattr(cell, "__len__") else (cell, cell); out = np.zeros((h, w), np.float32); amp = 1.
    for _ in range(octaves):
        g = r.normal(0, 1, (max(1, round(h / cy)), max(1, round(w / cx)))); y, x = np.arange(h) / h * g.shape[0], np.arange(w) / w * g.shape[1]; a, b = y.astype(int), x.astype(int); fy, fx = y - a, x - b; fy, fx = (fy * fy * (3 - 2 * fy))[:, None], fx * fx * (3 - 2 * fx); A, B = (a + 1) % g.shape[0], (b + 1) % g.shape[1]
        out += amp * ((g[a][:, b] * (1 - fx) + g[a][:, B] * fx) * (1 - fy) + (g[A][:, b] * (1 - fx) + g[A][:, B] * fx) * fy); amp *= .55; cy = max(1, cy / 2); cx = max(1, cx / 2)
    return out / 1.25
def bump(h, k=2.): gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k, (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * k; n = np.stack([-gx, -gy, np.ones_like(gx)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5
def n3(p, f, seed, k=14):                 # soft 3D noise, about -1..1
    r = np.random.default_rng(seed); d = r.normal(0, 1, (k, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; return np.sin(p @ d.T * f * r.uniform(.6, 1.5, k) + r.uniform(0, 6.28, k)).sum(1) / k ** .5
def mesh(name, v, f, m, uv=None, smooth=True):   # v in house axes
    v = np.asarray(v, np.float64); me = bpy.data.meshes.new(name); me.from_pydata(np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).tolist(), [], np.asarray(f).tolist())
    if uv is not None: l = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", l); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv, np.float32)[l].ravel())
    if smooth: me.shade_smooth()
    me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); m and me.materials.append(m); return o
def sheet(name, fn, nx, ny, m, uvs=(0, 0, 1, 1), flip=False, thick=0):
    """fn(u, v) arrays -> house points (x, y, z); the face looks along d/du x d/dv"""
    g, w = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)); u, v = g.ravel(), w.ravel(); q = np.stack(np.broadcast_arrays(*fn(u, v), u), 1)[:, :3]; i, j = np.meshgrid(np.arange(nx), np.arange(ny)); k = (j * (nx + 1) + i).ravel(); f = np.stack([k, k + 1, k + nx + 2, k + nx + 1], 1)
    o = mesh(name, q, f[:, ::-1] if flip else f, m, np.stack([uvs[0] + (uvs[2] - uvs[0]) * u, uvs[1] + (uvs[3] - uvs[1]) * v], 1)); thick and mod(o, "SOLIDIFY", thickness=thick, offset=-1); return o
flat = lambda L: [o for q in L for o in (flat(q) if isinstance(q, (list, tuple)) else [q])]
def put(objs, x, y, z, ry=0, rx=0, rz=0, s=1.):   # carries a group built around the origin to its place
    M = Matrix.Translation(P(x, y, z)) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(-rz), 4, "Y") @ Matrix.Scale(s, 4); objs = flat([objs])
    bpy.context.view_layer.update()
    for o in objs: o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update(); return objs
def verts(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def setv(o, v): o.data.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); o.data.update(); return o
def edges(o): e = np.empty(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get("vertices", e); return e.reshape(-1, 2)
def relax(v, e, k, w):                    # moves every point towards the middle of its neighbours
    s_, n_ = np.zeros(v.shape), np.zeros(len(v))
    for a, b in ((0, 1), (1, 0)): np.add.at(s_, e[:, a], v[e[:, b]]); np.add.at(n_, e[:, a], 1)
    return v + (k * np.where(n_ > 1, w, 0))[:, None] * (s_ / np.maximum(n_, 1)[:, None] - v)
def paint(o, col, m):                     # one linear colour per vertex
    c = np.clip(np.asarray(col, np.float32), 0, 1); s = np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055); l = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", l); a = o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); a.data.foreach_set("color_srgb", np.concatenate([s[l], np.ones((len(l), 1), np.float32)], 1).ravel()); return setm(o, m)
def strand(name, pts, r, m, n=7, step=None):   # a tube whose radius may follow a function of 0..1
    p = np.array(pts, float); t = np.arange(len(p)); k = step or (len(p) - 1) * 6; s = np.linspace(0, len(p) - 1, k + 1); i = np.clip(s.astype(int), 0, len(p) - 2); f = (s - i)[:, None]; q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    c_ = .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3); D = np.gradient(c_, axis=0); D /= np.linalg.norm(D, axis=1)[:, None] + 1e-12; up = np.array([0, 1, 0]) if abs(D[:, 1]).mean() < .8 else np.array([1, 0, 0]); A = np.cross(D, up); A /= np.linalg.norm(A, axis=1)[:, None] + 1e-9; B = np.cross(D, A); R = np.array([r(x) if callable(r) else r for x in np.linspace(0, 1, k + 1)]); ang = np.arange(n) / n * 2 * np.pi
    v = (c_[:, None] + (A[:, None] * np.cos(ang)[None, :, None] + B[:, None] * np.sin(ang)[None, :, None]) * R[:, None, None]).reshape(-1, 3); F = [(j * n + h, j * n + (h + 1) % n, (j + 1) * n + (h + 1) % n, (j + 1) * n + h) for j in range(k) for h in range(n)]; v = np.concatenate([v, [c_[0], c_[-1]]]); F3 = [(h, len(v) - 2, (h + 1) % n, h) for h in range(n)] + [(k * n + (h + 1) % n, len(v) - 1, k * n + h, k * n + (h + 1) % n) for h in range(n)]
    uv = np.concatenate([np.stack([np.tile(np.arange(n) / n, k + 1), np.repeat(np.linspace(0, 1, k + 1), n)], 1), [[.5, 0], [.5, 1]]]); o = mesh(name, v, F, m, uv); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    for a, b, c, _ in F3: bm.faces.new((bm.verts[a], bm.verts[b], bm.verts[c]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); return o
def cloth(name, o, solids, frames=60, pin=None, bend=.4, stretch=15, mass=.25, selfhit=False, dist=.006, ver=0, friction=20, damp=6, fine=1):
    """lets a sheet fall over solids and keeps the result (cached)"""
    v = verts(o); key = hashlib.md5(repr((ver, frames, bend, stretch, mass, dist, selfhit, v.shape, np.round(v, 3).tobytes(), [np.round(np.array(s.matrix_world), 3).tolist() for s in solids])).encode()).hexdigest()[:10]; f = CACHE / f"cloth_{name}_{key}.npy"
    if f.exists(): return setv(o, np.load(f))
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames; mods = []
    for s in solids: mods.append((s, s.modifiers.new("hit", "COLLISION"))); s.collision.thickness_outer = dist; s.collision.cloth_friction = friction; s.collision.use_culling = False
    if pin is not None: g = o.vertex_groups.new(name="pin"); g.add([int(i) for i in pin], 1., "REPLACE")
    m = o.modifiers.new("c", "CLOTH"); q = m.settings; q.quality = 5 * fine; q.mass = mass; q.tension_stiffness = q.compression_stiffness = stretch; q.shear_stiffness = stretch * .4; q.bending_stiffness = bend; q.tension_damping = q.compression_damping = damp; q.air_damping = 1.5; m.collision_settings.distance_min = dist; m.collision_settings.collision_quality = 2 + 3 * (fine - 1); m.collision_settings.use_self_collision = selfhit; m.collision_settings.self_distance_min = dist * .8; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    if pin is not None: q.vertex_group_mass = "pin"
    for k in range(1, frames + 1): sc.frame_set(k); k % 10 == 0 and log(name, k)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); a = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", a); o.modifiers.clear(); [s.modifiers.remove(k) for s, k in mods]; sc.frame_set(1); a = a.reshape(-1, 3); np.save(f, a); return setv(o, a)

# ---------------------------------------------------------------- sculpting with distance fields (centimetres, x right, y up, z to the front)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def ell(p, c, r): q = (p - np.array(c, np.float32)) / np.array(r, np.float32); k = np.sqrt((q * q).sum(-1)) + 1e-6; return (k - 1) * min(r) * .5 + (k - 1) * k / np.sqrt(((q / np.array(r, np.float32)) ** 2).sum(-1) + 1e-9) * .5
def chain(p, pts, rs, k=.7):
    d = None
    for a, b, ra, rb in zip(pts, pts[1:], rs, rs[1:]): a, b = np.array(a, np.float32), np.array(b, np.float32); e = b - a; t = np.clip(((p - a) @ e) / (e @ e), 0, 1); q = p - a - t[..., None] * e; dd = np.sqrt((q * q).sum(-1)) - (ra + (rb - ra) * t); d = dd if d is None else smin(d, dd, k)
    return d
def carve(name, field, lo, hi, h, tris, m, col):
    """surface nets over field(points) -> mesh, thinned to about `tris`, coloured by col(points)"""
    g = [np.arange(a, b + h, h, dtype=np.float32) for a, b in zip(lo, hi)]; p = np.stack(np.meshgrid(*g, indexing="ij"), -1); D = field(p); n = np.array(D.shape); ins = D < 0; o = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]; c = np.stack([ins[i:n[0] - 1 + i, j:n[1] - 1 + j, k:n[2] - 1 + k] for i, j, k in o], -1); cell = c.any(-1) & ~c.all(-1); idx = np.full(cell.shape, -1); ids = np.argwhere(cell); idx[cell] = np.arange(len(ids)); V = np.stack([D[ids[:, 0] + i, ids[:, 1] + j, ids[:, 2] + k] for i, j, k in o], -1); O = np.array(o, np.float32); s, w = np.zeros((len(ids), 3)), np.zeros(len(ids))
    for a in range(8):
        for b in range(a + 1, 8):
            if np.abs(O[a] - O[b]).sum() == 1: x = (V[:, a] < 0) != (V[:, b] < 0); t = V[x, a] / (V[x, a] - V[x, b]); s[x] += O[a] + (O[b] - O[a]) * t[:, None]; w[x] += 1
    v = np.array(lo) + (ids + s / w[:, None]) * h; F = []
    for ax in range(3):
        u, q = (ax + 1) % 3, (ax + 2) % 3; sl = [slice(1, -1)] * 3; sl[ax] = slice(0, -1); s2 = list(sl); s2[ax] = slice(1, None); A, B = ins[tuple(sl)], ins[tuple(s2)]; hit = np.argwhere(A != B); up = A[tuple(hit.T)]; b = hit.copy(); b[:, u] += 1; b[:, q] += 1; eu, eq = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[q]; f = np.stack([idx[tuple((b - e).T)] for e in (eu + eq, eq, 0 * eu, eu)], 1); F.append(np.where(up[:, None], f, f[:, ::-1]))
    F = np.concatenate(F); a = mesh(name, v, F, m); mod(a, "SMOOTH", factor=.4, iterations=2); mod(a, "DECIMATE", ratio=min(1, tris / (2 * len(F)))); q = verts(a); q = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1); paint(a, col(q.astype(np.float32)), m); a.data.shade_smooth(); return a
def onto(field, p, d, far=8.):   # walk from p along d to the surface
    p, d = np.array(p, np.float32), np.array(d, np.float32) / np.linalg.norm(d)
    for _ in range(60): s = float(field(p[None])[0]); p = p + d * s * .7
    return p

# ---------------------------------------------------------------- materials
glaze = vcol("glaze", .13); gloss = vcol("gloss", .30, True); matte = vcol("matte", .85, True); fabric = vcol("fabric", .93, True); brass = mat("brass", lin(244, 200, 108), .32, .9)
plaster = mat("plaster", lin(226, 212, 188), .9, two=True); pearl = mat("pearl", lin(248, 243, 236), .22); bronze = mat("bronze", lin(52, 42, 36), .38, .8)
def crepe(n=256):
    y, x = np.mgrid[0:n, 0:n] / n * 2 * np.pi; h = .35 * np.sin(x * 64 + 1.2 * np.sin(y * 9)) + .35 * np.sin(y * 64 + 1.2 * np.sin(x * 7)) + .30 * noise(n, n, (8, 6), 4, 2); return np.clip(rgb(244, 174, 198) * (1 + .025 * h[..., None]), 0, 1), h
c_, h_ = crepe(); pinkm = mat("pink_cloth", rough=.72, image=img("pink", c_), normal=img("pink_n", bump(h_, .28), True), scale=5, two=True)
def shaded(m):   # the picture times the colour of the points: the folds keep their own depth
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; l = b.inputs["Base Color"].links[0]; src = l.from_socket; nt.links.remove(l); v = nt.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Col"; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; nt.links.new(v.outputs["Color"], mx.inputs[6]); nt.links.new(src, mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
shaded(pinkm)
def waffle(n=256):
    y, x = np.mgrid[0:n, 0:n] / n; h = np.maximum(np.abs(np.sin(x * np.pi * 16)), np.abs(np.sin(y * np.pi * 16))) ** 2; return np.clip(rgb(240, 232, 218) * (.92 + .08 * h[..., None] + .012 * noise(n, n, 3, 9, 2)[..., None]), 0, 1), h
c_, h_ = waffle(); wafflem = mat("waffle", rough=.95, image=img("waffle", c_), normal=img("waffle_n", bump(h_, .8), True), scale=9, two=True)
def oak(h=128, w=512): return np.clip(rgb(222, 188, 146) * (1 + .035 * noise(h, w, (3, 160), 3, 4)[..., None] + .025 * noise(h, w, (14, 300), 5, 2)[..., None]), 0, 1)
oakm = mat("oak", rough=.55, image=img("oak", oak()), scale=2.5)

# ---------------------------------------------------------------- the altar table and its cloth
def altar():
    cx, cz = ALTAR; col = lin(228, 214, 190); t = box("top", TD - .03, .022, TW - .03, (cx, TOP - .034, cz), vcol("matte"), bevel=.010); tint(t, col, matte); legs = [tint(strand("leg", [(cx + a * (TD / 2 - .05), TOP - .03, cz + b * (TW / 2 - .05)), (cx + a * (TD / 2 - .045), Y + .3, cz + b * (TW / 2 - .045)), (cx + a * (TD / 2 - .04), Y, cz + b * (TW / 2 - .04))], lambda k: .013 - .005 * k, None, 8, 6), col, matte) for a in (-1, 1) for b in (-1, 1)]
    tint(box("apron", TD - .10, .05, TW - .10, (cx, TOP - .08, cz), None, bevel=.003), col, matte)
    # the cloth: thin cotton voile, far too big for the little table. It really falls (drape.Cloth): breaks over the edge, hangs in its own folds, corners on the floor. The fine folds live in its normal map
    # Cut a hand above the floor in front and at the sides and rounded at the corners, which just touch the boards; a little wider at the hem than at the table's edge, so it hangs in soft folds
    HG = .600; A, B = TW + 2 * HG + .03, TD + HG + .012; nx, nz = 150, 232; lo, hi = cz - TW / 2 - .085, cz + TW / 2 + .150; U, V_ = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, nz + 1)); r_ = D.slow(nz + 1, nx + 1, 9, 21); a = (.5 - V_) * A + .012 + .02 * (U - .5); over = (U * B > TD) | (np.abs(a) > TW / 2)
    solids = [D.box_s((cx + .002, TOP - .10, cz), (TD / 2 + .004, .101, TW / 2 + .006), .008, mu=.6), D.plane_s((0, 1, 0), Y, 1.), D.plane_s((1, 0, 0), W, .3), D.plane_s((0, 0, 1), lo, .2, (0, 0, -.7), (.05, .7)), D.plane_s((0, 0, -1), -hi, .2, (0, 0, .7), (.05, .7))] + [D.rod_s((cx + p * (TD / 2 - .045), Y, cz + q * (TW / 2 - .045)), (cx + p * (TD / 2 - .045), TOP, cz + q * (TW / 2 - .045)), .013) for p in (-1, 1) for q in (-1, 1)]
    def cut_(u, v, flare=.19, pw=1.95):   # the cloth as sewn, in its own plane: u runs out from the wall, v along it
        x, z = u, A / 2 - v; e, f = np.maximum(0, x - TD), np.maximum(0, np.abs(z) - TW / 2); m = np.maximum(e, f) / HG; q = np.where((e > 0) & (f > 0), np.maximum(e, f) / ((e ** pw + f ** pw) ** (1 / pw) + 1e-12), 1.); e, f = e * q, f * q
        return np.minimum(x, TD) * (1 + flare * f / HG) + e, np.sign(z) * (np.minimum(np.abs(z), TW / 2) * (1 + flare * e / HG) + f)
    ez, ex = np.maximum(0, np.abs(a) - TW / 2), np.maximum(0, U * B - TD); wavy = np.cos(2 * np.pi * (a / TW * 5.6 + .35 * r_ + .2)) * ex + np.cos(2 * np.pi * (U * B / TD * 4.6 + .4 * r_)) * ez
    k = D.Cloth(); k.add(np.stack([W + .006 + U * B, TOP + .004 + (.003 * r_ + .16 * wavy) * over, cz + a], -1), (B, A), bend=.006, shear=.2, pins=np.flatnonzero(((np.abs(a) < TW / 2 - .012) & (U * B < TD - .012)).ravel()))
    q_ = np.concatenate(k.rest); sx, sz = cut_(q_[:, 0], q_[:, 1]); k.L = [np.where(np.abs(ks) + np.abs(kc) > 0, np.hypot(sx[c[:, 0]] - sx[c[:, 1]], sz[c[:, 0]] - sz[c[:, 1]]), L) for c, L, ks, kc in zip(k.c, k.L, k.ks, k.kc)]
    F_ = k.run(solids, 2.8, CACHE, "altar", thick=.0066, dist=.002, mu=.5, damp=1.5, ver=2)[0]; F_ = D.gsmooth(F_, 4)
    G = D.resample(F_, 84, 138, 2); px = (1024, 640); size = (B, A); x_, y_ = np.meshgrid((np.arange(px[1]) + .5) / px[1] * B, (np.arange(px[0]) + .5) / px[0] * A)
    fine = D.creases(*px, size, 210, (.03, .22), (.0016, .0050), .20, 3, bend=5) + D.hem(*px, size, "rbt", .011, .0011, .0011, 4)   # crumples from the cupboard, a narrow sewn hem
    for q, t, d_ in ((.33, 0, 1), (.655, 0, -1), (.27, 1, 1), (.50, 1, -1), (.73, 1, 1)): e = ((x_ / B if t == 0 else y_ / A) - q) * (B if t == 0 else A) + .0025 * np.sin(y_ * 9 + x_ * 7 + q * 9); fine += .0006 * d_ * np.exp(-(e / .0042) ** 2) * (.55 + .45 * D.slow(*px, 60, int(q * 99)))   # and the lines where it lay folded
    op = D.seen(F_, reach=.16, rays=40); th = D.threads(*px, size, .0016, .011, .3, 4, .012) * D.up(D.lie(F_, (.55, .35, .75), .20), *px); edge = np.minimum(np.minimum(B - x_, y_), A - y_); th = th * (1 - .10 * np.exp(-((edge - .011) / .0012) ** 2)) * np.where(edge < .010, .965, 1) * (1 + .13 * np.exp(-edge / .05) * (D.up(F_[..., 1], *px) < TOP - .10))   # the doubled hem is a shade fuller, one layer near it lets a little light through
    m = mat("altar_cloth", rough=.86, image=image("altar_c", D.dyed((240, 170, 190), op, th * (1 - .16 * D.cavity(fine, size, (.004, .012), (.0006, .0018))), .85, (.12, .85, .62), px)), normal=image("altar_n", D.folds_down(F_, G, px, fine + D.weave(*px, size, .0034, .00006, 6), size, 1.), True), two=True); c = D.sheet("altar_cloth", D.B(G), m, thick=.0022, lip=1, back=.007, crisp=True); log("cloth", G.reshape(-1, 3).min(0).round(3), G.reshape(-1, 3).max(0).round(3), "open", op.min().round(2), op.mean().round(2))
    return c

# ---------------------------------------------------------------- the two mermaids
TEAL, DEEP, PALE, LUST, SKIN = (np.array(lin(*c)) for c in ((90, 154, 132), (36, 98, 84), (142, 198, 178), (190, 156, 90), (228, 156, 144)))
def mermaid(which):
    v3 = lambda *a: np.array(a, np.float32)
    if which == "a":   # facing you, her tail swept round to the left, one hand held out to the shell
        path, rad = [(0, 11, 0), (1.6, 8, .2), (2.6, 5, 1), (0, 3.2, 2.6), (-4.6, 2.5, 2.8), (-8.4, 3.0, 2.2), (-10.8, 5.2, 1.6), (-12.2, 8.2, 1.2)], [2.3, 3.6, 4.5, 3.0, 2.3, 1.7, 1.2, .35]
        skirt = lambda p: smin(chain(p, path, rad, 1.6), chain(p, [(2.5, 3.6, 1), (6.2, 2.6, .8), (8.2, 1.6, .4)], [3.2, 2.4, 1.1], 1), 1.5); fold = lambda p: np.hypot(p[..., 0] + 5.2, p[..., 1] - 12.5) * 2.7 + p[..., 2] * .5
        torso = lambda p: smin(smin(chain(p, [(0, 10.6, 0), (0, 13.4, .1), (0, 16, 0)], [2.1, 2.5, 2.7], 1), ell(p, (0, 15, 1), (3.0, 1.9, 1.9)), 1.2), chain(p, [(-3.4, 16.9, -.1), (3.4, 16.9, -.1)], [1.25, 1.25]), 1.2)
        arms = lambda p: np.minimum(chain(p, [(-4.0, 17.2, 0), (-5.6, 13.4, .3), (-7.6, 9.8, 1.2), (-9.4, 7.2, 1.8)], [1.55, 1.25, 1.25, 1.0], .5), chain(p, [(4.0, 17.2, 0), (4.8, 13.6, .8), (6.4, 11.6, 2.2), (8.0, 11.8, 3)], [1.55, 1.3, 1.35, 1.05], .5)); hands = lambda p: np.minimum(chain(p, [(-9.4, 7.0, 1.8), (-10.4, 5.9, 2.2)], [.62, .35]), chain(p, [(8.0, 11.9, 3), (9.2, 12.6, 3.3), (10.2, 13.9, 3.4)], [.62, .55, .25]))
        neck = lambda p: chain(p, [(0, 17, 0), (0, 20, .1)], [1.7, 1.45]); H = v3(0, 22.6, .5); face = lambda p: smin(ell(p, H, (2.35, 2.9, 2.3)), ell(p, H + v3(0, -1.9, .7), (1.35, 1.35, 1.3)), 1.0); hair = lambda p: smin(ell(p, H + v3(0, 1.0, -1.0), (3.5, 3.7, 2.7)), np.minimum(ell(p, H + v3(-3.0, -1.5, -.6), (1.2, 2.2, 1.4)), ell(p, H + v3(3.0, -1.5, -.6), (1.2, 2.2, 1.4))), .8)
        halo = lambda p: np.maximum(np.abs(p[..., 2] - (H[2] - 1.5)) - .55, np.hypot(p[..., 0] - H[0], p[..., 1] - H[1] - 1.0) - 5.2) + .15
        lo, hi, turn, look = (-13.6, -.2, -5), (11.4, 30.4, 7), 0, v3(0, 0, 1)
    else:              # in half profile, kneeling, leaning on one hand, gazing at the shell
        path, rad = [(1, 11.5, -.2), (.6, 8, 0), (-2.4, 7.4, 1.4), (-5.6, 7.2, 1.6)], [2.4, 4.0, 3.7, 2.8]
        skirt = lambda p: smin(chain(p, path, rad, 1.8), chain(p, [(-6.0, 5.4, 1.4), (-3.4, 3.4, 2.6), (1.6, 3.0, 3.2), (6.0, 2.0, 3.4), (9.6, 1.1, 3.6)], [3.0, 3.6, 3.2, 2.2, .9], 1.4), 2); fold = lambda p: (p[..., 1] * .92 + p[..., 0] * .42 + .035 * (p[..., 0] + 3) ** 2) * 2.7 + p[..., 2] * .4
        torso = lambda p: smin(smin(chain(p, [(1, 11, -.2), (.7, 14, 0), (.3, 16.6, 0)], [2.2, 2.4, 2.7], 1), ell(p, (-1.4, 16.4, .8), (2.7, 2.0, 2.1)), .7), chain(p, [(.3, 17.6, -1.6), (3.4, 17.4, .3)], [1.4, 1.5]), 1.2)
        arms = lambda p: np.minimum(chain(p, [(3.6, 17.6, .6), (5.0, 13.2, 1.6), (6.6, 8.6, 2.4), (8.6, 4.8, 2.6)], [1.7, 1.75, 1.7, 1.2], .5), chain(p, [(-.6, 17.4, -1.8), (-3.4, 13.8, -1.2), (-6.4, 10.8, .4)], [1.5, 1.3, 1.1], .5)); hands = lambda p: np.minimum(chain(p, [(8.7, 4.6, 2.6), (10.0, 2.6, 2.8), (10.9, 1.2, 3.2)], [.75, .62, .35]), chain(p, [(-6.4, 10.6, .4), (-7.6, 9.8, .8), (-8.6, 8.4, 1.0)], [.62, .55, .28]))
        neck = lambda p: smin(chain(p, [(.2, 17.4, 0), (-.1, 20.6, .2)], [1.7, 1.4]), ell(p, (0, 19.0, .1), (2.3, .9, 2.0)), .5); H = v3(-.5, 23.0, .9); look = v3(-.62, -.10, .78); look /= np.linalg.norm(look); face = lambda p: smin(ell(p, H, (2.35, 2.8, 2.35)), ell(p, H + look * .8 + v3(0, -1.8, 0), (1.3, 1.3, 1.3)), 1.0)
        hair = lambda p: smin(smin(ell(p, H + v3(.7, 1.5, -1.0), (3.4, 2.9, 3.0)), ell(p, H + v3(-2.4, 2.1, -.3), (1.6, 1.9, 1.7)), .6), ell(p, H + v3(3.4, .2, .2), (1.3, 2.5, 1.5)), .7); halo = lambda p: np.maximum(np.maximum(np.abs(p[..., 2] - p[..., 0] * .2 - .2) - 1.7, np.hypot((p[..., 0] - .3) * .92, p[..., 1] + .22 * p[..., 0] - 26.0) - 3.7), -(np.hypot((p[..., 0] - .5) * .85, p[..., 1] + .22 * p[..., 0] - 23.2) - 3.9)) + .05
        lo, hi, turn = (-10.6, -.2, -5), (12.2, 31, 7.6), 0
    ridge = lambda p: np.abs(np.sin(fold(p) * .5)) ; sl = lambda p: np.sin(p[..., 1] * 3.1 + p[..., 0] * 1.4 + p[..., 2] * 1.2)
    def bits(p): s, a = skirt(p) + .30 * (1 - ridge(p)) ** 2 * 1.4 - .1, arms(p) + .10 * sl(p); return [s, torso(p) + .05 * np.sin(p[..., 1] * 5), a, neck(p) + .12 * np.sin(p[..., 1] * 6), hair(p) + .10 * np.sin(np.arctan2(p[..., 1] - H[1], p[..., 0] - H[0]) * 16), halo(p), face(p), hands(p)]
    def field(p):
        b = bits(p); d = smin(b[0], b[1], 1.0); d = smin(d, b[2], .45); d = smin(d, b[3], .5); e = smin(b[4], b[5], .3); d = smin(d, e, .25); d = smin(d, b[6], .12); d = smin(d, b[7], .2); return np.maximum(d, -p[..., 1])
    def col(p):   # sea mint, deeper in the grooves, a fine line of gold brushed along the ridges
        S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); L = lambda a, b, k: a + (b - a) * np.reshape(k, (-1, 1)); b = np.stack(bits(p), -1); near = b.argmin(-1); r = ridge(p); worn = .45 + .55 * S(-.5, .4, n3(p, .9, 5)); c = L(DEEP, TEAL, S(.0, .55, r)); body = near == 0
        c = np.where((body | (near == 2))[:, None], c, L(DEEP, TEAL, np.full(len(p), .85))); c = np.where((near == 2)[:, None], L(DEEP, TEAL, S(-1, -.2, sl(p))), c); c = c + (PALE - c) * (.45 * np.clip(n3(p, .8, 9) * .6 + .3, 0, 1))[:, None]
        ha = np.sin(np.arctan2(p[..., 1] - H[1], p[..., 0] - H[0]) * 16); g = np.where(body, S(.90, .975, r), 0) + np.where(near == 2, S(.80, .97, sl(p)), 0) + np.where(near == 4, .8 * S(.82, .97, ha), 0) + np.where(near == 5, S(.55, .9, np.abs(ha)) * .8, 0) + np.where(near == 3, S(.7, .95, np.sin(p[..., 1] * 6)), 0); c = c + (LUST - c) * np.clip(g * worn, 0, 1)[:, None] * .9
        f = near == 6; q = p - H; front = q @ look; sd = np.abs(q @ np.cross(np.array([0, 1, 0], np.float32), look)); skin = L(SKIN, np.array(lin(246, 200, 186)), S(1.5, 2.6, front)); skin = skin + (np.array(lin(236, 132, 128)) - skin) * (.45 * np.exp(-((sd - 1.25) / .6) ** 2 - ((q[..., 1] + .95) / .6) ** 2))[:, None]; skin = skin + (TEAL - skin) * S(1.5, 2.2, q[..., 1])[:, None]
        c[f] = np.where((front[f] > .55)[:, None], skin[f], TEAL); c[near == 7] = SKIN; return c * (.97 + .03 * n3(p, 1.8, 11))[:, None]
    o = [carve("mermaid_" + which, field, lo, hi, .3 if "draft" in ARGS else .2, 17000, glaze, col)]; side = np.cross(np.array([0, 1, 0]), look); side /= np.linalg.norm(side); up = np.cross(look, side)
    def dab(q, name, pts, r, c): o.append(tint(strand(name, [onto(field, q + side * a + up * b + look * 5, -look) + look * .02 for a, b in pts], r, None, 5, 8), lin(*c), gloss))
    for s in (-1, 1): dab(H, "eye", [(s * .45, -.25), (s * .95, -.42), (s * 1.55, -.12)], lambda k: .035 + .075 * math.sin(math.pi * min(1, k * 1.1)), (38, 26, 30)); dab(H, "brow", [(s * .4, .45), (s * 1.0, .75), (s * 1.75, .55)], lambda k: .02 + .05 * math.sin(math.pi * k), (52, 34, 34))
    dab(H, "lip", [(-.5, -1.85), (0, -1.98), (.5, -1.85)], lambda k: .05 + .16 * math.sin(math.pi * k), (176, 44, 62)); dab(H, "nose", [(0, -.4), (0, -1.05)], lambda k: .05 + .12 * k, (238, 178, 166))
    bead = lambda at, r, c=(206, 214, 196): o.append(tint(ball("bead", r, tuple(float(x) for x in at), None, 1), lin(*c), glaze))
    if which == "a":
        for t in np.linspace(-.42, math.pi + .42, 25): bead((H[0] + 5.35 * math.cos(t), H[1] + 1.0 + 5.35 * math.sin(t), H[2] - 1.15), .36)
        for t in np.linspace(.55, math.pi - .55, 9): bead(onto(field, H + v3(2.6 * math.cos(t), 1.0 + 2.4 * math.sin(t), 6), v3(0, 0, -1)), .22)
        bead(onto(field, v3(0, 15.4, 6), v3(0, 0, -1)), .75, (196, 190, 170)); [bead(onto(field, v3(x, 17.6 - .12 * (4 - abs(x) ** 2), 6), v3(0, 0, -1)), .24) for x in np.linspace(-1.9, 1.9, 8)]
    else:
        for k, (x, y) in enumerate(((3.9, 1.7), (4.6, .9), (4.8, -.1), (4.5, -1.1), (3.7, -1.8))): bead(H + v3(x, y, 1.0), .42)
        bead(H + v3(3.6, .1, 1.7), .62, (214, 196, 166)); [bead(H + v3(-1.5 + k * .9, 3.6 - .08 * k, 2.1 - .12 * abs(k - 2)), .26) for k in range(6)]; [bead(onto(field, v3(-3.6 + k * .9, 15.0 - .12 * (6 - (k - 2) ** 2), 7), v3(0, 0, -1)), .22) for k in range(6)]
    return o

# ---------------------------------------------------------------- the shell, its pearl and what may be laid in it (centimetres, hinge at the origin, opening towards +z)
def shell_():
    white, inner = np.array(lin(244, 238, 226)), np.array(lin(226, 220, 206)); nx, ny = (72, 18)
    def valve(name, up):
        def f(u, v): a = (u * 2 - 1) * 1.50; rib = np.cos(a * 11.5); s = v ** .8; R = 13.4 * np.cos(a) ** .30 * (1 + .075 * np.abs(np.cos(a * 5.75)) ** .7 * s ** 4); x, z = R * s * np.sin(a) * .98, R * s * np.cos(a); y = (-3.6 * np.sin(np.pi * np.clip(s, 0, 1) ** .8) ** .75 + rib * (.14 + .42 * s ** 2) * np.minimum(1, s * 4)) * np.sqrt(np.clip(1 - (a / 1.52) ** 6, 0, 1)); return x, (-y if up else y), z
        o = sheet(name, f, nx, ny, None, flip=not up); mod(o, "SOLIDIFY", thickness=.42, offset=-1 if up else 1); v = verts(o); paint(o, white + (inner - white) * np.clip(-v[:, 2:3] * (-1 if up else 1) * .28, 0, 1), gloss); return o
    base = valve("shell_base", False); lid = valve("shell_lid", True); put(lid, 0, -.5, .1, rx=-80); knob = tint(ball("umbo", 1, (0, -.35, .1), None, 3, (3.0, 1.25, 1.35)), (.78, .74, .66), gloss); pl = ball("pearl", 4.1, (0, .85, 6.6), pearl, 4)
    # one small marigold and a folded note
    c = [tint(sheet("pt", lambda u, v, a=a, r=r, h=h: ((v * r * math.cos(a) - (u - .5) * r * .75 * np.sin(np.pi * v * .92 + .1) * math.sin(a)), h + .5 * v - .55 * v ** 3 + .12 * np.cos(u * 6.28), (v * r * math.sin(a) + (u - .5) * r * .75 * np.sin(np.pi * v * .92 + .1) * math.cos(a))), 4, 5, None), lin(*cc), fabric) for n_, r, h, cc, off in ((11, 2.3, 0, (246, 164, 34), 0), (9, 1.6, .3, (252, 188, 48), .3), (6, .9, .55, (240, 142, 26), .1)) for a in np.arange(n_) / n_ * 6.283 + off] + [tint(ball("ct", .42, (0, .6, 0), None, 2), lin(150, 84, 20), fabric), tint(strand("st", [(0, 0, 0), (.6, -.5, 1.6), (2.4, -.3, 3.4)], .11, None, 5), lin(96, 122, 60), fabric)]
    fl = put(c, 5.2, 2.3, 9.2, rx=38, rz=-12, s=1.7); crease = lambda u, v: .10 * np.sin(u * 5 + v * 2)
    note = put([tint(sheet("nt", lambda u, v: ((u - .5) * 6.2, 2.1 * v + crease(u, v), .6 - 1.3 * v), 8, 5, None), lin(252, 246, 232), fabric), tint(sheet("nt2", lambda u, v: ((u - .5) * 6.2 + .15 * v, 2.1 * v + crease(u, v) - .06, -.72 - .5 * (1 - v)), 8, 5, None, flip=True), lin(246, 236, 216), fabric)], -3.4, -.5, 9.6, ry=12, rx=-6, s=1.3); all_ = [base, knob, lid, pl, *fl, *note]; put(all_, 0, 0, 0, rx=17, s=.74); bpy.context.view_layer.update(); up = .02 - float((verts(base) @ np.array(base.matrix_world)[:3, :3].T)[:, 2].min()); put(all_, 0, up, 0); return base, knob, lid, pl, fl, note, up

def altar_things():
    cx, cz = ALTAR; s = .01; at = lambda objs, x, z, ry=0, y=0.: put(objs, W + z, TOP + .008 + y, cz - x, 90 + ry, s=s)   # x to the viewer's right along the wall, z out from it
    a = mermaid("a"); at(a, -.128, .125, 4); b = mermaid("b"); at(b, .166, .112, -4); [o.__setitem__("fig", 1) for o in a + b]
    base, knob, lid, pl, fl, note, up = shell_(); at([base, knob, lid, pl, *fl, *note], .012, .172, 3); hinge = P(W + .172, TOP + .008 + up * s, cz - .012); ix("shell_base", base, knob); pivot(ix("shell_lid", lid), hinge.x, hinge.z, -hinge.y); bpy.context.view_layer.update(); c = pl.matrix_world @ Vector(verts(pl).mean(0)); p = ix("pearl", pl); pivot(p, c.x, c.z, -c.y); ix("offer_flower", *fl); ix("offer_note", *note)
    # the two bells: a gilded one with a blue enamel bird, and a tiny cream one with a cord
    big = [lathe("bell", [(2.05, .1), (2.15, 0), (2.2, .2), (2.05, .9), (1.95, 2.0), (1.7, 3.2), (1.15, 4.0), (.4, 4.35), (.32, 4.5), (0, 4.5)], (0, 0, 0), brass, 24), tube("loop", [(0, 4.45, 0), (.42, 4.95, 0), (0, 5.4, 0), (-.42, 4.95, 0)], .13, brass, 6, True, res=3), ball("clap", .42, (0, .55, 0), brass, 1)]; [big.append(tint(sheet("enamel", lambda u, v, w=w, dx=dx, dy=dy, tw=tw: ((lambda a, h: (np.interp(h, [0, .9, 2, 3.2, 4], [2.2, 2.05, 1.95, 1.7, 1.15]) * 1.02 * np.sin(a), h, np.interp(h, [0, .9, 2, 3.2, 4], [2.2, 2.05, 1.95, 1.7, 1.15]) * 1.02 * np.cos(a)))(dx + (u - .5) * w * np.sin(np.pi * (v * .9 + .05)) + tw * (v - .5), dy + v * 1.9)), 5, 8, None), lin(*c), gloss)) for w, dx, dy, tw, c in ((.55, .05, 1.1, .5, (44, 84, 150)), (.34, -.28, .8, -.5, (120, 172, 214)), (.22, .42, .9, .1, (236, 232, 220)))]
    for k in range(12): big.append(ball("gr", .16, (2.12 * math.cos(k * .5236), 2.75 - .9 * 0, 2.12 * math.sin(k * .5236)) if False else (1.93 * math.cos(k * .5236), 2.55, 1.93 * math.sin(k * .5236)), brass, 1))
    at(big, -.168, .355, 10); ix("bell_a", *big)
    sm = [lathe("bell2", [(1.35, .1), (1.45, 0), (1.5, .2), (1.36, .8), (1.25, 1.2)], (0, 0, 0), brass, 20), tint(lathe("band", [(1.31, .95), (1.38, 1.0), (1.33, 1.6), (1.1, 2.1), (1.02, 2.1)], (0, 0, 0), None, 20), lin(240, 230, 204), gloss), lathe("cap", [(1.08, 2.0), (.95, 2.4), (.5, 2.75), (0, 2.85)], (0, 0, 0), brass, 20), tube("loop2", [(0, 2.75, 0), (.28, 3.1, 0), (0, 3.45, 0), (-.28, 3.1, 0)], .10, brass, 6, True, res=3), ball("clap2", .3, (0, .45, 0), brass, 1)]; at(sm, .118, .410, -8); ix("bell_b", *sm)
    at([tint(strand("cord", [(0, 3.3, 0), (.5, 1.2, 1.3), (.9, .1, 2.6), (2.2, .1, 3.6), (4.0, .1, 3.2), (4.6, .1, 4.8)], .06, None, 5), lin(96, 52, 40), fabric)], .118, .410, -8)

# ---------------------------------------------------------------- print, plaster flower
def pink_print(h=480, w=307):
    y, x = np.mgrid[0:h, 0:w]; x, y = x / w * 2 - 1, y / h * 2 - 1; a, b, c = (noise(h, w, q, s, 5) for q, s in ((90, 1), (40, 2), (150, 3))); wx, wy = x + .10 * a, y + .08 * b; e = lambda t, k=26: 1 / (1 + np.exp(-t * k))
    fig = np.maximum.reduce([e(.17 - np.hypot(wx + .02, (wy + .52) * .8)), e(.30 + .10 * np.clip(wy, 0, 1) - np.abs(wx)) * e(wy + .42), e(.44 - np.hypot(wx * .9, (wy - .62) * .9)) * e(wy - .12)]); pillars = np.maximum(e(.27 - np.abs(np.abs(wx) - .72)) * e(wy + .18), .8 * e(.16 - np.abs(wy + .80)) * e(np.abs(wx) - .15)); inside = np.maximum.reduce([e(.10 - np.hypot((wx + .02) * 1.2, wy + .50), 30), e(.05 - np.abs(np.hypot(wx, wy - .52) - .26), 40), .7 * e(.05 - np.abs(wx + .05 * np.sin(wy * 9))) * e(.4 - np.abs(wy - .1)), .8 * e(.10 - np.hypot(wx - .06, (wy - .32) * .7), 30)])
    pig = np.clip(pillars * (1 - .80 * fig) + .74 * inside * fig + .17, 0, 1) * np.clip(.80 + .30 * c + .22 * b, .15, 1.15); edge = np.clip(np.hypot(*np.gradient(gaussian_filter(pig, 1.5))) * 14, 0, 1); pig = np.clip(pig + .18 * edge, 0, 1); paper = rgb(246, 236, 222); pig = gaussian_filter(pig, 2) * .8; out = paper * (1 - pig[..., None]) + rgb(242, 142, 176) * pig[..., None]
    m = np.minimum(e(.90 + .02 * a - np.abs(x), 60), e(.925 + .015 * b - np.abs(y), 60))[..., None]; return np.clip(paper * (1 - m) + out * m + .008 * noise(h, w, 2, 7, 1)[..., None], 0, 1)
def print_():
    old = set(bpy.data.objects); picture("print", .355, .555, mat("print", rough=.28, image=img("print", pink_print())), (W + .016, Y + 1.70, ALTAR[1]), 90, frame=oakm, fw=.017, fd=.024); box("printback", .010, .57, .365, (W + .0065, Y + 1.70, ALTAR[1]), oakm, bevel=0, base=False)
    for k, o in enumerate(o for o in bpy.data.objects if o not in old and o.name.startswith("print_f")):   # the grain runs along each bar, no two bars alike
        up = o.dimensions.z > max(o.dimensions.x, o.dimensions.y); l = o.data.uv_layers[0].data; a = np.empty(len(l) * 2, np.float32); l.foreach_get("uv", a); a = a.reshape(-1, 2); a = (a[:, ::-1] if up else a) * (.55, 1) + (k * .37, k * .23); l.foreach_set("uv", np.ascontiguousarray(a, np.float32).ravel())
def flower():
    r = np.random.default_rng(3); L = []
    def petal(ang, l, w, lift, curl, pl, ph, o=(0, 0), n=(26, 14), k0=5.):   # rooted at o, pointing along ang (0 = up, + to the right); torn, unevenly pleated plaster
        d, s = np.array([math.sin(ang), math.cos(ang)]), np.array([math.cos(ang), -math.sin(ang)])
        def f(u, v):
            a = u * 2 - 1; sp = w * (.20 + .80 * np.sin(np.clip(v * 1.35, 0, 1.5)) ** .8); rim = v ** 1.6; torn = .10 * np.sin(a * 5.3 + ph) + .07 * np.sin(a * 11.7 + ph * 3) + .05 * np.sin(a * 23 + ph * 5); k = l * v * (1 - .22 * a * a + torn * rim); q = a * sp * (1 + .10 * np.sin(v * 7 + ph)); q = q + .012 * np.sin(v * 9 + ph * 2) * v
            fold = np.sin(a * k0 + ph + 2.4 * v + 1.3 * np.sin(v * 4 + ph)); z = .012 + lift * np.sin(v * 1.9) - curl * v ** 3 + pl * rim * (1.5 * fold * np.abs(fold) ** .4 + .5 * np.sin(a * k0 * 2.3 + ph * 2 + v * 3)) + .010 * (1 - a * a) * v; return o[0] + d[0] * k + s[0] * q, o[1] + d[1] * k + s[1] * q, np.maximum(z, .003 + .002 * v)
        L.append(sheet("petal", f, *n, plaster, flip=False))
    petal(-.55, .215, .120, .045, .030, .012, .5, k0=4.2); petal(.12, .225, .075, .060, .010, .014, 2.0, k0=6.); petal(-1.35, .200, .070, .075, .030, .013, 1.2, (0, .03), k0=7.); petal(-1.75, .205, .060, .060, .020, .014, 3.1, (0, -.01), k0=8.); petal(.75, .150, .055, .085, .020, .013, 4.0, k0=5.)
    petal(-2.35, .150, .070, .050, .012, .016, 5.3, (0, -.06), k0=6.); petal(-2.85, .20, .062, .075, .012, .018, .3, (-.005, -.07), k0=7.); petal(2.95, .185, .050, .085, .018, .016, 4.4, (.01, -.09), k0=6.); petal(-3.05, .125, .045, .105, .010, .014, 2.6, (-.01, -.11), (20, 10), 8.)
    def leaf(u, v): a = (u - .5) * 2.6; rr = .046 * np.sin(np.pi * np.clip(v * .86 + .10, 0, 1)) ** .7 * (1 + .10 * np.sin(v * 8 + u * 3)); c = np.interp(v, [0, .25, .5, .75, 1], [.095, .060, .062, .060, .030]); return c + rr * np.sin(a), .135 - .33 * v, .034 + rr * np.cos(a) * .9 + .006 * np.sin(v * 9)
    L.append(sheet("fold", leaf, 14, 22, plaster)); 
    for pts, rr in (([(-.005, .02, .055), (-.012, .055, .085), (.012, .085, .095), (.035, .070, .10), (.06, .105, .09), (.095, .115, .075)], .0085), ([(-.01, .01, .06), (.012, -.04, .085), (-.012, -.09, .095), (.010, -.13, .085), (-.004, -.175, .07)], .0085), ([(-.02, .0, .055), (-.035, -.05, .08), (-.022, -.10, .092), (-.042, -.15, .075)], .0075), ([(.01, -.03, .06), (.034, -.09, .082), (.018, -.14, .085), (.034, -.20, .06)], .007), ([(-.02, .03, .06), (-.05, .035, .085), (-.055, .005, .092), (-.03, -.012, .09)], .0065)): L.append(strand("curl", pts, lambda k, rr=rr: rr * (1.15 - .75 * k) * (1 + .18 * math.sin(k * 23)), plaster, 8))
    for k in range(9): a = r.uniform(0, 6.28); L.append(ball("knob", r.uniform(.006, .010), (.02 * math.cos(a), .0 + .03 * math.sin(a) - .02, .062 + r.uniform(0, .018)), plaster, 2))
    put(L, W, Y + 1.53, .235, 90, s=1.0)

# ---------------------------------------------------------------- the blue silk scroll
def silk(h=768, w=224, n=3):
    r = np.random.default_rng(5); im = Image.new("RGB", (w * n, h * n), (16, 30, 138)); d = ImageDraw.Draw(im); cols = [(236, 236, 246), (226, 230, 246), (222, 48, 62), (240, 232, 226), (170, 188, 240)]; rows = 58
    for j in range(rows):
        for i in range(10):
            x, y = (i + .5 * (j % 2) + .25 + r.normal(0, .06)) * w * n / 10, (j + .5 + r.normal(0, .08)) * h * n / rows; s = 5.4 * n * r.uniform(.75, 1.25); k = (i * 2 + j * 3) % 5; c = cols[(i + j * 2) % 5 if k < 4 else 0]
            if k in (0, 3):
                for q in range(5): a = q * 1.2566 + r.uniform(0, .4); d.ellipse((x + s * .75 * math.cos(a) - s * .48, y + s * .75 * math.sin(a) - s * .48, x + s * .75 * math.cos(a) + s * .48, y + s * .75 * math.sin(a) + s * .48), outline=c, width=n)
                d.ellipse((x - s * .3, y - s * .3, x + s * .3, y + s * .3), fill=cols[(k + j) % 5])
            elif k == 1: d.arc((x - s, y - s, x + s, y + s), 20, 170, fill=c, width=int(1.4 * n)); d.arc((x - s * .2, y - s * 1.3, x + s * 1.8, y + s * .7), 100, 210, fill=c, width=n)
            elif k == 2: d.line((x - s, y + s * .4, x, y - s * .5, x + s, y + s * .2), fill=c, width=int(1.3 * n), joint="curve")
            else: d.ellipse((x - s * .4, y - s * .4, x + s * .4, y + s * .4), fill=c)
    a = arr(im.resize((w, h), 1)); return np.clip(a * (1 + .10 * noise(h, w, (2, 14), 8, 2)[..., None] + .06 * noise(h, w, 60, 9, 2)[..., None]), 0, 1)
# invented signs, only in the spirit of the flowing ones: strokes on a 0..10 grid (y down), drawn with a slanted broad nib
SIGNS = [((250, 246, 238), [[(1.0, 3.6), (5, 3.3), (8.6, 3.6)], [(3.0, 3.6), (1.6, 5.2), (3.2, 6.4), (4.4, 5.2), (3.4, 7.6), (1.6, 8.6)], [(6.0, 3.6), (5.4, 6.0), (6.6, 7.0), (7.8, 5.6)], [(7.9, 3.6), (8.2, 6.8), (7.8, 10)], [(3.2, 1.9), (4.8, 2.7), (6.6, 1.7)], [(4.9, .3), (5.1, .7)]]), ((24, 122, 74), [[(.8, 2.6), (4.6, 2.3), (9.0, 2.6)], [(2.6, 2.6), (2.2, 5.2), (3.9, 6.6), (5.4, 5.0)], [(6.8, 2.5), (6.6, 5.6), (6.9, 9.0)], [(6.8, 5.6), (4.4, 7.6), (2.2, 7.8)]]), ((250, 208, 34), [[(1.6, 2.0), (5.2, 1.6), (7.8, 2.6), (6.2, 4.4), (3.6, 4.6)], [(3.6, 4.6), (6.6, 5.2), (7.4, 7.2), (5.0, 8.6), (2.6, 7.6)], [(5.0, 4.8), (3.4, 6.8), (2.0, 9.6)]]), ((44, 78, 178), [[(.4, 2.8), (3.0, 2.5), (5.4, 2.8)], [(1.5, 2.8), (1.3, 5.6), (3.0, 6.4)], [(4.3, 2.8), (4.2, 6.0), (4.4, 8.4)], [(6.2, 3.0), (8.8, 2.7), (9.6, 4.2), (7.8, 5.2), (6.6, 4.6)], [(8.0, 5.2), (9.0, 7.0), (8.4, 9.6)]]), ((206, 36, 40), [[(1.0, 3.4), (4.8, 3.0), (9.0, 3.4)], [(2.8, 3.4), (2.0, 5.6), (3.8, 6.8), (5.4, 5.4)], [(7.0, 3.3), (6.8, 6.4), (7.2, 9.4)], [(3.0, 2.0), (5.4, .6), (7.6, 1.8)], [(5.8, 6.6), (3.4, 8.6), (1.6, 8.2)]]), ((30, 26, 34), [[(2.0, 1.2), (4.8, .9), (7.4, 1.3)], [(6.8, 1.3), (5.4, 2.8), (7.4, 3.8), (4.0, 4.4)], [(2.6, 4.2), (5.6, 4.0), (7.6, 4.8), (5.8, 6.2), (3.0, 6.0)], [(5.8, 6.2), (7.6, 7.6), (6.2, 9.6), (3.2, 9.6), (2.2, 7.6)]])]
def panel(h=768, w=128, n=3):
    im = Image.new("RGB", (w * n, h * n), (238, 142, 28)); d = ImageDraw.Draw(im); d.rectangle((9 * n, 11 * n, (w - 9) * n, (h - 11) * n), outline=(240, 162, 60), width=2 * n); a0 = arr(im)
    for i, (c, strokes) in enumerate(SIGNS):
        cx, cy, s = w * .5, h * (.022 + .956 * (i + .5) / 6), 100
        for st in strokes:
            p = np.array(st, float); t = np.linspace(0, len(p) - 1, 60); q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); k = np.clip(t.astype(int), 0, len(p) - 2); f = (t - k)[:, None]; A, B, C, D = q[k], q[k + 1], q[k + 2], q[k + 3]; z = .5 * (2 * B + (C - A) * f + (2 * A - 5 * B + 4 * C - D) * f ** 2 + (3 * B - A - 3 * C + D) * f ** 3); z = np.stack([cx + (z[:, 0] - 5) / 10 * s, cy + (z[:, 1] - 5) / 10 * s], 1) * n; e = np.array([.80, -.60]) * 6.0 * n
            for g in range(59):
                r0, r1 = (min(1, .45 + 1.6 * min(x / 59, 1 - x / 59 * .92)) for x in (g, g + 1)); d.polygon([tuple(v) for v in (z[g] - e * r0, z[g] + e * r0, z[g + 1] + e * r1, z[g + 1] - e * r1)], fill=c); d.ellipse((z[g][0] - 2.2 * n, z[g][1] - 2.2 * n, z[g][0] + 2.2 * n, z[g][1] + 2.2 * n), fill=c)
    a = arr(im.resize((w, h), 1)); return np.clip(a * (1 + .02 * noise(h, w, (2, 2), 8, 1)[..., None]), 0, 1)
def scroll():
    x0, yt, w, h = -5.86, Y + 1.73, .275, .93; pw, ph, pt = .105, .607, .098; Z = lambda x, y: N + .014 + .0045 * np.sin(y * 5.2 + 1) * (yt - y) + .0028 * np.sin(x * 21 + y * 3) * np.clip((yt - y) * 2, 0, 1) + .004 * (yt - y); sm = mat("silk", rough=.50, image=img("silk", silk()), two=True); pm = mat("panel", rough=.60, image=img("panel", panel()), two=True); wood = lambda o: tint(o, lin(112, 56, 34), gloss)
    B = [sheet("silk", lambda u, v: (x0 + (u - .5) * w * (1 - .02 * np.sin(np.pi * v)), yt - h + v * h, Z((u - .5) * w, yt - h + v * h)), 12, 48, sm), wood(cyl("rod", .0065, w + .012, (x0, yt, N + .014), None, n=12, rz=90, base=False)), wood(cyl("dowel", .0115, w + .02, (x0, yt - h, float(Z(0, yt - h))), None, n=16, rz=90, base=False))]
    B += [wood(put(lathe("end", [(.0115, 0), (.018, .002), (.0195, .012), (.018, .022), (.012, .027), (0, .028)], (0, 0, 0), None, 18), x0 + s * (w / 2 + .008), yt - h, float(Z(0, yt - h)), 0, 0, 90 * s)[0]) for s in (-1, 1)]; red = lin(196, 26, 40)
    B += [tint(strand("hang", [(x0 + s * .012, yt + .002, N + .016), (x0 + s * .010, yt + .05, N + .012), (x0, yt + .098, N + .012)], .0035, None, 6), red, fabric) for s in (-1, 1)] + [cyl("nail", .003, .02, (x0, yt + .094, N + .008), bronze, n=8, rx=90, base=False), ball("nailh", .0055, (x0, yt + .094, N + .019), bronze, 1)]
    B = [o for o in B]; s = ix("scroll", *B); pivot(s, x0, yt + .094, N + .012); g = [sheet("sign", lambda u, v, i=i: ((x0 + (u - .5) * pw), yt - pt - ph + (5 - i + v) * ph / 6, Z((u - .5) * pw, yt - pt - ph + (5 - i + v) * ph / 6) + .0016), 5, 8, pm, (0, (5 - i) / 6, 1, (6 - i) / 6)) for i in range(6)]
    for i, o in enumerate(g): ix(f"sign_{i}", o)

# ---------------------------------------------------------------- the laundry basket
def seagrass(h=512, w=1024, rows=17, cols=26):   # one picture all the way round, so no plait repeats: thick straw, over and under, each strand a little different
    r = np.random.default_rng(6); y, x = np.mgrid[0:h, 0:w]; y, x = y / h * rows, x / w * cols; y = y + .16 * noise(h, w, (90, 70), 2, 3); y = np.clip(y, 0, rows - 1e-3); row = np.floor(y).astype(int); off = (row % 2) * .5 + r.normal(0, .07, rows)[row]; x_ = x + off + .10 * noise(h, w, (60, 60), 7, 2); col = np.floor(x_).astype(int) % cols; fx, fy = x_ % 1, y % 1
    fat = r.uniform(.8, 1.15, (rows, cols))[row, col]; hgt = np.sin(np.pi * fx) ** .55 * np.sin(np.pi * fy) ** .5 * fat; twist = .5 + .5 * np.sin((fx * 2.2 + fy * 1.7 + r.uniform(0, 6, (rows, cols))[row, col]) * 2 * np.pi); tone = r.normal(1, .075, (rows, cols))[row, col]; warm = r.normal(0, .02, (rows, cols))[row, col]
    c = rgb(206, 170, 128) * ((.70 + .30 * np.clip(hgt, 0, 1) ** .7) * tone * (.95 + .07 * twist))[..., None] * (1 + .05 * noise(h, w, (4, 26), 4, 3)[..., None]); c[..., 2] *= 1 - warm * 2; return np.clip(c, 0, 1), np.clip(hgt, 0, 1.15) + .10 * twist
def laundry():
    cx, cz, H = -5.60, -1.300, .43; c, h = seagrass(); m = mat("seagrass", rough=.9, image=img("seagrass", c), normal=img("seagrass_n", bump(np.asarray(zoom(h, (.5, .5), order=1)), 1.3), True), two=True); rad = lambda v: .150 + .045 * v ** .7 + .010 * np.sin(np.pi * v); hs = gaussian_filter(h, (3, 3), mode=("nearest", "wrap"))
    def f(u, v):   # the plaits stand out for real, so the outline is as uneven as the thing itself
        a = -u * 2 * np.pi; k = hs[np.clip(((1 - v) * (h.shape[0] - 1)).astype(int), 0, h.shape[0] - 1), ((u % 1) * h.shape[1]).astype(int) % h.shape[1]]; r = rad(v) - .002 + .0075 * k + .004 * np.sin(a * 3 + 1) * v + .003 * np.sin(a * 5 + v * 4); return cx + r * np.cos(a), Y + .004 + v * H + .007 * np.sin(a * 2) * v, cz + r * np.sin(a)
    o = [sheet("basket", f, 130, 51, m, (0, 0, 1, 1), flip=False), sheet("basketi", lambda u, v: (cx + (rad(v) - .012) * np.cos(-u * 2 * np.pi), Y + .010 + v * H, cz + (rad(v) - .012) * np.sin(-u * 2 * np.pi)), 40, 6, m, (0, 0, 1, 1), flip=True), cyl("bottom", .152, .012, (cx, Y + .003, cz), m, n=36, bevel=0)]
    edge = lambda a, ph: ((rad(1) - .004 + .0055 * math.cos(a * 13 + ph)), Y + .008 + H + .007 * math.sin(2 * a) + .0055 * math.sin(a * 13 + ph) + .003 * math.sin(a * 5))   # two strands twisted round each other
    for ph in (0, math.pi): o.append(tint(strand("rim", [(cx + edge(a, ph)[0] * math.cos(a), edge(a, ph)[1], cz + edge(a, ph)[0] * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 105)], lambda k, ph=ph: .0085 + .0012 * math.sin(k * 61 + ph), None, 6, 208), lin(*((204, 168, 126) if ph else (188, 150, 108))), fabric))
    a0 = -1.05; t = [(cx + (rad(1) + .004 + .010 * math.sin(math.pi * k)) * math.cos(a0 + (k - .5) * .58), Y + H - .035 + .115 * math.sin(math.pi * k) ** .8, cz + (rad(1) + .004 + .010 * math.sin(math.pi * k)) * math.sin(a0 + (k - .5) * .58)) for k in np.linspace(0, 1, 8)]; o.append(tint(strand("loop", t, lambda k: .0042 + .0005 * math.sin(k * 90), None, 6, 48), lin(236, 224, 200), fabric))
    # washing: a black dress sunk in the middle, a cream towel, a white shirt over the edge
    ring, fill, wall_ = D.sd_ring((cx, cz), .172, .212, Y + H + .024), D.sd_ball((cx, Y + H * .60, cz), (.170, .105, .170)), D.sd_box((cx, Y + 1, N - .30), (2, 1.2, .30), .01); lying = []
    def piece(name, col, V, size, thick=.005, bend=.10, steps=95):
        V = D.drop(V, size, [ring, fill, wall_, D.sd_floor(Y)] + [D.sd_height(q, base=Y + .1, lift=.020) for q in lying], CACHE, name, steps=steps, bend=bend * .3, thick=.012, dist=thick * .9, mu=1., damp=.90); V = D.above(V, lying, thick + .005) if lying else V; lying.append(V); o_ = D.sheet(name, D.B(V), fabric, thick=thick, lip=1, back=.014); o_.data.materials.clear(); tint(o_, lin(*col), fabric); return D.hollows(o_, V, .5, .014, 12)
    def heap(ox, oz, w, d, sq, y, amp, seed, ang, nx, nz):
        U, W_ = np.meshgrid(np.linspace(-.5, .5, nx + 1), np.linspace(.5, -.5, nz + 1)); n1, n2 = D.slow(nz + 1, nx + 1, 6, seed), D.slow(nz + 1, nx + 1, 6, seed + 1); a, b = U * w * sq + .015 * n1, W_ * d * sq + .015 * n2; h = amp * np.sin(2 * np.pi * (3.0 * U + .8 * W_ + .35 * n2)) + .6 * amp * np.sin(2 * np.pi * (2.4 * W_ - .7 * U + .3 * n1) + 1); c_, s_ = math.cos(ang), math.sin(ang); x, z = ox + a * c_ + b * s_, oz - a * s_ + b * c_; q = np.hypot(x, z) + 1e-9; k = .140 * np.tanh(q / .140) / q; return np.stack([cx + x * k, Y + H + y + h, cz + z * k], -1)      # gathered by hand, all of it inside the rim
    piece("black", (34, 32, 38), heap(.015, -.01, .46, .42, .52, .03, .050, 4, .5, 40, 36), (.46, .42)); piece("cream", (232, 219, 198), heap(-.050, .045, .30, .27, .50, .13, .036, 8, 1.2, 34, 30), (.30, .27), .006)
    U, W_ = np.meshgrid(np.linspace(0, 1, 49), np.linspace(.5, -.5, 37)); n1, n2 = D.slow(37, 49, 6, 12), D.slow(37, 49, 6, 13); t = .01 + U * .50; over = np.clip((t - .20) / .04, 0, 1); out = np.maximum(0, t - .235); a, b = np.minimum(t, .222) + .010 * np.sin(W_ * 24 + 1) * over, W_ * .36 * (.72 + .16 * U) + .012 * n1; h = .055 + .022 * np.sin(2 * np.pi * (3.2 * W_ + .5 * U + .3 * n2)) * (1 - .6 * over) + .02 * n1 * (1 - over) - out; c_, s_ = math.cos(-.35), math.sin(-.35)
    piece("white", (241, 239, 238), np.stack([cx + a * c_ + b * s_, Y + H + .02 + h, cz - a * s_ + b * c_], -1), (.52, .38), .0045)      # a shirt, half over the rim
    # a wool sock on top: ribbed cuff, heel and toe in another yarn
    k = 40; pts = [(0, 0, 0), (.045, .004, .01), (.085, .010, 0), (.118, .012, .018), (.128, .008, .055), (.124, .003, .092)]; s = strand("sock", pts, lambda t: .022 + .003 * math.sin(t * 9) + .0014 * math.sin(t * 160) * (t < .16) - .012 * max(0, t - .92) * 12, fabric, 16, 60); v = verts(s); v[:, 2] *= .50; v[:, 2] += .0025 * np.sin(v[:, 0] * 90 + 2) * np.sin(v[:, 1] * 70); setv(s, v); i = np.clip(np.arange(len(v)) // 16, 0, 60) / 60; g_ = np.random.default_rng(5).normal(1, .05, len(v))[:, None]; A_, B_ = (np.array(lin(*q)) for q in ((196, 118, 138), (228, 214, 194)))
    paint(s, np.where(((i > .88) | ((i > .52) & (i < .64)) | (i < .12) | ((i > .16) & (i < .19)))[:, None], B_, A_) * g_, fabric); put(s, cx - .075, Y + H + .085, cz + .045, 40, 8, 12); ix("sock", s); return o

# ---------------------------------------------------------------- robe on its hook, black bag, lamp, switch, things on the doors
def robe():
    x0, yt = -5.86, Y + 1.74; o = [lathe("hookp", [(.020, 0), (.020, .004), (.012, .008), (0, .009)], (0, 0, 0), brass, 16)]; put(o, x0, yt, S, 180, 90); o[0].matrix_world = Matrix.Translation(P(x0, yt, S)) @ Matrix.Rotation(math.radians(90), 4, "X"); strand("hook", [(x0, yt, S - .004), (x0, yt - .004, S - .035), (x0, yt + .010, S - .056), (x0, yt + .032, S - .058)], .0042, brass, 8); strand("hook2", [(x0, yt - .012, S - .006), (x0, yt - .034, S - .022), (x0, yt - .030, S - .038)], .0035, brass, 8)
    # cut like a kimono: front and back of a flat T sewn along shoulders and sides, slit in front, then left to hang from its collar
    c = .0165; top = yt + .004; ny = 62; body, slv, arm = 17, 13, 41; key = {}; V, F, col, U = [], [], [], []; rose = np.array(lin(222, 120, 142)); mats_ = []
    has = lambda i, j: 0 <= j < ny and (-body <= i < body or (j < slv and -arm <= i < arm))   # cell (i, j): i across from the middle, j down
    def vert(i, j, f):
        seam = f and not (has(i, j) and has(i - 1, j) and has(i, j - 1) and has(i - 1, j - 1)) and not (j == ny or (abs(i) == arm)); k = (i, j, 0 if seam else f, 0)
        if k not in key: key[k] = len(V); x = i * c; drop = .20 * max(0, abs(x) - .05) + .25 * max(0, abs(x) - .28); z = S - .030 - (0 if seam else f * .012) - .010 * math.sin(i * .55 + j * .02) * min(1, j / 12); V.append((x0 + x * (.92 if abs(x) < .28 else .9), top - j * c - drop, z)); U.append((x, -j * c))
        return key[k]
    for f in (0, 1):
        for j in range(ny):
            for i in range(-arm, arm):
                if not has(i, j): continue
                q = [vert(i, j, f), vert(i + 1, j, f), vert(i + 1, j + 1, f), vert(i, j + 1, f)]
                if f and i == 0 and j > 1: q[0], q[3] = (key.setdefault((0, jj, 1, 1), None) for jj in (j, j + 1))
                if None in q or any(x is None for x in q):   # the other edge of the slit
                    for t, jj in ((0, j), (3, j + 1)):
                        if q[t] is None: key[(0, jj, 1, 1)] = len(V); b_ = V[vert(0, jj, 1)]; V.append((b_[0] + .004, b_[1], b_[2] - .003)); U.append((0, -jj * c)); q[t] = len(V) - 1
                F.append(q if f == 0 else q[::-1]); lap = f and (abs(i + .5) < 3) or (abs(i) >= arm - 3 and j < slv) or (i == -arm); mats_.append(1 if lap else 0)
    o = mesh("robe", V, F, wafflem, np.array(U)); pins = [n for (i, j, f, k), n in key.items() if j <= 1 and abs(i) <= 2]; wall = box("rw", 2.4, 2.6, .1, (x0, 0, S + .05), matte, bevel=0); fl_ = box("rf", 2.4, .1, 1, (x0, Y - .1, S - .3), matte, bevel=0); cloth("robe", o, [wall, fl_], 10 if "nosim" in ARGS else 110, pins, .25, 14, .25, True, .005, 3, 5, 9); [bpy.data.objects.remove(q) for q in (wall, fl_)]
    seam = np.array(sorted(n for (i, j, f, k), n in key.items() if k or i in (-body, body) or j == slv or not (has(i, j) and has(i - 1, j) and has(i, j - 1) and has(i - 1, j - 1)))); v = verts(o); e = edges(o); on = np.zeros(len(v), bool); on[seam] = True; hold = np.zeros(len(v), bool); hold[pins] = True; hard = e[on[e[:, 0]] & on[e[:, 1]]]
    for _ in range(6): v = relax(v, hard, .5, on & ~hold)
    for _ in range(6): v = relax(v, e, .4, ~hold)
    setv(o, v); k = len(o.data.polygons) // 2; z = np.array([p.normal.y * p.area for p in o.data.polygons]); log("robe front looks", "into the room" if z[k:].sum() > 0 else "at the wall, turned"); z[k:].sum() < 0 and o.data.flip_normals()
    paint(o, np.tile(rose, (len(V), 1)), wafflem); o.data.materials.append(fabric); o.data.polygons.foreach_set("material_index", mats_); o.data.update(); pivot(ix("robe", o), x0, yt, S - .04)
def bag():
    a, b, h = .175, .080, .285; c = lin(26, 25, 29)
    def f(u, v):
        t = u * 2 * np.pi; sq = lambda q: np.sign(q) * np.abs(q) ** .45; bl = 1 - .10 * v + .05 * np.sin(np.pi * v); s = v; x, z = a * sq(np.cos(-t)) * bl, b * sq(np.sin(-t)) * (1 - .42 * s ** 1.5) * bl; y = h * v - .030 * v ** 3 * np.cos(t * 2) + .012 * np.sin(3 * t) * v ** 2; p = np.stack([x, y, z], 1); w = .0045 * n3(p, 34, 2) + .003 * (1 - 2 * np.abs(n3(p, 48, 6))); return x * (1 + w * 5), y, z * (1 + w * 9)
    o = [sheet("bag", f, 72, 26, None), sheet("bagin", lambda u, v: tuple(q * (.965 if i != 1 else 1) for i, q in enumerate(f(u, v))), 40, 8, None, flip=True), box("bagb", a * 1.86, .01, b * 1.80, (0, .001, 0), None, bevel=.003)]; o += [strand("strap", [(-.075, h - .06, s * .050), (-.070, h + .02, s * .046), (-.045 + .03 * s, h + .15, s * .040 + q), (.02 + .03 * s, h + .175, s * .030 + q * 1.5), (.062, h + .05, s * .044), (.075, h - .06, s * .050)], .0048, None, 7) for s, q in ((1, .02), (-1, -.02))] + [box("tab", .020, .030, .004, (x, h - .072, s * .056), None, bevel=.001, rx=0) for x in (-.075, .075) for s in (1, -1)]
    [tint(q, c, gloss) for q in o]; put(o, -5.33, Y, .385, 6)
def lamp():
    x, z, y = -6.22, -.50, 2.399; lathe("lampring", [(.165, 0), (.168, -.012), (.166, -.050), (.158, -.058), (.150, -.056), (.148, -.045)], (x, y, z), bronze, 48); gl = lathe("lamp_glass", [(.152, -.050), (.145, -.064), (.120, -.082), (.080, -.094), (.040, -.099), (0, -.100)], (x, y, z), mat("lampglass", lin(238, 230, 214), .35, emit=(1., .80, .56, .02)), 40)
    for o in (bpy.data.objects["lampring"], gl): o.data.flip_normals()
    ix("lamp_glass", gl); lathe("finial", [(0, -.116), (.008, -.112), (.010, -.104), (.007, -.098)], (x, y, z), bronze, 12)
def switch():
    x, y, z = E - .0035, 1.43, -.275; col = lin(236, 226, 200); tint(box("plate", .007, .118, .074, (x, y, z), None, bevel=.003, base=False), col, gloss); [ball("screw", .003, (x - .0035, y + s * .042, z), brass, 1) for s in (-1, 1)]; t = tint(box("tg", .026, .012, .010, (x - .012, y, z), None, bevel=.002, base=False), col, gloss); pivot(ix("switch_toggle", t), x - .002, y, z)
def doors():   # strikes on the jambs, latches in the door edges, and a small thing hung on two of the knobs
    def strike(x, z, nx, nz, y=1.142): o = [box("strike", .032, .070, .002, (0, 0, .0008), brass, bevel=.0006, seg=1, base=False), tint(box("slot", .011, .026, .0006, (0, 0, .0021), None, bevel=0, base=False), (.01, .01, .01), matte)] + [ball("scr", .0032, (0, s * .026, .0012), brass, 1, (1, 1, .5)) for s in (-1, 1)]; put(o, x, y, z, math.degrees(math.atan2(nx, nz)))
    strike(-6.516, -1.6, -1, 0); strike(-7.434, .6, 1, 0); strike(-7.6, -.716, 0, -1)
    def edge(hx, hz, yaw, w): s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw)); put([box("latch", .024, .056, .0016, (0, 0, .0006), brass, bevel=.0005, seg=1, base=False), cyl("bolt", .0055, .009, (0, 0, .001), brass, n=10, rx=-90, bevel=.001)], hx + s * w, 1.142, hz + c * w, yaw)
    edge(-7.31, -1.685, 177, .80); edge(-6.64, .685, 2, .80); edge(-7.685, -1.46, -81, .75)
    # bedroom: a rose silk tassel. office: a string of wooden beads with a small heart
    kx, kz = -7.31 + math.sin(math.radians(177)) * .735 + .062, -1.685 + math.cos(math.radians(177)) * .735; red = lin(206, 48, 96); r = np.random.default_rng(2); q = [tint(strand("cord", [(kx - .012, 1.172, kz), (kx - .010, 1.150, kz + .026), (kx - .002, 1.095, kz + .006), (kx, 1.06, kz)], .0022, None, 6), red, fabric), tint(strand("cord", [(kx - .012, 1.172, kz), (kx - .010, 1.150, kz - .026), (kx - .002, 1.095, kz - .006), (kx, 1.06, kz)], .0022, None, 6), red, fabric), tint(lathe("knot", [(0, 0), (.009, .003), (.012, .012), (.009, .022), (.004, .027), (0, .028)], (kx, 1.035, kz), None, 12), red, fabric), tint(lathe("wrap", [(.0095, 0), (.0105, .004), (.0085, .010)], (kx, 1.024, kz), None, 12), lin(226, 184, 92), fabric)]
    for k in range(34): a, d = k * 2.4, .0085 * math.sqrt((k + .5) / 34); tint(strand("tas", [(kx + d * math.cos(a), 1.03, kz + d * math.sin(a)), (kx + d * 1.3 * math.cos(a), .985, kz + d * 1.3 * math.sin(a)), (kx + d * 1.5 * math.cos(a) + r.normal(0, .001), .928 + r.uniform(0, .006), kz + d * 1.5 * math.sin(a))], .0013, None, 4, 4), red, fabric)
    kx, kz = -6.64 + math.sin(math.radians(2)) * .735 - .066, .685 + math.cos(math.radians(2)) * .735; tint(strand("cord", [(kx + .016, 1.17, kz), (kx + .012, 1.150, kz + .028), (kx, 1.09, kz + .006), (kx, 1.045, kz)], .0016, None, 5), lin(150, 120, 84), fabric); tint(strand("cord", [(kx + .016, 1.17, kz), (kx + .012, 1.150, kz - .028), (kx, 1.09, kz - .006), (kx, 1.045, kz)], .0016, None, 5), lin(150, 120, 84), fabric); y = 1.040
    for i, (rr, c) in enumerate(((.008, (196, 142, 88)), (.010, (232, 206, 168)), (.0085, (108, 172, 166)), (.010, (232, 206, 168)), (.008, (196, 142, 88)))): y -= rr; tint(ball("bd", rr, (kx, y, kz), None, 2), lin(*c), gloss); y -= rr
    t = np.linspace(0, 2 * np.pi, 41)[:-1]; hx_, hy_ = 16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t); bm = bmesh.new(); f = bm.faces.new([bm.verts.new((0, a * .0014, b * .0014)) for a, b in zip(hx_, hy_)]); e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(.007, 0, 0), verts=[v for v in e["geom"] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = from_bm("heart", bm, None, (kx - .0035, y - .018, kz), ry=-38, smooth=False); tint(o, lin(214, 110, 96), gloss); mod(o, "BEVEL", width=.0015, segments=2, limit_method="ANGLE")

def wear():
    """the passage everybody squeezes through with bags and a hoover: scuffed skirting, bare spots low on the door casings, on both faces"""
    X.skirt((-6.40, -1.519), (-5.12, -1.519), .16, (0, 1), matte, 21, per=1.3)
    for k, (x, a) in enumerate(((-6.502, 1), (-7.318, -1))): X.edge_wear(x, -1.511, (a, 0), (0, 1), .17, 1.25, matte, 30 + k, 9); X.edge_wear(x, -1.689, (a, 0), (0, -1), .17, 1.1, matte, 34 + k, 7)
# ---------------------------------------------------------------- all of it
altar(); log("altar"); altar_things(); log("altar things"); print_(); flower(); scroll(); log("walls"); laundry(); log("laundry"); robe(); bag(); lamp(); switch(); doors(); wear(); log("all")
VIEWS = {"door": ((-4.95, 1.80, -.80), (-7.5, 1.02, -.28), 74), "altar": ((-6.62, 1.68, -.36), (-7.5, 1.02, -.32), 66), "close": ((-6.95, 1.18, -.34), (-7.5, .94, -.33), 40), "scroll": ((-6.0, 1.62, .15), (-5.75, 1.10, -1.53), 66), "north": ((-6.95, 1.75, .30), (-5.95, .85, -1.55), 70), "south": ((-6.35, 1.65, -1.25), (-6.2, 1.10, .55), 78), "west": ((-6.2, 1.70, -.35), (-7.53, 1.45, .12), 60), "basket": ((-5.75, 1.45, -.55), (-5.58, .5, -1.32), 50), "bag": ((-5.9, 1.2, -.5), (-5.5, .75, .5), 60), "shell": ((-7.02, 1.10, -.34), (-7.42, .86, -.335), 40)}
if "export" in ARGS:
    for o in bpy.context.scene.objects:   # plain vertex colours need no texture coordinates
        if o.type == "MESH" and not o.get("context") and {m.name for m in o.data.materials} <= {"glaze", "gloss", "matte", "fabric", "brass", "bronze", "pearl", "plaster", "lampglass"} and not o.name.startswith("sign"):
            while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    finish(quality=84)
if "preview" in ARGS:
    if "bare" not in ARGS: context("shell")
    size = (360, 480) if "draft" in ARGS else (540, 720)
    for a in ARGS:
        if a in VIEWS: e, t, fv = VIEWS[a]; preview(CACHE / f"p_{a}.png", e, t, fv, size, 16 if "draft" in ARGS else 40, 4.0 if "bare" not in ARGS else -1.8)
[log(k, v) for k, v in sorted(((o.name, sum(len(p.vertices) - 2 for p in o.data.polygons)) for o in bpy.context.scene.objects if o.type == "MESH" and not o.get("context")), key=lambda t: -t[1])[:14]]; log("tris", sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH" and not o.get("context")))
