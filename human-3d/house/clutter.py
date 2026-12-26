"""The half-readable things that pile up in a lived-in house: tangled cables, crumpled bags and paper, stacks that lean, garments and cloths thrown down, flakes and scuffs.
Every piece is one small mesh with colours in its points, so a whole heap adds no material. Points are house metres (x east, y up, z south)."""
from kit import *
pi = math.pi
def vts(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3).astype(float)
def setv(o, v): o.data.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); o.data.update(); return o
def n3(p, f, seed=0, k=10): r = np.random.default_rng(seed); d = r.normal(0, 1, (k, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; return np.sin(np.asarray(p) @ d.T * f * r.uniform(.6, 1.6, k) + r.uniform(0, 6.28, k)).sum(1) / k ** .5
def shade(o, c, m):
    """c: colour per point (n, 3), linear"""
    tint(o, (1, 1, 1), m); li = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", li); c = np.clip(c, 0, 1)[li]; o.data.color_attributes["Col"].data.foreach_set("color", np.c_[c, np.ones(len(c))].astype(np.float32).ravel()); return o
def spun(o, x, y, z, ry=0, rx=0, rz=0): o.matrix_world = Matrix.Translation(P(x, y, z)) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(-rz), 4, "Y"); return o

def tangle(name, x, y, z, R, turns, r, col, m, seed=0, ends=(), flat=.9, n=4, step=7):
    """one cable dropped in a heap: loops of uneven size that slide off centre and lie over each other; ends: house points it runs on to"""
    g = np.random.default_rng(seed); pts, c = [], np.zeros(2); N = int(turns * step); a0 = g.uniform(0, 6.28)
    for i in range(N): t = i / step; a = a0 + t * 2 * pi * (1 + .06 * math.sin(t * 2.3)); q = R * (.62 + .30 * math.sin(t * 2.1 + seed) + g.normal(0, .05)); c = c * .9 + g.normal(0, R * .07, 2); pts.append((x + c[0] + q * math.cos(a), y + r * (1 + 1.6 * flat * t * (.5 + .5 * math.sin(a * 1.5 + seed))), z + c[1] + q * .72 * math.sin(a)))
    return tint(tube(name, pts + list(ends), r, None, n, res=2), col, m)
def run(name, pts, r, col, m, seed=0, wander=.012, sub=3, n=4, lie=None):
    """a cable between points that never runs quite straight; lie: height it may not sink under"""
    g = np.random.default_rng(seed); P_ = [np.array(p, float) for p in pts]; out = []
    for a, b in zip(P_[:-1], P_[1:]):
        for k in range(sub): t = k / sub; q = a + (b - a) * t + (g.normal(0, wander, 3) * (1, .25, 1) if k else 0); lie is not None and q.__setitem__(1, max(q[1], lie)); out.append(tuple(q))
    return tint(tube(name, out + [tuple(P_[-1])], r, None, n, res=2), col, m)
def crumple(name, r, at, col, m, seed=0, sub=3, squash=(1, .8, 1), planes=26, sink=.30, ry=0, tone=.18, inside=None):
    """paper or thin plastic pressed together: flat facets, sharp ridges, hollows; its foot is flat"""
    o = ball(name, 1, (0, 0, 0), None, sub); v = vts(o); d = v / np.linalg.norm(v, axis=1)[:, None]; g = np.random.default_rng(seed); n = g.normal(0, 1, (planes, 3)); n /= np.linalg.norm(n, axis=1)[:, None]; q = d @ n.T; h = g.uniform(.66, .96, planes); R = np.min(np.where(q > .05, h / np.maximum(q, .05), 9), 1); R = np.minimum(R, 1.25); near = np.sort(q, 1); crease = near[:, -1] - near[:, -2]; hollow = np.clip(n3(d, 3.2, seed + 1), 0, 2); R *= 1 - sink * .5 * hollow - .10 * np.exp(-crease / .03) + .05 * n3(d, 11, seed + 2)
    p = d * R[:, None] * r * np.array([squash[0], squash[2], squash[1]]); lo = -.62 * r * squash[1]; p[:, 2] = np.maximum(p[:, 2], lo) - lo; setv(o, p); c = np.array(col) * (1 + tone * (.6 * n3(d, 5, seed + 3) - 1.3 * hollow * sink - .5 * np.exp(-crease / .05)))[:, None]
    shade(o, c, m); sharp(o, 32); return spun(o, *at, ry)
def sack(name, w, h, d, at, col, m, seed=0, ry=0, neck=.45, print_=None, nu=40, nv=22, rx=0, rz=0):
    """a thin bag that stands or slumps on what is in it: bulging low down, gathered and crumpled towards an open, ragged mouth"""
    g = np.random.default_rng(seed); u, t = np.meshgrid(np.arange(nu) / nu * 2 * pi, np.linspace(0, 1, nv + 1)); u, t = u.ravel(), t.ravel(); sq = lambda a, k: np.sign(a) * np.abs(a) ** k
    prof = np.where(t < .55, 1 - .10 * (1 - t / .55) ** 2 + .06 * np.sin(t / .55 * pi), 1 - (1 - neck) * ((t - .55) / .45) ** 1.3); x, z = w / 2 * sq(np.cos(u), .75) * prof, d / 2 * sq(np.sin(u), .75) * prof; e = np.stack([np.cos(u), np.sin(u), t * 2.2], 1); fold = 1 - 2 * np.abs(n3(e, 4.5, seed)); fine = 1 - 2 * np.abs(n3(e, 11, seed + 1)); ga = np.cos(u * 9 + 2 * n3(e, 2, seed + 2)); k = 1 + fold * .055 + fine * .022 + ga * .11 * np.clip((t - .5) * 2, 0, 1)
    y = h * t * (1 + .05 * n3(e, 2.5, seed + 4)) + h * .09 * np.clip(t - .8, 0, 1) * 5 * n3(e, 3.5, seed + 3); lean = .10 * h * t[None] ** 2 * g.normal(0, 1, (2, 1)); X = np.stack([x * k + lean[0], -(z * k + lean[1]), np.maximum(y, 0)], 1); F_ = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv) for i in range(nu)] + [tuple(range(nu))[::-1]]
    me = bpy.data.meshes.new(name); me.from_pydata(X.tolist(), [], F_); me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); c = np.array(col) * (1 + .12 * fold + .08 * fine - .25 * np.clip(t - .7, 0, 1) * (1 - ga) / 2)[:, None]
    if print_ is not None: pc, ta, tb, ua, ub = print_; k_ = ((t > ta) & (t < tb) & (u > ua) & (u < ub))[:, None]; c = np.where(k_, np.array(pc) * (1 + .12 * fold + .08 * fine)[:, None], c)
    shade(o, c, m); return spun(o, *at, ry, rx, rz)
