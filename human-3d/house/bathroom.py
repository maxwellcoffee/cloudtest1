"""The bathroom: the tub under the high window, the long pink curtain, the espresso vanity, and everything two people leave around a sink.
Run: bash $S/run.sh v/bin/python -u house/bathroom.py [preview names...]   (no names: build and export only)"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kit import *
import drape as D; start("bathroom"); F = .16; rng = np.random.default_rng(7); pi = math.pi
X0, X1, Z0, Z1 = -10.83, -7.67, -1.53, .53          # the inner faces of the walls
def L(r, g, b): return tuple(((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 3294 for c in (r, g, b))
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1., max(0., (x - a) / (b - a))))
def noise(h, w, cells, seed, oct=4):                 # tileable value noise, 0..1
    g = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1.; tot = 0
    for o in range(oct):
        cy, cx = (int(c * 2 ** o) for c in (cells if hasattr(cells, "__len__") else (cells, cells))); a = g.random((cy, cx)); y = np.arange(h) / h * cy; x = np.arange(w) / w * cx; y0, x0 = y.astype(int), x.astype(int); fy, fx = y - y0, x - x0; fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx); g_ = lambda i, j: a[(y0 + i) % cy][:, (x0 + j) % cx]
        out += amp * ((g_(0, 0) * (1 - fx) + g_(0, 1) * fx) * (1 - fy)[:, None] + (g_(1, 0) * (1 - fx) + g_(1, 1) * fx) * fy[:, None]); tot += amp; amp *= .5
    return out / tot
def nmap(h, k):
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = np.stack([-dx, -dy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5

# ------------------------------------------------------------------ materials
g = np.random.default_rng(3); T = 256
loops = np.zeros((T, T), np.float32); yy, xx = np.mgrid[0:T, 0:T]
for k in range(1500):                                # terry: thousands of little loops
    cx, cy, r, a = g.random() * T, g.random() * T, g.uniform(3.2, 5.5), g.uniform(0, pi); dx, dy = (xx - cx + T / 2) % T - T / 2, (yy - cy + T / 2) % T - T / 2; u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a); q = 1 - (u / r) ** 2 - (v / r * 1.9) ** 2; loops = np.maximum(loops, np.where(q > 0, np.sqrt(np.maximum(q, 0)) * g.uniform(.5, 1), 0))
terry_n = image("terry_n", nmap(loops, 1.5), True); terry_c = image("terry_c", np.repeat((.62 + .38 * loops)[..., None], 3, 2))
weave = .5 + .25 * np.sin(xx / T * 2 * pi * 40) * np.where(np.sin(yy / T * 2 * pi * 40) > 0, 1, -1) + .5 * noise(T, T, (6, 40), 5); weave_n = image("weave_n", nmap(weave, .55), True)
porc = acryl = mat("tub", L(242, 241, 238), .18); cream = mat("counter", L(241, 237, 228), .20)
panel = mat("surround", L(246, 245, 242), .34); steel = mat("steel", L(172, 168, 162), .30, 1.); chrome = mat("chrome", L(220, 220, 222), .10, 1.)
W = noise(512, 512, (3, 60), 11, 4); W2 = noise(512, 512, 5, 12); W3 = noise(512, 512, (8, 90), 13, 3); worn = np.clip((W3 - .60) * 6, 0, 1) * np.clip((W2 - .52) * 5, 0, 1)
wood = np.array([.074, .048, .056]) * (.62 + .75 * W[..., None]) + worn[..., None] * np.array([.15, .075, .06])
espresso = mat("espresso", (.02, .012, .012), .42, image=image("espresso", wood), scale=1.6)
def terry(): return mat("terry", rough=.95, image=terry_c, normal=terry_n, two=True, scale=9)
def terrycol(name, c):                               # one material per towel colour, all sharing the two small textures
    if name in bpy.data.materials: return bpy.data.materials[name]
    im = image(name + "_c", (np.array([((12.92 * q) if q < .0031 else 1.055 * q ** (1 / 2.4) - .055) for q in c])[None, None] * (.80 + .24 * loops[..., None])).astype(np.float32)); return mat(name, c, .95, image=im, normal=terry_n, two=True, scale=9)
orchid, magenta, white_t = terrycol("t_orchid", L(206, 82, 204)), terrycol("t_magenta", L(190, 12, 126)), terrycol("t_white", L(243, 239, 232))
cotton = mat("cotton", L(241, 238, 232), .92, normal=weave_n, two=True, scale=7)
H = 256; v = np.linspace(0, 1, H)[:, None]; vk = .12 * v + .88 * v ** 3.2; ombre = np.array([232, 134, 162]) * (1 - vk) + np.array([246, 112, 106]) * vk; ombre = np.repeat(ombre[:, None], 64, 1) / 255 * (.96 + .08 * noise(H, 64, (3, 8), 21)[..., None]); hem = np.zeros(H); hem[int(H * .020)] = hem[int(H * .968)] = 1; ombre *= (1 - .20 * hem)[:, None, None]
amber = mat("amber", (.40, .135, .0), .08, alpha=.88); clear = mat("clear", L(214, 226, 218), .06, alpha=.34); water = mat("water", L(172, 214, 190), .05, alpha=.52)
matte, gloss = vcol(), vcol("gloss", .22); leafm = vcol("leaf", .5, True); dark = mat("darkglass", L(26, 20, 34), .10)
ledg, ledr = mat("led_g", (0, 0, 0), .5, emit=(.02, 1, .12, .20)), mat("led_r", (0, 0, 0), .5, emit=(1, .03, .01, .26)); rose = mat("roseglass", L(236, 150, 178), .10)
flame_m = mat("flame", (1, .55, .15), .5, emit=(1, .50, .12, 14))

# ------------------------------------------------------------------ helpers
def loft(name, rings, m, cap0=False, cap1=False, deg=48, closed=True, uv=1.):
    """rings of house points, each the same length; the outside is to the right of the ring's direction seen from the next ring (checked below)"""
    bm = bmesh.new(); R = [[bm.verts.new(P(*p)) for p in r] for r in rings]; n = len(R[0])
    for a, b in zip(R, R[1:]):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            try: bm.faces.new((a[i], a[j], b[j], b[i]))
            except ValueError: pass
    if cap0: bm.faces.new(R[0][::-1])
    if cap1: bm.faces.new(R[-1])
    if closed and (cap0 and cap1 or math.dist(rings[0][0], rings[-1][0]) < 1e-6) and bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)     # a closed body always looks outwards
    uvbox(bm, uv); o = from_bm(name, bm, m); sharp(o, deg); return o
def flip(o): o.data.flip_normals(); return o
def rrect(x0, x1, z0, z1, r, y, nx=10, nz=40, nc=8):
    """rounded rectangle, counter-clockwise from above (x right, z towards you); y may be a function of x, z"""
    r = min(r, (x1 - x0) / 2 - 1e-4, (z1 - z0) / 2 - 1e-4); p = []
    side = lambda a, b, n: [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]; arc = lambda cx, cz, a: [(cx + r * math.cos(a + pi / 2 * k / nc), cz - r * math.sin(a + pi / 2 * k / nc)) for k in range(nc)]
    p += side((x1, z1 - r), (x1, z0 + r), nz) + arc(x1 - r, z0 + r, 0) + side((x1 - r, z0), (x0 + r, z0), nx) + arc(x0 + r, z0 + r, pi / 2) + side((x0, z0 + r), (x0, z1 - r), nz) + arc(x0 + r, z1 - r, pi) + side((x0 + r, z1), (x1 - r, z1), nx) + arc(x1 - r, z1 - r, 1.5 * pi)
    return [(x, y(x, z) if callable(y) else y, z) for x, z in p]
def surf(name, fn, nu, nv, m, thick=0, at=(0, 0, 0)):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); U, V = np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1); pts = [[fn(u, v) for u in U] for v in V]; lu = np.cumsum([0] + [math.dist(a, b) for a, b in zip(pts[nv // 2], pts[nv // 2][1:])]); lv = np.cumsum([0] + [math.dist(a[nu // 2], b[nu // 2]) for a, b in zip(pts, pts[1:])]); B = [[bm.verts.new(P(*p)) for p in r] for r in pts]
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((B[j][i], B[j][i + 1], B[j + 1][i + 1], B[j + 1][i])); [setattr(l[uv], "uv", (lu[a], lv[b])) for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)))]
    o = from_bm(name, bm, m, at)
    if thick: mod(o, "SOLIDIFY", thickness=thick, offset=0)
    return o
def plate(name, outline, d, m, at, ry=0, bevel=.003, rx=0, rz=0):
    """an outline (x right, y up) pushed out by d towards +z, then turned by ry"""
    bm = bmesh.new(); vs = [bm.verts.new((x, 0, y)) for x, y in outline]; f = bm.faces.new(vs); r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, -d, 0), verts=[q for q in r["geom"] if isinstance(q, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6 and e.verts[0].co.y < -d / 2], offset=bevel, segments=2, affect="EDGES")
    uvbox(bm); o = from_bm(name, bm, m, at, ry, rx, rz); sharp(o, 40); return o
def pump(at, r, h, m, col, ry=0, head=(.92, .92, .90), glass=None):
    x, y, z = at; b = lathe("pump", [(0, 0), (r * .92, 0), (r, .006), (r, h * .74), (r * .86, h * .84), (r * .34, h * .92), (r * .34, h)], at, glass or gloss, 20); glass or tint(b, col, gloss)
    n = lathe("neck", [(r * .40, 0), (r * .40, .014), (.004, .016), (.004, .040), (r * .30, .042), (r * .30, .052), (0, .054)], (x, y + h, z), gloss, 12); tint(n, head, gloss); s = box("spout", .010, .008, .040, (x + .018 * math.sin(math.radians(ry)), y + h + .043, z + .018 * math.cos(math.radians(ry))), gloss, ry=ry, bevel=.003); tint(s, head, gloss); return [b, n, s]

