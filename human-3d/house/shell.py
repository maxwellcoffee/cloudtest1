"""The building: walls, floors, ceilings, beams, windows with blinds, doors, and the outside of the house. Straight from play/house/plan.json."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kit import *
start("shell"); T = PLAN["wall"]; H2 = T / 2; R = PLAN["rooms"]; W = {w["id"]: w for w in PLAN["walls"]}; rng = np.random.default_rng(7)

# ------------------------------------------------------------------ textures (all tile)
def nse(h, w, lo, hi, seed, ax=1., ay=1.):
    """tiling noise whose waves are lo..hi pixels long; ax / ay > 1 stretch it along x / y"""
    f = np.fft.fft2(np.random.default_rng(seed).normal(size=(h, w))); r = np.hypot(np.fft.fftfreq(w)[None] * ax, np.fft.fftfreq(h)[:, None] * ay); r[0, 0] = 1e-9
    f *= np.exp(-(r * lo) ** 2 * 2) * (1 - np.exp(-(r * hi) ** 2 * 2)); a = np.fft.ifft2(f).real; return (a - a.mean()) / a.std()
def nrm(h, k):
    """height in pixels -> normal map"""
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k / 2; n = np.stack([-dx, -dy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5
S01 = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lin = lambda *c: np.array([(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (q / 255 for q in c)])
def tone(c, k): return np.clip(np.array(c)[None, None] / 255 * k[..., None], 0, 1)

def t_carpet(n=768):
    tuft = nse(n, n, 2.9, 7, 1); clump = nse(n, n, 11, 34, 2); lay = nse(n, n, 90, 260, 3); fib = nse(n, n, 1.6, 4, 4); h = tuft * .8 + clump * .55 + fib * .35
    c = tone((156, 147, 144), .97 + .075 * tuft + .028 * clump + .012 * lay + .035 * fib); hue = nse(n, n, 2.5, 7, 5)[..., None]; c = c + hue * np.array([.016, .0, -.010]); return image("carpet_c", c), image("carpet_n", nrm(h, .5), True)
def t_plank(n=64): return image("plank_c", np.tile(np.array((94, 88, 83)) / 255, (n, n, 1)))   # only the mean colour, for the light bake: grain, joints and the tone of each board come from planks.py and light.js
def t_block(n=512):   # 0.8 m: slump block 40 x 10 cm under thick paint, the joints half filled
    y, x = np.mgrid[0:n, 0:n] / n; row = (y * 8).astype(int); fy = y * 8 - row; fx = (x * 2 + .5 * (row % 2)) % 1; wob = nse(n, n, 18, 80, 21) * .012; dy = np.minimum(fy, 1 - fy) * .1 + wob * .10; dx = np.minimum(fx, 1 - fx) * .4 + wob * .10
    fill = S01(-1.0, .9, nse(n, n, 60, 200, 22)); jy = 1 - S01(.002, .008, dy); jx = 1 - S01(.002, .008, dx); j = np.maximum(jy * (.25 + .75 * fill), jx * (.55 + .45 * fill)); h = -j * 2.4 + nse(n, n, 5, 22, 23) * .22 + nse(n, n, 40, 120, 24) * .5; return nrm(h, .8), 1 - .045 * j + .010 * nse(n, n, 30, 160, 25)
def t_wood(n=512, seed=31):   # grain along x
    a, b = nse(n, n, 2, 12, seed, 14, 1), nse(n, n, 8, 60, seed + 1, 7, 1); return .97 + .09 * a + .10 * b, nrm(a * .28 + b * .30, 1)
def t_beam(n=1024, seed=61):   # 1.6 m of painted beam, grain along x. Calm paint: what is left of the wood only shows from close up
    a, b = nse(n, n, 2.5, 9, seed, 40, 1), nse(n, n, 10, 60, seed + 1, 14, 1); y, x = np.mgrid[0:n, 0:n]; r = np.random.default_rng(seed); h = np.zeros((n, n)); k = 1 + .012 * a + .016 * b; wrap = lambda d: np.minimum(d, n - d)
    for _ in range(7):   # hairline cracks along the grain, a hand to an arm long, never straight
        cx, cy, L = r.random() * n, r.random() * n, n * r.uniform(.05, .22); dx = (x - cx + n / 2) % n - n / 2; line = cy + 3 * np.sin(dx / 60 + cx) + 1.5 * np.sin(dx / 23); d = wrap(abs((y - line) % n)); m = np.exp(-(d / 1.1) ** 2) * S01(1, .6, abs(dx) / L); h -= m; k -= .22 * m
    for _ in range(3):   # a knot under the paint
        cx, cy, s = r.random() * n, r.random() * n, r.uniform(8, 15); d = np.hypot(wrap(abs(x - cx)) / 1.7, wrap(abs(y - cy))) / s; m = np.exp(-d ** 2); h += .8 * m * np.cos(d * 5); k -= .05 * m
    return k, nrm(a * .05 + b * .10 + h * .5, 1)
def t_rock(n=512, s=9, seed=41):   # gravel: rounded cells
    r = np.random.default_rng(seed); m = int(n / s); gy, gx = np.mgrid[0:m, 0:m]; px, py = (gx + r.random((m, m))) * n / m, (gy + r.random((m, m))) * n / m; yy, xx = np.mgrid[0:n, 0:n]; best = np.full((n, n), 1e9); sec = best.copy(); idn = np.zeros((n, n), int); cy, cx = (yy * m // n), (xx * m // n)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            iy, ix_ = (cy + oy) % m, (cx + ox) % m; dx = abs(px[iy, ix_] - xx); dy = abs(py[iy, ix_] - yy); d = np.hypot(np.minimum(dx, n - dx), np.minimum(dy, n - dy)); f = d < best; sec = np.where(f, best, np.minimum(sec, d)); idn = np.where(f, iy * m + ix_, idn); best = np.where(f, d, best)
    e = np.clip((sec - best) / s, 0, 1); return S01(0, .55, e), r.random(m * m)[idn]

cC, cN = t_carpet(); pC = t_plank(); bN, bK = t_block(); wK, wN = t_wood(); gH, gI = t_rock(); n5 = 512
bN = image("block_n", bN, True); peel = nse(n5, n5, 5, 20, 51); wallN = image("wall_n", nrm(peel * .16 + nse(n5, n5, 50, 160, 52) * .12, .8), True)
pop = S01(.15, 2.0, nse(n5, n5, 3.2, 9, 53)) + .35 * S01(-.4, 1.6, nse(n5, n5, 2.2, 5, 54)); popN = image("pop_n", nrm(pop * 2.0, .9), True); popC = image("pop_c", tone((248, 247, 245), .97 + .03 * np.clip(pop, 0, 1)))
stK = nse(n5, n5, 4, 16, 55) * .5 + nse(n5, n5, 14, 50, 56) * .6; stN = image("stucco_n", nrm(stK * .7, .8), True); stC = image("stucco_c", tone((214, 199, 176), 1 + .014 * stK + .018 * nse(n5, n5, 80, 260, 57)))
grC = image("gravel_c", tone((205, 183, 155), (.62 + .38 * gH) * (.78 + .44 * gI))); grN = image("gravel_n", nrm(gH * 3, .8), True)
coK = nse(n5, n5, 2, 8, 58) * .5 + nse(n5, n5, 60, 240, 59); coC = image("concrete_c", tone((178, 168, 154), 1 + .035 * coK)); wdN = image("wood_n", wN, True)
bmK, bmH = t_beam(); bmC = image("beam_c", tone((82, 35, 31), bmK)); bmN = image("beam_n", bmH, True); lwC = image("low_c", tone((192, 195, 197), .8 + .2 * bK)); lvC = image("low_liv_c", tone((226, 224, 217), bK))

def strength(m, k): [setattr(n.inputs["Strength"], "default_value", k) for n in m.node_tree.nodes if n.type == "NORMAL_MAP"]; return m
wall = mat("wall", (.865, .855, .835), .88, normal=wallN, scale=2); popc = mat("popcorn", rough=.96, image=popC, normal=popN, scale=1.8); popl = strength(mat("popcorn_soft", rough=.96, image=popC, normal=popN, scale=1.8), .32); ceil = mat("ceiling", (.885, .878, .862), .92, normal=wallN, scale=1.5); trim = mat("trim", (.88, .872, .855), .42); trimw = mat("board", rough=.62, normal=wdN, scale=.9); strength(trimw, .5); BOARD = (.855, .843, .822)
_n = trimw.node_tree; _v = _n.nodes.new("ShaderNodeVertexColor"); _v.layer_name = "Col"; _n.links.new(_v.outputs["Color"], _n.nodes["Principled BSDF"].inputs["Base Color"])   # coloured by its points: the soft shadow beside each batten is painted there
low = strength(mat("wall_low", rough=.70, image=lwC, normal=bN, scale=1.25), .08); lowl = strength(mat("block", rough=.72, image=lvC, normal=bN, scale=1.25), .38); carpet = mat("carpet", rough=1., image=cC, normal=cN, scale=1 / 1.15); plank = mat("plank", rough=.43, image=pC, scale=(1 / 1.2, 1 / 2.4)); beam = mat("beam", rough=.34, image=bmC, normal=bmN, scale=1 / 1.6)
stucco = mat("stucco", rough=.95, image=stC, normal=stN, scale=.8); gravel = mat("gravel", rough=.97, image=grC, normal=grN, scale=1.25); conc = mat("concrete", rough=.93, image=coC, normal=stN, scale=.6); strength(conc, .35); steel = mat("steel", (.55, .54, .52), .30, 1.); brass = mat("brass", (.62, .42, .17), .28, 1.); glass = mat("glass", (.80, .88, .90), .04, alpha=.10, two=True); screen = mat("screen", (.30, .31, .32), .9, alpha=.04, two=True); slat = mat("blind", (.80, .79, .765), .50, two=False); props = vcol(rough=.7); wood = mat("bench_wood", (.36, .225, .125), .72, normal=wdN, scale=2)

# ------------------------------------------------------------------ the solid house as one clean skin (no doubled or hidden faces)
def union(name, boxes, cls, extra=((), (), ()), fan=True):
    """union of axis-aligned boxes (x0,x1,y0,y1,z0,z1) -> its outer surface. cls(centre of the air beside a face, normal) -> material or None to drop the face"""
    B = np.round(np.array(boxes, float), 4); cs = [np.unique(np.round(np.concatenate([B[:, 2 * a], B[:, 2 * a + 1], np.array(extra[a], float)]), 4)) for a in range(3)]; n = [len(c) - 1 for c in cs]; S = np.zeros([k + 2 for k in n], bool)
    for b in B: s = [slice(np.searchsorted(cs[a], b[2 * a]) + 1, np.searchsorted(cs[a], b[2 * a + 1]) + 1) for a in range(3)]; S[tuple(s)] = True
    mid = [np.concatenate([[c[0] - 1], (c[1:] + c[:-1]) / 2, [c[-1] + 1]]) for c in cs]; mats, rects = [], []
    for a in range(3):
        o1, o2 = (a + 1) % 3, (a + 2) % 3
        for sg in (1, -1):
            F = np.moveaxis(S & ~np.roll(S, -sg, a), (a, o1, o2), (0, 1, 2)); nn = [0, 0, 0]; nn[a] = sg
            for i in np.flatnonzero(F.any((1, 2))):
                M = np.full(F.shape[1:], -1)
                for u, v in np.argwhere(F[i]):
                    q = [0, 0, 0]; q[a], q[o1], q[o2] = mid[a][i + sg], mid[o1][u], mid[o2][v]; m = cls(q, nn)
                    if m: m in mats or mats.append(m); M[u, v] = mats.index(m)
                while True:   # greedy rectangles
                    left = np.argwhere(M >= 0)
                    if not len(left): break
                    u, v = left[0]; k = M[u, v]; e = v
                    while e < M.shape[1] and M[u, e] == k: e += 1
                    f = u
                    while f < M.shape[0] and (M[f, v:e] == k).all(): f += 1
                    M[u:f, v:e] = -1; rects.append((a, sg, i - 1 + (sg > 0), u - 1, f - 1, v - 1, e - 1, k))
    pts = set()
    def corners(r): a, sg, i, u0, u1, v0, v1, k = r; return [(i, u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    def key(a, i, u, v): q = [0, 0, 0]; q[a] = int(i); q[(a + 1) % 3] = int(u); q[(a + 2) % 3] = int(v); return tuple(q)
    for r in rects: pts.update(key(r[0], *c) for c in corners(r))
    bm = bmesh.new(); V = {}; vert = lambda q: V.get(q) or V.setdefault(q, bm.verts.new(P(cs[0][q[0]], cs[1][q[1]], cs[2][q[2]])))
    for r in rects:   # every corner of a neighbour that touches an edge becomes a point of that edge: no cracks
        a, sg, i, u0, u1, v0, v1, k = r; ring = [(u, v0) for u in range(u0, u1)] + [(u1, v) for v in range(v0, v1)] + [(u, v1) for u in range(u1, u0, -1)] + [(u0, v) for v in range(v1, v0, -1)]
        cor = {(u0, v0), (u1, v0), (u1, v1), (u0, v1)}; L = [vert(q) for uv in ring for q in [key(a, i, *uv)] if uv in cor or q in pts]; L = L if sg > 0 else L[::-1]
        if len(L) == 4 or not fan: bm.faces.new(L).material_index = k; continue
        mid_ = bm.verts.new([sum(c) / 4 for c in zip(*[tuple(vert(key(a, i, *uv)).co) for uv in cor])])   # points along an edge: a fan from the middle, or thin air shows between the triangles
        for p0, p1 in zip(L, L[1:] + L[:1]): bm.faces.new((mid_, p0, p1)).material_index = k
    uvbox(bm); o = from_bm(name, bm, None, smooth=False); [o.data.materials.append(m) for m in mats]; return o

def inroom(x, z):
    for id, r in R.items():
        if r["x0"] < x < r["x1"] and r["z0"] < z < r["z1"]: return id
def outward(w):
    (ax, az), (bx, bz) = w["a"], w["b"]; L = math.hypot(bx - ax, bz - az); return (bx - ax) / L, (bz - az) / L, L
opens = []   # every opening with its geometry
for w in PLAN["walls"]:
    ux, uz, L = outward(w)
    for o in w["open"]:
        m = (o["s"] + o["e"]) / 2; cx, cz = w["a"][0] + ux * m, w["a"][1] + uz * m; nx, nz = -uz, ux   # normal n = turned from the wall direction
        side = 0 if inroom(cx + nx * .3, cz + nz * .3) and inroom(cx - nx * .3, cz - nz * .3) else (1 if inroom(cx - nx * .3, cz - nz * .3) else -1); opens.append(dict(o, w=w["id"], ux=ux, uz=uz, nx=nx, nz=nz, ax=w["a"][0], az=w["a"][1], out=side))   # out: +1 when outside lies along +n
O = {o["id"]: o for o in opens}
solids = []; extra = ([-2.9], [1.15, 1.16], [1.0])
for id, r in R.items():
    b = (r["x0"] - H2, r["x1"] + H2); c = (r["z0"] - H2, r["z1"] + H2); solids += [(*b, -.3, r["y"], *c), (*b, r["ceil"], r["ceil"] + .12, *c)]
for w in PLAN["walls"]:
    ux, uz, L = outward(w)
    def seg(s, e, y0, y1):
        if e - s < .005 or y1 - y0 < .005: return
        p, q = (w["a"][0] + ux * s, w["a"][0] + ux * e), (w["a"][1] + uz * s, w["a"][1] + uz * e); solids.append((min(p) - H2 * abs(uz), max(p) + H2 * abs(uz), y0, y1, min(q) - H2 * abs(ux), max(q) + H2 * abs(ux)))
    at, top = -H2, w["top"] + .12
    if w["id"] == "west": seg(-H2, 1.93, -.3, 2.52); at = 1.93; seg(.4, 1.6, 0, 0)
    if w["id"] == "west":   # the low stretch beside the bedroom has its own window
        solids.pop(); o = O["w_bedE"]; seg(-H2, o["s"], -.3, 2.52); seg(o["s"], o["e"], -.3, o["y0"]); seg(o["s"], o["e"], o["y1"], 2.52); seg(o["e"], 1.93, -.3, 2.52)
    for o in sorted(w["open"], key=lambda o: o["s"]):
        if o["id"] == "w_bedE": continue
        seg(at, o["s"], -.3, top); at = o["e"]; seg(o["s"], o["e"], -.3, o["y0"]); seg(o["s"], o["e"], o["y1"], top)
    seg(at, L + H2, -.3, top)
floorm = lambda r: carpet if r["floor"] == "carpet" else plank
def skin(c, n):
    x, y, z = c; id = inroom(x, z)
    if id and R[id]["y"] - .01 < y < R[id]["ceil"] + .01:
        r = R[id]
        if n[1] > 0: return floorm(r)
        if n[1] < 0: return popl if id == "living" else popc if id in ("office", "bedroom") else ceil
        if id == "living" and n[0] > 0: return trimw if y > 1.15 else lowl
        if id in ("movement", "dining") and y < 1.16: return low
        if id == "kitchen" and y < 1.16 and n[0] > 0 and z < 1.0: return low
        if id == "hall" and y < 1.16 and n[0] < 0: return low
        return wall
    for o in opens:
        s = (x - o["ax"]) * o["ux"] + (z - o["az"]) * o["uz"]; t = (x - o["ax"]) * o["nx"] + (z - o["az"]) * o["nz"]
        if o["s"] < s < o["e"] and abs(t) < H2 and o["y0"] < y < o["y1"]:
            if o["id"] == "d_front": return conc if n[1] > 0 else trim
            if n[1] > 0 and o["out"] == 0: return plank if o["id"] in ("d_hall", "d_bath") else carpet
            return stucco if o["out"] and t * o["out"] > 0 else wall
    if n[1] < 0 and y < -.2: return None
    return stucco
extra[0].extend([w["a"][0] for w in PLAN["walls"] if w["a"][0] == w["b"][0]]); extra[2].extend([w["a"][1] for w in PLAN["walls"] if w["a"][1] == w["b"][1]])
house = union("skin", solids, skin, extra)
_c = house.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); _c.data.foreach_set("color_srgb", np.tile([1.055 * v ** (1 / 2.4) - .055 for v in BOARD] + [1.], len(_c.data)).astype(np.float32))
for p in house.data.polygons:   # the grain of the boards runs up the wall
    if house.data.materials[p.material_index] == trimw:
        for l in p.loop_indices: u = house.data.uv_layers.active.data[l]; u.uv = (u.uv[1], -u.uv[0])
log("skin", len(house.data.polygons), "faces")
bpy.ops.object.select_all(action="DESELECT"); house.select_set(True); bpy.context.view_layer.objects.active = house; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.separate(type="MATERIAL"); bpy.ops.object.mode_set(mode="OBJECT")
for o in list(bpy.context.selected_objects):   # only the boards are coloured by their points
    if o.data.materials[0] != trimw: o.data.color_attributes.remove(o.data.color_attributes["Col"])

# ------------------------------------------------------------------ helpers that work along a wall opening: s along the wall, t across it (+ = along n)
def bar(o, s0, s1, y0, y1, t0, t1, m, bevel=.004, seg=1, name="bar", ry=0):
    s, t = (s0 + s1) / 2, (t0 + t1) / 2; return box(name, abs(s1 - s0), y1 - y0, abs(t1 - t0), (o["ax"] + o["ux"] * s + o["nx"] * t, y0, o["az"] + o["uz"] * s + o["nz"] * t), m, ry=math.degrees(math.atan2(-o["uz"], o["ux"])) + ry, bevel=bevel, seg=seg)
def pt(o, s, y, t): return (o["ax"] + o["ux"] * s + o["nx"] * t, y, o["az"] + o["uz"] * s + o["nz"] * t)

# w_livE lets the sun of world.js through in stripes: slats 20 to 25 degrees off its line; with 40 they would lie along it and let it all in
# ---- windows: white slider in the outer half of the wall, blind in the inner half
#      (casing width inside, [(from, to, how far down 0..1, tilt in degrees)], which half has the insect screen)
WIN = {"w_livN": (0, [(0, 1, 1, 58)], 1), "w_livE": (0, [(0, 1, 1, 13)], 0), "w_livS": (0, [(0, 1, 1, 34)], 1), "w_longN": (.075, [(0, .5, .62, 26), (.5, 1, .0, 0)], 0), "w_longS": (.06, [(0, 1, .30, 48)], 1), "w_bedE": (0, [(0, 1, 1, 28)], 0), "w_bedN": (0, [(0, 1, 1, 60)], 1), "w_offS": (0, [(0, 1, .34, 44)], 0), "w_bath": (.045, [], 1)}
PITCH, STACK, RAIL, CURB = .043, .0042, .018, .250
def slats(o, s0, s1, down, tilt, live):
    d = -o["out"] or 1; tc = d * .041; top, H = o["y1"] - .058, o["y1"] - o["y0"] - .064; N = int((H - RAIL) / PITCH); full = N * PITCH; L = max(down * full, N * STACK); w = s1 - s0 - .012; parts = []; ry = math.degrees(math.atan2(-o["uz"], o["ux"])); a = -math.radians(tilt) * d
    cs = [(-.0245, 0), (0, .0032), (.0245, 0), (.0245, -.0022), (0, .0010), (-.0245, -.0022)]; bm = bmesh.new(); M = Matrix.Rotation(math.radians(ry), 4, "Z")
    for k in range(N):
        y = top - min((k + .5) * PITCH, L - (N - k - .5) * STACK); hung = (k + .5) * PITCH <= L - (N - k - .5) * STACK; e = a if hung else 0; ca, sa = math.cos(e), math.sin(e); rows = []
        for q in np.linspace(-w / 2, w / 2, 4 if live else 2): rows.append([bm.verts.new(M @ Vector((q, -(c * ca - v * sa), y + c * sa + v * ca))) for c, v in cs])
        [bm.faces.new((A[(i + 1) % 6], B[(i + 1) % 6], B[i], A[i])) for A, B in zip(rows, rows[1:]) for i in range(6)]   # the live ones get points in mid-window too: the light bake looks there for the sun
    uvbox(bm); c = pt(o, (s0 + s1) / 2, 0, tc); sl = from_bm("slats", bm, slat, c); sharp(sl, 25)
    rail = bar(o, s0 + .006, s1 - .006, top - L - RAIL, top - L - .002, tc - .024, tc + .024, slat, .004, 2); cords = []
    for q in ([.16, .5, .84] if w > 1.3 else [.18, .82]):
        for t in (-.0255, .0255): cords.append(bar(o, s0 + 6e-3 + q * w - .0011, s0 + 6e-3 + q * w + .0011, top - L - .004, top, tc + t - .0006, tc + t + .0006, slat, 0))
    bar(o, s0 + .004, s1 - .004, o["y1"] - .052, o["y1"] - .002, tc - .026, tc + .024, trim, .002); f = d * H2; bar(o, s0 - .012, s1 + .012, o["y1"] - .068, o["y1"] + .012, f, f + d * .012, trim, .004, 2, name="valance")
    q = s1 - .10 if d * 1 > 0 else s0 + .10; hang = top - .38 if down < .9 else o["y0"] + .12; cords_ = [tube("pull", [pt(o, q, top, f + d * .010), pt(o, q + .004, (top + hang) / 2, f + d * .012), pt(o, q, hang, f + d * .011)], .0013, trim, 4, res=2), lathe("tassel", [(.0, 0), (.007, .002), (.008, .012), (.0045, .03), (.0015, .036)], pt(o, q, hang - .034, f + d * .011), trim, 8)]
    if not live: still.extend([sl, rail, *cords])
    if live: ix("blind_" + o["id"][2:], sl, rail); pivot(bpy.data.objects["blind_" + o["id"][2:]], *pt(o, (s0 + s1) / 2, top, tc)); ix("cords_" + o["id"][2:], *cords); pivot(bpy.data.objects["cords_" + o["id"][2:]], *pt(o, (s0 + s1) / 2, top, tc))
glasses, screens, still = [], [], []
for o in opens:
    if o["kind"] != "window": continue
    s0, s1, y0, y1, d = o["s"], o["e"], o["y0"], o["y1"], -o["out"]; case, blinds, net = WIN[o["id"]]; m = (s0 + s1) / 2; F = .032
    for a, b in ((s0, s0 + F), (s1 - F, s1)): bar(o, a, b, y0, y1, -d * .056, d * .006, trim, 0)
    for a, b in ((y0, y0 + F), (y1 - F, y1)): bar(o, s0 + F - .002, s1 - F + .002, a, b, -d * .056, d * .006, trim, 0)
    for k, (a, b, t) in enumerate(((s0 + F, m + .018, -.034), (m - .018, s1 - F, -.012))):   # two sashes, one behind the other
        t0, t1 = d * (t - .010), d * (t + .010); G = .030
        for c, e in ((a - .002, a + G), (b - G, b + .002)): bar(o, c, e, y0 + F - .002, y1 - F + .002, t0, t1, trim, 0)
        for c, e in ((y0 + F - .002, y0 + F + G), (y1 - F - G, y1 - F + .002)): bar(o, a + G - .001, b - G + .001, c, e, t0 + d * .001, t1 - d * .001, trim, 0)
        glasses.append(picture("pane", b - a - 2 * G + .006, y1 - y0 - 2 * F - 2 * G + .006, glass, pt(o, (a + b) / 2, (y0 + y1) / 2, d * t), math.degrees(math.atan2(o["nx"] * d, o["nz"] * d))))
        if k == net: screens.append(picture("net", b - a, y1 - y0 - 2 * F, screen, pt(o, (a + b) / 2, (y0 + y1) / 2, -d * .050), math.degrees(math.atan2(o["nx"] * d, o["nz"] * d))))
    f = d * H2; bar(o, s0 - (case + .012 if case else -.001), s1 + (case + .012 if case else -.001), y0 - .020, y0 + .004, d * .004, f + d * (.030 if case else .012), trim, .004, 2, name="sill")
    if case:
        for a, b in ((s0 - case, s0 + .001), (s1 - .001, s1 + case)): bar(o, a, b, y0, y1, f - d * .004, f + d * .016, trim, .003, 2)
        bar(o, s0 - case - .006, s1 + case + .006, y1 - .001, y1 + case, f - d * .004, f + d * .016, trim, .003, 2); bar(o, s0 - case, s1 + case, y0 - .065, y0 - .018, f - d * .004, f + d * .012, trim, .004, 2)
    g = -d * H2   # a plain raised band around it outside, with a sloping sill
    for a, b, c, e in ((s0 - .09, s0 + .001, y0 - .02, y1 + .09), (s1 - .001, s1 + .09, y0 - .02, y1 + .09), (s0, s1, y1 - .001, y1 + .0895)): bar(o, a, b, c, e, g + d * .004, g - d * .018, trim, 0)
    bar(o, s0 - .11, s1 + .11, y0 - .06, y0 - .001, g + d * .05, g - d * .045, trim, .008, 2)
    for a, b, down, tilt in blinds: slats(o, s0 + a * (s1 - s0) + .004, s0 + b * (s1 - s0) - .004, down, tilt, o["id"] in ("w_livN", "w_livE", "w_livS"))
ix("blind_static", *still); bpy.data.objects["blind_static"]["name"] = "shell_blind"   # the rooms know it as shell_blind; the name in the file makes the bake light it by its points, like the ones that move
ix("glass_noshadow", *glasses); ix("glass_screens_noshadow", *screens)

# ---- door openings: jamb boards, casings, thresholds
def framed(o, top, wa, wb, proud=.018, extra_n=0):
    """wa / wb: casing width on the +n and -n side; extra_n widens the one nearest the start of the wall"""
    s0, s1, y0 = o["s"], o["e"], o["y0"]; J = .016
    f = H2 + .004   # the casings lie over the ends of the jamb boards, flush with their inner face, and the head board closes against the sides without a groove: a step of a millimetre or two is thinner than a pixel and drew dashed lines
    for a, b in ((s0 - .002, s0 + J), (s1 - J, s1 + .002)): bar(o, a, b, y0, top, -f, f, trim, 0)
    bar(o, s0 + J - .0005, s1 - J + .0005, top - J, top, -f, f, trim, 0); bar(o, s0 + .001, s1 - .001, top - .002, o["y1"] + .001, -H2 - .009, H2 + .009, trim, 0)
    for sg, w in ((1, wa), (-1, wb)):
        if not w: continue
        for a, b in ((s0 - w - extra_n, s0 + J + .0006), (s1 - J - .0006, s1 + w)): bar(o, a, b, y0 if y0 else 0, top + w * .999, sg * (H2 - .003), sg * (H2 + proud), trim, .003, 2)
        bar(o, s0 + J - .0024, s1 - J + .0024, top - J - .0006, top + w, sg * (H2 - .003), sg * (H2 + proud), trim, 0)
# wall 'mid' runs south, so its +n looks west (the long room) and -n east (the living room)
framed(O["o_wide"], 2.30, .085, .10, .022, .035); framed(O["o_din"], 2.16, .07, .09)
for k in ("d_hall", "d_bed", "d_office", "d_bath"): framed(O[k], 2.17 if k != "d_hall" else 2.18, .062, .062)
framed(O["d_front"], 2.045, .07 if O["d_front"]["out"] < 0 else .09, .09 if O["d_front"]["out"] < 0 else .07)
for k in ("d_office", "d_bed"): o = O[k]; bar(o, o["s"] + .016, o["e"] - .016, .158, .168, (-1 if o["w"] == "hallN" else 1) * -.066, (-1 if o["w"] == "hallN" else 1) * -.030, steel, .003)
o = O["d_front"]; bar(o, o["s"] + .016, o["e"] - .016, -.02, .012, -.075, .085, steel, .005, 2, name="threshold")
def cut(o, y):
    """off with everything below the floor: points down there catch light from outside and shine through the last centimetre"""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, y + .001 - o.matrix_world.translation.z), plane_no=(0, 0, 1), clear_inner=True); bm.to_mesh(o.data); bm.free(); return o
for k in ("o_wide", "o_din"): o = O[k]; cut(bar(o, o["s"] + .008, o["e"] - .008, -.10, CURB, .170, -.064, carpet, .070, 8, name="curb"), .16)   # a carpeted curb on the threshold, higher than the boards behind it and the wide ledge before it

# ---- doors: flush white slabs, brass knobs, open where the video shows them open
def knob(at, axis, m, r=.026, rose=.030):
    """axis: unit (x, z) out of the door"""
    ry = math.degrees(math.atan2(axis[0], axis[1])); q = lathe("knob", [(rose, 0), (rose, .004), (rose * .8, .008), (.010, .012), (.0095, .030), (r * .75, .036), (r, .048), (r * .92, .060), (r * .55, .067), (0, .069)], (0, 0, 0), m, 14); q.matrix_world = Matrix.Translation(P(*at)) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X"); return q
def leaf(hx, hz, yaw, w, y0, h, m=trim, kn=brass, name="leaf"):
    """a slab whose hinge edge stands at (hx, hz) and which runs along yaw (degrees, 0 = +z south, 90 = +x east)"""
    dx, dz = math.sin(math.radians(yaw)), math.cos(math.radians(yaw)); nx, nz = dz, -dx; at = lambda s, y, t: (hx + dx * s + nx * t, y, hz + dz * s + nz * t); L = [box(name, .036, h, w, at(w / 2, y0, 0), m, ry=yaw, bevel=.003, seg=2)]
    for t in (1, -1): L.append(knob(at(w - .065, y0 + .97, t * .017), (nx * t, nz * t), kn))
    for y in (.18, h - .2) if h < 2.02 else (.18, h / 2, h - .2): L.append(cyl("hinge", .0055, .085, at(-.004, y0 + y, .019), kn, n=8, bevel=0)); L.append(cyl("hinge", .0055, .085, at(-.004, y0 + y, -.019), kn, n=8, bevel=0))
    return L
b, f = O["d_bed"], O["d_office"]; x = lambda o, s: o["ax"] + s
leaf(x(b, b["s"]) + .040, -1.6 - .085, 180 - 3, .80, .172, 1.985); leaf(x(f, f["e"]) - .040, .6 + .085, 2, .80, .172, 1.985); leaf(-7.6 - .085, -1.6 + .1 + .040, -90 + 9, .75, .165, 1.99)
# front door: hinged on its south edge as in the video (knob to the north), swings out onto the porch
o = O["d_front"]; hz = o["az"] + o["e"] - .020; hx = 6.598; sl = leaf(hx, hz, 180, .861, .014, 2.013, kn=steel, name="door")
for t in (1, -1): q = lathe("bolt", [(.030, 0), (.030, .006), (.024, .013), (0, .014)] if t > 0 else [(.026, 0), (.026, .008), (.022, .012), (0, .013)], (0, 0, 0), steel, 18); q.matrix_world = Matrix.Translation(P(hx + t * .018, 1.17, hz - .793)) @ Matrix.Rotation(math.radians(90 * t), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X"); sl.append(q)
for a, b, y0, y1 in ((o["s"] + .015, o["s"] + .034, .012, 2.03), (o["e"] - .034, o["e"] - .015, .012, 2.03), (o["s"] + .03, o["e"] - .03, 2.012, 2.031)): box("stop", .022, y1 - y0, b - a, (hx - .031, y0, o["az"] + (a + b) / 2), trim, bevel=.002, seg=1)
sl.append(box("turn", .006, .030, .008, (hx - .036, 1.155, hz - .793), steel, bevel=.002)); fd = ix("front_door", *sl); pivot(fd, hx, 0, hz)
# broom closet in the kitchen's west wall
for a, c, y0, y1 in ((4.44, 4.505, .16, 2.21), (5.295, 5.36, .16, 2.21), (4.44, 5.36, 2.155, 2.2205)): box("bc", .016, y1 - y0, c - a, (-4.923, y0, (a + c) / 2), trim, bevel=.005)
box("bcdoor", .016, 1.98, .782, (-4.9265, .170, 4.90), trim, bevel=.003); knob((-4.918, 1.12, 4.575), (1, 0), steel)

# ---- beams: deep red-brown, east-west about a metre apart, a ridge beam and plates along the walls
bz = [R["movement"]["z0"] + .3 + k * .95 for k in range(6)] + [R["dining"]["z0"] + .3 + k * .95 for k in range(5)]; BB = [(-4.931, -.069, 2.79, 2.96, z - .05, z + .05) for z in bz] + [(-2.56, -2.44, 2.805, 2.96, -4.931, 5.531)]
BB += [(-4.931, -4.885, 2.815, 2.96, -4.931, 5.531), (-.115, -.069, 2.815, 2.96, -4.931, 5.531), (-4.931, -.069, 2.8255, 2.96, -4.931, -4.89), (-4.931, -.069, 2.8255, 2.96, 5.49, 5.531)]
bo = union("beams", BB, lambda c, n: None if c[1] > 2.95 else beam, fan=False)
for p in bo.data.polygons:   # the grain runs along the wood, on the ridge and the plates too
    v = np.array([tuple(bo.data.vertices[i].co) for i in p.vertices]); d = np.ptp(v, 0)
    if d[1] > d[0] and d[1] > d[2]:
        for l in p.loop_indices: u = bo.data.uv_layers.active.data[l]; u.uv = (u.uv[1], u.uv[0]) if abs(p.normal.z) > .5 else u.uv
mod(bo, "BEVEL", width=.006, segments=1, limit_method="ANGLE")
for z in bz:   # their tails under the eaves
    for x0, x1 in ((.069, .46), (-5.46, -5.069)): box("tail", x1 - x0, .15, .095, ((x0 + x1) / 2, 2.80, z), beam, bevel=.005, seg=1)

# ---- the living room's west wall: boards with slim battens above a ledge, painted block below; the ledges you step up on
ob = O["o_wide"]; od = O["o_din"]; X = H2
def shade(z, y0, y1):
    """the soft shadow a batten throws on the board beside it, on the side one sees coming in from the front door: 20 mm, darkest at the batten, gone at its far edge"""
    bm = bmesh.new(); c = bm.loops.layers.color.new("Col"); L = ((.0, .20), (.007, .27), (.013, .70), (.020, 1.)); V = [[bm.verts.new(P(X + .0007 - .015 * d, y, z + d)) for y in (y0, y1)] for d, _ in L]
    for i in range(3):
        for l in (q := bm.faces.new((V[i][0], V[i][1], V[i + 1][1], V[i + 1][0]))).loops: k = L[i if l.vert in V[i] else i + 1][1]; l[c] = (*[1.055 * (v * k) ** (1 / 2.4) - .055 for v in BOARD], 1)
    bm.normal_update(); [q.normal_flip() for q in bm.faces if q.normal.x < 0]; uvbox(bm); return from_bm("shade", bm, trimw, smooth=False)
def battens(z0, z1, y0, y1, off=.14, step=.285):   # the same white paint as the boards; what one sees of them is their depth
    z = z0 + off
    while z < z1 - .03: tint(box("batten", .018, y1 - y0, .021, (X + .0085, y0, z), None, bevel=.0015, seg=1), BOARD, trimw); shade(z + .0104, y0, y1); z += step
z_n0, z_n1 = -4.53, ob["az"] + ob["s"] - .137; z_a0, z_a1 = ob["az"] + ob["e"] + .102, od["az"] + od["s"] - .092; z_b0, z_b1 = od["az"] + od["e"] + .092, 3.33
battens(z_n0, z_n1, 1.152, 2.462, .10, .13); battens(z_a0, z_a1, 1.152, 2.462, .15); battens(z_b0, 1.72, 1.152, 2.462, .058, .092); battens(1.72, z_b1, 2.315, 2.462, .10);   # the glass-front cabinet covers the rest
battens(ob["az"] + ob["s"], ob["az"] + ob["e"], 2.402, 2.462, .15); battens(od["az"] + od["s"], od["az"] + od["e"], 2.252, 2.462, .15)
box("crown", .022, .038, 7.86, (X + .010, 2.4615, -.60), trim, bevel=.006)
for a, b, dp in ((z_n0, z_n1, .115), (z_a0, z_a1, .075), (z_b0, z_b1, .075)): box("ledge", dp, .034, b - a, (X + dp / 2 - .002, 1.128, (a + b) / 2), trim, bevel=.007, seg=2); box("ledge2", .018, .045, b - a, (X + .008, 1.084, (a + b) / 2), trim, bevel=.004)
for s in PLAN["steps"]:
    x1 = s["x1"]; w = x1 + .05; q = box("step", w, s["y"] + .14, s["z1"] - s["z0"], ((x1 - .05) / 2, -.14, (s["z0"] + s["z1"]) / 2), carpet, bevel=.105, seg=9)
    v = np.array([tuple(p.co) for p in q.data.vertices]); jig = rng.normal(0, 1, 3)
    for p in q.data.vertices: p.co.z += .003 * math.sin(p.co.y * 7 + jig[0]) * (p.co.z > .17)
    cut(q, 0)

# ---- baseboards, the grey half wall with its cap in the hall, sockets and switches
def base(id, side, gaps, h=.075, d=.012):
    r = R[id]; a, b = (r["z0"], r["z1"]) if side in "we" else (r["x0"], r["x1"]); a += H2; b -= H2; at = a; inw = {"w": r["x0"] + H2, "e": r["x1"] - H2, "n": r["z0"] + H2, "s": r["z1"] - H2}[side]; sg = 1 if side in "wn" else -1
    for g0, g1 in sorted(gaps) + [(b, b)]:
        if g0 - at > .02:
            L, m, c = g0 - at, (g0 + at) / 2, inw + sg * (d / 2 - .001); box("base", *((d, h, L) if side in "we" else (L, h, d)), (c, r["y"], m) if side in "we" else (m, r["y"], c), trim, bevel=.004, seg=1)
        at = max(at, g1)
c = .064
base("living", "n", []); base("living", "e", [(1.2 - .07, 2.1 + .07)]); base("living", "s", []); base("office", "n", [(-7.45 - c, -6.6 + c)]); base("office", "e", []); base("office", "s", []); base("office", "w", []); base("bedroom", "n", []); base("bedroom", "w", []); base("bedroom", "e", []); base("bedroom", "s", [(-7.35 - c, -6.5 + c)])
base("hall", "n", [(-7.35 - c, -6.5 + c)]); base("hall", "s", [(-7.45 - c, -6.6 + c)]); base("hall", "w", [(-1.5 - c, -.7 + c)]); base("hall", "e", [(-1.35 - c, -.45 + c)]); base("bathroom", "n", []); base("bathroom", "s", []); base("bathroom", "e", [(-1.5 - c, -.7 + c)])
for a, b in ((-1.53, -1.35 - .062), (-.45 + .062, .53)): box("cap", .052, .026, b - a, (-5.07 - .024, 1.158, (a + b) / 2), trim, bevel=.006)
iv = (.62, .55, .40)
def plate(x, y, z, yaw, kind="out", col=iv):
    """a cover plate looking along yaw; kind out | switch | thermo"""
    M = Matrix.Translation(P(x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"); L = [(box("plate", .072, .116, .007, (0, 0, 0), None, bevel=.003, base=False), (0, 0, 0), col)]
    if kind == "switch": L += [(box("tg", .010, .024, .016, (0, 0, 0), None, bevel=.002, base=False, seg=1), (0, -.006, .003), (.12, .10, .08))]
    if kind == "out": L += [(box("so", .034, .028, .004, (0, 0, 0), None, bevel=.0015, base=False, seg=1), (0, -.0035, s * .020), (.50, .44, .31)) for s in (1, -1)] + [(box("sl", .003, .009, .002, (0, 0, 0), None, bevel=0, base=False), (q * .007, -.0058, s * .020 + .002), (.03, .03, .03)) for s in (1, -1) for q in (1, -1)]
    for b, off, cc in L: b.matrix_world = M @ Matrix.Translation(off); tint(b, cc)
plate(6.527, 1.19, .93, -90, "switch"); plate(.62, .47, -4.527, 0); plate(4.72, .42, 3.327, 180); plate(6.527, .40, 2.75, -90); plate(-.073, 1.33, -.30, -90); plate(-.073, 1.50, .30, -90, "switch"); plate(-.92, 1.36, -4.927, 0); plate(-1.05, 1.32, 5.527, 180); plate(-5.073, 1.42, -1.47, -90); plate(-7.62, 1.36, .673, 0, "switch"); plate(-6.3, .48, 4.927, 180); plate(-8.7, .48, 4.927, 180); plate(-6.36, 1.36, -1.673, 180, "switch"); plate(-7.9, .47, -6.927, 0); plate(-5.073, .47, -4.6, -90); plate(-4.927, 1.40, -.30, 90, "switch"); plate(-7.8, 1.45, .527, 180)
box("remote", .012, .10, .045, (-.077, 1.63, .30), trim, bevel=.004)
for p, rz_ in (((-4.930, 2.52, -.32), -90), ((-6.1, 2.401, -.9), 180)): q = lathe('smoke', [(0, 0), (.058, 0), (.060, .012), (.052, .026), (.020, .032), (0, .032)], (0, 0, 0), trim, 20); q.matrix_world = Matrix.Translation(P(*p)) @ (Matrix.Rotation(math.radians(90), 4, 'Y') if rz_ == -90 else Matrix.Rotation(math.pi, 4, 'X'))
# the old through-the-wall cooler: living_n has the inside of it
box("acout", .30, .44, .66, (6.6 + .07 + .13, 1.395, -3.30), trim, bevel=.012)

# ------------------------------------------------------------------ outside
def slab(name, x0, x1, z0, z1, y, h, m, bevel=.01): return box(name, x1 - x0, h, z1 - z0, ((x0 + x1) / 2, y, (z0 + z1) / 2), m, bevel=bevel, seg=1)
def flat(x0, x1, z0, z1, y, skip=""):   # flat roof: soffit slab, gravel on top, a fascia board with a metal drip edge
    slab("soffit", x0 + .02, x1 - .02, z0 + .02, z1 - .02, y, .13, trim, 0); slab("gravel", x0 + .05, x1 - .05, z0 + .05, z1 - .05, y + .125, .025, gravel, 0)
    for k, (a, b, c, e) in dict(w=(x0, x0 + .032, z0, z1), e=(x1 - .032, x1, z0, z1), n=(x0 + .031, x1 - .031, z0, z0 + .032), s=(x0 + .031, x1 - .031, z1 - .032, z1)).items():
        if k not in skip: slab("fascia", a, b, c, e, y - .045, .215, trim, .005); g = .009; tint(slab("drip", a - g, b + g, c - g, e + g, y + .165, .02, None, .003), (.30, .27, .24))
flat(.071, 7.05, -5.05, 3.85, 2.615, "w"); flat(-11.35, -5.071, -7.45, 5.45, 2.515, "e")
# porch roof carried on two slim posts
flat(6.62, 8.02, .12, 3.18, 2.44, "w"); PX = 7.72   # the ceiling runs into the wall, or sky light falls through the gap between
for z in (.30, 3.0): box("post", .09, 2.47, .09, (PX, -.02, z), trim, bevel=.006)
box("lintel", .09, .10, 2.79, (PX, 2.345, 1.65), trim, bevel=.006)
# low gable over the tall middle
yr, ye, xe = 3.60, 3.075, 3.02; bm = bmesh.new(); gz = (-5.069, 5.669)
A = [[bm.verts.new(P(-2.5 + x, y, z)) for x, y in ((-2.56, 3.05), (2.56, 3.05), (2.56, 3.12), (0, yr - .02), (-2.56, 3.12))] for z in gz]; bm.faces.new(A[0]); bm.faces.new(A[1][::-1]); [bm.faces.new((A[0][i], A[1][i], A[1][(i + 1) % 5], A[0][(i + 1) % 5])) for i in range(5)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); uvbox(bm); from_bm("gable", bm, stucco, smooth=False)
sl_ = math.atan2(yr - ye, xe); Ls = math.hypot(xe, yr - ye)
for sg in (1, -1):
    c = (-2.5 + sg * xe / 2, (yr + ye) / 2, .3); box("roof", Ls + .02, .10, 11.70, c, trim, rz=sg * -math.degrees(sl_), bevel=.006, base=False); q = box("shingle", Ls + .03, .022, 11.72, (c[0] + sg * math.sin(sl_) * .058, c[1] + math.cos(sl_) * .058, .3), gravel, rz=sg * -math.degrees(sl_), bevel=.004, base=False)
tint(box("ridgecap", .16, .03, 11.74, (-2.5, yr + .052, .3), None, bevel=.012), (.33, .28, .24))
for z in (-5.55, 6.15): box("ridgeend", .12, .15, .95, (-2.5, yr - .20, z + (.42 if z < 0 else -.42)), beam, bevel=.005)
# flue, vent pipes and a swamp cooler on the roof
cyl("flue", .085, .95, (5.75, 2.75, -3.85), steel, n=20); lathe("cowl", [(.09, 0), (.14, .02), (.14, .09), (.05, .15), (0, .16)], (5.75, 3.72, -3.85), steel, 20); cyl("vent", .035, .4, (-9.3, 2.65, -.4), steel, n=12); cyl("vent", .03, .3, (-4.2, 3.2, 2.2), steel, n=12)
tint(box("cooler", .80, .78, .80, (-7.6, 2.72, 1.6), None, bevel=.02), (.52, .47, .39)); [tint(box("louv", .70, .012, .03, (-7.6, 2.80 + k * .05, 1.6 + sg * .402), None, rx=0, bevel=.002, seg=1), (.36, .32, .26)) for k in range(12) for sg in (1, -1)]; [tint(box("foot", .82, .06, .06, (-7.6, 2.66, 1.6 + d), None, bevel=.004), (.25, .20, .16)) for d in (-.3, .3)]
# concrete porch with a scored line, doormat, stepping stones
for a, b in ((.32, 1.645), (1.655, 2.98)): slab("porch", 6.672, 7.90, a, b, -.16, .14, conc, .014)
tint(box("mat_rug", .46, .014, .78, (7.02, -.0205, 1.65), None, bevel=.006), (.30, .19, .10)); [tint(box("matline", .47, .004, .035, (7.02, -.0068, 1.65 + d), None, bevel=0), (.12, .10, .09)) for d in (-.33, .33)]
for k, (px, pz) in enumerate(((8.45, 1.55), (9.15, 1.85), (9.85, 1.62))): bpy.context.view_layer.update(); s = cyl("stone", .30, .06, (px, -.135, pz), conc, n=9, ry=k * 37, bevel=.012); [setattr(v, "co", Vector((v.co.x * (1 + .10 * math.sin(3 * math.atan2(v.co.y, v.co.x) + k)), v.co.y * (.85 + .1 * math.cos(k)), v.co.z))) for v in s.data.vertices]
# gravel edge around the walls: a thin bed, loose pebbles, a border of bigger stones
def rock(name, n, spots, r0, r1, cols, seed):
    g = np.random.default_rng(seed); bm = bmesh.new(); cl = bm.loops.layers.color.new("Col")
    for k in range(n):
        x, y, z = spots(g); r = g.uniform(r0, r1); t = bmesh.new(); bmesh.ops.create_icosphere(t, subdivisions=1, radius=1); M = Matrix.Translation(P(x, y, z)) @ Matrix.Rotation(g.uniform(0, 6.3), 4, "Z") @ Matrix.Diagonal((r * g.uniform(.8, 1.3), r * g.uniform(.7, 1.1), r * g.uniform(.45, .8), 1)); vs = [bm.verts.new(M @ (v.co * g.uniform(.86, 1.12))) for v in t.verts]; c = np.array(cols[g.integers(len(cols))]) * g.uniform(.7, 1.15); c = [12.92 * q if q < .0031 else 1.055 * q ** (1 / 2.4) - .055 for q in c]
        for f in t.faces:
            q = bm.faces.new([vs[v.index] for v in f.verts])
            for l in q.loops: l[cl] = (*c, 1)
        t.free()
    uvbox(bm); o = from_bm(name, bm, props); return o
edges = [((6.67, -4.67), (6.67, .30)), ((6.67, 3.0), (6.67, 3.47)), ((6.67, 3.47), (.07, 3.47)), ((.07, 3.47), (.07, 5.67)), ((.07, 5.67), (-5.07, 5.67)), ((-5.07, 5.07), (-9.67, 5.07)), ((-9.67, 5.07), (-9.67, .67)), ((-9.67, .67), (-10.97, .67)), ((-10.97, .67), (-10.97, -1.67)), ((-10.97, -1.67), (-9.47, -1.67)), ((-9.47, -1.67), (-9.47, -7.07)), ((-9.47, -7.07), (-4.93, -7.07)), ((-4.93, -7.07), (-4.93, -5.07)), ((-4.93, -5.07), (.07, -5.07)), ((.07, -4.67), (6.67, -4.67))]
def nout(a, b):
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); dx, dz = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dz); n = (-dz / L, dx / L); return n if not any(r["x0"] - .1 < m[0] + n[0] * .3 < r["x1"] + .1 and r["z0"] - .1 < m[1] + n[1] * .3 < r["z1"] + .1 for r in R.values()) else (-n[0], -n[1])
beds = []
for a, b in edges:
    n = nout(a, b); GW = .55; x0, x1 = sorted((a[0], b[0])); z0, z1 = sorted((a[1], b[1])); g = (min(x0, x0 + n[0] * GW), max(x1, x1 + n[0] * GW), min(z0, z0 + n[1] * GW), max(z1, z1 + n[1] * GW)); beds.append((g[0], g[1], -.2, -.082, g[2], g[3]))
union("bed", beds, lambda c, n: gravel if n[1] >= 0 else None); lens = np.array([math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in edges]); tan = [(.42, .33, .25), (.35, .28, .22), (.50, .42, .34), (.30, .22, .17), (.46, .34, .26)]
def on_bed(g): k = g.choice(len(edges), p=lens / lens.sum()); a, b = edges[k]; t = g.random(); n = nout(a, b); d = g.uniform(.05, .54); return a[0] + (b[0] - a[0]) * t + n[0] * d, -.082, a[1] + (b[1] - a[1]) * t + n[1] * d
def on_rim(g): k = g.choice(len(edges), p=lens / lens.sum()); a, b = edges[k]; t = g.random(); n = nout(a, b); d = .55 + g.uniform(-.03, .05); return a[0] + (b[0] - a[0]) * t + n[0] * d, -.085, a[1] + (b[1] - a[1]) * t + n[1] * d
rock("pebbles", 170, on_bed, .014, .032, tan, 3); rock("border", 250, on_rim, .05, .10, tan, 4)
# a bench under the window, looking out east
def bench():
    x, z = 7.02, -.62; L = []
    for k in range(4): L.append(box("b", .098, .030, 1.35, (x - .16 + k * .107, .34, z), wood, bevel=.006))
    for k in range(3): L.append(box("bb", .024, .085, 1.35, (x - .245 - .03 * k, .50 + k * .115, z), wood, rz=-14, bevel=.006))
    for s in (-.52, .52): L += [box("leg", .05, .45, .05, (x + .17, -.10, z + s), wood, bevel=.005), box("leg", .05, .93, .05, (x - .235, -.10, z + s), wood, rz=-7, bevel=.005), box("rail", .46, .06, .035, (x - .02, .275, z + s), wood, bevel=.004), box("arm", .48, .028, .07, (x - .02, .56, z + s * 1.17), wood, bevel=.008), box("armp", .04, .25, .04, (x + .17, .33, z + s * 1.17), wood, bevel=.004)]
    return ix("bench", *L)
bench(); tint(box("cush", .40, .05, .40, (7.03, .369, -.39), None, bevel=.022, seg=4), (.55, .10, .05)); bpy.data.objects["cush"].rotation_euler.z = .12
# pots
terra = (.44, .17, .085)
def pot(x, z, r, h, col, y=-.02): tint(lathe("pot", [(0, 0), (r * .66, 0), (r * .70, .01), (r * .777, h * .27), (r * .853, h * .535), (r * .93, h * .80), (r * 1.06, h * .81), (r * 1.08, h), (r * .95, h), (r * .92, h * .88), (0, h * .88)], (x, y, z), None, 28), col); tint(cyl("soil", r * .90, .01, (x, y + h * .87, z), None, n=20, bevel=0), (.10, .07, .05)); return y + h * .88
def agave(x, y, z, n, L, col, seed, up=.5):
    g = np.random.default_rng(seed); bm = bmesh.new()
    for k in range(n):
        a = k * 2.39996 + g.uniform(-.1, .1); q = k / n; el = up + (1.35 - up) * q + g.uniform(-.06, .06); l = L * (1 - .45 * q) * g.uniform(.9, 1.08); wd = .10 * l + .012; rows = []
        for i in range(7):
            t = i / 6; r = l * (t * math.cos(el) + .10 * t * t); hh = l * (t * math.sin(el) - .10 * t * t); w = wd * (1 - t) ** .6 * (.75 + .9 * t * (1 - t)); c = (math.cos(a) * (r + .01), math.sin(a) * (r + .01), hh); s = (-math.sin(a), math.cos(a)); rows.append([bm.verts.new((c[0] + s[0] * w * e, c[1] + s[1] * w * e, c[2] + abs(e) * w * .35 + dz)) for e, dz in ((-1, 0), (0, -.006), (1, 0), (0, .008))])
        for i in range(6): [bm.faces.new((rows[i][j], rows[i][(j + 1) % 4], rows[i + 1][(j + 1) % 4], rows[i + 1][j])) for j in range(4)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); uvbox(bm); return tint(from_bm("agave", bm, props, (x, y, z)), col)
def cactus(x, y, z, r, h, col, ribs=11):
    bm = bmesh.new(); rows = []; n = ribs * 4
    for i in range(12): t = i / 11; rr = r * (math.sin(min(1, t * 3.2) * 1.571) * .22 + .78) * math.sqrt(max(0, 1 - max(0, (t - .72) / .28) ** 2)) + .001; rows.append([bm.verts.new((rr * (1 + .10 * math.cos(ribs * a)) * math.cos(a), rr * (1 + .10 * math.cos(ribs * a)) * math.sin(a), t * h)) for a in np.linspace(0, 6.28319, n, endpoint=False)])
    for i in range(11): [bm.faces.new((rows[i][j], rows[i][(j + 1) % n], rows[i + 1][(j + 1) % n], rows[i + 1][j])) for j in range(n)]
    uvbox(bm); return tint(from_bm("cactus", bm, props, (x, y, z)), col)
P1 = [(7.10, .52, .17, .30), (7.40, .50, .11, .19), (6.90, 2.75, .20, .36), (7.27, 2.84, .13, .22), (6.84, 2.42, .09, .15)]
ys = [pot(*p, c) for p, c in zip(P1, (terra, (.10, .28, .30), terra, (.55, .48, .38), terra))]
agave(7.10, ys[0], .52, 19, .30, (.13, .22, .13), 1); cactus(7.40, ys[1] - .01, .50, .070, .20, (.10, .19, .08)); agave(6.90, ys[2], 2.75, 24, .40, (.20, .28, .22), 2, .7); cactus(7.27, ys[3] - .01, 2.84, .085, .17, (.13, .22, .10), 13); agave(6.84, ys[4], 2.42, 16, .10, (.24, .27, .17), 3)
# watering can: spout along +z before it is turned; its origin is where the hand closes around the handle
cx, cy, cz = 7.53, -.02, 2.80; zinc = (.34, .40, .38); can = [lathe("can", [(0, 0), (.074, 0), (.078, .006), (.070, .125), (.073, .131), (.066, .133), (.062, .110), (0, .110)], (cx, cy, cz), None, 28), tube("spout", [(cx, cy + .035, cz + .068), (cx, cy + .085, cz + .15), (cx, cy + .165, cz + .235)], .0105, None, 10), tube("handle", [(cx, cy + .128, cz - .066), (cx, cy + .142, cz - .110), (cx, cy + .095, cz - .128), (cx, cy + .038, cz - .112), (cx, cy + .022, cz - .072)], .0075, None, 8), tube("bow", [(cx, cy + .128, cz - .062), (cx, cy + .178, cz - .01), (cx, cy + .128, cz + .060)], .0055, None, 8)]
rose = lathe("rose", [(.009, 0), (.026, .024), (.027, .028), (0, .031)], (0, 0, 0), None, 18); rose.matrix_world = Matrix.Translation(P(cx, cy + .160, cz + .230)) @ Matrix.Rotation(math.radians(48), 4, "X"); [tint(q, zinc) for q in can]; tint(rose, (.42, .27, .10)); ix("can", *can, rose); o = bpy.data.objects["can"]; pivot(o, cx, cy + .095, cz - .128); o.rotation_euler.z = math.pi / 2
# coiled hose on its hanger, a tap
hc = (6.72, .82, -1.62); tint(tube("hose", [(hc[0] + .03 + .055 * (k % 7) / 7, hc[1] + (.20 + .013 * math.sin(k * 1.9)) * math.sin(k * math.pi / 4) - .03 * math.cos(k * .7) ** 2, hc[2] + (.19 + .013 * math.cos(k * 1.3)) * math.cos(k * math.pi / 4)) for k in range(58)] + [(6.80, .45, -1.86), (6.86, .0, -1.98), (6.98, -.066, -2.12), (7.12, -.068, -2.45), (7.02, -.068, -2.78)], .0095, None, 6, res=2), (.055, .16, .075)); box("hanger", .13, .05, .10, (6.73, .98, -1.62), steel, bevel=.01); tube("tap", [(6.67, .42, -2.02), (6.74, .42, -2.02), (6.765, .40, -2.02), (6.768, .355, -2.02)], .012, brass, 8); cyl("valve", .028, .008, (6.735, .445, -2.02), brass, n=12)
# lamp by the door, wind chime under the porch roof
tint(box("lampb", .05, .16, .10, (6.696, 1.72, .72), None, bevel=.01), (.06, .055, .05)); lamp = mat("porch_glass", (.85, .74, .55), .35, emit=(1., .72, .38, .02)); ix("porch_lamp", lathe("lamp", [(0, 0), (.045, .004), (.062, .06), (.060, .13), (.040, .165), (0, .17)], (6.765, 1.715, .72), lamp, 20))
CH = (7.50, 2.44, 2.86); ch = [tint(cyl("cd", .065, .014, (CH[0], CH[1] - .20, CH[2]), None, n=24, bevel=.004), (.20, .11, .055)), tint(tube("cs", [CH, (CH[0], CH[1] - .19, CH[2])], .0016, None, 4), (.3, .27, .22)), tint(cyl("cp", .022, .012, (CH[0], CH[1] - .47, CH[2]), None, n=16, bevel=.003), (.20, .11, .055)), tint(tube("cs2", [(CH[0], CH[1] - .20, CH[2]), (CH[0], CH[1] - .78, CH[2])], .0012, None, 4), (.3, .27, .22)), tint(box("sail", .002, .10, .05, (CH[0], CH[1] - .86, CH[2]), None, bevel=.0008, seg=1), (.05, .25, .27))]
ix("chime", *ch); pivot(bpy.data.objects["chime"], *CH)
for k in range(6): a = k * math.pi / 3; l = .34 + .035 * k; px, pz = CH[0] + .050 * math.cos(a), CH[2] + .050 * math.sin(a); t = cyl("t", .0085, l, (px, CH[1] - .26 - l, pz), steel, n=10, bevel=.001); s = tube("ts", [(px, CH[1] - .20, pz), (px, CH[1] - .262, pz)], .001, steel, 4); ix(f"chime_{k}", t, s); pivot(bpy.data.objects[f"chime_{k}"], px, CH[1] - .20, pz)

def lean():   # no picture, no texture coordinates to store: corners share their points
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o.data.uv_layers and not any(n.type == "TEX_IMAGE" for m in o.data.materials if m for n in m.node_tree.nodes): o.data.uv_layers.active.data.foreach_set("uv", np.zeros(2 * len(o.data.loops), np.float32))

if __name__ == "__main__":
    lean(); finish(quality=58)
    if "preview" in sys.argv: preview(BUILD / "shell.png", (3.4, 1.6, .6), (1.4, .9, -4), 74)
