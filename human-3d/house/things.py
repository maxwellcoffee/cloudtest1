"""Things that used to be a ball on a stick, a cone or a stack of loose bars: an oil radiator pressed from sheet, cables that lie on the floor and arrive somewhere, a plush hen, twisted rope,
an old porcelain figure, two beaded folk headdresses, a studio monitor. Each piece is one skin with its colours in its points, so nothing here adds a material. Points are house metres (x east, y up, z south)."""
from kit import *
from clutter import shade, setv, vts, n3
pi, G_ = math.pi, lambda x, s: np.exp(-(np.asarray(x) / s) ** 2)
def sm(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def skin(name, X, F_, col, m, smooth=True, deg=None):
    """X: points in house axes (n, 3); col: one colour or one per point (linear)"""
    X = np.asarray(X, float); me = bpy.data.meshes.new(name); me.from_pydata(np.c_[X[:, 0], -X[:, 2], X[:, 1]].tolist(), [], [tuple(int(i) for i in f) for f in F_]); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); smooth and me.shade_smooth(); shade(o, np.broadcast_to(np.asarray(col, float), (len(X), 3)), m); deg and sharp(o, deg); return o
def rows(nv, nu, wrap=True, caps=False):
    f = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu if wrap else nu - 1)]
    return f + ([tuple(range(nu))[::-1], tuple(range((nv - 1) * nu, nv * nu))] if caps else [])