# ------------------------------------------------------------------ the tub: one skin from the floor over the rim to the bottom, wall to wall
TX0, TX1, TZ0, TZ1 = X0 + .002, -10.06, Z0 + .002, Z1 - .002; RIM = .575
pad = lambda z: 1 - smooth(-1.06, -.98, z)                                           # the raised arm rest on the front rim, at the north end
top = lambda dy: (lambda x, z: RIM + dy + .026 * pad(z) * smooth(TX1 - .20, TX1 - .15, x))
def inner(a, y, r, n=0., s=0., b=0.):                                                 # an opening inset by a; n, s, b: more at the north, south, back
    pts = rrect(TX0 + .062 + a + b, TX1 - .088 - a, TZ0 + .085 + a + n, TZ1 - .11 - a - s, r, y); out = []
    for x, yy, z in pts:
        k = smooth(TX1 - .26, TX1 - .10, x) * pad(z) * .062; x -= k; out.append((x, y(x, z) if callable(y) else yy, z))
    return out
O_ = lambda i, y, r: rrect(TX0 - .0, TX1 - i, TZ0, TZ1, r, y)
rings = [O_(.040, F + .001, .002), O_(.034, F + .03, .002), O_(.032, F + .09, .002), O_(.029, F + .16, .002), O_(.026, F + .23, .002), O_(.024, F + .29, .002), O_(.022, RIM - .085, .002), O_(.016, RIM - .058, .002), O_(.003, RIM - .044, .004), O_(.000, RIM - .030, .006), O_(.001, top(-.014), .008), O_(.006, top(-.004), .010), O_(.016, top(0), .012), O_(.030, top(.001), .016),
         inner(-.016, top(.001), .19), inner(-.006, top(-.001), .185), inner(.004, top(-.008), .18), inner(.012, top(-.022), .175), inner(.020, RIM - .06, .17, .012, .004), inner(.030, RIM - .13, .165, .040, .01), inner(.044, RIM - .22, .155, .085, .018), inner(.058, RIM - .295, .145, .125, .025), inner(.078, RIM - .335, .13, .155, .03), inner(.110, RIM - .355, .11, .175, .035), inner(.150, RIM - .362, .08, .18, .04)]
tub = loft("tub", rings, acryl, cap1=True, deg=60)
cyl("drain", .024, .004, (-10.45, RIM - .361, .20), chrome, n=20, bevel=.0015); cyl("overflow", .034, .006, (-10.45, RIM - .115, TZ1 - .127), chrome, n=20, rx=-86, bevel=.002)
box("seal", .010, .012, TZ1 - TZ0, (X0 + .007, RIM + .000, (TZ0 + TZ1) / 2), panel, bevel=.004)
wat = grid("bath_water", .70, 1.96, 28, 78, water, (-10.445, .470, (TZ0 + TZ1) / 2)); ix("bath_water", wat)
# smooth panels around it, the seams a hand wide below the ceiling
PT = 1.965
def pan(x0, x1, z0, z1, y0, y1): return box("pan", x1 - x0, y1 - y0, z1 - z0, ((x0 + x1) / 2, y0, (z0 + z1) / 2), panel, bevel=.0025)
wz0, wz1, wy = -.90 - .040, .10 + .040, 1.6 - .030                                         # the sheet runs in under the window's casing and sill
zm_ = (Z0 + Z1) / 2; plate("pan", [(zm_ - z, y) for z, y in ((Z1, RIM - .01), (Z0, RIM - .01), (Z0, PT), (wz0, PT), (wz0, wy), (wz1, wy), (wz1, PT), (Z1, PT))], .007, panel, (X0, 0, zm_), 90, .002)
pan(X0 + .0075, -10.0, Z0, Z0 + .007, RIM - .01, PT); pan(X0 + .0075, -10.0, Z1 - .007, Z1, RIM - .01, PT)
for z in (Z0 + .012, Z1 - .012): box("corner", .012, PT - RIM, .010, (X0 + .011, RIM, z), panel, bevel=.004)
for a, b in ((Z0 + .008, wz0), (wz1, Z1 - .008)): box("strip", .010, .006, b - a, (X0 + .005, PT - .001, (a + b) / 2), panel, bevel=.002)
for z in (Z0 + .005, Z1 - .005): box("strip", .81, .006, .010, (-10.415, PT - .001, z), panel, bevel=.002); box("strip", .008, PT - RIM + .01, .010, (-10.0, RIM - .005, z), panel, bevel=.002)

# ------------------------------------------------------------------ steel: grab rails, the little shower valve, the curtain rail, the towel bar
def flange(x, y, z, axis, r=.040, m=steel):
    q = lathe("flange", [(r, 0), (r, .004), (r * .92, .009), (r * .55, .012), (0, .0125)], (0, 0, 0), m, 22); q.matrix_world = Matrix.Translation(P(x, y, z)) @ (P(*axis) - P(0, 0, 0)).to_track_quat("Z", "Y").to_matrix().to_4x4(); return q
def bend(pts, r=.045, k=5):                                                                   # straight runs with round elbows
    P_ = [np.array(p, float) for p in pts]; out = [P_[0]]
    for a, b, c in zip(P_, P_[1:], P_[2:]):
        u, w = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b); s, e = b + u * r, b + w * r
        for t in np.linspace(0, 1, k): out.append((1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e)
    return [tuple(p) for p in out + [P_[-1]]]
def pipe(name, pts, r, m, n=14, step=.09):                                                     # a mitred sweep; long straight parts get a ring every step, so the light per vertex can change along them
    p = [np.array(pts[0], float)]
    for q in pts[1:]: q = np.array(q, float); k = max(1, math.ceil(np.linalg.norm(q - p[-1]) / step)); p += [p[-1] + (q - p[-1]) * i / k for i in range(1, k + 1)]
    t = [p[1] - p[0]] + [b - a for a, b in zip(p, p[2:])] + [p[-1] - p[-2]]; t = [v / np.linalg.norm(v) for v in t]; up = np.array([0, 1., 0]) if abs(t[0][1]) < .9 else np.array([1., 0, 0]); R = []
    for q, d in zip(p, t): s = np.cross(d, up); s /= np.linalg.norm(s); up = np.cross(s, d); R.append([tuple(q + r * (math.cos(a) * s + math.sin(a) * up)) for a in np.linspace(0, 2 * pi, n, endpoint=False)])
    return loft(name, R, m, True, True, 50)
wx = X0 + .007; ry_ = 1.085
pipe("rail_w", bend([(wx, ry_, -.02), (wx + .055, ry_, -.02), (wx + .055, ry_, -.63), (wx, ry_, -.63)], .035), .0155, steel); flange(wx, ry_, -.02, (1, 0, 0)); flange(wx, ry_, -.63, (1, 0, 0))
nz = Z0 + .001; nx_ = -9.80; pipe("rail_n", bend([(nx_, .93, nz), (nx_, .93, nz + .062), (nx_, 1.70, nz + .062), (nx_, 1.70, nz)], .045), .0160, steel); flange(nx_, .93, nz, (0, 0, 1)); flange(nx_, 1.70, nz, (0, 0, 1))
flange(wx, ry_ + .050, -.15, (1, 0, 0), .036, chrome); cy = lathe("valve", [(.017, 0), (.017, .030), (.024, .034), (.026, .052), (.018, .060), (0, .061)], (0, 0, 0), chrome, 18); cy.matrix_world = Matrix.Translation(P(wx, ry_ + .050, -.15)) @ Matrix.Rotation(math.radians(90), 4, "Y")
pipe("lever", [(wx + .02, ry_ - .018, -.185), (wx + .045, ry_ - .035, -.187), (wx + .062, ry_ - .115, -.205)], .0085, chrome, 10); cyl("ring", .021, .010, (wx + .055, ry_, -.555), steel, n=18, rx=90, base=False)
RX, RY = -10.02, 2.165; pipe("rod", [(RX, RY, Z0 + .008), (RX, RY, Z1 - .008)], .0125, steel, 14); flange(RX, RY, Z0 + .008, (0, 0, 1), .030); flange(RX, RY, Z1 - .008, (0, 0, -1), .030)
BY, BZ = 1.335, -1.462; pipe("tbar", [(-9.50, BY, BZ), (-8.62, BY, BZ)], .009, chrome, 12)
for x in (-9.49, -8.63): box("post", .022, .030, BZ - Z0 + .012, (x, BY - .015, (BZ + Z0) / 2), chrome, bevel=.006, seg=3); box("rosette", .048, .048, .008, (x, BY - .024, Z0 + .005), chrome, bevel=.003)

# ------------------------------------------------------------------ the curtain: real folds, gathered at the south end and hanging outside the tub
CZ0, CZ1, CT, CB, NF, NR = Z1 - .035, -.250, RY - .030, .505, 7, 12
wid = np.array([1.05, .66, 1.12, 1.42, .74, 1.20, .81]); wid /= wid.sum(); cumw = np.concatenate([[0], np.cumsum(wid)]); deep = np.array([.052, .078, .058, .094, .066, .084, .050]); lean = np.array([.3, -.5, .6, .1, -.7, .5, .2]); ph2 = rng.uniform(0, 6.28, 6)
def drape(p, t):                                      # p: which fold (0..NF), t: 0 at the rod, 1 at the hem. Seven soft folds, no two alike; two pairs run together on the way down
    k = min(NF - 1, int(p)); f = p - k; c = np.arange(NF) + .5; d = np.interp(p, c, deep) * (1 + .30 * np.interp(p, c, lean) * math.sin(2.2 * t + .4)); h = (.5 - .5 * math.cos(2 * pi * f)) ** .82
    for m_, t0 in ((2, .34), (5, .50)): h += (1 - h) * .90 * math.exp(-((p - m_) / .40) ** 2) * smooth(t0, t0 + .34, t)
    am = (.22 + .78 * smooth(.02, .42, t)) * (1 - .25 * smooth(.80, 1, t)); e = smooth(0, .25, p) * smooth(0, .3, NF - p)
    w = 1 - .05 * smooth(.08, .40, t) * (1 - smooth(.45, .9, t)) + .135 * smooth(.45, 1, t)
    z = CZ0 + (CZ1 - CZ0) * w * (cumw[k] + wid[k] * (f + .062 * smooth(.02, .4, t) * math.sin(4 * pi * f))) + e * t * (.018 * math.sin(1.25 * p + 2.4 * t + ph2[0]) + .010 * math.sin(2.3 * p - 3.1 * t + ph2[1]))
    x = RX - .012 + .092 * smooth(.22, 1, t) + d * am * h + .012 * math.sin(.9 * p + 2.6 * t + ph2[2]) * t + (.0035 * math.sin(7.3 * p + 9 * t + ph2[4]) + .0030 * math.sin(11.9 * p - 6 * t + ph2[5]) + .0040 * math.sin(3.7 * p + 13 * t + ph2[3])) * smooth(.03, .3, t)
    return x, CT + (CB - CT) * t, z
pp = np.linspace(0, NF, 1401); q = np.array([drape(p, .55) for p in pp]); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); arc /= arc[-1]      # even cloth: u is the length along the middle of the drape
def fold(u, v):
    t = 1 - v; p = float(np.interp(u, arc, pp)); x, y, z = drape(p, t); g = 1 - smooth(0, .095, t); a = 2 * pi * (NR - 1) * u     # small gathers at the rings, gone a hand further down
    return x + .013 * math.cos(a) * g, y - .013 * math.sin(a / 2) ** 2 * (1 - smooth(0, .05, t)) + .007 * math.sin(9 * u + ph2[3]) * smooth(.8, 1, t) - .004 * math.sin(23 * u) * smooth(.9, 1, t), z + .004 * math.sin(2 * a) * g
