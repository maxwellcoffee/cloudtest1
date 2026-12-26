"""Sewn cloth for the rooms: creases as separate folds (not noise), a hem with a seam, thickness, and the textures that carry the small folds.
   from drape import *   after kit. All sizes in metres; a height map is (rows, cols), row 0 = v 0."""
import hashlib, pathlib
import numpy as np, bpy, bmesh
from kit import P, image, mat, log

def _blur1(a, s, ax, wrap):
    if s < .3: return a
    r = int(3 * s + 1); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum(); n = a.shape[ax]
    p = np.pad(a, [(r, r) if i == ax else (0, 0) for i in range(a.ndim)], "wrap" if wrap else "edge") if r < n or wrap else np.pad(a, [(r, r) if i == ax else (0, 0) for i in range(a.ndim)], "edge")
    m = p.shape[ax]; L = 1 << int(np.ceil(np.log2(m + 2 * r + 1))); f = np.fft.irfft(np.fft.rfft(p, L, ax) * np.fft.rfft(k, L).reshape([-1 if i == ax else 1 for i in range(a.ndim)]), L, ax); return np.take(f, range(2 * r, 2 * r + n), ax)
def blur(a, s, wrap=False): return _blur1(_blur1(np.asarray(a, np.float64), s, 0, wrap), s, 1, wrap)
def slow(h, w, s, seed, wrap=False):                                 # soft noise, about -1..1, features s pixels wide
    a = blur(np.random.default_rng(seed).normal(size=(h, w)), s, wrap); return a / (a.std() * 2 + 1e-12)

def creases(h, w, size, n, L=(.10, .40), W=(.006, .02), A=.5, seed=0, turn=None, jitter=.35, bend=2.5, wrap=False, keep=None):
    """n single folds: each a slightly bent line that tapers out, steeper on one side, with a shallow valley along it. size=(width, height) in metres, W the half width, A height / half width.
       turn(x, y) gives the direction the cloth pulls in (radians); keep(x, y) the chance that a fold may lie there."""
    r = np.random.default_rng(seed); H = np.zeros((h, w)); mx, my = size[0] / w, size[1] / h
    for _ in range(n):
        cx, cy = r.uniform(0, size[0]), r.uniform(0, size[1])
        if keep is not None and r.random() > keep(cx, cy): continue
        q = r.random() ** 1.7; l = L[0] + (L[1] - L[0]) * q; s = W[0] + (W[1] - W[0]) * (.25 * r.random() + .75 * q); a = (turn(cx, cy) if turn else r.uniform(0, np.pi)) + r.normal(0, jitter); k = r.normal(0, bend); amp = A * s * r.uniform(.45, 1.2); R = l / 2 + 4 * s
        i0, i1, j0, j1 = int((cx - R) / mx), int((cx + R) / mx) + 1, int((cy - R) / my), int((cy + R) / my) + 1
        if not wrap: i0, i1, j0, j1 = max(0, i0), min(w, i1), max(0, j0), min(h, j1)
        if i1 <= i0 or j1 <= j0: continue
        X, Y = np.meshgrid((np.arange(i0, i1) + .5) * mx - cx, (np.arange(j0, j1) + .5) * my - cy); t = X * np.cos(a) + Y * np.sin(a); d = -X * np.sin(a) + Y * np.cos(a) - k * t * t * .5; u = np.clip(np.abs(t) / (l / 2), 0, 1); wd = s * (1 - .45 * u ** 2); sk = np.where(d > 0, .72, 1.25)
        g = (1 - u ** 2) ** 1.6 * amp * (np.exp(-(d / (wd * sk)) ** 2) - .42 * np.exp(-((np.abs(d) - 2.0 * wd) / (1.1 * wd)) ** 2))
        if wrap: np.add.at(H, (np.arange(j0, j1)[:, None] % h, np.arange(i0, i1)[None] % w), g)
        else: H[j0:j1, i0:i1] += g
    return H
def hem(h, w, size, sides="lrbt", inset=.022, depth=.0030, pucker=.0016, seed=3, wrap=0):
    """a sewn edge: a groove inset from the border, the folded seam allowance a little fuller, small puckers pulled along the thread. sides: l u=0, r u=1, b v=0, t v=1"""
    x, y = (np.arange(w) + .5) * size[0] / w, (np.arange(h) + .5) * size[1] / h; X, Y = np.meshgrid(x, y); H = np.zeros((h, w)); D = {"l": (X, Y), "r": (size[0] - X, Y), "b": (Y, X), "t": (size[1] - Y, X)}; r = np.random.default_rng(seed)
    for s in sides:
        d, along = D[s]; f = sum(np.sin(along * 2 * np.pi / p + r.uniform(0, 6.3) + .8 * np.sin(along * 7 + k)) for k, p in enumerate((.026, .043, .071))) / 2
        f = f * (.35 + .65 * np.clip(slow(h, w, 24, seed + 9) + .4, 0, 1.4)); H += -depth * np.exp(-((d - inset) / .0032) ** 2) + depth * .5 * np.exp(-((d - inset * .45) / (inset * .4)) ** 2) + pucker * f * np.exp(-((d - inset) / .020) ** 2)
    return H
def weave(h, w, size, pitch=.0045, amp=.00010, seed=9):              # threads, only felt from close up
    X, Y = np.meshgrid(np.arange(w) * size[0] / w, np.arange(h) * size[1] / h); n = slow(h, w, 40, seed) * 1.2; a, b = np.sin(2 * np.pi * X / pitch + n), np.sin(2 * np.pi * Y / pitch + n); return amp * (a * np.sign(b) * .5 + b * .5 + .8 * np.random.default_rng(seed).normal(size=(h, w)))