def curve(pts, step):      # evenly spaced points on a smooth line through pts
    p = np.asarray(pts, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []; t = np.linspace(0, 1, 12, endpoint=False)[:, None]
    for i in range(1, len(q) - 2): a, b, c, d = q[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [p[-1:]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]; k = max(2, int(s[-1] / step)); u = np.linspace(0, s[-1], k + 1); return np.stack([np.interp(u, s, out[:, i]) for i in range(3)], 1), u
def swept(name, p, s, r, n, col, m, strands=0, lay=0., deep=.2, dark=.5, seed=0, soft=0.):
    """a round section carried along p. strands and lay twist it into rope: the grooves are cut in and darker"""
    K = len(p); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; u = np.array([0, 1., 0]) if abs(T[0][1]) < .9 else np.array([1., 0, 0]); X, C = [], []; a = 2 * pi * np.arange(n) / n; col = np.asarray(col, float); rs = r * np.ones(K) if np.isscalar(r) else np.asarray(r); g = np.random.default_rng(seed); ph = g.uniform(0, 6, 3)
    for i in range(K):
        u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u) + 1e-12; w = np.cross(T[i], u); h = np.abs(np.cos((strands * a - lay * s[i]) / 2)) if strands else np.ones(n); q = rs[i] * (1 - deep * (1 - h) ** 1.4 * 1.6 + soft * math.sin(s[i] * 37 + ph[0]) * math.sin(s[i] * 91 + ph[1]))
        X.append(p[i] + (q * np.cos(a))[:, None] * u + (q * np.sin(a))[:, None] * w); C.append(np.outer(1 - dark * (1 - h) ** 1.2, col) * (1 + .10 * math.sin(s[i] * 23 + ph[2])))
    return skin(name, np.vstack(X), rows(K, n, True, True), np.vstack(C), m)

# ---------------------------------------------------------------- the oil radiator
def radiator(x0, x1, z, y0, y1, d, m, m2, n=7, col=(.0090, .0090, .0100)):
    """one pressed skin from x0 to x1: flat-faced columns that grow together at the head and the foot, narrow dark slots between them. Built round z, d deep"""
    pw = (x1 - x0) / n; h = y1 - y0; r = .024; L = []; at = np.array([0, .10, .16, .24, .37, .5, .63, .76, .84, .90]); xs = np.r_[(np.arange(n)[:, None] + at).ravel(), n]; cut = np.r_[np.tile([1, 1, .45, .04, 0, 0, 0, .04, .45, 1], n), 1.]
    ring = [(d / 2, t) for t in np.r_[r, .045, .070, .085, .11, .20, .5 * h, h - .20, h - .115, h - .090, h - .075, h - .05, h - r]]; ring += [(d / 2 - r + r * math.cos(q), h - r + r * math.sin(q)) for q in (.5, 1.05, pi / 2)]; ring += [(0, h)]; ring += [(-a, b) for a, b in ring[-2::-1]]; ring = np.array(ring + [(-d / 2 + r, 0.), (d / 2 - r, 0.)]); N = len(ring); X, C = [], []; g = np.random.default_rng(3)
    slot = np.where(np.abs(ring[:, 0]) > d / 2 - .001, sm(.050, .085, ring[:, 1]) * (1 - sm(h - .115, h - .075, ring[:, 1])), 0); top = (ring[:, 1] > h - r * .9) * 1.
    for i, (u, c) in enumerate(zip(xs, cut)):
        k = min(n - 1, int(u)); wob = g.normal(0, .0006) if i % 10 == 0 else 0; zz = ring[:, 0] - np.sign(ring[:, 0]) * (slot * c * .030 + (1 - slot) * c * .0016); emb = np.exp(-(((u - k) - .5) / .13) ** 2) * slot * .0022 * (np.abs(ring[:, 0]) > .02); yy = ring[:, 1] - top * c * .0022
        end = .014 * (1 - math.sqrt(max(0, 1 - max(0, 1 - min(i, len(xs) - 1 - i) / 3) ** 2))); X.append(np.c_[np.full(N, x0 + u * pw + wob), y0 + np.clip(yy - np.sign(yy - h / 2) * end, 0, h), z + zz - np.sign(zz) * end + np.sign(zz) * emb]); C.append(np.array(col)[None] * (1 - .80 * slot * c + .25 * (emb > .001))[:, None] * (1.12 if k % 3 == 1 else 1))
    L.append(skin("rad", np.vstack(X), rows(len(xs), N, True, True), np.vstack(C), m, deg=50)); return L
def cord(name, pts, r, col, m, floor=None, n=6, step=.02, seed=0, wander=0.):
    """a cable that never sinks into what it lies on"""
    p, s = curve(pts, step); g = np.random.default_rng(seed); w = np.stack([np.interp(s, np.linspace(0, s[-1], 9), g.normal(0, wander, 9) * np.r_[0, np.ones(7), 0]) for _ in (0, 1)], 1); p[:, 0] += w[:, 0]; p[:, 2] += w[:, 1]
    if floor is not None: p[:, 1] = np.maximum(p[:, 1], floor + r)
    return swept(name, p, s, r, n, col, m)

# ---------------------------------------------------------------- the plush hen
def hen(at, h, m, ry=0, col=(.80, .74, .60), red=(.36, .010, .030), mr=None):
    """a stuffed white hen that has sat on a shelf for years: slumped to one side, felt feathers in ragged rows, a slim neck, a tall floppy comb and a red face"""; mr = mr or m
    nu, nv = 40, 34; v = np.linspace(0, 1, nv); th = 2 * pi * np.arange(nu) / nu; T, V = np.meshgrid(th, v); prof = np.interp(V, [0, .02, .08, .20, .36, .52, .66, .77, .85, .92, .97, 1], [.02, .185, .222, .240, .234, .196, .142, .104, .092, .096, .070, .004]); front, rowk = np.cos(T), V * 15
    e = np.stack([np.cos(T), np.sin(T), V * 3], -1).reshape(-1, 3); lump = n3(e, 2.4, 5).reshape(T.shape); fine = n3(e, 9, 6).reshape(T.shape); tuft = np.abs(np.sin(T * 8.5 + (np.floor(rowk) % 2) * pi / 2 + .5 * lump)); saw = (1 - rowk % 1) * (V > .06) * (V < .90); rad = prof * (1 + .055 * lump + .020 * fine) + .0065 * saw * (.35 + .65 * tuft)
    rad += .058 * G_(np.angle(np.exp(1j * (T - pi))), .55) * G_(V - .40, .12) + .040 * G_(np.angle(np.exp(1j * T)), .7) * G_(V - .38, .13) + .022 * G_(np.abs(np.angle(np.exp(1j * T))) - 1.5, .38) * G_(V - .36, .15); wing = G_(np.abs(np.angle(np.exp(1j * T))) - 1.65, .30) * G_(V - .27, .035); rad -= .016 * wing
    lean = np.array([.035, .055]) ; X = h * np.stack([rad * np.cos(T) * 1.02 + lean[0] * V ** 1.5 + .055 * sm(.60, .9, V), V * (1 - .015 * lump), rad * np.sin(T) * .86 + lean[1] * V ** 1.6], -1); c = (1 - .09 * (1 - saw) * (V > .06) * (V < .9) * (.4 + .6 * tuft) - .10 * np.clip(-lump, 0, 1) - .24 * np.exp(-V / .05) - .22 * wing)[..., None] * np.array(col); c *= np.array([1, .985, .95]) ** (1 + np.clip(lump, 0, 1))[..., None]
    L = [skin("hen", X.reshape(-1, 3), rows(nv, nu, True, True), c.reshape(-1, 3), m)]; top = X[-1].mean(0); q = lambda a, b, s=0.: tuple(top + np.array([a, b, s]) * h)
    n = 15; t = np.linspace(0, 1, n); hh = .036 + .092 * np.abs(np.sin(t * pi * 2.6 + .5)) * (1 - .25 * t) * sm(-.02, .12, t) * (1 - sm(.92, 1.03, t)); cx = .070 - .135 * t; bend = .020 * np.sin(t * 5) + .028 * t; P0 = np.stack([cx, -.052 + .050 * np.sin(np.clip(t * pi, 0, pi)), 0 * t], 1); rowsX = [top + h * (P0 + np.c_[0 * t, hh * k, bend * k ** 1.5 + sd * .011 * (1 - k) ** .7]) for sd, k in ((-1, 0), (-1, .55), (0, 1), (1, .55), (1, 0))]
    L.append(skin("comb", np.vstack(rowsX), rows(5, n, False), np.repeat(np.array([.7, .95, 1.15, .95, .7]), n)[:, None] * np.array(red), mr))
    for s in (-1, 1): L += [tint(ball("wat", .026 * h, q(.098, -.170, s * .018), None, 2, (.55, 1.9, .8)), red, mr), tint(ball("cheek", .034 * h, q(.040, -.098, s * .066), None, 2, (1.1, 1.25, .5)), red, mr), tint(ball("eye", .0095 * h, q(.048, -.088, s * .084), None, 1), (.012, .010, .010), m)]
    a = [q(.078, -.085, .024), q(.078, -.085, -.024), q(.078, -.126, .020), q(.078, -.126, -.020), q(.150, -.122, 0)]; L.append(skin("beak", a, [(0, 1, 4), (1, 3, 4), (3, 2, 4), (2, 0, 4), (0, 2, 3, 1)], (.50, .25, .05), m, False))
    M = Matrix.Translation(P(*at)) @ Matrix.Rotation(math.radians(ry), 4, "Z")
    for o in L: o.matrix_world = M @ o.matrix_world
    return L

# ---------------------------------------------------------------- rope
def rope(name, pts, r, col, m, seed=0, floor=None, fray=False, step=.011, n=7):
    p, s = curve(pts, step); g = np.random.default_rng(seed); k = np.linspace(0, s[-1], max(4, int(s[-1] / .07))); p += np.stack([np.interp(s, k, g.normal(0, .0032, len(k))) for _ in range(3)], 1)
    if floor is not None: p[:, 1] = np.maximum(p[:, 1], floor + r * .88)
    O = [swept(name, p, s, r, n, col, m, 3, 118, .30, .62, seed, .05)]
    if fray:                                       # the end opens into its yarns
        d = p[-1] - p[-3]; d /= np.linalg.norm(d); w = np.cross(d, (0, 1, 0)); w /= np.linalg.norm(w)
        for i in range(9): a = g.normal(0, .55); L = r * g.uniform(2.2, 4.6); e = p[-1] + (d * math.cos(a) + w * math.sin(a)) * L; mid = p[-1] + d * L * .45 + w * math.sin(a) * L * .2; pp, ss = curve([p[-1] - d * r * .4, mid + (0, .002, 0), (e[0], max(e[1] - .004, (floor if floor is not None else -9) + .0012), e[2])], .006); O.append(swept(name, pp, ss, np.linspace(r * .20, r * .07, len(pp)), 3, np.array(col) * g.uniform(.8, 1.25), m))
    return O
def rope_pail(px, py, pz, m, gl, r=.0098, R0=.112, R1=.142, H=.275, red=(.30, .0022, .034)):
    """a black bin with a clear liner turned over its rim, and one very long red rope dropped into it in hanks: some hang over the edge, one runs out over the floor towards the south"""
    g = np.random.default_rng(12); L = [tint(lathe("pail", [(.001, .002), (R0 - .005, .002), (R0, .01), (R1 - .010, H - .02), (R1, H - .012), (R1, H), (R1 - .010, H), (R1 - .018, H - .018), (R0 - .012, .10), (.001, .10)], (px, py, pz), gl, n=32), (.013, .013, .015), gl)]
    nu, nv = 72, 7; T, V = np.meshgrid(2 * pi * np.arange(nu) / nu, np.linspace(0, 1, nv)); e = np.stack([np.cos(T), np.sin(T), V * 1.6], -1).reshape(-1, 3); a = n3(e, 9, 3).reshape(T.shape); b = np.abs(n3(e, 17, 4)).reshape(T.shape); fall = .055 + .040 * n3(e * [1, 1, 0], 3, 8).reshape(T.shape); y = H + .004 + .010 * np.sin(np.clip(V * 5, 0, pi)) * (1 + a) - np.clip(V - .3, 0, 1) / .7 * np.clip(fall, .02, .12); rr = np.interp(V, [0, .3, .45, 1], [R1 - .016, R1 + .001, R1 + .006, R1 - .002]) + .0055 * a * sm(.2, .6, V) + .004 * (1 - b) * V
    c = np.clip(.028 + .34 * np.clip(1 - b * 3.4, 0, 1) ** 2 + .035 * a, .018, .5); L.append(skin("liner", np.stack([px + rr * np.cos(T), py + y, pz + rr * np.sin(T)], -1).reshape(-1, 3), rows(nv, nu), c.reshape(-1, 1) * np.array([.96, 1, 1.02]), gl, deg=28))
    tone = lambda: np.array(red) * g.uniform(.72, 1.22); Hm = lambda rad: H - .055 + .115 * (1 - min(1, rad / .115) ** 2)       # how high the heap stands
    for s in range(7):                              # loose bights, each lying its own way over the ones before
        a0, cx, cz = g.uniform(0, 6.28), g.normal(0, .030), g.normal(0, .026); A, B = g.uniform(.052, .092), g.uniform(.026, .062); k = int(g.integers(9, 13)); pts = []
        for i in range(k): t = a0 + i * g.uniform(.74, .92); x, z = cx + A * math.cos(t) * g.uniform(.8, 1.1), cz + B * math.sin(t * 1.02) * g.uniform(.8, 1.15); q = math.hypot(x, z); f = min(1, (R1 - .028) / max(q, 1e-3)); pts.append((px + x * f, py + Hm(q * f) + .011 * s * .7 + g.normal(0, .006), pz + z * f))
        L += rope("rope", pts, r, tone(), m, 30 + s)
    for s, (az, drop, wid) in enumerate(((68, .150, .030), (102, .215, .026), (133, .120, .034), (20, .085, .030), (166, .175, .022), (-38, .06, .03))):   # hanks over the rim: out, down, a bight, and back in again. az: 90 = south
        q = math.radians(az); d, w = np.array([math.cos(q), 0, math.sin(q)]), np.array([-math.sin(q), 0, math.cos(q)]); O_ = np.array([px, py, pz]); at = lambda rad, y, side: tuple(O_ + d * rad + w * side + (0, y, 0)); j = lambda: g.normal(0, .006); lo = H - drop
        L += rope("rope", [at(.02, H + .045, -wid * 1.6), at(.085, H + .052, -wid * 1.1), at(R1 + .010, H + .018 + j(), -wid), at(R1 + .016, H - drop * .45, -wid * .9 + j()), at(R1 + .008, lo + .02, -wid * .55), at(R1 + .008, lo, j()), at(R1 + .010, lo + .022, wid * .6), at(R1 + .017, H - drop * .4, wid + j()), at(R1 + .011, H + .017 + j(), wid * .85), at(.080, H + .050, wid * 1.2), at(.01, H + .040, wid * 2.0)], r, tone(), m, 50 + s)
    O_ = lambda x, y, z: (px + x, py + y, pz + z); f = r * .9                                                   # the long end, doubled, sliding down and wandering off
    L += rope("ropeend", [O_(.0, H + .06, .02), O_(.045, H + .055, .09), O_(.058, H + .020, .140), O_(.062, .17, .156), O_(.066, .05, .165), O_(.074, f, .200), O_(.052, f, .262), O_(-.012, f, .300), O_(-.050, f, .362), O_(-.018, f, .430), O_(.060, f, .446), O_(.098, f, .402), O_(.070, f + .010, .350), O_(.012, f + .019, .356), O_(-.028, f + .008, .418), O_(-.040, f, .505), O_(.010, f, .570)], r, np.array(red) * 1.05, m, 70, py, True)
    L += rope("ropeend", [O_(-.03, H + .05, .03), O_(.012, H + .056, .095), O_(.022, H + .020, .143), O_(.018, .16, .154), O_(.022, .045, .160), O_(.018, f, .196), O_(-.032, f, .232), O_(-.070, f, .290), O_(-.040, f + .012, .330), O_(.040, f + .014, .338), O_(.105, f, .322), O_(.150, f, .366), O_(.128, f, .430)], r, np.array(red) * .88, m, 71, py, True); return L

# ---------------------------------------------------------------- the porcelain lady
def lady(at, h, m, ry=0, por=(.60, .585, .545)):
    """white glazed porcelain, h tall: a high crown under a long veil, a face turned down, wide sleeves, a child on her arm, robes that fall in slanting folds on a bank of clouds. Local front is +z"""
    nu, nv = 48, 66; v = np.linspace(0, 1, nv); T, V = np.meshgrid(2 * pi * np.arange(nu) / nu - pi, v); D = lambda a: np.angle(np.exp(1j * (T - a)))      # angle from the front (0), + to her left
    R = np.interp(V, [0, .02, .06, .10, .15, .19, .24, .34, .46, .56, .63, .69, .725, .76, .80, .845, .88, .915, .95, .98, 1], [.120, .168, .176, .160, .172, .150, .128, .122, .134, .150, .142, .112, .076, .066, .070, .072, .066, .054, .038, .018, .002]); e = np.stack([np.sin(T), np.cos(T), V * 3], -1).reshape(-1, 3); c = np.ones(T.shape); fr = sm(-.15, .75, np.cos(T))
    cloud = np.abs(np.sin(T * 3.5 + 9 * V)) * np.abs(np.cos(V * 24 + 1.3 * np.sin(T * 2))); base = 1 - sm(.17, .21, V); R += .022 * cloud * base; c -= .30 * (1 - cloud) * base
    fold = np.sin(T * 9 + 16 * V + 1.6 * np.sin(V * 9)); f2 = np.sin(T * 5 - 24 * V); robe = sm(.19, .24, V) * (1 - sm(.62, .70, V)); R += robe * (.0075 * fold + .006 * f2 * fr); c -= robe * (.42 * np.clip(-fold, 0, 1) + .22 * np.clip(-f2, 0, 1) * fr)
    hem = G_(V - .27 - .03 * np.cos(T * 2), .012) * .008; R += hem; knee = G_(D(.35), .42) * G_(V - .36, .075) * .024 + G_(D(-.45), .40) * G_(V - .33, .07) * .016; R += knee
    for s in (-1, 1):                                # sleeves: from the shoulder down to the hands before her breast, a wide mouth hanging from each
        arm = np.clip(1 - np.abs(V - (.63 - .115 * sm(1.75, .35, s * D(0)) * 1.)) / .036, 0, 1) ** .7 * sm(-.02, .2, s * T) * (1 - sm(1.8, 2.3, s * T)); R += .030 * arm; hang = G_(D(s * .78), .23) * sm(.36, .42, V) * (1 - sm(.50, .57, V)); R += .040 * hang; c -= .30 * G_(D(s * .78), .10) * G_(V - .405, .022) + .22 * G_(D(s * 1.12), .07) * sm(.38, .44, V) * (1 - sm(.55, .6, V))
    R += .030 * G_(D(0), .17) * G_(V - .555, .022); child = G_(D(.62), .24) * G_(V - .60, .040) * .034 + G_(D(.60), .16) * G_(V - .672, .020) * .038; R += child; c -= .22 * G_(D(.36), .06) * G_(V - .62, .06)
    veil = sm(.62, .78, np.abs(D(0))) ; hd = sm(.70, .74, V) * (1 - sm(.875, .90, V)); R += hd * veil * .024; c -= hd * .50 * G_(np.abs(D(0)) - .66, .10); R += .012 * veil * sm(.52, .70, V) * (1 - sm(.70, .74, V)); R += G_(D(0), .13) * (.008 * G_(V - .797, .010) + .004 * G_(V - .768, .006)); R -= .005 * (G_(D(.24), .10) + G_(D(-.24), .10)) * G_(V - .812, .008); c -= .75 * (G_(D(.24), .13) + G_(D(-.24), .13)) * G_(V - .810, .0065)
    C = np.clip(c, .16, 1.08)[..., None] * np.array(por); fc = (G_(D(0), .40) * sm(.757, .772, V) * (1 - sm(.842, .850, V)))[..., None]; C = C * (1 - fc) + fc * C * np.array([1.0, .74, .62]); hr = (G_(D(0), .62) * G_(V - .858, .009))[..., None]; C *= 1 - .80 * hr; pk = (.5 * G_(V - .36, .11) * fr + .8 * G_(D(.62), .22) * G_(V - .61, .05))[..., None]; C *= 1 - pk * np.array([0, .30, .26]); C = C * (1 - (.9 * G_(D(0), .11) * G_(V - .777, .0050))[..., None] * np.array([.1, .75, .75])); gold = (G_(V - .893, .014) * (1 - .5 * sm(1.2, 2.2, np.abs(D(0)))) + sm(.965, .985, V) + .55 * hem / .008 * (.5 + .5 * np.sin(T * 14)) * .6)[..., None]; C = C * (1 - .75 * np.clip(gold, 0, 1)) + .75 * np.clip(gold, 0, 1) * np.array([.40, .20, .035])
    tintb = (base * (.70 + .3 * cloud))[..., None]; hue = (.5 + .5 * np.sin(T * 2 + V * 14))[..., None]; C *= 1 - tintb + tintb * (hue * np.array([.96, .52, .56]) + (1 - hue) * np.array([.42, .70, .95])); R += .012 * G_(np.abs(((T + pi) % (2 * pi / 7)) - pi / 7), .12) * G_(V - .900, .016)
    sway = .030 * np.sin(V * 4.2 - .5) + .014 * (1 - V); X = h * np.stack([R * np.sin(T) * (1 - .10 * (V > .7)) + sway, V, R * np.cos(T) * .86 + .030 * sm(.70, .85, V)], -1); o = skin("lady", X.reshape(-1, 3), rows(nv, nu, True, True), C.reshape(-1, 3), m); o.matrix_world = Matrix.Translation(P(*at)) @ Matrix.Rotation(math.radians(ry), 4, "Z"); return [o]

# ---------------------------------------------------------------- beaded folk headdresses
def tassel(at, L, col, m, seed=0, r=.0055):
    g = np.random.default_rng(seed); n = 10; th = 2 * pi * np.arange(n) / n; pr = ((r * .3, 0), (r * .75, -.004), (r * .85, -.009), (r * .5, -.012), (r * 1.0, -.020), (r * 1.15, -L * .6), (r * 1.25, -L)); X, C = [], []
    for k, (q, y) in enumerate(pr): j = 1 + (.22 * (np.arange(n) % 2) if k > 3 else 0); X.append(np.c_[at[0] + q * j * np.cos(th) + .003 * (y / L) ** 2, at[1] + y + (g.normal(0, .0022, n) if k == 6 else np.zeros(n)), at[2] + q * j * np.sin(th)]); C.append(np.outer((.75 if k in (3,) else 1) * (1 - .38 * (np.arange(n) % 2 == 0) * (k > 3)), col))
    return skin("tas", np.vstack(X), rows(len(pr), n, True, True), np.vstack(C), m)
def headdress(at, w, m, style=0, seed=1):
    """a small ceremonial cap for a doll or a child, w wide: an embroidered drum with a scalloped crown, silver balls trembling on wires, tassels at both sides. Front looks along +x"""
    g = np.random.default_rng(seed); X0, Y0, Z0 = at; main, dark, sil, gol = ((.30, .003, .016), (.10, .004, .012), (.62, .62, .60), (.34, .13, .018)) if style == 0 else ((.012, .105, .040), (.004, .030, .014), (.60, .62, .60), (.50, .32, .08)); gay = ((.60, .60, .56), (.52, .30, .05), (.05, .26, .38), (.55, .06, .20), (.04, .22, .10), (.62, .10, .02)); L = []
    r = w * (.27 if style == 0 else .46); H = w * (.34 if style == 0 else .30); nu, nv = 36, 9; T, V = np.meshgrid(2 * pi * np.arange(nu) / nu, np.linspace(0, 1, nv)); sc = np.abs(np.sin(T * 4)); rad = r * np.interp(V, [0, .10, .16, .62, .70, .80, .92, 1], [.97, 1.03, .98, 1.0, 1.06, .96, .55, .03]) * (1 + .03 * sc * (V > .6)); y = H * V * (1 + .16 * sc * G_(V - .70, .10)); st = (np.floor(T / (2 * pi / 18)).astype(int) + (V > .4)) % 6
    C = np.where(((V > .18) & (V < .60) & (np.sin(T * 9) > .2))[..., None], np.array(gay)[st] * .75, np.array(main)); C = np.where(((V < .10) | ((V > .64) & (V < .74)))[..., None], np.array(gol) * (.55 + .5 * (np.sin(T * 18) > 0))[..., None], C); L.append(skin("cap", np.stack([X0 + rad * np.cos(T), Y0 + y, Z0 + rad * np.sin(T)], -1).reshape(-1, 3), rows(nv, nu, True, True), C.reshape(-1, 3), m, deg=45))
    for k in range(11): a = -1.45 + 2.9 * k / 10; q = 1.02 * r; b = w * g.uniform(.020, .034); L.append(tint(ball("sew", b, (X0 + q * math.cos(a), Y0 + H * (.36 + .10 * (k % 2)) + g.normal(0, .0012), Z0 + q * math.sin(a)), None, 1, (.6, 1, 1)), np.array(gay[(k * 5 + style) % 6]) * g.uniform(.8, 1.2), m))
    N = 13 if style == 0 else 7
    for k in range(N):                               # wires with a silver ball, the middle ones highest; the red cap spreads two wings
        t = k / (N - 1) * 2 - 1; ex = (w * .49 * t if style == 0 else w * .34 * t); ey = H * (1.62 - .75 * abs(t) ** 1.6 + (.42 if k == N // 2 else 0)) + g.normal(0, .002) if style == 0 else H * (1.12 + .55 * (1 - t * t)) + g.normal(0, .002); a = (X0 + g.uniform(-.2, .5) * r, Y0 + H * (.70 if style == 0 else .85), Z0 + ex * .45); b = (X0 + r * g.uniform(-.1, .7), Y0 + ey, Z0 + ex); mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + .006, a[2] * .45 + b[2] * .55)
        pp, ss = curve([a, mid, b], .012); L.append(swept("wire", pp, ss, .0009, 3, np.array(gol) * .8, m)); L.append(tint(ball("bead", w * (.021 if style == 0 else .034), b, None, 2), np.array(sil) * g.uniform(.8, 1.15), m)); k % 2 and L.append(tint(ball("pom", w * .018, (mid[0] + .002, mid[1], mid[2]), None, 1), np.array(gay[(k + 2) % 6]), m))
    if style == 0:
        for s in (-1, 1):
            for q, (z, y1, ln) in enumerate(((.47, 1.02, .30), (.385, .96, .34), (.30, .80, .26))): zz = Z0 + s * w * z; L.append(tassel((X0 + r * (.35 + .1 * q), Y0 + H * y1 * .88, zz), min(w * ln * g.uniform(.9, 1.1), H * y1 * .88 - .003), (.28, .002, .012), m, k + q, w * .020))
        L.append(tassel((X0 + r * 1.10, Y0 + H * .10, Z0 - w * .015), w * .22, (.62, .17, .012), m, 9, w * .024))
    else: L += [tint(ball("pend", w * .10, (X0 + r * 1.04, Y0 - w * .02, Z0 + .002), None, 2, (.5, .8, 1.3)), (.56, .54, .50), m), tint(ball("pend", w * .055, (X0 + r * 1.10, Y0 - w * .015, Z0 + w * .06), None, 1), (.45, .02, .03), m), tint(ball("pend", w * .05, (X0 + r * 1.10, Y0 - w * .02, Z0 - w * .065), None, 1), (.05, .22, .40), m)]
    return L

# ---------------------------------------------------------------- a studio monitor and a glass pot
def monitor(w, h, d, m, col=(.80, .82, .86)):
    """the cabinet of a small studio monitor, standing on y = 0 round the origin, front at +z = d / 2: sides and top fall back in wide bevels round the baffle, a fine joint where the baffle meets the box, soft corners"""
    S_ = [(-d / 2, .010, .010, .010, .004), (-d / 2 + .002, .003, .003, .003, .006), (-d / 2 + .010, 0, 0, 0, .009), (d / 2 - .052, 0, 0, 0, .009), (d / 2 - .0495, .0022, .0022, 0, .009), (d / 2 - .0470, .0022, .0022, 0, .009), (d / 2 - .0445, 0, 0, 0, .009), (d / 2 - .034, .0008, .0008, 0, .011), (d / 2 - .029, .0032, .0028, .0006, .013), (d / 2 - .0055, .0235, .0205, .0050, .016), (d / 2 - .0015, .0275, .0245, .0075, .017), (d / 2, .0325, .0295, .0110, .017)]; X, C = [], []
    for k, (z, a, t, b, r) in enumerate(S_):
        x1, y0, y1 = w / 2 - a, b, h - t
        for cx, cy, q0 in ((x1 - r, y1 - r, 0), (-x1 + r, y1 - r, 90), (-x1 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
            for q in np.radians(q0 + np.linspace(0, 90, 5)): X.append((cx + r * math.cos(q), cy + r * math.sin(q), z)); C.append(np.array(col) * (.30 if k in (4, 5) else 1))
    return skin("spk", X, rows(len(S_), 20, True, True), C, m, deg=24)
def brew(name, x, y, z, R, col, m, seed=0, n=36):
    """what stands in a pot since the morning: a surface that climbs a little up the glass, darker in the middle, with a pale scum that has drifted to one side"""
    q = np.r_[0.02, np.linspace(.18, .93, 7), .975, 1.]; T, V = np.meshgrid(2 * pi * np.arange(n) / n, q); e = np.stack([V * np.cos(T), V * np.sin(T), 0 * T], -1).reshape(-1, 3); a, b = n3(e, 3.2, seed).reshape(T.shape), n3(e, 9, seed + 1).reshape(T.shape); foam = np.clip(sm(.35, 1.1, a + .35 * b + 1.1 * V * np.cos(T - 2.2)) + .8 * sm(.955, 1, V), 0, 1)[..., None]
    c = np.array(col) * (1 - .30 * (1 - V) + .12 * b)[..., None] * (1 - foam) + foam * (np.array(col) * .5 + np.array([.42, .30, .23]) * .5); o = skin(name, np.stack([x + R * V * np.cos(T), y + .0028 * sm(.90, 1, V) + .0005 * foam[..., 0] * (1 + b), z + R * V * np.sin(T)], -1).reshape(-1, 3), rows(len(q), n, True, False) + [tuple(range(n))], c.reshape(-1, 3), m); sum(f_.normal.z * f_.area for f_ in o.data.polygons) < 0 and o.data.flip_normals(); return o