# the cloth itself really hangs (drape.Cloth): the rings hold it, everything between them falls as it likes, the hem leans against the outside of the tub
def hang(ver=1, CU=180, CV=48, NVs=150, WS=1.85, HS=1.63):
    KC = BUILD.parent / "w_house" / "bathroom"; zr = np.array([fold(k / (NR - 1), 1)[2] for k in range(NR)]); U, V_ = np.meshgrid(np.linspace(0, 1, CU + 1), np.linspace(0, 1, NVs + 1)); t = 1 - V_; r_ = np.random.default_rng(12); n1 = D.slow(NVs + 1, CU + 1, 26, 3); z = np.interp(U * (NR - 1), np.arange(NR), zr)
    f = U * (NR - 1); amp = np.interp(f, np.arange(NR - 1) + .5, r_.uniform(.036, .070, NR - 1)); lead = np.interp(f, np.arange(NR - 1) + .5, r_.choice([-1, 1], NR - 1) * .010); x = RX + amp * np.abs(np.sin(np.pi * f)) ** .8 * (.55 + .45 * np.minimum(1, t * 4)) + .004 * n1 + .085 * t; P0 = np.stack([x, CT - t * HS * .985, z + lead * np.sin(2 * np.pi * f)], -1)
    pin = [int(round(k * CU / (NR - 1))) for k in range(NR)]; top = np.arange((CU + 1) * NVs, (CU + 1) * (NVs + 1)); pins = sorted({int(top[min(CU, max(0, i + d))]) for i in pin for d in (0, 1 if i < CU else -1)}); P0[-1, :, 1] -= .012 * np.abs(np.sin(np.pi * f[-1])); q = D.Cloth(); q.add(P0, (WS, HS), bend=.010, shear=.12, squash=.5, pins=pins)
    V = q.run([D.box_s((RX - .355, .27, .5), (.335, .295, 1.2), .03, mu=.4), D.plane_s((0, 0, -1), -(Z1 - .008), .3)], 2.4, KC, "curtain", thick=.009, dist=.004, mu=.4, damp=1.4, ver=ver)[0]
    V = D.gsmooth(V, 1); px = (1024, 640); size = (WS, HS); G = D.resample(V, CU, CV, 0); y_ = (np.arange(px[0]) + .5) / px[0] * HS; fine = D.creases(*px, size, 90, (.05, .30), (.003, .008), .16, 6, turn=lambda x, y: pi / 2, jitter=.5, bend=2)
    for y0, d_ in ((.42, 1), (.83, -1), (1.24, 1)): fine += (.0009 * d_ * np.exp(-((y_ - y0) / .004) ** 2))[:, None] * (.5 + .5 * D.slow(*px, 50, int(y0 * 90)))            # three lines from the packet it came in
    fine -= .0016 * (np.exp(-((y_ - .038) / .0025) ** 2) + np.exp(-((y_ - HS + .034) / .0025) ** 2))[:, None]; v = np.linspace(0, 1, px[0]); om = np.stack([np.interp(v, (0, .22, .52, .80, 1), q) for q in ((222, 228, 234, 240, 243), (104, 106, 106, 78, 62), (130, 144, 162, 104, 70))], -1)[:, None].repeat(px[1], 1) / 255      # coral at the rod, pink half way, paler and warmer at the hem
    op = D.seen(V, reach=.10, rays=36); op = (op + D.seen(V, reach=.10, rays=24, side=-1)) / 2; th = D.threads(*px, size, .0022, .014, .3, 7, .02) * D.up(D.lie(V, (.75, .1, -.65), .16), *px); hm = (y_ < .036) | (y_ > HS - .032); th = th * np.where(hm, .86, 1)[:, None]      # two layers at the hems let less light through
    pic = D.dyed(om, op, th * (1 - .15 * D.cavity(fine, size, (.005, .014), (.0008, .002))), .60, (.05, 1., .85), px); m = mat("curtain", (.8, .3, .3), .70, image=image("curtain_c", pic), normal=image("curtain_n", D.folds_down(V, G, px, fine + D.weave(*px, size, .005, .00008, 4), size), True), two=True)
    return D.sheet("curtain", D.B(G), m, under=False)
cur = hang()
ix("curtain", cur); pivot(cur, RX, RY, CZ0)
rg = []
for k in range(NR): z = fold(k / (NR - 1), 1)[2] + (.006 if k == NR - 1 else -.004 if k == 0 else 0); q = tube("rg", [(RX + .021 * math.cos(a), RY - .010 + .027 * math.sin(a), z + .004 * math.sin(a * 2)) for a in np.linspace(0, 2 * pi, 8, endpoint=False)], .0018, chrome, 6, closed=True, res=3); rg.append(q)
ix("curtain_rings", *rg); pivot(bpy.data.objects["curtain_rings"], RX, RY, CZ0)

# ------------------------------------------------------------------ the toilet, with its clever seat
TX = -9.50
def egg(w, zf, zb, y, n=56, zm=.10, p=3.2, x=TX):
    out = []
    for a in np.linspace(0, 2 * pi, n, endpoint=False): c, s = math.cos(a), math.sin(a); out.append((x + w / 2 * c, y, zm + (zf - zm) * s) if s >= 0 else (x + w / 2 * np.sign(c) * abs(c) ** (2 / p), y, zm + (zb - zm) * abs(s) ** (2 / p)))
    return out