def normal(H, size, k=1., wrap=False):                               # height in metres -> tangent-space normals, 0..1
    h, w = H.shape; m = "wrap" if wrap else "edge"; p = np.pad(H, 1, m); dx, dy = (p[1:-1, 2:] - p[1:-1, :-2]) * k / (2 * size[0] / w), (p[2:, 1:-1] - p[:-2, 1:-1]) * k / (2 * size[1] / h); n = np.stack([-dx, -dy, np.ones_like(H)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5
def cavity(H, size, scales=(.008, .025, .06), gain=(.0012, .004, .009)):   # 0 on ridges and open cloth .. 1 deep in a valley
    m = size[0] / H.shape[1]; o = 0
    for s, g in zip(scales, gain): o = o + np.tanh((blur(H, s / m) - blur(H, .2 * s / m)) / g)
    return np.tanh(np.maximum(o / len(scales) * 1.25, 0))
def shade(H, size, col, sun=(.0, -1.), k=.62, deep=.20, tone=0., low=.55, warm=(.0, .05, .13)):
    """cloth colour (0..255 or an image 0..1) with the soft shading of its small folds: a slope turned to the window (sun: direction in u, v) is lighter, one turned away darker, a narrow valley darker still and a little warmer"""
    c = np.asarray(col, np.float64); c = c / 255 if c.ndim == 1 else c; h = blur(H, .8); gy, gx = np.gradient(h, size[1] / H.shape[0], size[0] / H.shape[1]); t = -(gx * sun[0] + gy * sun[1]); f = 1 + k * np.tanh(t * 1.3) / 1.3 - deep * cavity(H, size, (.006, .018), (.0009, .0028)); f = np.where(f < 1, 1 - (1 - low) * np.tanh((1 - f) / (1 - low)), 1 + .10 * np.tanh((f - 1) / .10)) * (1 + tone)
    d = np.clip(1 - f, 0, 1)[..., None]; return np.clip(c * f[..., None] * (1 - d * np.array(warm)), 0, 1)

def sample(H, u, v):                                                 # bilinear, u v 0..1
    h, w = H.shape[:2]; x, y = np.clip(np.asarray(u) * w - .5, 0, w - 1.001), np.clip(np.asarray(v) * h - .5, 0, h - 1.001); i, j = x.astype(int), y.astype(int); f, g = x - i, y - j
    if H.ndim == 3: f, g = f[..., None], g[..., None]
    return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g
def gnormal(V):                                                      # normals of a grid (rows, cols, 3): cols along u, rows along v
    p = np.pad(V, ((1, 1), (1, 1), (0, 0)), "edge"); n = np.cross(p[1:-1, 2:] - p[1:-1, :-2], p[2:, 1:-1] - p[:-2, 1:-1]); return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)
def gsmooth(V, k=1, a=.5):
    for _ in range(k): p = np.pad(V, ((1, 1), (1, 1), (0, 0)), "edge"); V = (1 - a) * V + a / 4 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
    return V
def settle(o, n, solids, cache, name, frames=60, bend=.6, stretch=20, mass=.25, dist=.008, ver=0, pins=None, selfhit=True, friction=20, damp=10, air=2):
    """lets the grid object o ((rows, cols) = n points) fall over solids; returns its points (rows, cols, 3) in Blender axes, cached"""
    v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); key = hashlib.md5(repr((ver, frames, bend, stretch, mass, dist, friction, damp, air, selfhit, n, np.round(v, 4).tobytes(), [np.round(np.array([s.matrix_world @ q.co for q in s.data.vertices][:8]), 3).tolist() + [len(s.data.vertices)] for s in solids])).encode()).hexdigest()[:10]; f = pathlib.Path(cache) / f"drape_{name}_{key}.npy"
    if f.exists(): return np.load(f)
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames; bpy.context.view_layer.update()
    for s in solids: s.modifiers.new("hit", "COLLISION"); s.collision.thickness_outer = dist; s.collision.cloth_friction = friction; s.collision.use_culling = False
    m = o.modifiers.new("c", "CLOTH"); q = m.settings; q.quality = 7; q.mass = mass; q.tension_stiffness = q.compression_stiffness = stretch; q.shear_stiffness = stretch * .5; q.bending_stiffness = bend; q.tension_damping = q.compression_damping = damp; q.air_damping = air; m.collision_settings.distance_min = dist; m.collision_settings.collision_quality = 3; m.collision_settings.use_self_collision = selfhit; m.collision_settings.self_distance_min = dist * .8; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    if pins is not None: g = o.vertex_groups.new(name="pin"); g.add([int(i) for i in pins], 1., "REPLACE"); q.vertex_group_mass = "pin"
    for k in range(1, frames + 1): sc.frame_set(k); k % 15 == 0 and log(name, k)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); a = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", a); o.modifiers.clear(); [s.modifiers.clear() for s in solids]; sc.frame_set(1); W = np.array(o.matrix_world); a = a.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]; a = a.reshape(*n, 3); np.save(f, a); return a
def sheet(name, V, m, box=(0, 0, 1, 1), thick=.02, lip=2, back=.05, col=None, under=True, crisp=False):
    """a mesh from grid points V (rows along v, cols along u; Blender axes, face up along gnormal): the hem is round and turns under by `back`, so no open edge shows. box: where its UVs lie in the picture"""
    R, C = V.shape[:2]; N = gnormal(V); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); G = [[bm.verts.new(V[j, i]) for i in range(C)] for j in range(R)]; T = {}
    U = lambda i, j: (box[0] + (box[2] - box[0]) * min(max(i / (C - 1), .002), .998), box[1] + (box[3] - box[1]) * min(max(j / (R - 1), .002), .998))
    def face(q, c):
        try: f = bm.faces.new(q)
        except ValueError: return
        for l, k in zip(f.loops, c): l[uv].uv = k
    for j in range(R - 1):
        for i in range(C - 1):
            q, c = (G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]), (U(i, j), U(i + 1, j), U(i + 1, j + 1), U(i, j + 1))
            if not crisp: face(q, c)                                     # crisp: the two triangles share the longer diagonal, so a slanting fold runs along edges and shows no teeth
            elif (q[0].co - q[2].co).length >= (q[1].co - q[3].co).length: face((q[0], q[1], q[2]), (c[0], c[1], c[2])); face((q[0], q[2], q[3]), (c[0], c[2], c[3]))
            else: face((q[1], q[2], q[3]), (c[1], c[2], c[3])); face((q[1], q[3], q[0]), (c[1], c[3], c[0]))
    if under:                                                        # the rim, walked once round: down round the hem, then in under the cloth
        ring = [(i, 0) for i in range(C - 1)] + [(C - 1, j) for j in range(R - 1)] + [(i, R - 1) for i in range(C - 1, 0, -1)] + [(0, j) for j in range(R - 1, 0, -1)]; out = []
        for i, j in ring:
            a, b = min(max(i, 1), C - 2), min(max(j, 1), R - 2); d = V[j, i] - V[b, a]; d = d - N[j, i] * (d @ N[j, i]); out.append(d / (np.linalg.norm(d) + 1e-9))
        out = np.array(out)
        for _ in range(3): out = .5 * out + .25 * (np.roll(out, 1, 0) + np.roll(out, -1, 0))
        out /= np.linalg.norm(out, axis=1, keepdims=True); prev = [G[j][i] for i, j in ring]; uvp = [U(i, j) for i, j in ring]; steps = [(t, thick / 2 * np.sin(t), thick / 2 * (1 - np.cos(t))) for t in np.linspace(0, np.pi, lip + 2)[1:]] + [(4, -back * .5, thick * .9), (5, -back, thick * .55)]
        for s, (t, o_, dn) in enumerate(steps):
            now = [bm.verts.new(V[j, i] + out[k] * o_ - N[j, i] * dn) for k, (i, j) in enumerate(ring)]; cu = [(U(i, j)[0] + (.5 * (box[0] + box[2]) - U(i, j)[0]) * .006 * (s + 1), U(i, j)[1] + (.5 * (box[1] + box[3]) - U(i, j)[1]) * .006 * (s + 1)) for i, j in ring]; M = len(ring)
            for k in range(M): q = (k + 1) % M; face((prev[k], now[k], now[q], prev[q]), (uvp[k], cu[k], cu[q], uvp[q]))
            prev, uvp = now, cu
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free(); me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.data.materials.append(m)
    if col is not None: white(o, col)
    return o
def white(o, c=(1, 1, 1)):                                           # a plain point colour, so a textured piece can be joined with tinted ones
    a = o.data.color_attributes.get("Col") or o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); a.data.foreach_set("color_srgb", np.tile([*c, 1.], len(a.data)).astype(np.float32)); return o

def cushion(w, d, h, n=(30, 22), corner=.55, seed=1, dent=(.0, .0, .0, .1), sag=.0):
    """points of the upper and the lower side of a pillow round the origin (x, z in the plane, y up as (rows, cols, 3) house axes): pointed ears at the corners, sides drawn in, a soft dent (x, z, depth, radius)"""
    nx, nz = n; u, v = np.meshgrid(np.linspace(-1, 1, nx + 1), np.linspace(-1, 1, nz + 1)); f = lambda t: np.sin(t * np.pi / 2) * .55 + t * .45; u, v = f(u), f(v)
    e = np.clip((1 - np.abs(u) ** 2.6) * (1 - np.abs(v) ** 2.6), 0, 1); t = e ** .42; r = np.random.default_rng(seed); pull = .055 * (1 - v ** 2) * np.abs(u) ** 3, .055 * (1 - u ** 2) * np.abs(v) ** 3
    x, z = u * w / 2 * (1 - pull[0]), v * d / 2 * (1 - pull[1]); ax, az, dd, rad = dent; y = h / 2 * t * (1 + .10 * np.sin(2.3 * u + r.uniform(0, 6)) * np.cos(1.9 * v + r.uniform(0, 6))); g = np.exp(-(((x - ax) ** 2 + (z - az) ** 2) / rad ** 2)); y = y - dd * g + dd * .22 * np.exp(-((np.sqrt((x - ax) ** 2 + (z - az) ** 2) - 1.35 * rad) / (.4 * rad)) ** 2) * t
    top = np.stack([x, y, z], -1); low = np.stack([x, -h / 2 * t * .75, z], -1); return top, low