def sheaf(name, at, size, n, m, seed=0, ry=0, cols=((.78, .77, .74),), gap=.0011, turn=7, slip=.012, curl=.010, nx=6, nz=5, lines=0):
    """n sheets fallen on each other: each turned and shifted a little, corners lifting, the top ones most"""
    g = np.random.default_rng(seed); out = []; y = 0.; tr = 0.
    for i in range(n):
        w, d = size[0] * g.uniform(.86, 1.0), size[1] * g.uniform(.86, 1.0); cx, cz = g.choice((-1, 1), 2); k = curl * g.uniform(.2, 1.3) * (.3 + .7 * i / max(1, n - 1)); b = g.normal(0, .0012)
        o = grid(name, w, d, nx, nz, None, (0, 0, 0), 0, lambda a, c: (0, k * max(0, (a * cx / w + c * cz / d)) ** 2.2 * 1.4 + b * math.sin(a / w * 5 + i), 0), .0003); tr += g.normal(0, turn * .4); c = np.array(cols[g.integers(len(cols))]) * g.uniform(.92, 1.03); tint(o, tuple(c), m); L = [o]
        if lines and i >= n - 2: L += [tint(grid(name, w * g.uniform(.35, .72), .0016, 5, 1, None, (-w * .06, .0006, -d * .32 + q * d * .075), 0), tuple(c * .45), m) for q in range(lines)]
        M = Matrix.Translation(P(at[0] + g.normal(0, slip), at[1] + y, at[2] + g.normal(0, slip))) @ Matrix.Rotation(math.radians(ry + tr + g.normal(0, turn)), 4, "Z")
        for q in L: q.matrix_world = M @ q.matrix_world
        out += L; y += gap
    return out