loft("bowl", [egg(.215, -.03, .44, F), egg(.222, -.035, .445, F + .012), egg(.215, -.030, .445, F + .04), egg(.190, .005, .44, F + .10), egg(.186, .010, .44, F + .17), egg(.215, -.03, .44, F + .23), egg(.285, -.115, .43, F + .29), egg(.340, -.178, .42, F + .345), egg(.362, -.200, .42, F + .375), egg(.366, -.204, .42, F + .392), egg(.356, -.196, .41, F + .400), egg(.270, -.140, .24, F + .400), egg(.255, -.128, .23, F + .385), egg(.20, -.08, .20, F + .30), egg(.12, -.01, .17, F + .22)], porc, cap1=True, deg=60)
wl = grid("w", .16, .16, 2, 2, mat("bowlwater", L(150, 170, 176), .04), (TX, F + .255, .075))
tank = lambda y, w, d, r=.035: rrect(TX - w / 2, TX + w / 2, Z1 - .018 - d, Z1 - .018, r, y, 6, 4, 6)
loft("tank", [tank(F + .39, .36, .150), tank(F + .41, .375, .162), tank(F + .70, .435, .185), tank(F + .725, .437, .186)], porc, cap0=True, deg=50)
loft("tanklid", [tank(F + .722, .437, .188), tank(F + .728, .456, .204), tank(F + .752, .458, .206), tank(F + .762, .452, .200, .032), tank(F + .766, .438, .188, .03)], porc, cap0=True, cap1=True, deg=40)
bm_ = cyl("neck", .10, .06, (TX, F + .345, .40), porc, n=24); lathe("button", [(.024, 0), (.024, .004), (.021, .006), (0, .0062)], (TX + .02, F + .7655, .41), chrome, 24)
box("split", .0012, .001, .042, (TX + .02, F + .7718, .41), dark, bevel=0)
SY = F + .401                                                                               # the seat: a body with the panel at the back, a ring, and the lid
loft("seatbase", [egg(.366, -.205, .318, SY, p=5), egg(.372, -.210, .322, SY + .006, p=5), egg(.372, -.210, .322, SY + .022, p=5), egg(.360, -.200, .316, SY + .030, p=5), egg(.235, -.115, .165, SY + .030, zm=.06), egg(.222, -.105, .155, SY + .022, zm=.06), egg(.222, -.105, .155, SY, zm=.06)], porc, deg=40)
def slab_(y, i, z0, z1, wf=.374, wb=.374): return rrect(TX - wf / 2 + i, TX + wf / 2 - i, z0 + i, z1 - i, .022, y, 8, 3, 5)
loft("back", [slab_(SY + .02, .0, .206, .324), slab_(SY + .062, .0, .206, .324), slab_(SY + .070, .008, .206, .324)], porc, cap1=True, deg=40)
loft("panel", [slab_(SY + .066, .008, .200, .318), slab_(SY + .0722, .010, .206, .318), slab_(SY + .0738, .013, .206, .318)], dark, cap1=True, deg=30)
for k, (dx, m) in enumerate(((-.115, ledr), (-.098, ledg), (-.081, ledg))): cyl("led", .0030, .0015, (TX + dx, SY + .0736, .262), m, n=10, bevel=0)
for k in range(5): tint(box("tick", .016, .0008, .0026, (TX + .02 + k * .026, SY + .0737, .262), matte, bevel=0), L(120, 116, 128))
lid_ = lambda y, i, zb=.197: [(x, yy + .030 * smooth(-.21, .20, z), z) for x, yy, z in egg(.378 - 2 * i, -.216 + i, zb - i, y, p=6, zm=.05)]
lid = loft("washlet_lid", [lid_(SY + .031, .010), lid_(SY + .032, .003), lid_(SY + .038, .0), lid_(SY + .050, .001), lid_(SY + .057, .008), lid_(SY + .0600, .030), lid_(SY + .0605, .046), lid_(SY + .0610, .062), lid_(SY + .0615, .080), lid_(SY + .0617, .100, .195), lid_(SY + .0619, .120, .192), lid_(SY + .0620, .140, .19)], porc, cap0=True, cap1=True, deg=40)
trim_ = tint(loft("lidline", [[(x, y - .0012, z) for x, y, z in lid_(SY + .0600, .026)], [(x, y + .0006, z) for x, y, z in lid_(SY + .0600, .028)], [(x, y - .0012, z) for x, y, z in lid_(SY + .0600, .030)]], gloss), L(150, 140, 186), gloss)
ix("washlet_lid", lid, trim_); pivot(bpy.data.objects["washlet_lid"], TX, SY + .062, .205)
tube("cord", [(TX + .17, SY + .02, .30), (TX + .25, F + .30, .40), (TX + .30, F + .55, .50), (TX + .36, F + .72, .522), (TX + .39, F + .80, .52)], .0032, porc, 6)
tube("hose", [(TX - .10, F + .39, .42), (TX - .20, F + .28, .44), (TX - .21, F + .17, .49), (TX - .21, F + .155, .525)], .006, steel, 8); lathe("stop", [(.018, 0), (.018, .006), (.009, .008), (.009, .03), (0, .031)], (TX - .21, F + .15, .515), chrome, 12)

# two bright books and the remote on the tank. The covers are painted, not lettered
def cover(kind):
    n = 256; a = np.ones((n, n, 3), np.float32); y, x = np.mgrid[0:n, 0:n] / n; w = noise(n, n, 5, 31 + kind) - .5
    if kind == 0:                                                                            # red, with a flock of cream strokes and a small yellow sun
        a[:] = (.80, .10, .11); r = np.hypot(x - .74 + w * .02, y - .24); a[r < .13] = (.96, .78, .16)
        for k in range(9): yk = .92 - k * .055; q = np.abs(y - yk - .012 * np.sin(x * 22 + k * 2) - .10 * (x - .5) ** 2) < .010 * (1 + np.sin(x * 40 + k)) * .5 + .003; q &= (x > .12 + .03 * (k % 3)) & (x < .88 - .05 * (k % 4)); a[q] = (.97, .92, .84)
    else:                                                                                   # yellow, with red petals
        a[:] = (.95, .78, .10); th = np.arctan2(y - .56, x - .5); r = np.hypot(x - .5, y - .56); a[r < .20 + .10 * np.abs(np.cos(th * 4)) + w * .02] = (.86, .22, .12); a[r < .13 + .05 * np.abs(np.sin(th * 4))] = (.98, .93, .84); a[r < .05] = (.20, .30, .42); a[(y < .13) & (y > .10)] = (.80, .16, .12)
    return a * (.93 + .14 * (w[..., None] + .5))
atlas = np.concatenate([cover(0), cover(1)], 1); bookm = mat("covers", rough=.38, image=image("covers", atlas))
def book(at, w, d, h, ry, k, col, pages=(.85, .80, .68), fan=0):
    x, y, z = at; p = tint(box("pages", w - .008, h - .004, d - .006, (x, y + .002, z), matte, ry=ry, bevel=.001), pages); c = tint(box("bk", w, .0014, d, at, gloss, ry=ry, bevel=0), col, gloss); a = math.radians(ry); s = tint(box("spine", .003, h, d, (x - w / 2 * math.cos(a), y, z + w / 2 * math.sin(a)), gloss, ry=ry, bevel=.001), col, gloss)
    t = grid("cover", w, d, 10, 8, bookm, (x, y + h - .0005, z), ry=ry, fn=lambda u, v_: (0, .0012 + fan * smooth(-w / 2, w / 2, u) ** 2 * (1 + .5 * v_ / d), 0), thick=.0008); [setattr(l, "uv", ((l.uv[0] * .98 + .01 + k) / 2, l.uv[1])) for l in t.data.uv_layers[0].data]; return [p, c, s, t]
TT = F + .7665; bA = book((TX + .150, TT, .425), .135, .195, .016, 98, 1, L(236, 196, 30)); bB = book((TX + .070, TT + .0005 + .016 * 0, .415), .13, .175, .017, 104, 0, L(200, 26, 30), fan=.007)
for o in bB: o.matrix_world = Matrix.Translation(P(0, .0168, 0) - P(0, 0, 0)) @ o.matrix_world
rm = [box("remote", .052, .012, .150, (TX - .165, TT, .425), porc, ry=4, bevel=.005, seg=3)] + [tint(cyl("rb", .0045, .0012, (TX - .165 + (i - 1) * .013, TT + .0118, .37 + j * .017), gloss, n=8, bevel=0), L(*((196, 190, 200) if (i + j) % 4 else (150, 130, 190))), gloss) for i in range(3) for j in range(6)]

# ------------------------------------------------------------------ the vanity: espresso, worn where hands go, with a cream top and an oval basin
VX0, VX1, VZ0, VT = -9.125, -7.885, .010, F + .800; vm = (VX0 + VX1) / 2; vw = VX1 - VX0; TH = .032
bx = lambda x0, x1, y0, y1, z0, z1, m=espresso, b=.003, **k: box("b", x1 - x0, y1 - y0, z1 - z0, ((x0 + x1) / 2, y0, (z0 + z1) / 2), m, bevel=b, **k)
bx(VX0 + .012, VX1 - .012, F + .09, VT - .150, VZ0 + .020, Z1 - .002)                                 # the carcass stays below the bowl
for x in (VX0 + .012, VX1 - .032): bx(x, x + .020, VT - .152, VT - TH, VZ0 + .020, Z1 - .002)
for x in (VX0, VX1 - .050): bx(x, x + .050, F, VT - TH + .001, VZ0, VZ0 + .050)
bx(VX0 + .049, VX1 - .049, VT - TH - .065, VT - TH + .001, VZ0 + .004, VZ0 + .04); bx(VX0 + .049, VX1 - .049, F + .085, F + .125, VZ0 + .004, VZ0 + .04)
for a, b in ((VX0 + .054, vm - .002), (vm + .002, VX1 - .054)):                                     # two framed doors
    y0, y1, z0, w = F + .128, VT - TH - .069, VZ0 - .004, .058
    bx(a, a + w, y0, y1, z0, z0 + .020); bx(b - w, b, y0, y1, z0, z0 + .020); bx(a + w, b - w, y0, y0 + w, z0 + .0005, z0 + .020); bx(a + w, b - w, y1 - w, y1, z0 + .0005, z0 + .020); bx(a + w - .002, b - w + .002, y0 + w - .002, y1 - w + .002, z0 + .010, z0 + .018, b=0); q = .007
    for c, d, e, f in ((a + w, b - w, y0 + w, y0 + w + q), (a + w, b - w, y1 - w - q, y1 - w), (a + w, a + w + q, y0 + w, y1 - w), (b - w - q, b - w, y0 + w, y1 - w)): bx(c, d, e, f, z0 + .005, z0 + .012, b=.003)