def folds_at_corners(h, w, size, n=9, L=.16, seed=2, A=.45):         # creases that run from the ears and the seam of a pillow inwards
    r = np.random.default_rng(seed); H = np.zeros((h, w)); X, Y = np.meshgrid((np.arange(w) + .5) * size[0] / w, (np.arange(h) + .5) * size[1] / h)
    def fold(x, y, a, l, s, amp, k): dx, dy = X - x, Y - y; t = dx * np.cos(a) + dy * np.sin(a); q = -dx * np.sin(a) + dy * np.cos(a) - k * t * t; u = np.clip(t / l, 0, 1); return np.where((t > 0) & (t < l), (1 - u) ** 1.2 * np.minimum(1, t / .02), 0) * amp * (np.exp(-(q / (s * (.5 + .9 * u))) ** 2) - .4 * np.exp(-((np.abs(q) - 2 * s) / s) ** 2))
    for x, y, a in ((0, 0, .25), (size[0], 0, .75), (size[0], size[1], 1.25), (0, size[1], 1.75)):
        for i in range(n): s = r.uniform(.004, .010); H += fold(x, y, a * np.pi + r.uniform(-.62, .62), L * r.uniform(.5, 1.6), s, A * s * 1.6, r.normal(0, 1.2))
    for i in range(n * 5):
        k = r.integers(4); q = r.random(); x, y, a = ((q * size[0], 0, .5), (size[0], q * size[1], 1), (q * size[0], size[1], 1.5), (0, q * size[1], 0))[k]; s = r.uniform(.003, .008); H += fold(x, y, a * np.pi + r.normal(0, .35), L * r.uniform(.25, .8), s, A * s, r.normal(0, 1.5))
    return H

# ------------------------------------------------------------------ a cloth solver for grids: position based, solids as distance functions, so heaps and hems come out the same every time
def sd_box(c, half, r=.03, ry=0.):                                   # house axes: centre, half sizes, rounding, turn about the vertical (radians, three.js sense)
    c, H = np.array(c, float), np.maximum(np.array(half, float) - r, 1e-4); C, S = np.cos(ry), np.sin(ry)
    def f(p):
        q = p - c; q = np.stack([q[:, 0] * C - q[:, 2] * S, q[:, 1], q[:, 0] * S + q[:, 2] * C], 1); a = np.abs(q) - H; o = np.maximum(a, 0); L = np.linalg.norm(o, axis=1); ins = np.minimum(a.max(1), 0); d = L + ins - r
        k = a.argmax(1); n = np.where(L[:, None] > 1e-9, o / np.maximum(L, 1e-9)[:, None], np.eye(3)[k]) * np.where(q < 0, -1., 1.); return d, np.stack([n[:, 0] * C + n[:, 2] * S, n[:, 1], -n[:, 0] * S + n[:, 2] * C], 1)
    return f
def sd_ball(c, rad):                                                  # an ellipsoid, near enough
    c, R = np.array(c, float), np.array(rad, float) * np.ones(3)
    def f(p): q = (p - c) / R; L = np.linalg.norm(q, axis=1) + 1e-9; n = q / R; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; return (L - 1) * R.min() if np.ptp(R) < 1e-6 else (L - 1) / (np.linalg.norm(q / R, axis=1) / L + 1e-9), n
    return f