def cloth_heap(name, w, d, h, at, col, m, seed=0, ry=0, nx=44, nz=36, stripe=None, over=None):
    """a garment or tea towel dropped on something: long folds that run together where it was held, hem lying uneven. over: fn(x, z) -> height of what is underneath (local)"""
    g = np.random.default_rng(seed); a0 = g.uniform(0, 3.14); f1, f2 = g.uniform(16, 24), g.uniform(30, 46); H = {}
    x, z = np.meshgrid(np.linspace(-1, 1, nx + 1), np.linspace(-1, 1, nz + 1)); x, z = x.ravel(), z.ravel(); p = np.stack([x, z, 0 * x], 1); e = np.clip(1.15 - np.maximum(np.abs(x) ** 3, np.abs(z) ** 3), 0, 1); s = x * math.cos(a0) + z * math.sin(a0) + .18 * n3(p, 2.4, seed); q = -x * math.sin(a0) + z * math.cos(a0); fan = 1 / (.55 + .45 * np.abs(q + .9)); r1 = np.abs(np.sin(s * f1 / 6 * fan + .8 * n3(p, 1.8, seed + 1))) ; r2 = np.abs(np.sin(s * f2 / 6 * fan + n3(p, 3, seed + 2)))
    y = h * (.15 + .85 * e) * (.30 + .45 * (1 - r1) ** 1.5 + .22 * (1 - r2) ** 1.5 + .10 * n3(p, 3.5, seed + 3)); y *= np.where(e < .4, e / .4, 1); X = x * w / 2 * (.80 + .10 * n3(p, 2.6, seed + 4)) ; Z = z * d / 2 * (.80 + .10 * n3(p, 2.4, seed + 5)); y = np.maximum(y, .0016)
    if over is not None: y = y + np.array([over(a, b) for a, b in zip(X, Z)])
    V = np.stack([X, -Z, y], 1); F_ = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)[::-1] for j in range(nz) for i in range(nx)]; me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F_); me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); c = np.array(col) * (1.08 - .42 * r1 ** 2 * e - .14 * r2 ** 2 * e)[:, None]
    if stripe is not None: sc, per, wd = stripe; c = np.where((((x * w / 2) % per) < wd)[:, None] | (((z * d / 2) % per) < wd)[:, None], np.array(sc) * (1.08 - .42 * r1 ** 2 * e)[:, None], c)
    shade(o, c, m); mod(o, "SOLIDIFY", thickness=.0012, offset=-1); return spun(o, *at, ry)
def flakes(name, c, spread, n, size, cols, m, seed=0, y=0., lift=.35):
    """swept-together crumbs: thin broken chips, splinters and a few grains, denser to the middle; never round"""
    g = np.random.default_rng(seed); V, F_, C_ = [], [], []
    for _ in range(n):
        a = g.uniform(0, 6.28); q = spread * abs(g.normal(0, .55)) ; cx, cz = c[0] + q * math.cos(a), c[2] + q * .7 * math.sin(a); s = size * g.lognormal(-.35, .5); k = g.integers(4, 7); an = np.sort(g.uniform(0, 6.28, k)); lx, lz = s * g.uniform(.5, 1.3), s * g.uniform(.25, .8); b = g.uniform(0, 6.28); t = s * g.uniform(.05, .28); tl = g.normal(0, lift, 2); i0 = len(V)
        for top in (0, 1):
            for w_ in an: ex, ez = lx * math.cos(w_), lz * math.sin(w_); X, Z = ex * math.cos(b) - ez * math.sin(b), ex * math.sin(b) + ez * math.cos(b); V.append((cx + X, -(cz + Z), c[1] + y + max(0, (X * tl[0] + Z * tl[1])) + top * t + .0002))
        F_ += [tuple(i0 + k + i for i in range(k))[::-1]] + [(i0 + i, i0 + (i + 1) % k, i0 + k + (i + 1) % k, i0 + k + i)[::-1] for i in range(k)]; C_ += [np.array(cols[g.integers(len(cols))]) * g.uniform(.6, 1.1)] * (2 * k)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F_); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return shade(o, np.array(C_), m)
def patch(name, q, col, m, seed=0, n=9, fill=.5, thick=.0004):
    """worn paint: an uneven chip lying on a surface. q: corner points (house) a, b along, c up; what is left is a ragged strip between a-b, c high"""
    g = np.random.default_rng(seed); a, b, c = (np.array(k, float) for k in q); h = np.clip(np.convolve(g.uniform(0, 1, n + 3), (.25, .5, .25), "same")[1:n + 2] * 1.6 - (1 - fill), .02, 1); V = []
    for i in range(n + 1): p = a + (b - a) * i / n; V += [P(*p), P(*(p + c * h[i]))]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return tint(o, col, m)