arch = [(-vw / 2, 0), (-vw / 2 + .085, 0)] + [(-vw / 2 + .085 + .06 * math.sin(a), .058 * (1 - math.cos(a)) + .0) for a in np.linspace(.2, pi / 2, 6)] + [(vw / 2 - .085 - .06 * math.sin(a), .058 * (1 - math.cos(a))) for a in np.linspace(pi / 2, .2, 6)] + [(vw / 2 - .085, 0), (vw / 2, 0), (vw / 2, .088), (-vw / 2, .088)]
plate("skirt", arch[::-1], .018, espresso, (vm, F + .001, VZ0 + .012), 180, .003); bx(VX0 - .002, VX1 + .002, F + .086, F + .094, VZ0 - .012, VZ0 + .02, b=.003)
wornw = noise(256, 256, (4, 30), 41); hw = np.array([.22, .11, .10]) * (.45 + 1.0 * wornw[..., None]) + np.clip((noise(256, 256, (5, 12), 42) - .55) * 5, 0, 1)[..., None] * np.array([.30, .20, .17]); handm = mat("handles", rough=.55, image=image("handles", hw), scale=(9, 5))
for sx in (-1, 1): x = vm + sx * .033; hy = F + .41; n_ = 13; loft("pull", [[(x + (.009 + .002 * math.sin(pi * t)) * math.cos(a), hy + .27 * t, VZ0 - .010 - .024 * math.sin(pi * min(1, max(0, t)) ** .8) ** .5 * 1 + .006 * math.sin(a)) for a in np.linspace(0, 2 * pi, 10, endpoint=False)] for t in np.linspace(0, 1, n_)], handm, True, True)
# the top
CX, CZ, EA, EB = -8.555, .235, .232, .165
def rtop(i, y): return rrect(VX0 - .014 + i, VX1 + .014 - i, VZ0 - .032 + i, Z1 - .001 - i, .012, y, 24, 12, 4)
base_ring = rtop(.010, VT)
def oval(k, y, dz=0): return [(CX + EA * k * math.cos(a), y, CZ + dz + EB * k * math.sin(a)) for a in [math.atan2((z - CZ) / EB, (x - CX) / EA) for x, _, z in base_ring]]
flipz = [oval(1.10, VT - TH), rtop(.004, VT - TH), rtop(.0, VT - TH + .005), rtop(0, VT - .008), rtop(.003, VT - .002), base_ring, oval(1.20, VT + .0002), oval(1.14, VT + .0042), oval(1.09, VT + .0052), oval(1.03, VT + .0025), oval(.985, VT - .006), oval(.94, VT - .024), oval(.86, VT - .056), oval(.74, VT - .088), oval(.56, VT - .112), oval(.34, VT - .124), oval(.12, VT - .127)]
loft("top", flipz, cream, cap1=True, deg=50)     # open underneath, or the slab would lie across the bowl and keep the light out
lathe("basin_drain", [(.026, 0), (.026, .002), (.020, .003), (.018, .001), (0, .001)], (CX, VT - .1235, CZ), chrome, 20); cyl("plug", .010, .003, (CX, VT - .1222, CZ), dark, n=12)
bx(VX0 - .012, VX1 + .012, VT - .002, VT + .085, Z1 - .024, Z1 - .001, cream, .006, seg=3)
# centre-set tap: a base, a low spout, two levers that turn
TZ = .432; loft("tapbase", [[(CX + (x - 0), y, z) for x, y, z in rrect(-w / 2, w / 2, TZ - d / 2, TZ + d / 2, .022, yy, 4, 2, 6)] for w, d, yy in ((.168, .052, VT), (.168, .052, VT + .008), (.150, .042, VT + .017), (.120, .034, VT + .020))], chrome, cap1=True)
sp = [((0, VT + .012, TZ), .021), ((0, VT + .045, TZ - .004), .019), ((0, VT + .062, TZ - .030), .0165), ((0, VT + .062, TZ - .065), .0145), ((0, VT + .052, TZ - .098), .0135), ((0, VT + .040, TZ - .112), .0128)]
def swp(name, pr, m, n=16, sq=1.):
    R = []; ps = [np.array(p) for p, _ in pr]
    for i, (p, r) in enumerate(pr): d = ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]; d /= np.linalg.norm(d); s = np.array([1., 0, 0]); s = s - d * s.dot(d); s /= np.linalg.norm(s); u = np.cross(s, d); R.append([tuple(ps[i] + r * (math.cos(a) * s + sq * math.sin(a) * u)) for a in np.linspace(0, 2 * pi, n, endpoint=False)])
    return loft(name, R, m, True, True, 50)
q = swp("spout", sp, chrome); q.matrix_world = Matrix.Translation(P(CX, 0, 0)) @ q.matrix_world
for sx, nm in ((-1, "tap_l"), (1, "tap_r")):
    hx = CX + sx * .051; a = lathe("hub", [(.017, 0), (.017, .012), (.013, .020), (.012, .034), (.015, .038), (.012, .048), (0, .050)], (hx, VT + .016, TZ), chrome, 18); d = (sx * .92, .39); y = VT + .058
    b = swp("lev", [((hx, y - .006, TZ), .0075), ((hx + d[0] * .025, y + .002, TZ + d[1] * .025), .0068), ((hx + d[0] * .05, y + .006, TZ + d[1] * .05), .0066), ((hx + d[0] * .068, y + .012, TZ + d[1] * .068), .0070)], chrome, 10, .6) if False else pipe("lev", [(hx, y - .006, TZ), (hx + d[0] * .025, y + .002, TZ + d[1] * .025), (hx + d[0] * .050, y + .006, TZ + d[1] * .050), (hx + d[0] * .070, y + .014, TZ + d[1] * .070)], .0064, chrome, 10); ix(nm, a, b); pivot(bpy.data.objects[nm], hx, VT + .016, TZ)
# paper on its holder at the vanity's side
hx, hy, hz = VX0 - .062, F + .60, .115; loft("roll", [[(hx - .001 + w, hy + r * math.sin(a), hz + r * math.cos(a)) for a in np.linspace(0, 2 * pi, 28, endpoint=False)] for w, r in ((-.050, .019), (-.050, .052), (-.048, .054), (.048, .054), (.050, .052), (.050, .019), (-.050, .019))], cotton, deg=40); pipe("holder", bend([(VX0 + .001, hy + .07, hz), (hx + .056, hy + .07, hz), (hx + .056, hy, hz), (hx - .062, hy, hz)], .012, 4), .004, chrome, 8); surf("tail", lambda u, v: (hx - .048 + .096 * u, hy - .004 - .085 * v + .002 * math.sin(6 * u), hz - .0545 - .004 * math.sin(3 * v)), 6, 6, cotton)

# ------------------------------------------------------------------ on the counter
CT_ = VT + .0002; cb = []
def on(x, z): return (x, CT_, z)
tint(lathe("tube_y", [(0, 0), (.024, 0), (.025, .004), (.025, .130), (.022, .150), (.012, .160), (.012, .178), (0, .179)], on(-8.02, .30), gloss, 20), L(240, 206, 16), gloss)
pump(on(-8.035, .425), .026, .115, gloss, None, 200, glass=clear); pump(on(-8.155, .440), .025, .098, gloss, L(74, 34, 18), 160)
def tubeflat(at, l, w, col, cap, ry):                                                                # a squeezed tube lying down
    a = math.radians(ry); R = []
    for t in np.linspace(0, 1, 9): h = .004 + .026 * smooth(0, .9, t); ww = w * (1 - .35 * smooth(.55, 1, t)); R.append([(ww / 2 * math.cos(b), h / 2 + .003 + h / 2 * math.sin(b) * 1, -l / 2 + l * t) for b in np.linspace(0, 2 * pi, 18, endpoint=False)])
    o = tint(loft("tubef", R, gloss, True, True), col, gloss); c = tint(cyl("cap", .013, .026, (0, .017, l / 2 - .001), gloss, rx=-90, n=16, bevel=.002), cap, gloss)
    for q in (o, c): q.matrix_world = Matrix.Translation(P(*at)) @ Matrix.Rotation(a, 4, "Z") @ q.matrix_world
tubeflat(on(-8.14, .105), .135, .044, L(236, 238, 232), L(70, 196, 140), 14)
jar = lathe("jar", [(0, 0), (.036, 0), (.040, .005), (.040, .032), (.038, .036)], on(-8.255, .375), gloss, 24); tint(jar, L(232, 168, 146), gloss); jl = lathe("jarlid", [(.041, 0), (.041, .018), (.036, .026), (0, .029)], (-8.255, CT_ + .035, .375), gloss, 24); tint(jl, L(46, 74, 60), gloss)
tint(cyl("oil", .013, .040, on(-8.735, .445), gloss, n=14), L(206, 204, 70), gloss); tint(cyl("oilc", .009, .018, (-8.735, CT_ + .040, .445), gloss, n=12), (.02, .02, .02), gloss)
b = ball("soap", .036, (-8.815, CT_ + .020, .41), gloss, 3, (1, .42, .72), ry=20); tint(b, L(240, 196, 176), gloss); lathe("dish", [(0, 0), (.030, 0), (.052, .008), (.055, .014), (.051, .013), (.030, .005), (0, .004)], on(-8.815, .41), porc, 28)
# two toothbrushes leaning on each other in one cup
lathe("cup", [(0, 0), (.030, 0), (.034, .004), (.037, .085), (.034, .085), (.031, .008), (0, .006)], on(-8.345, .455), clear, 24)
for sx, c in ((-1, L(48, 120, 176)), (1, L(226, 84, 128))):
    a, e = np.array([-8.345 + sx * .020, CT_ + .01, .452]), np.array([-8.345 - sx * .034, CT_ + .180, .468 + sx * .004]); tint(pipe("brush", [tuple(a), tuple(a + (e - a) * .5 + np.array([0, 0, .002])), tuple(e)], .0036, gloss, 8), c, gloss); d = (e - a) / np.linalg.norm(e - a); h = e - d * .012; tint(box("bristle", .010, .024, .011, (h[0], h[1] - .012, h[2] - .008), matte, rz=math.degrees(math.atan2(d[0], d[1])), bevel=.002), (.86, .88, .86))