def sd_floor(y): return lambda p: (p[:, 1] - y, np.tile([0., 1., 0.], (len(p), 1)))
def drop(V, rest, solids, cache, name, steps=260, iters=14, dt=1 / 90, bend=.25, shear=.5, stretch=1., dist=.010, mu=.5, damp=.985, thick=0., pins=None, ver=0, g=9.8):
    """V: start points (rows, cols, 3) in house axes; rest: (width, height) as sewn. thick > 0: cloth keeps that distance to itself. bend 0..1. Returns the points where they came to rest, cached."""
    R, C = V.shape[:2]; key = hashlib.md5(repr((ver, steps, iters, dt, bend, shear, stretch, dist, mu, damp, thick, g, rest, np.round(V, 4).tobytes(), [np.round(s(V.reshape(-1, 3)[::37])[0], 4).tolist() for s in solids], None if pins is None else np.asarray(pins).tolist())).encode()).hexdigest()[:10]; f = pathlib.Path(cache) / f"drop_{name}_{key}.npy"
    if f.exists(): return np.load(f)
    lx, ly = rest[0] / (C - 1), rest[1] / (R - 1); X = V.astype(np.float64).reshape(-1, 3).copy(); Y = X.copy(); I = np.arange(R * C).reshape(R, C); w = np.ones(R * C); S = []
    if pins is not None: w[np.asarray(pins)] = 0
    def add(a, b, L, k): S.append((a.ravel(), b.ravel(), L, k))
    for o in (0, 1): add(I[:, o:-1:2], I[:, 1 + o::2], lx, stretch); add(I[o:-1:2], I[1 + o::2], ly, stretch)
    D_ = np.hypot(lx, ly)
    for o in (0, 1): add(I[o:-1:2, :-1], I[1 + o::2, 1:], D_, shear); add(I[o:-1:2, 1:], I[1 + o::2, :-1], D_, shear)
    for st in (2, 5):
        for o in range(2 * st):
            c = [k for k in range(C - st) if (k // st) % 2 == (o // st) and k % st == o % st]; r = [k for k in range(R - st) if (k // st) % 2 == (o // st) and k % st == o % st]
            if c: add(I[:, c], I[:, [k + st for k in c]], lx * st, -bend)
            if r: add(I[r], I[[k + st for k in r]], ly * st, -bend)
    S = [(a[:min(len(a), len(b))], b[:min(len(a), len(b))], L, k) for a, b, L, k in S]
    from scipy.spatial import cKDTree
    pair = None; row, colu = np.divmod(np.arange(R * C), C)
    for s in range(steps):
        v = (X - Y) * damp; sp = np.linalg.norm(v, axis=1, keepdims=True); v *= np.minimum(1, .02 / np.maximum(sp, 1e-9)); Y = X.copy(); X = X + (v + np.array([0, -g * dt * dt, 0])) * (w[:, None] > 0)
        if thick and s % 4 == 0:
            q = cKDTree(X).query_pairs(thick * 1.05, output_type="ndarray"); far = np.maximum(np.abs(row[q[:, 0]] - row[q[:, 1]]) * ly, np.abs(colu[q[:, 0]] - colu[q[:, 1]]) * lx) > 2.2 * thick; pair = q[far]
        for it in range(iters):
            for a, b, L, k in S:
                d = X[b] - X[a]; l = np.sqrt((d * d).sum(1)) + 1e-12; wa, wb = w[a], w[b]; e = (l - L) / (l * np.maximum(wa + wb, 1e-9))
                if k < 0: e = np.minimum(e, 0) * -k                    # bending only pushes apart
                else: e = np.where(e < 0, e * k * .6, e * k)
                d *= e[:, None]; X[a] += d * wa[:, None]; X[b] -= d * wb[:, None]
            if thick and pair is not None and len(pair) and it % 4 == 3:
                a, b = pair.T; d = X[b] - X[a]; l = np.linalg.norm(d, axis=1) + 1e-9; m = l < thick; a, b, d, l = a[m], b[m], d[m], l[m]; c = d * ((l - thick) / l * .35)[:, None]; np.add.at(X, a, c * w[a, None]); np.add.at(X, b, -c * w[b, None])
            if it % 3 == 2 or it == iters - 1:
                for sd in solids:
                    d, n = sd(X); m = (d < dist) & (w > 0); X[m] += n[m] * (dist - d[m])[:, None]; t = X[m] - Y[m]; t -= n[m] * (t * n[m]).sum(1, keepdims=True); X[m] -= t * mu
        s % 60 == 59 and log(name, s + 1)
    X = X.reshape(R, C, 3); np.save(f, X); return X
def B(V): return np.stack([V[..., 0], -V[..., 2], V[..., 1]], -1)      # house axes -> Blender axes
def sd_height(V, base=-9., lift=0., cell=.014, soft=1.2, reach=.12):   # something already lying there, seen from above: cloth that falls on it later rests on its highest points
    R, C = V.shape[:2]; U, W = np.meshgrid(np.linspace(0, 1, C * 3), np.linspace(0, 1, R * 3)); q = np.asarray(sample(V, U, W)).reshape(-1, 3); x0, z0 = q[:, 0].min() - 4 * cell, q[:, 2].min() - 4 * cell; nx, nz = int((q[:, 0].max() - x0) / cell) + 5, int((q[:, 2].max() - z0) / cell) + 5
    H = np.full((nz, nx), base, float); np.maximum.at(H, (((q[:, 2] - z0) / cell).astype(int), ((q[:, 0] - x0) / cell).astype(int)), q[:, 1] + lift); h = blur(H, soft); gz, gx = np.gradient(h, cell); st = np.hypot(gx, gz); k = np.minimum(1, 1.6 / np.maximum(st, 1e-9)); gx, gz = gx * k, gz * k
    def f(p):
        i, j = (p[:, 0] - x0) / cell, (p[:, 2] - z0) / cell; ok = (i > 1) & (i < nx - 2) & (j > 1) & (j < nz - 2); a, b = np.clip(i.astype(int), 0, nx - 2), np.clip(j.astype(int), 0, nz - 2); fu, fv = np.clip(i - a, 0, 1), np.clip(j - b, 0, 1); I = lambda G: (G[b, a] * (1 - fu) + G[b, a + 1] * fu) * (1 - fv) + (G[b + 1, a] * (1 - fu) + G[b + 1, a + 1] * fu) * fv
        n = np.stack([-I(gx), np.ones(len(p)), -I(gz)], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); d = (p[:, 1] - I(h)) * n[:, 1]; return np.where(ok & (d > -reach), d, 1.), n
    return f
def above(V, under, gap=.006, reach=.05, r=.011, steps=3):               # last touch after the fall: no point of the upper cloth stays inside a cloth it lies on
    V = V.copy(); S_ = V.shape
    for U_ in under:
        R, C = U_.shape[:2]; u, w = np.meshgrid(np.linspace(0, 1, C * 4), np.linspace(0, 1, R * 4)); q = np.asarray(sample(U_, u, w)).reshape(-1, 3); G = {}
        for i, k in enumerate(map(tuple, np.floor(q[:, [0, 2]] / r).astype(int))): G.setdefault(k, []).append(i)
        for _ in range(steps):
            up = np.zeros(S_[0] * S_[1])
            for i, p in enumerate(V.reshape(-1, 3)):
                a, b = int(np.floor(p[0] / r)), int(np.floor(p[2] / r)); n = [j for x in (-1, 0, 1) for z in (-1, 0, 1) for j in G.get((a + x, b + z), ())]
                if n: h = q[n]; h = h[np.hypot(h[:, 0] - p[0], h[:, 2] - p[2]) < r, 1]; up[i] = max(0, h.max() + gap - p[1]) if len(h) and h.max() - p[1] < reach else 0
            up = up.reshape(S_[:2]); V[..., 1] += np.maximum(up, gsmooth(np.repeat(up[..., None], 3, 2), 2)[..., 0])
            if up.max() < 1e-4: break
    return V
def resample(V, nx, nz, smooth=1):                                   # a lighter grid of the same cloth, borders kept
    A = gsmooth(V, smooth) if smooth else V; R, C = A.shape[:2]; j, i = np.meshgrid(np.linspace(0, R - 1, nz + 1), np.linspace(0, C - 1, nx + 1), indexing="ij"); a, b = np.minimum(i.astype(int), C - 2), np.minimum(j.astype(int), R - 2); f, g = (i - a)[..., None], (j - b)[..., None]; return (A[b, a] * (1 - f) + A[b, a + 1] * f) * (1 - g) + (A[b + 1, a] * (1 - f) + A[b + 1, a + 1] * f) * g
def hollows(o, V, gain=.45, depth=.012, k=14, low=.50, rim=.72):          # multiplies the vertex colours of a sheet() made from V: what lies lower than its surroundings is darker, ridges a little lighter, the turned-in hem dark
    L = gsmooth(V, 1); hc = L[..., 1] - gsmooth(L, k)[..., 1]; f = np.clip(1 + hc / depth * gain, low, 1.12) * (1 + .04 * slow(*V.shape[:2], 5, 77)); li = np.empty(len(o.data.loops), int); o.data.loops.foreach_get("vertex_index", li); f = np.concatenate([f.ravel(), np.full(max(0, len(o.data.vertices) - f.size), rim)])[li]
    a = o.data.color_attributes["Col"].data; c = np.empty(len(li) * 4, np.float32); a.foreach_get("color", c); c = c.reshape(-1, 4); c[:, :3] = np.clip(c[:, :3] * f[:, None], 0, 1); a.foreach_set("color", c.ravel()); return o
def sd_ring(c, r0, r1, top, soft=.006):                                  # an upright wall round a centre (a basket)
    def f(p):
        x, z = p[:, 0] - c[0], p[:, 2] - c[1]; r = np.hypot(x, z) + 1e-9; a = np.abs(r - (r0 + r1) / 2) - (r1 - r0) / 2 + soft; b = p[:, 1] - top + soft; s = np.sign(r - (r0 + r1) / 2); out = np.hypot(np.maximum(a, 0), np.maximum(b, 0)); d = out + np.minimum(np.maximum(a, b), 0) - soft
        k = (a > 0) & (b > 0); nr = np.where(k, a / (out + 1e-9), np.where(a > b, 1., 0.)) * s; ny = np.where(k, b / (out + 1e-9), np.where(a > b, 0., 1.)); return d, np.stack([nr * x / r, ny, nr * z / r], 1)
    return f

# ------------------------------------------------------------------ real cloth: Blender's solver on a fine grid, then every small fold moved into a normal map and a picture of its own, on a light mesh
def fall(name, V, solids, cache, frames=80, mass=.15, stretch=15, shear=5, bend=.05, damp=5, air=1., dist=.004, friction=15, self_=True, quality=8, pins=None, shrink=0., press=0., before=None, during=None, ver=0, tri=None, sewn=None):
    """V: grid (rows, cols, 3) in house axes, or points (n, 3) with faces tri. solids: Blender objects. before(scene, k) moves solids at frame k; during: (first, last) frames at which pins hold.
       sewn: edges (pairs of points) pulled together. Returns the points where they came to rest, cached."""
    P_ = B(np.asarray(V, float)).reshape(-1, 3); shp = V.shape
    if tri is None: R, C = shp[:2]; q = (np.arange(R - 1)[:, None] * C + np.arange(C - 1)[None]).ravel(); tri = np.stack([q, q + 1, q + C + 1, q + C], 1)
    bpy.context.view_layer.update(); key = hashlib.md5(repr((ver, frames, mass, stretch, shear, bend, damp, air, dist, friction, self_, quality, shrink, press, during, shp, np.round(P_, 4).tobytes(), None if pins is None else np.asarray(pins).tolist(), [np.round(np.array([s.matrix_world @ q.co for q in s.data.vertices][:8]), 3).tolist() + [len(s.data.vertices)] for s in solids])).encode()).hexdigest()[:10]; f = pathlib.Path(cache) / f"fall_{name}_{key}.npy"
    if f.exists(): return np.load(f)
    pathlib.Path(cache).mkdir(parents=True, exist_ok=True); me = bpy.data.meshes.new(name + "_sim"); me.from_pydata(P_.tolist(), [] if sewn is None else np.asarray(sewn).tolist(), np.asarray(tri).tolist() if not isinstance(tri, list) else tri); o = bpy.data.objects.new(name + "_sim", me); bpy.context.collection.objects.link(o); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames
    for s in solids: s.modifiers.new("hit", "COLLISION"); s.collision.thickness_outer = dist; s.collision.cloth_friction = friction; s.collision.use_culling = False
    m = o.modifiers.new("c", "CLOTH"); q = m.settings; q.quality = quality; q.mass = mass; q.tension_stiffness = q.compression_stiffness = stretch; q.shear_stiffness = shear; q.bending_stiffness = bend; q.tension_damping = q.compression_damping = q.shear_damping = damp; q.bending_damping = .5; q.air_damping = air; q.shrink_min = shrink; q.use_pressure = press > 0; q.uniform_pressure_force = press
    if sewn is not None: q.use_sewing_springs = True; q.sewing_force_max = 6
    c = m.collision_settings; c.distance_min = dist; c.collision_quality = 4; c.use_self_collision = self_; c.self_distance_min = dist; c.self_friction = 5; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    if pins is not None: g = o.vertex_groups.new(name="pin"); g.add([int(i) for i in pins], 1., "REPLACE"); q.vertex_group_mass = "pin"
    for k in range(1, frames + 1):
        if before: before(k)
        if during and pins is not None and k == during[1]: q.pin_stiffness = 0
        sc.frame_set(k); k % 10 == 0 and log(name, k)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); a = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", a); bpy.data.objects.remove(o); [s.modifiers.clear() for s in solids]; sc.frame_set(1); a = a.reshape(-1, 3); a = np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).reshape(shp); np.save(f, a); log("fell", name); return a
def seen(V, others=(), reach=.10, rays=40, side=1, lift=.0015, seed=1, thin=2):
    """how open every point of a grid is, 0..1: short rays against the cloth itself and other grids (rows, cols, 3). Only what lies within `reach` darkens it; the wide light is the light bake's business"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    pts, fc, n0 = [], [], 0
    for G in (V, *others): R, C = G.shape[:2]; q = (np.arange(R - 1)[:, None] * C + np.arange(C - 1)[None]).ravel(); pts.append(G.reshape(-1, 3)); fc.append(np.stack([q, q + 1, q + C + 1, q + C], 1) + n0); n0 += R * C
    T = BVHTree.FromPolygons(np.concatenate(pts).tolist(), np.concatenate(fc).tolist()); full = V.shape[:2]; N = gnormal(V) * side; thin = thin if min(full) > 60 else 1
    if thin > 1: ri, ci = (np.unique(np.linspace(0, q - 1, q // thin + 1).round().astype(int)) for q in full); N, V = N[ri][:, ci], V[ri][:, ci]
    N = N.reshape(-1, 3); X = V.reshape(-1, 3); r = np.random.default_rng(seed); A = np.zeros(len(X)); g = (1 + 5 ** .5) / 2
    k = np.arange(rays); z = np.sqrt((k + .5) / rays); ph = 2 * np.pi * k / g; D_ = np.stack([np.sqrt(1 - z * z) * np.cos(ph), np.sqrt(1 - z * z) * np.sin(ph), z], 1); cast = T.ray_cast
    for i in range(len(X)):
        n = N[i]; t = np.cross(n, (1., 0, 0) if abs(n[0]) < .7 else (0, 1., 0)); t /= np.linalg.norm(t) + 1e-12; b = np.cross(n, t); a = r.random() * 6.283; c, s = np.cos(a), np.sin(a); W = (D_[:, :1] * c - D_[:, 1:2] * s) * t + (D_[:, :1] * s + D_[:, 1:2] * c) * b + D_[:, 2:] * n; o = Vector(X[i] + n * lift); h = 0.
        for w in W.tolist():
            q = cast(o, w, reach)[3]
            if q is not None: h += 1 - (q / reach) ** 1.5
        A[i] = 1 - h / rays
    A = A.reshape(V.shape[:2]); return up(A, *full) if thin > 1 else A
def frames_of(V):                                                    # unit tangents along u and v and the normal of a grid
    p = np.pad(V, ((1, 1), (1, 1), (0, 0)), "edge"); a, b = p[1:-1, 2:] - p[1:-1, :-2], p[2:, 1:-1] - p[:-2, 1:-1]; n = np.cross(a, b); u = lambda q: q / (np.linalg.norm(q, axis=-1, keepdims=True) + 1e-12); return u(a), u(b), u(n)
def up(A, h, w): u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); return sample_n(A, u, v)
def sample_n(H, u, v):                                               # like sample(), but the first and last point of the grid lie on the border of the picture
    h, w = H.shape[:2]; x, y = np.clip(np.asarray(u) * (w - 1), 0, w - 1.001), np.clip(np.asarray(v) * (h - 1), 0, h - 1.001); i, j = x.astype(int), y.astype(int); f, g = x - i, y - j
    if H.ndim == 3: f, g = f[..., None], g[..., None]
    return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g
def folds_down(V, G, px, fine=None, size=None, k=1., most=.80):
    """tangent normals (h, w, 3) 0..1, row 0 = v 0, that make the light grid G look like the fine grid V. px = (h, w); fine: height map in metres with weave, hem, creases, laid on top"""
    h, w = px; N = up(frames_of(gsmooth(V, 1, .4))[2], h, w); T, B_, M = (up(q, h, w) for q in frames_of(G)); M /= np.linalg.norm(M, axis=-1, keepdims=True) + 1e-9; T = T - M * (T * M).sum(-1, keepdims=True); T /= np.linalg.norm(T, axis=-1, keepdims=True) + 1e-9; B2 = np.cross(M, T); B2 *= np.sign((B2 * B_).sum(-1, keepdims=True)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    n = np.stack([(N * T).sum(-1), (N * B2).sum(-1), np.maximum((N * M).sum(-1), .25)], -1); s = n[..., :2] / n[..., 2:] * k
    if fine is not None: f = normal(fine, size) * 2 - 1; s = s + f[..., :2] / np.maximum(f[..., 2:], .2)
    l = np.linalg.norm(s, axis=-1, keepdims=True); s = s * np.minimum(1, most * 1.6 / np.maximum(l, 1e-9)); n = np.concatenate([s, np.ones_like(l)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return n * .5 + .5
def dyed(col, open_, thread=None, deep=.62, warm=(.30, 1., .80), px=None):
    """the picture of a cloth: its dye, darker and fuller in colour where little light gets in (light that bounces between two folds takes the dye twice)"""
    c = np.asarray(col, float); c = c / 255 if c.max() > 1.5 else c; o = up(open_, *px) if px else open_; o = np.clip(o, 0, 1); c = c if c.ndim == 3 else np.broadcast_to(c, (*o.shape, 3)); e = (1 - o)[..., None] * deep; f = 1 - e * (.62 + .38 * np.array(warm)); return np.clip(c * f * (1 if thread is None else thread[..., None]), 0, 1)
def threads(h, w, size, pitch=.0011, amp=.05, slub=.5, seed=5, L=.035):      # tone of warp and weft: every thread its own shade, some thicker for a stretch; the finest that the picture can still hold
    r = np.random.default_rng(seed); a = r.normal(size=(h, w)); mx, my = size[0] / w, size[1] / h; u = _blur1(_blur1(a, L / mx, 1, True), max(.3, pitch / my / 2), 0, True); v = _blur1(_blur1(r.normal(size=(h, w)), L / my, 0, True), max(.3, pitch / mx / 2), 1, True); u /= u.std(); v /= v.std(); q = (u + v) / 1.41; return 1 + amp * (q + slub * np.maximum(q - 1.3, 0) * 1.5)

# ------------------------------------------------------------------ and a small fast solver of our own (C, built on first use): thousands of tiny steps, fine grids, several cloths at once, heaps, filled covers
_C = r'''
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define D double
static D cl(D a,D b,D c){return a<b?b:a>c?c:a;}
/* solids: 16 numbers each. 0 kind (0 box, 1 plane, 2 ellipsoid, 3 capsule), 1-3 centre / normal / a, 4-6 half / d / b, 7 rounding / radius, 8 turn, 9 friction, 10-12 offset at the start, 13-14 seconds from .. to when it has moved in */
static D sdf(const D*s,const D*p,D t,D*n){D o=1-cl((t-s[13])/(s[14]-s[13]+1e-9),0,1),q[3];for(int k=0;k<3;k++)q[k]=p[k]-(s[0]==1?0:s[1+k])-s[10+k]*o;
 if(s[0]==1){D d=q[0]*s[1]+q[1]*s[2]+q[2]*s[3]-s[4];n[0]=s[1];n[1]=s[2];n[2]=s[3];return d;}
 if(s[0]==3){D e[3]={s[4]-s[1],s[5]-s[2],s[6]-s[3]},h=cl((q[0]*e[0]+q[1]*e[1]+q[2]*e[2])/(e[0]*e[0]+e[1]*e[1]+e[2]*e[2]+1e-12),0,1),l=0;for(int k=0;k<3;k++){n[k]=q[k]-e[k]*h;l+=n[k]*n[k];}l=sqrt(l)+1e-9;for(int k=0;k<3;k++)n[k]/=l;return l-s[7];}
 D C=cos(s[8]),Z=sin(s[8]),r[3]={q[0]*C-q[2]*Z,q[1],q[0]*Z+q[2]*C},m[3],d;
 if(s[0]==2){D L=0,g=0;for(int k=0;k<3;k++){D a=r[k]/s[4+k];L+=a*a;m[k]=a/s[4+k];g+=m[k]*m[k];}L=sqrt(L)+1e-9;g=sqrt(g)+1e-9;d=(L-1)*L/g;for(int k=0;k<3;k++)m[k]/=g;}
 else{D a[3],l=0,mx=-9;int w=0;for(int k=0;k<3;k++){a[k]=fabs(r[k])-(s[4+k]-s[7]);if(a[k]>mx){mx=a[k];w=k;}if(a[k]>0)l+=a[k]*a[k];}l=sqrt(l);d=l+(mx<0?mx:0)-s[7];for(int k=0;k<3;k++)m[k]=(l>1e-9?(a[k]>0?a[k]/l:0):k==w)*(r[k]<0?-1:1);}
 n[0]=m[0]*C+m[2]*Z;n[1]=m[1];n[2]=-m[0]*Z+m[2]*C;return d;}
void sim(int n,D*x,const D*w,const D*rest0,const int*layer,int nc,const int*c,const D*L,const D*ks,const D*kc,int nt,const int*tr,const D*press,int ns,const D*sol,int steps,int iters,D dt,D g,D damp,D thick,D dist,D mu,D t1p,D wind){
 D*y=malloc(24*n),*v=calloc(3*n,8),*F=malloc(24*n);int H=1;while(H<2*n)H<<=1;int*head=malloc(4*H),*nx=malloc(4*n);int cap=n*24,np=0;int*pr=malloc(8*cap);D R=thick*1.45;
 for(int st=0;st<steps;st++){D t=st*dt;
  memset(F,0,24*n);if(nt&&t<t1p)for(int i=0;i<nt;i++){const int*q=tr+3*i;D*a=x+3*q[0],*b=x+3*q[1],*e=x+3*q[2],u[3],z[3];for(int k=0;k<3;k++){u[k]=b[k]-a[k];z[k]=e[k]-a[k];}D m[3]={u[1]*z[2]-u[2]*z[1],u[2]*z[0]-u[0]*z[2],u[0]*z[1]-u[1]*z[0]};for(int j=0;j<3;j++)for(int k=0;k<3;k++)F[3*q[j]+k]+=m[k]/6*press[i];}
  D dm=exp(-damp*dt);for(int i=0;i<n;i++){D*p=x+3*i,*q=y+3*i,*u=v+3*i;for(int k=0;k<3;k++)q[k]=p[k];if(w[i]<=0)continue;D s=0;for(int k=0;k<3;k++){u[k]=(u[k]+dt*(F[3*i+k]*w[i]-(k==1?g:0)))*dm;s+=u[k]*u[k];}s=sqrt(s);D m=.35*(thick>0?thick:.006)/dt;if(s>m)for(int k=0;k<3;k++)u[k]*=m/s;for(int k=0;k<3;k++)p[k]+=u[k]*dt;}
  if(thick>0&&st%5==0){np=0;memset(head,-1,4*H);for(int i=0;i<n;i++){D*p=x+3*i;int a=floor(p[0]/R),b=floor(p[1]/R),e=floor(p[2]/R);unsigned h=((unsigned)a*73856093u^(unsigned)b*19349663u^(unsigned)e*83492791u)&(H-1);
    for(int A=-1;A<2;A++)for(int B=-1;B<2;B++)for(int E=-1;E<2;E++){unsigned z=((unsigned)(a+A)*73856093u^(unsigned)(b+B)*19349663u^(unsigned)(e+E)*83492791u)&(H-1);for(int j=head[z];j>=0;j=nx[j]){D*q=x+3*j,d=0,r=0;for(int k=0;k<3;k++){d+=(p[k]-q[k])*(p[k]-q[k]);r+=(rest0[3*i+k]-rest0[3*j+k])*(rest0[3*i+k]-rest0[3*j+k]);}if(d<R*R&&(layer[i]!=layer[j]||r>1.7*1.7*thick*thick)&&np<cap){pr[2*np]=i;pr[2*np+1]=j;np++;}}}
    nx[i]=head[h];head[h]=i;}}
  for(int it=0;it<iters;it++){
   for(int s=0;s<nc;s++){int i=(st+it)&1?nc-1-s:s;int a=c[2*i],b=c[2*i+1];D wa=w[a],wb=w[b],sw=wa+wb;if(sw<=0)continue;D*p=x+3*a,*q=x+3*b,d0=q[0]-p[0],d1=q[1]-p[1],d2=q[2]-p[2],l=sqrt(d0*d0+d1*d1+d2*d2)+1e-12,e=l-L[i],k=e>0?ks[i]:kc[i];if(k==0)continue;e*=k/(l*sw);d0*=e;d1*=e;d2*=e;p[0]+=wa*d0;p[1]+=wa*d1;p[2]+=wa*d2;q[0]-=wb*d0;q[1]-=wb*d1;q[2]-=wb*d2;}
   if(thick>0)for(int i=0;i<np;i++){int a=pr[2*i],b=pr[2*i+1];D wa=w[a],wb=w[b],sw=wa+wb;if(sw<=0)continue;D*p=x+3*a,*q=x+3*b,d[3],l=0;for(int k=0;k<3;k++){d[k]=q[k]-p[k];l+=d[k]*d[k];}if(l>=thick*thick)continue;l=sqrt(l)+1e-9;D e=(thick-l)/l*.5/sw;for(int k=0;k<3;k++){p[k]-=wa*e*d[k];q[k]+=wb*e*d[k];}
     D*py=y+3*a,*qy=y+3*b,r[3],rn=0;for(int k=0;k<3;k++){r[k]=(p[k]-py[k])-(q[k]-qy[k]);rn+=r[k]*d[k]/l;}for(int k=0;k<3;k++){D f=(r[k]-rn*d[k]/l)*.25/sw;p[k]-=wa*f;q[k]+=wb*f;}}
  }
  for(int i=0;i<n;i++){if(w[i]<=0)continue;D*p=x+3*i,m[3];for(int s=0;s<ns;s++){const D*S=sol+16*s;D d=sdf(S,p,t,m);if(d<dist){D e=dist-d;for(int k=0;k<3;k++)p[k]+=m[k]*e;D r[3],rn=0,rl=0;for(int k=0;k<3;k++){r[k]=p[k]-y[3*i+k];rn+=r[k]*m[k];}for(int k=0;k<3;k++){r[k]-=rn*m[k];rl+=r[k]*r[k];}rl=sqrt(rl)+1e-12;D f=mu*S[9]*(e+g*dt*dt*2);f=f>rl?1:f/rl;for(int k=0;k<3;k++)p[k]-=r[k]*f;}}
   for(int k=0;k<3;k++)v[3*i+k]=(p[k]-y[3*i+k])/dt;}
 }
 free(y);free(v);free(F);free(head);free(nx);free(pr);}
'''
_lib = None
def _solver():
    global _lib
    if _lib: return _lib
    import ctypes, subprocess, tempfile, os
    f = pathlib.Path(tempfile.gettempdir()) / ("drape_" + hashlib.md5(_C.encode()).hexdigest()[:10] + ".so")
    if not f.exists(): c = f.with_suffix(".c"); c.write_text(_C); t = str(f) + str(os.getpid()); subprocess.run(["cc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", t, str(c), "-lm"], check=True); os.replace(t, f)
    _lib = ctypes.CDLL(str(f)); return _lib
box_s = lambda c, half, r=.01, ry=0., mu=1., move=(0, 0, 0), when=(0, 0): [0, *c, *half, r, ry, mu, *move, *when, 0]      # solids for Cloth.run: ry in radians, half with the rounding included
plane_s = lambda n, d, mu=1., move=(0, 0, 0), when=(0, 0): [1, *n, d, 0, 0, 0, 0, mu, *move, *when, 0]
ball_s = lambda c, rad, ry=0., mu=1.: [2, *c, *(np.ones(3) * rad), 0, ry, mu, 0, 0, 0, 0, 0, 0]
rod_s = lambda a, b, r, mu=1., move=(0, 0, 0), when=(0, 0): [3, *a, *b, r, 0, mu, *move, *when, 0]
class Cloth:
    """several sheets in one fall: k = add(points, rest=(width, height) as sewn); run(solids, seconds); then .V[k]"""
    def __init__(s): s.P, s.rest, s.lay, s.w, s.c, s.L, s.ks, s.kc, s.shape, s.tri, s.pr, s.n = [], [], [], [], [], [], [], [], [], [], [], 0
    def link(s, a, b, L, ks, kc): a, b = np.ravel(a), np.ravel(b); s.c.append(np.stack([a, b], 1)); s.L.append(np.broadcast_to(np.ravel(L) if np.ndim(L) else L, a.shape).astype(float)); s.ks.append(np.broadcast_to(np.ravel(ks) if np.ndim(ks) else ks, a.shape).astype(float)); s.kc.append(np.broadcast_to(np.ravel(kc) if np.ndim(kc) else kc, a.shape).astype(float))
    def add(s, V, rest, stretch=1., squash=.35, shear=.30, bend=.02, pins=None, layer=None, scale=None, mass=1., press=0., flip=False):
        """bend: how hard a fold is pushed open, over 2, 4 and 8 threads of the grid (thin cotton .01, felt .3). scale (rows, cols): local shrinking of the cloth, for gathers along a seam. press: air inside, in g per point"""
        R, C = V.shape[:2]; I = np.arange(R * C).reshape(R, C) + s.n; lx, ly = rest[0] / (C - 1), rest[1] / (R - 1); u, v = np.meshgrid(np.linspace(0, rest[0], C), np.linspace(0, rest[1], R)); k = len(s.shape); q = np.ones((R, C)) if scale is None else scale; m = lambda a, b: (a + b) / 2
        s.P.append(V.reshape(-1, 3)); s.rest.append(np.stack([u, v, 0 * u], -1).reshape(-1, 3)); s.lay.append(np.full(R * C, k if layer is None else layer)); w = np.full(R * C, 1. / mass); w[np.asarray([] if pins is None else pins, int)] = 0; s.w.append(w); s.shape.append((s.n, R, C)); D_ = np.hypot(lx, ly)
        s.link(I[:, :-1], I[:, 1:], lx * m(q[:, :-1], q[:, 1:]), stretch, squash); s.link(I[:-1], I[1:], ly * m(q[:-1], q[1:]), stretch, squash); s.link(I[:-1, :-1], I[1:, 1:], D_ * m(q[:-1, :-1], q[1:, 1:]), shear, shear * .5); s.link(I[:-1, 1:], I[1:, :-1], D_ * m(q[:-1, 1:], q[1:, :-1]), shear, shear * .5)
        for h, b in ((2, 1.), (4, .5), (8, .25)):
            if C > h: s.link(I[:, :-h], I[:, h:], lx * h * m(q[:, :-h], q[:, h:]), 0, bend * b)
            if R > h: s.link(I[:-h], I[h:], ly * h * m(q[:-h], q[h:]), 0, bend * b)
        if press: a, b, c, d = I[:-1, :-1].ravel(), I[:-1, 1:].ravel(), I[1:, 1:].ravel(), I[1:, :-1].ravel(); t = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]); s.tri.append(t[:, ::-1] if flip else t); s.pr.append(np.full(len(t), press * 9.8 / (lx * ly)))
        s.n += R * C; return k
    def ids(s, k): n, R, C = s.shape[k]; return np.arange(n, n + R * C).reshape(R, C)
    def run(s, solids, secs=2., cache=None, name="c", dt=1 / 900, iters=2, g=9.8, damp=1.2, thick=0., dist=.003, mu=.5, blow=1e9, ver=0):
        x = np.concatenate(s.P).astype(np.float64).copy(); r0, w = np.concatenate(s.rest).astype(np.float64), np.concatenate(s.w).astype(np.float64); lay = np.concatenate(s.lay).astype(np.int32); c = np.concatenate(s.c).astype(np.int32); L, ks, kc = (np.concatenate(q).astype(np.float64) for q in (s.L, s.ks, s.kc)); S = np.asarray(solids, np.float64).reshape(-1, 16); t = np.concatenate(s.tri).astype(np.int32) if s.tri else np.zeros((0, 3), np.int32); pr = np.concatenate(s.pr).astype(np.float64) if s.pr else np.zeros(0)
        f = None
        if cache is not None:
            key = hashlib.md5(repr((_C, ver, secs, dt, iters, g, damp, thick, dist, mu, blow, *[hashlib.md5(np.ascontiguousarray(np.round(q, 6)).tobytes()).hexdigest() for q in (x, w, r0, L, ks, kc, S, pr)], c.shape)).encode()).hexdigest()[:10]; pathlib.Path(cache).mkdir(parents=True, exist_ok=True); f = pathlib.Path(cache) / f"cl_{name}_{key}.npy"
        if f is not None and f.exists(): x = np.load(f)
        else:
            import ctypes, time; a = time.time(); p = lambda q, ty: q.ctypes.data_as(ctypes.POINTER(ty)); d, i = ctypes.c_double, ctypes.c_int; o = np.random.default_rng(3).permutation(len(c)); o = o[np.argsort(np.arange(len(c)) // 1, kind="stable")] if False else np.arange(len(c)); c, L, ks, kc = np.ascontiguousarray(c[o]), L[o].copy(), ks[o].copy(), kc[o].copy()
            _solver().sim(i(len(x)), p(x, d), p(w, d), p(np.ascontiguousarray(r0), d), p(np.ascontiguousarray(lay), i), i(len(c)), p(c, i), p(L, d), p(ks, d), p(kc, d), i(len(t)), p(np.ascontiguousarray(t), i), p(pr, d), i(len(S)), p(np.ascontiguousarray(S), d), i(int(secs / dt)), i(iters), d(dt), d(g), d(damp), d(thick), d(dist), d(mu), d(blow), d(0)); log("cloth", name, len(x), "points", round(time.time() - a, 1), "s"); f is not None and np.save(f, x)
        s.V = [x[n:n + R * C].reshape(R, C, 3) for n, R, C in s.shape]; return s.V
def lie(V, to=(.3, .5, .8), k=.14):                                    # the slope of every fold against the room's window side: a little lighter towards it, a little darker away. Only a hint, the light itself is baked
    n = gnormal(gsmooth(V, 2)); t = np.array(to, float); t /= np.linalg.norm(t); d = n @ t; d = d - blur(d, 14); return 1 + k * np.tanh(d * 1.6)
def pouch(k, P0, rest, seams=None, gather=.10, reach=.016, press=3., gap=.006, **kw):
    """two sheets sewn together round the rim and along the grid lines in seams=(rows, cols); air (or down) between them. k: a Cloth. P0: the middle, (rows, cols, 3), outside looking along du x dv. Returns the two numbers of the sheets"""
    R, C = P0.shape[:2]; rows, cols = seams or ((), ()); S = np.zeros((R, C), bool); S[[0, R - 1]] = True; S[:, [0, C - 1]] = True; S[list(rows)] = True; S[:, list(cols)] = True
    dv = np.min(np.abs(np.arange(R)[:, None] - np.array([0, *rows, R - 1])[None]), 1) * rest[1] / (R - 1); du = np.min(np.abs(np.arange(C)[:, None] - np.array([0, *cols, C - 1])[None]), 1) * rest[0] / (C - 1); g = 1 - gather * np.maximum(np.exp(-(dv / reach) ** 2)[:, None], np.exp(-(du / reach) ** 2)[None]); n = gnormal(P0); q = np.where(S, 0, gap)[..., None]
    a = k.add(P0 + n * q, rest, scale=g, layer=0, press=press, **kw); b = k.add(P0 - n * q, rest, scale=g, layer=0, press=press, flip=True, **kw); k.link(k.ids(a)[S], k.ids(b)[S], 0., 1., 0.); return a, b, S
def filled(name, Vt, Vb, m_, lo, px, size, dye, fine=None, share=.62, thread=None, deep=.8, warm=(.2, .9, .7), smooth=1, others=(), rays=36, reach=.12, to=(.3, .5, .8), lean=.14, weave_=None):
    """a pouch as a light mesh of two halves closed at the rim, with one picture for both (the outside takes `share` of its width). m_(colour, normal) makes the material. dye: colour or (h, w, 3) picture over the outside. fine: height map (h, w) in metres for both"""
    E = (Vt + Vb) / 2; r = np.zeros(Vt.shape[:2], bool); r[[0, -1]] = True; r[:, [0, -1]] = True; Vt, Vb = np.where(r[..., None], E, Vt), np.where(r[..., None], E, Vb); Vt, Vb = gsmooth(Vt, smooth), gsmooth(Vb, smooth); E = (Vt + Vb) / 2; Vt, Vb = np.where(r[..., None], E, Vt), np.where(r[..., None], E, Vb)
    for _ in range(3): n = gnormal(gsmooth(Vt + Vb, 2)); d = np.clip(.004 - ((Vt - Vb) * n).sum(-1), 0, .02) * ~r; d = blur(d, .8) * ~r; Vt, Vb = Vt + n * d[..., None] * .55, Vb - n * d[..., None] * .55   # the two sheets never lie inside one another
    h, w = px; w1 = int(w * share); cols, nrm, gr = [], [], []
    for V, W_, fl in ((Vt, w1, 0), (Vb, w - w1, 1)):
        o = Vb if not fl else Vt; V, o = (V[:, ::-1], o[:, ::-1]) if fl else (V, o); G = resample(V, lo[0], lo[1], 0); f = None if fine is None else (np.asarray(sample_n(fine[:, ::-1] if fl else fine, *np.meshgrid((np.arange(W_) + .5) / W_, (np.arange(h) + .5) / h)))); op = seen(V, (gsmooth(o, 0) - gnormal(V) * .001, *others), reach, rays); op = np.pad(op[3:-3, 3:-3], 3, 'edge') * up(lie(V, to, lean), *V.shape[:2]); u, v = np.meshgrid((np.arange(W_) + .5) / W_, (np.arange(h) + .5) / h)
        c = dye if not callable(dye) else dye(1 - u if fl else u, v); t = np.ones((h, W_)) if thread is None else thread(h, W_, size); cols.append(dyed(c, up(op, h, W_), t * (1 if f is None else 1 - .25 * cavity(f, size, (.004, .012), (.0006, .0018))), deep, warm)); nrm.append(folds_down(V, G, (h, W_), f if weave_ is None else (0 if f is None else f) + weave(h, W_, size, *weave_), size)); gr.append(G)
    m = m_(np.concatenate(cols, 1), np.concatenate(nrm, 1)); s = w1 / w; e = 1.5 / w; T, U_ = [sheet(name + q, B(G), m, bx, under=False, crisp=True) for q, G, bx in (("_a", gr[0], (0, 0, s - e, 1)), ("_b", gr[1], (s + e, 0, 1, 1)))]; bpy.ops.object.select_all(action="DESELECT"); T.select_set(True); U_.select_set(True); bpy.context.view_layer.objects.active = T; bpy.ops.object.join(); T.name = name; bm = bmesh.new(); bm.from_mesh(T.data); bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if v.is_boundary], dist=2e-5); log(name, "open edges", sum(e_.is_boundary for e_ in bm.edges), "faces", len(bm.faces)); bm.to_mesh(T.data); bm.free(); T.data.shade_smooth(); return T
def rim_of(V, step=1): R, C = V.shape[:2]; q = np.concatenate([V[0, :-1], V[:-1, -1], V[-1, :0:-1], V[:0:-1, 0]]); return q[::step]
class Atlas:
    """several pieces of cloth in one picture and one material: p = Atlas("name", rough); filled(..., p, ...) ...; p.done(). All pictures get the same width; mark(name) keeps where each one lies: (v0, v1)"""
    def __init__(s, name, rough, width=1024, **k): s.n, s.r, s.w, s.k, s.q = name, rough, width, k, []
    def __call__(s, c, n): m = mat(f"{s.n}_{len(s.q)}", s.k.get("color", (.8, .8, .8)), s.r); s.q.append((c, n, m)); return m
    def done(s, objs=()):
        f = lambda a, h: a if a.shape[1] == s.w else sample_n(a, *np.meshgrid((np.arange(s.w) + .5) / s.w, (np.arange(h) + .5) / h)); q = [(f(c, max(2, round(c.shape[0] * s.w / c.shape[1]))), f(n, max(2, round(n.shape[0] * s.w / n.shape[1]))), m) for c, n, m in s.q]; z = 12; q = [(*(np.pad(b, ((z, z), (0, 0), (0, 0)), 'edge') for b in (c, n)), m) for c, n, m in q]; H = sum(c.shape[0] for c, _, _ in q); y = 0; s.at = []; M = mat(s.n, s.k.get("color", (.8, .8, .8)), s.r, image=image(s.n + "_c", np.concatenate([a[0] for a in q])), normal=image(s.n + "_n", np.concatenate([a[1] for a in q]), True), two=s.k.get("two", False))
        for c, _, m in q:
            v0, v1 = (y + z + .5) / H, (y + c.shape[0] - z - .5) / H; y += c.shape[0]; s.at.append((v0, v1))
            for o in list(bpy.data.objects):
                if o.type == "MESH" and m.name in [i.name for i in o.data.materials if i]: uv = o.data.uv_layers.active.data; a = np.empty(len(uv) * 2, np.float32); uv.foreach_get("uv", a); a[1::2] = v0 + (v1 - v0) * a[1::2]; uv.foreach_set("uv", a); o.data.materials.clear(); o.data.materials.append(M)
        return M