def skirt(a, b, y, out, m, seed=0, high=.07, base=(.60, .59, .56), per=1.):
    """what years of a vacuum cleaner, shoes and chair legs leave on a painted skirting board from a to b (x, z of its face): bare wood along the lower edge, short scuffs, dust on its top"""
    g = np.random.default_rng(seed); a, b, n = np.array(a, float), np.array(b, float), np.array(out, float); L = float(np.linalg.norm(b - a)); d = (b - a) / L; O = []; at = lambda s, h, e=.0007: (a[0] + d[0] * s + n[0] * e, y + h, a[1] + d[1] * s + n[1] * e)
    for _ in range(int(L * 2.2 * per)): s = g.uniform(0, L - .06); w = min(g.lognormal(-3.3, .7), L - s); O.append(patch("chip", (at(s, .0), at(s + w, .0), (0, g.uniform(.004, .013), 0)), tuple(np.array(((.62, .59, .55), (.66, .64, .60), (.58, .56, .52))[g.integers(3)])), m, int(g.integers(1e6)), 7, .55))
    for _ in range(int(L * 3 * per)):                                 # rubber and paint from passing things: thin, slanting, a little lighter than black
        s, h, w, t = g.uniform(0, L), g.uniform(.012, high - .012), g.uniform(.012, .075), g.uniform(-.10, .10); q = g.uniform(.0008, .0022); h2 = min(high - .003, max(.003, h + w * t)); s2 = min(L, s + w); o = tint(tube("scuff", [at(s, h, .0002), at((s + s2) / 2, (h + h2) / 2 + g.normal(0, .001), .0003), at(s2, h2, .0002)], q * .5, None, 4, res=2), tuple(np.array(base) * g.uniform(.95, 1.25)), m); O.append(o)
    V = []; k = max(4, int(L / .05)); w = .011
    for i in range(k + 1): s = L * i / k; f = w * g.uniform(.25, .95); V += [P(*at(s, high + .0006, -w + .0008)), P(*at(s, high + .0006, -w + f))]
    me = bpy.data.meshes.new("dust"); me.from_pydata([tuple(v) for v in V], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(k)]); o = bpy.data.objects.new("dust", me); bpy.context.collection.objects.link(o); me.update(); me.polygons[0].normal.z < 0 and me.flip_normals(); O.append(tint(o, tuple(np.array(base) * 1.05), m)); return O
def sill(a, b, y, depth, inward, m, seed=0, flies=2):
    """a window sill nobody wiped: grit and paint flakes blown into the corner of the frame, a dead fly or two. a, b: ends (x, z) of the line at the glass; inward: towards the room"""
    g = np.random.default_rng(seed); a, b, n = (np.array(k, float) for k in (a, b, inward)); O = []
    for _ in range(int(np.linalg.norm(b - a) * 5)): c = a + (b - a) * g.uniform(.02, .98) + n * depth * abs(g.normal(0, .25)); O.append(flakes("grit", (c[0], y, c[1]), .018, int(g.integers(5, 14)), .0028, ((.60, .56, .50), (.64, .61, .56), (.72, .70, .67), (.55, .52, .47)), m, int(g.integers(1e6)), lift=.1))
    for _ in range(flies):
        c = a + (b - a) * g.uniform(.1, .9) + n * depth * g.uniform(.2, .6); r = g.uniform(0, 360); O += [tint(ball("fly", .0021, (c[0], y + .0018, c[1]), None, 1, (1.9, .8, 1), r), (.42, .40, .38), m)]; q = math.radians(r); O += [tint(ball("wing", .0022, (c[0] + .0024 * math.cos(q + s), y + .0022, c[1] - .0024 * math.sin(q + s)), None, 1, (1.5, .10, .7), r + s * 57), (.62, .61, .59), m) for s in (-.6, .6)] + [tint(tube("leg", [(c[0] + .001 * math.cos(k), y + .002, c[1] + .001 * math.sin(k)), (c[0] + .0035 * math.cos(k), y + .0042, c[1] + .0035 * math.sin(k)), (c[0] + .005 * math.cos(k), y + .003, c[1] + .005 * math.sin(k))], .00022, None, 3, res=1), (.46, .44, .42), m) for k in np.arange(4) * 1.6 + r]
    return O
def edge_wear(x, z, along, out, y0, y1, m, seed=0, n=9, white=True):
    """chips on the corner of a door frame: small spots where the older coat of paint shows, most of them where hips, bags and hoover pass. Pale: seen from across the room a dark chip is a black dashed line"""
    g = np.random.default_rng(seed); al, ou = np.array(along, float), np.array(out, float); O = []
    for _ in range(n): h = min(y1, max(y0, y0 + (y1 - y0) * g.beta(1.2, 2.2))); L = g.uniform(.006, .045); e = .0006; a = (x + ou[0] * e, h, z + ou[1] * e); O.append(patch("chip", (a, (a[0], h + L, a[2]), (al[0] * g.uniform(.002, .007), 0, al[1] * g.uniform(.002, .007))), ((.70, .68, .65), (.74, .73, .70), (.66, .64, .61))[g.integers(3)], m, int(g.integers(1e6)), 6, .5))
    return O