# lilac pump with a round body, the woven bowl of hair things, a periwinkle brush, a black clip
b = ball("lilac", .036, (-8.955, CT_ + .036, .430), gloss, 3, (1, .95, .8)); tint(b, L(172, 138, 212), gloss); n = lathe("ln", [(.012, 0), (.012, .016), (.004, .018), (.004, .05), (.011, .052), (.011, .062), (0, .063)], (-8.955, CT_ + .066, .430), clear, 12); [tint(ball("e", .005, (-8.955 + s * .013, CT_ + .046, .404), gloss, 1), (.02, .02, .03), gloss) for s in (-1, 1)]
R = []
for j, (r, y) in enumerate(((.040, 0), (.048, .006), (.058, .022), (.066, .042), (.069, .050), (.066, .052), (.060, .044), (.050, .020), (.036, .010))): R.append([((-8.99) + r * (1 + (.025 * math.sin(a * 13 + j * pi) if j < 7 else 0)) * math.cos(a), CT_ + y, .285 + .8 * r * math.sin(a)) for a in np.linspace(0, 2 * pi, 52, endpoint=False)])
tint(loft("bowl_w", R[::1], matte, cap0=True, cap1=True), L(196, 160, 134))
for k in range(9): a = rng.uniform(0, 6.28); r = rng.uniform(.0, .028); c = [L(60, 36, 24), L(34, 24, 22), L(206, 150, 150), L(120, 84, 60)][k % 4]; q = tube("tie", [(-8.99 + r * math.cos(a) + .021 * math.cos(b), CT_ + .030 + .0045 * k * .6 + .006 * math.sin(b * 2 + k), .285 + r * .7 * math.sin(a) + .021 * math.sin(b)) for b in np.linspace(0, 2 * pi, 7, endpoint=False)], .0042, matte, 5, closed=True, res=3); tint(q, c)
tint(box("card", .034, .0015, .062, (-9.005, CT_ + .060, .275), gloss, ry=30, rx=14, bevel=0), L(206, 222, 226), gloss)
hb = [box("hb", .046, .016, .085, on(-9.035, .115), gloss, ry=78, bevel=.007, seg=3), box("hh", .020, .013, .095, on(-8.948, .134), gloss, ry=78, bevel=.006, seg=3)]; [tint(o, L(132, 150, 212), gloss) for o in hb]; tint(box("hbr", .036, .010, .072, (-9.035, CT_ + .014, .115), matte, ry=78, bevel=.004), (.03, .03, .035))
tint(cyl("masc", .008, .105, (-9.02, CT_ + .009, .175), gloss, n=12, rx=90, ry=62), (.012, .012, .014), gloss); tint(ball("clip", .021, (-8.91, CT_ + .012, .20), gloss, 2, (1.3, .55, .8)), (.012, .012, .014), gloss)
# aloe in a terracotta pot
lathe("pot", [(0, 0), (.034, 0), (.036, .004), (.045, .062), (.049, .064), (.049, .078), (.044, .078), (.043, .070), (0, .068)], on(-7.955, .165), gloss, 24); tint(bpy.context.view_layer.objects.active or jar, L(1, 1, 1)) if False else tint(bpy.data.objects["pot"], L(188, 96, 62), matte)
for k in range(15):
    a, t = k * 2.4, .25 + .055 * k ** .5 * 2.2; l = rng.uniform(.10, .15) * (1.1 - .02 * k); t = max(.12, 1.05 - k * .065); s = np.array([math.cos(a), 0, math.sin(a)]); pr = [((-7.955 + s[0] * r_, CT_ + .066 + h_, .165 + s[2] * r_)) for r_, h_ in ((.006, 0), (.01 + l * .35 * math.sin(t), l * .40 * math.cos(t * .8)), (.01 + l * .72 * math.sin(t), l * .74 * math.cos(t * .85)), (.01 + l * math.sin(t) * 1.0, l * 1.02 * math.cos(t * .8)))]
    R = []; side_ = np.array([-s[2], 0, s[0]])
    for p, w in zip(pr, (.0105, .0100, .0065, .0006)): R.append([tuple(np.array(p) + side_ * w * math.cos(b) + np.array([0, 1, 0]) * w * .42 * math.sin(b)) for b in np.linspace(0, 2 * pi, 6, endpoint=False)])
    tint(loft("aloe", R, matte, True, True, 80), L(*(int(c * q) for c, q in zip((104, 142, 96), [rng.uniform(.85, 1.1)] * 3))))

# ------------------------------------------------------------------ the mirror cabinet: a thin box with a polished edge; the glass itself is live. Two fine door gaps
MX, MY, MW, MH = -8.75, 1.62, 1.15, .85
box("cab", MW + .010, MH + .010, .0285, (MX, MY - MH / 2 - .005, Z1 - .0147), panel, bevel=.001)
for a, b, c, d in ((MW / 2, MW / 2 + .007, -MH / 2 - .007, MH / 2 + .007), (-MW / 2 - .007, -MW / 2, -MH / 2 - .007, MH / 2 + .007), (-MW / 2, MW / 2, -MH / 2 - .007, -MH / 2), (-MW / 2, MW / 2, MH / 2, MH / 2 + .007)): box("edge", b - a, d - c, .034, (MX + (a + b) / 2, MY + c, Z1 - .017), chrome, bevel=.0015)
for x in (MX - .19, MX + .19): box("gap", .0016, MH, .0012, (x, MY - MH / 2, .4988), dark, bevel=0)
# outlet with a small charger, under the mirror
box("outlet", .072, .115, .006, (-9.06, 1.055, Z1 - .003), porc, bevel=.002); box("charger", .044, .044, .030, (-9.06, 1.10, Z1 - .021), porc, bevel=.005); tint(box("slot", .003, .010, .001, (-9.067, 1.082, Z1 - .0065), matte, bevel=0), (.02, .02, .02)); tint(box("slot", .003, .010, .001, (-9.053, 1.082, Z1 - .0065), matte, bevel=0), (.02, .02, .02))
# the red mirror that hangs like a jewel
HX, HY = -9.515, 1.755; red = L(176, 12, 26); a = np.linspace(0, 2 * pi, 112, endpoint=False); sc = 1 + .070 * np.abs(np.cos(a * 7)) ** .8
handle = [(s * w, y) for s, ys in ((1, np.linspace(-.105, -.335, 40)), (-1, np.linspace(-.335, -.105, 40))) for y in ys for w in [(.013 + .012 * abs(math.sin((y + .105) / .230 * pi * 3.5)) ** .7) * (1 - .35 * smooth(-.24, -.335, y)) * (max(0, (y + .3355) / .016) ** .5 if y < -.319 else 1) + .0012]]
hm = [plate("oval", [(.074 * math.cos(b) * s, .108 * math.sin(b) * s) for b, s in zip(a, sc)], .012, matte, (HX, HY, Z1 - .001), 180, .003), plate("hand", handle, .0115, matte, (HX, HY, Z1 - .001), 180, .003)]; [tint(o, red, matte) for o in hm]
R = [[(HX + .054 * k * math.cos(b), HY + .084 * k * math.sin(b), Z1 - d) for b in a[::2]] for k, d in ((1.16, .012), (1.10, .0175), (1.02, .0170), (.99, .0125))]; tint(loft("bead", R, matte), red, matte); plate("rose", [(.0545 * math.cos(b), .0845 * math.sin(b)) for b in a[::2]], .0010, rose, (HX, HY, Z1 - .0125), 180, 0)
for k in range(5): tint(ball("bead", .0052, (HX, HY - .135 - .042 * k, Z1 - .0135), matte, 2), L(214, 40, 48), matte)

# ------------------------------------------------------------------ towels
def towel(name, xc, w, front, back, m, seed, th=.011, r=.020):
    g = np.random.default_rng(seed); p = g.uniform(0, 6.28, 6); Lt = front + back + pi * r; 
    def fn(u, v):
        s = v * Lt; x = xc + (u - .5) * w; k = (u - .5) * 2
        if s < back: d = back - s; y, z, dn = BY - d, BZ - r, d
        elif s < back + pi * r: a = (s - back) / r; y, z, dn = BY + r * math.sin(a), BZ - r * math.cos(a), 0; d = 0
        else: d = s - back - pi * r; y, z, dn = BY - d, BZ + r, d
        f = smooth(0, .25, dn); sgn = 1 if s > back + r else -1; wav = (.008 * math.sin(k * 5.2 + p[0] + dn * 1.6) + .005 * math.sin(k * 11 + p[1] - dn * 3)) * f; z = max(Z0 + .008, z + (wav + .006 * f) * (1 if sgn > 0 else .35)); x -= k * .010 * f + .006 * math.sin(dn * 7 + p[2]) * f; y += .006 * math.sin(k * 3 + p[3]) * f
        return x, y, z
    return surf(name, fn, 20, 44, m, th)
