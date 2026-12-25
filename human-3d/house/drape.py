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
def sheet(name, V, m, box=(0, 0, 1, 1), thick=.02, lip=2, back=.05, col=None, under=True):
    """a mesh from grid points V (rows along v, cols along u; Blender axes, face up along gnormal): the hem is round and turns under by `back`, so no open edge shows. box: where its UVs lie in the picture"""
    R, C = V.shape[:2]; N = gnormal(V); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); G = [[bm.verts.new(V[j, i]) for i in range(C)] for j in range(R)]; T = {}
    U = lambda i, j: (box[0] + (box[2] - box[0]) * min(max(i / (C - 1), .002), .998), box[1] + (box[3] - box[1]) * min(max(j / (R - 1), .002), .998))
    def face(q, c):
        try: f = bm.faces.new(q)
        except ValueError: return
        for l, k in zip(f.loops, c): l[uv].uv = k
    for j in range(R - 1):
        for i in range(C - 1): face((G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]), (U(i, j), U(i + 1, j), U(i + 1, j + 1), U(i, j + 1)))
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