def band(o, xc, w, front, m): pass
to = towel("towel", -9.265, .36, .40, .36, orchid, 1); ix("towel", to); pivot(to, -9.265, BY + .02, BZ)
tm = towel("towel_long", -8.865, .38, .74, .55, magenta, 2); tb = towel("towel_under", -8.865, .385, .755, .20, white_t, 2, .004, .012) if False else None
# two hooks on the east wall with a white hand towel and a magenta one, pinched where they hang
def hung(name, z, top_, l, w, m, seed, x=X1 - .040):
    g = np.random.default_rng(seed); p = g.uniform(0, 6.28, 5)
    def fn(u, v):                                         # hangs from a point: a long corner, a short one, folds that lean
        t = v; k = (u - .5) * 2; sp = .10 + .90 * smooth(-.05, .85, t); a = k * (3.1 + .5 * math.sin(p[1])) * pi + p[0] + .8 * t; A = (.026 - .010 * abs(k)) * (.45 + sp * .55) * (.6 + .4 * math.sin(a * .41 + p[2])); drop = l * (1 - .26 * smooth(0, 1, -k) - .12 * smooth(.3, 1, k) + .10 * math.exp(-((k - .25) / .3) ** 2))
        return min(X1 - .010, x + A * math.sin(a) - .010 * math.sin(pi * t) + .016 * abs(k) * (1 - t)), top_ - drop * t - .035 * abs(k) * (1 - smooth(0, .2, t)), z + (k * w / 2 + .03 * t * math.sin(p[3])) * sp + .012 * math.cos(2 * a) * sp
    return surf(name, fn, 56, 28, m, .007)
for z, t, l, w, m, s in ((-.345, 1.735, .62, .30, white_t, 4), (-.125, 1.70, .50, .26, magenta, 5)):
    hung("hung", z, t, l, w, m, s); flange(X1, t + .010, z, (-1, 0, 0), .020, chrome); pipe("hook", [(X1 - .004, t + .010, z), (X1 - .040, t + .002, z), (X1 - .058, t + .012, z), (X1 - .060, t + .032, z)], .0045, chrome, 8)

# ------------------------------------------------------------------ the white mat: a big soft bath cloth, pushed together where feet leave it
def mat_cloth(at=(-9.60, -.545), ry=13, W_=.62, D_=.80, nx=70, nz=86):
    """an old bath towel used as a mat: thin terry, a hand's breadth of it folded back over itself on the side of the toilet, that part rumpled by feet, the rest flat with two or three low creases"""
    U, V_ = np.meshgrid(np.linspace(-.5, .5, nx + 1), np.linspace(.5, -.5, nz + 1)); n1, n2, n3_ = [D.slow(nz + 1, nx + 1, q, k) for q, k in ((9, 3), (9, 4), (5, 5))]; a, b = U * W_ * .95 + .020 * n1, V_ * D_ + .016 * n2; c_, s_ = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    bf = .130 + .12 * U + .014 * n1; r = .007; e = b - bf; th = np.clip(e / r, 0, math.pi); b1 = np.where(e < 0, b, bf + r * np.sin(th) - np.maximum(0, e - math.pi * r)); over = np.clip(e / .04, 0, 1); y = np.where(e < 0, 0, r * (1 - np.cos(th))) + over * (.006 + .010 * (1 + np.sin(26 * a + 9 * e + 1.5 * n2)) + .006 * n3_)
    y = y + (1 - over) * (.016 * np.exp(-((V_ + .20 + .35 * U + .05 * n1) / .035) ** 2) * np.clip(.9 + U, 0, 1) + .013 * np.exp(-((U - .18 + .3 * V_ + .05 * n2) / .04) ** 2) + .002 * (n3_ + 1.5)); a = a * (1 - .10 * over)
    q = D.Cloth(); q.add(np.stack([at[0] + a * c_ + b1 * s_, F + .008 + y, at[1] - a * s_ + b1 * c_], -1), (W_, D_), bend=.010, shear=.6, squash=1.); V = q.run([D.plane_s((0, 1, 0), F + .0035), D.plane_s((0, -1, 0), -(F + .030), .2, (0, .30, 0), (.45, .8))], .8, BUILD.parent / "w_house" / "bathroom", "bathmat", thick=.0062, dist=.003, mu=.9, damp=3.5, ver=5)[0]
    log("mat height", (V[..., 1].max() - F).round(3), "size", np.ptp(V[..., 0]).round(2), np.ptp(V[..., 2]).round(2)); V = D.gsmooth(V, 5)
    # plain warm cotton: a few long soft creases, and the corner by the tub has curled up
    q_ = lambda t, k: np.exp(-(t / k) ** 2); V[..., 1] += .0045 * q_(U * .8 + V_ * .5 - .10 + .03 * n1, .030) + .0040 * q_(U * .3 - V_ + .06 + .04 * n2, .028) + .0035 * q_(U - .33 + .2 * V_ + .03 * n3_, .024) + .0012 * (n3_ + 1)
    dg = np.array([c_ * .78 - s_ * .62, 0, -s_ * .78 - c_ * .62]); s0 = (.5 - U) * W_ * .78 + (V_ + .5) * D_ * .62; t = np.clip(.085 - s0 - .006 * n1, 0, 1)[..., None]; r = .037; an = np.minimum(t / r, 2.3); V = V + dg * (r * np.sin(an) - t) + np.array([0, 1, 0]) * r * (1 - np.cos(an))
    j = int(np.argmin(np.abs(V_[:, nx // 2] * D_ - .160))); o = []      # row 0 is the turned-over edge. That part shows its other side: a sheet of its own that faces up, or it would be lit as an underside
    for G in (V[j:], V[:j + 1][::-1]): q = D.sheet("mat", D.B(G), matte, (0, 0, W_, D_), thick=.0060, lip=2, back=.02); q.data.materials.clear(); tint(q, L(236, 229, 219), matte); D.hollows(q, G, .35, .006, 10, low=.80, rim=.92); o.append(q)
    bpy.ops.object.select_all(action="DESELECT"); [q.select_set(True) for q in o]; bpy.context.view_layer.objects.active = o[0]; bpy.ops.object.join(); return o[0]
mat_cloth()
# ------------------------------------------------------------------ the sill: scents and treasures against the light. South to north as in the pictures
SX, SYL = -10.845, 1.6045
def dropper(name, z, col=None, h=.066):
    a = lathe("g", [(0, 0), (.0165, 0), (.0175, .003), (.0175, h * .80), (.015, h * .92), (.0085, h), (.0085, h + .008)], (SX, SYL, z), amber, 22); l = tint(lathe("lb", [(.0179, h * .08), (.0179, h * .40)], (SX, SYL, z), gloss, 22), L(58, 34, 24), gloss); c = lathe("t", [(.0098, 0), (.0098, .010), (.0055, .013), (.0045, .030), (.0020, .040), (0, .041)], (SX, SYL + h + .004, z), amber, 14); return ix(name, a, l, c)
dropper("scent_a", -.035); dropper("scent_b", -.092)
gl = lathe("g", [(0, 0), (.0130, 0), (.0140, .003), (.0140, .050), (.011, .058), (.0070, .062), (.0070, .068)], (SX, SYL, -.405), gloss, 20); tint(gl, L(30, 70, 56), gloss); gc = tint(lathe("t", [(.0085, 0), (.0085, .012), (.006, .014), (.005, .026), (0, .030)], (SX, SYL + .066, -.405), gloss, 14), (.012, .016, .014), gloss); ix("scent_c", gl, gc)
tint(cyl("mist", .0185, .155, (SX + .002, SYL, -.158), gloss, n=22, bevel=.004), L(226, 220, 196), gloss); tint(cyl("mistc", .017, .026, (SX + .002, SYL + .155, -.158), gloss, n=22, bevel=.004), L(206, 200, 178), gloss)
dk = lathe("onyx", [(0, 0), (.022, 0), (.033, .012), (.034, .022), (.022, .038), (.008, .044), (.009, .052), (0, .054)], (SX, SYL, -.255), gloss, 22); tint(dk, L(22, 26, 34), gloss)
sh = tint(lathe("shellpot", [(0, 0), (.030, 0), (.036, .010), (.037, .060), (.033, .078), (.030, .078), (.032, .060), (.028, .01), (0, .008)], (SX, SYL, .045), gloss, 26), L(150, 112, 78), gloss)
for k, (r, c) in enumerate(((.021, L(96, 62, 40)), (.014, L(186, 150, 112)), (.0075, L(52, 34, 26)))): tint(cyl("swirl", r, .0015, (SX + .0355 + .0012 * k, SYL + .038 - .002 * k, .045 - .002 * k), gloss, n=20, rz=-90, bevel=0), c, gloss)
tint(ball("pebble", .013, (SX + .012, SYL + .006, -.60), matte, 2, (1.2, .55, .9)), L(196, 176, 160)); tint(ball("pebble", .010, (SX - .006, SYL + .005, -.655), matte, 2, (1, .55, 1.2)), L(150, 128, 122))
# on the tub's edge: two grey-green bottles on the arm rest, a clear one by the curtain, a little wooden thing
for x, z, r, h in ((-10.125, -1.352, .023, .165), (-10.180, -1.445, .024, .175)): y = top(.0012)(x, z); tint(lathe("sham", [(0, 0), (r * .95, 0), (r, .003), (r, h * .78), (r * .97, h * .79)], (x, y, z), gloss, 24), L(140, 140, 118), gloss); tint(lathe("shc", [(r * .97, 0), (r * .97, h * .20), (r * .88, h * .22), (0, h * .222)], (x, y + h * .785, z), gloss, 24), L(206, 204, 190), gloss)
lathe("oilb", [(0, 0), (.024, 0), (.027, .005), (.027, .090), (.018, .112), (.010, .118), (.010, .13)], (-10.118, top(.0012)(-10.118, -.255), -.255), clear, 22); tint(lathe("oilt", [(.012, 0), (.012, .022), (0, .024)], (-10.118, RIM + .129, -.255), gloss, 14), L(238, 238, 232), gloss)
tint(box("woodbit", .020, .017, .014, (-10.10, top(.001)(-10.1, -.42), -.42), matte, ry=24, bevel=.003), L(150, 84, 52))
tint(pump((-8.98, F, -1.455), .034, .150, gloss, L(92, 14, 24), 180)[0], L(92, 14, 24), gloss)     # the dark red bottle on the floor behind the door

# ------------------------------------------------------------------ a basket with a leafy plant between the vanity and the wall
PX, PZ = -7.775, .27; R = []
for j, t in enumerate(np.linspace(0, 1, 15)): r = .068 + .020 * math.sin(pi * (.15 + .75 * t)); R.append([(PX + r * (1 + .030 * math.sin(a * 11 + (j % 2) * pi)) * math.cos(a), F + .255 * t, PZ + r * (1 + .030 * math.sin(a * 11 + (j % 2) * pi)) * math.sin(a)) for a in np.linspace(0, 2 * pi, 66, endpoint=False)])
R += [[(PX + r * math.cos(a), y, PZ + r * math.sin(a)) for a in np.linspace(0, 2 * pi, 66, endpoint=False)] for r, y in ((.074, F + .262), (.062, F + .255), (.060, F + .225))]
tint(loft("basket", R, matte, cap0=True, cap1=True), L(186, 146, 98)); tint(cyl("soil", .060, .004, (PX, F + .226, PZ), matte, n=20), (.03, .02, .014))
def leaf(p, d, l, w, col, curl=.5):
    d = np.array(d, float); d /= np.linalg.norm(d); s = np.cross(d, (0, 1, 0)); s /= np.linalg.norm(s) + 1e-6; n = np.cross(s, d); p = np.array(p)
    def fn(u, v): t = v; ww = w * math.sin(pi * min(1, t * .97 + .03) ** .72) ** .9; k = (u - .5) * 2; q = p + d * l * t + s * k * ww / 2 + n * (abs(k) * ww * .18 - curl * l * t * t * .5); return tuple(q)
    return tint(surf("lf", fn, 4, 7, leafm), col, leafm)
for k in range(26):
    a = k * 2.399; r = .012 + .0075 * k ** .5; el = 1.25 - .034 * k; h = .20 + .30 * (1 - k / 26) + rng.uniform(-.03, .03); d = np.array([math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)]); b = np.array([PX + r * math.cos(a), F + .23, PZ + r * math.sin(a)]); e = b + d * h * np.array([.42, 1, .75]); e[0] = min(X1 - .03, max(VX1 + .02, e[0])) if e[1] < VT + .03 else min(X1 - .03, e[0]); tint(pipe("stem", [tuple(b), tuple((b + e) / 2 + np.array([0, .01, 0])), tuple(e)], .0018, leafm, 5), L(110, 140, 70), leafm); ld = np.array([math.cos(a) * .45, .35 + rng.uniform(-.3, .2), math.sin(a)]) if e[1] > VT else np.array([math.cos(a) * .2, .5, math.sin(a)]); g_ = rng.uniform(.75, 1.15); leaf(e, ld, rng.uniform(.085, .125), rng.uniform(.045, .062), L(int(58 * g_), int(118 * g_), int(52 * g_)), .55)

# ------------------------------------------------------------------ what can float: a flower and a candle, waiting in a bowl on the arm of the tub (copied by bathroom.js)
FX, FY, FZ = -10.40, .470, -.62
pt_ = []
for ring_, (n, l, w, el, col) in enumerate(((8, .066, .040, .16, L(244, 150, 178)), (7, .055, .036, .55, L(250, 178, 198)), (6, .042, .030, .95, L(253, 208, 218)), (4, .028, .022, 1.25, L(254, 232, 232)))):
    for k in range(n):
        a = 2 * pi * (k + .5 * (ring_ % 2)) / n + .3 * ring_; d = np.array([math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)]); s = np.array([-math.sin(a), 0, math.cos(a)]); nn = np.cross(s, d); nn *= np.sign(nn[1]) or 1; b = np.array([FX, FY + .006 + .002 * ring_, FZ]) + d * .004
        def fn(u, v, d=d, s=s, nn=nn, b=b, l=l, w=w): k = (u - .5) * 2; ww = w * (.18 + .82 * math.sin(pi * v ** .85 * .93 + .07 * pi * 0) ** .8 if 0 < v < 1 else .16 * (1 - v)); q = b + d * l * v + s * k * ww / 2 + nn * (k * k * ww * .20 + l * .30 * v * v); return tuple(q)
        pt_.append(tint(surf("petal", fn, 4, 6, leafm), col, leafm))
pt_.append(tint(lathe("heart", [(0, 0), (.007, .004), (.008, .012), (.005, .017), (0, .018)], (FX, FY + .012, FZ), gloss, 12), L(240, 190, 60), gloss)); ix("float_flower", *pt_)
CXX, CZZ = -10.40, -.90; ix("float_candle", tint(lathe("cup_", [(0, 0), (.020, 0), (.031, .006), (.036, .016), (.037, .022), (.034, .022), (.032, .016), (0, .015)], (CXX, FY - .006, CZZ), gloss, 28), L(214, 172, 92), gloss), lathe("wax", [(0, 0), (.032, 0), (.032, .0015), (.010, .0005), (0, .0005)], (CXX, FY + .0095, CZZ), cotton, 24), tint(cyl("wick", .0012, .010, (CXX, FY + .010, CZZ), matte, n=6, bevel=0), (.02, .015, .01)))
ix("candle_flame", lathe("fl", [(0, 0), (.0042, .004), (.0056, .009), (.0042, .017), (.0018, .025), (0, .031)], (CXX, FY + .016, CZZ), flame_m, 12))

# ------------------------------------------------------------------ out
GL = {"porcelain": L(243, 242, 240), "counter": L(241, 237, 228), "roseglass": L(236, 150, 178), "bowlwater": L(150, 170, 176), "darkglass": L(24, 19, 34)}
for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.get("ix") and len(o.data.materials) == 1 and o.data.materials[0].name in GL]: tint(o, GL[o.data.materials[0].name], gloss)
def inside_out():                                       # every closed piece must hold a positive volume
    bad = []
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.get("context")]:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6); bm.verts.ensure_lookup_table(); seen = set()
        for v in bm.verts:
            if v.index in seen: continue
            st, fs, open_ = [v], set(), False; seen.add(v.index)
            while st:
                a = st.pop(); fs.update(a.link_faces)
                for e in a.link_edges:
                    open_ |= len(e.link_faces) != 2; b = e.other_vert(a)
                    if b.index not in seen: seen.add(b.index); st.append(b)
            if fs and not open_ and sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i + 1].co)) for f in fs for i in range(1, len(f.verts) - 1)) * (1 if o.matrix_world.determinant() > 0 else -1) < -1e-12: bad.append((o.name, tuple(round(c, 2) for c in o.matrix_world @ v.co)))
        bm.free()
    return bad
bad = inside_out(); log("inside out:", len(bad), bad[:20]); assert not bad
from contact import contact
contact([("counter", CT_, VX0 - .014, VX1 + .014, VZ0 - .032, Z1 - .024), ("tank", TT, TX - .226, TX + .226, .335, .526)], window=(-1, -.35), size=512)
if "raw" not in sys.argv: finish(quality=80, short=False)
# the curtain and the towels' light comes through them: only the .blend for the light bake knows this, the glb keeps its plain material
for nm, k in (("curtain", .5), ("cotton", .12)):
    nt = bpy.data.materials[nm].node_tree; b = nt.nodes["Principled BSDF"]; out_ = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); t = nt.nodes.new("ShaderNodeBsdfTranslucent"); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = k; src = b.inputs["Base Color"]
    if src.is_linked: nt.links.new(src.links[0].from_socket, t.inputs[0])
    else: t.inputs[0].default_value = src.default_value
    nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(t.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out_.inputs[0])
bpy.data.materials["flame"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0     # the candle is only lit in the game
if "raw" not in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=str(BUILD / "bathroom.blend"), compress=True)
shots = {"door": ((-7.52, F + 1.50, -1.08), (-10.3, F + .92, -.32), 56), "sink": ((-8.10, F + 1.62, -.62), (-8.62, F + .92, .42), 74), "toilet": ((-8.85, F + 1.45, -.68), (-9.62, F + .62, .28), 66), "tub": ((-9.42, F + 1.42, -.42), (-10.62, F + .72, -.78), 74), "north": ((-8.7, F + 1.55, .1), (-9.3, F + 1.1, -1.5), 74), "sill": ((-10.2, 1.85, -.35), (-10.84, 1.66, -.2), 40)}
want = [a for a in sys.argv[1:] if a in shots]
if want:
    context("shell"); out = pathlib.Path(os.environ["HUMAN_CACHE"]) / "w_house" / "bathroom"; N = int(os.environ.get("SPP", 10)); s = os.environ.get("SZ", "360x640").split("x")
    m = bpy.data.materials.new("mir"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Metallic"].default_value = 1; b.inputs["Roughness"].default_value = 0; b.inputs["Base Color"].default_value = (.9, .9, .9, 1); q = picture("mirror", MW, MH, m, (MX, MY, .50), 180); q["context"] = 1
    for w in want: e, t, f = shots[w]; preview(out / f"p_{w}.png", e, t, f, (int(s[0]), int(s[1])), N, 1.3)
