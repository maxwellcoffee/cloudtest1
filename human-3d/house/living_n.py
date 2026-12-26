"""The north half of the living room: Christmas tree, cobble fireplace with stove and FEEL sign, music corner, craft mat.

Run: bash $S/run.sh v/bin/python -u .../house/living_n.py            (export)
     ... living_n.py draft groups=stone,stove cams=fire,wide size=360x480 samples=12   (pictures only, into $LN_OUT)
"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kit import *
import things as TH
from PIL import Image as PI, ImageDraw, ImageFilter
from scipy.ndimage import zoom, gaussian_filter
ARG = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a); DRAFT = "draft" in sys.argv; WANT = ARG.get("groups", "").split(",") if ARG.get("groups") else None
start("living_n"); rnd = np.random.default_rng(11); hexc = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]); lin = lambda c: tuple(np.where(np.asarray(c) <= .04045, np.asarray(c) / 12.92, ((np.asarray(c) + .055) / 1.055) ** 2.4)); LH = lambda h: lin(hexc(h))

# ================================================================ helpers
def raw(name, V, F, m, uv=None, col=None, smooth=True):
    """mesh from house points; uv and col (sRGB) per vertex"""
    V = np.asarray(V, float); me = bpy.data.meshes.new(name); me.from_pydata(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], [list(map(int, f)) for f in F]); li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li)
    ul = me.uv_layers.new(name="UVMap")                                # always there, or joining would drop the others
    if uv is not None: ul.data.foreach_set("uv", np.asarray(uv, np.float32)[li].ravel())
    if col is not None: a = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); c = np.ones((len(li), 4), np.float32); c[:, :3] = np.asarray(col, np.float32)[li]; a.data.foreach_set("color_srgb", c.ravel())
    if smooth: me.shade_smooth()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.data.materials.append(m); return o
def wire(name, pts, q, m, n=3, res=2):
    """a thin cord with few sides, for the many that nobody looks at closely"""
    p = np.array(pts, float); k = len(p); t = np.linspace(0, k - 1, (k - 1) * res + 1); i = np.clip(t.astype(int), 0, k - 2); f = (t - i)[:, None]; g = lambda j: p[np.clip(j, 0, k - 1)]; p = .5 * (2 * g(i) + (g(i + 1) - g(i - 1)) * f + (2 * g(i - 1) - 5 * g(i) + 4 * g(i + 1) - g(i + 2)) * f ** 2 + (3 * g(i) - g(i - 1) - 3 * g(i + 1) + g(i + 2)) * f ** 3)
    d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; a = np.cross(d, np.where(np.abs(d[:, 1:2]) > .9, [[1., 0, 0]], [[0, 1., 0]])); a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9; b = np.cross(d, a); V = [p[j] + q * (a[j] * math.cos(h) + b[j] * math.sin(h)) for j in range(len(p)) for h in np.arange(n) * 2 * math.pi / n]; return raw(name, V, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(p) - 1) for i in range(n)], m)
def fur(name, base, count, length, m, seed=1, droop=.5, width=.0035):
    """tapered hairs over a mesh, one triangle each, lit like the skin they stand on"""
    g = np.random.default_rng(seed); me = base.data; me.calc_loop_triangles(); W = base.matrix_world; tr = np.array([[tuple(W @ me.vertices[i].co) for i in t.vertices] for t in me.loop_triangles]); nn = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0]); A = np.linalg.norm(nn, axis=1); up = nn / A[:, None]; k = g.choice(len(tr), count, p=A / A.sum()); c = g.random((count, 2)); f = c.sum(1) > 1; c[f] = 1 - c[f]
    p = tr[k, 0] + c[:, :1] * (tr[k, 1] - tr[k, 0]) + c[:, 1:] * (tr[k, 2] - tr[k, 0]); n = up[k]; d = n + g.normal(0, droop, (count, 3)) + np.array([0, 0, -.35]); d /= np.linalg.norm(d, axis=1)[:, None]; s = np.cross(d, n + g.normal(0, .3, (count, 3))); s /= np.linalg.norm(s, axis=1)[:, None]; L = length * (.6 + .8 * g.random((count, 1))); p = p - n * length * .15
    v = np.stack([p - s * width / 2, p + s * width / 2, p + d * L], 1).reshape(-1, 3); i = np.arange(count) * 3; o = raw(name, np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1), np.stack([i, i + 1, i + 2], 1), m); nr = np.repeat(n, 3, 0) + .35 * g.normal(0, 1, (count, 3)).repeat(3, 0); nr /= np.linalg.norm(nr, axis=1)[:, None]; o.data.normals_split_custom_set_from_vertices(nr.tolist()); return o
def fbm(h, w, base=4, oct=6, seed=0, gain=.55):
    """noise that tiles, mean 0, about -1..1"""
    r = np.random.default_rng(seed); out = np.zeros((h, w)); a = 1.
    for k in range(oct):
        n = min(base * 2 ** k, h // 2, w // 2); g = r.normal(0, 1, (n, n)); g = np.pad(g, 2, mode="wrap"); z = zoom(g, (h / n, w / n), order=3 if n < 64 else 1, mode="nearest"); oy, ox = int(2 * h / n), int(2 * w / n); out += a * z[oy:oy + h, ox:ox + w]; a *= gain
    return out / out.std() / 2.2
def normal_from(hgt, k):
    gx, gy = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * k, (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * k; n = np.stack([-gx, -gy, np.ones_like(gx)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5
def pbr(name, img=None, nrm=None, nscale=1., nstr=1., rough=.8, metal=0., rimg=None, two=False, tcol=False):
    """like mat(), but the normal map tiles on its own scale"""
    m = mat(name, rough=rough, metal=metal, two=two); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    if img: t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if nrm:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = nrm; uv = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (*((nscale, nscale) if np.isscalar(nscale) else nscale), 1); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nstr
        nt.links.new(uv.outputs["UV"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); nt.links.new(t.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m
def rect(o, r, flip=False, axes=None):
    """squeezes an object's UVs into an atlas rectangle (px of 1024, y down); axes: which local Blender axes give u and v"""
    me = o.data; uv = me.uv_layers.active.data; n = len(uv); a = np.empty(n * 2, np.float32); uv.foreach_get("uv", a); a = a.reshape(-1, 2)
    if axes: li = np.empty(n, int); me.loops.foreach_get("vertex_index", li); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)[li]; a = np.stack([co[:, abs(k) - 1] * np.sign(k) for k in axes], 1)
    a = (a - a.min(0)) / np.maximum(np.ptp(a, 0), 1e-6); x0, y0, x1, y1 = r; e = 2; a = a * (x1 - x0 - 2 * e, y1 - y0 - 2 * e) + (x0 + e, 1024 - y1 + e); uv.foreach_set("uv", (a / 1024).astype(np.float32).ravel()); return o
def put(o, at, ry=0, rx=0, rz=0): o.matrix_world = Matrix.Translation(P(*at)) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(-rz), 4, "Y"); return o
def group(objs, at, ry=0, rx=0, rz=0, k=1.):
    """moves things modelled around the origin into place together"""
    M = Matrix.Translation(P(*at)) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(-rz), 4, "Y") @ Matrix.Scale(k, 4)
    for o in objs: o.matrix_world = M @ o.matrix_world
    return objs
def rough_up(o, amp, size, seed=1):
    """pushes vertices along their normals with smooth noise"""
    from mathutils import noise
    for v in o.data.vertices: q = (o.matrix_world @ v.co) / size + Vector((seed * 7.1, seed * 3.3, seed)); v.co += v.normal * noise.noise(q) * amp + v.normal * noise.noise(q * 2.7) * amp * .4
    return o
def mixc(a, b, t): t = np.clip(t, 0, 1)[..., None]; return a * (1 - t) + b * t
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
iron = mat("iron", (.022, .022, .024), .55, .55)
matte, gloss, cloth = vcol(), vcol("gloss", .32), vcol("fuzz", 1., two=True); brass = mat("brass", (.72, .45, .13), .3, 1.)

# ================================================================ stone: a packed field of stones, painted and modelled from the same layout
NT = fbm(1024, 1024, 6, 8, 5, .6); NF = fbm(1024, 1024, 40, 5, 6, .75)
PAL = [("4e332b", 9), ("5e3b30", 9), ("6d4536", 8), ("4b3b35", 9), ("5c483b", 9), ("5f5b51", 7), ("565749", 7), ("6d6a5b", 6), ("4a4947", 6), ("736b5f", 5), ("85664a", 6), ("94764f", 5), ("7a5a3c", 4), ("a87a66", 4), ("bdad92", 4)]
class Field:
    def __init__(s, W, H, px, seed, mortar=.011, grow=.017):
        s.W, s.H, s.px, s.m, s.grow = W, H, px, mortar, grow; s.nx, s.ny = int(W * px), int(H * px); s.X, s.Y = np.meshgrid((np.arange(s.nx) + .5) / px, (np.arange(s.ny) + .5) / px); s.F1 = np.full((s.ny, s.nx), 9.); s.F2 = s.F1.copy(); s.lab = np.full((s.ny, s.nx), -1); s.st = []; s.r = np.random.default_rng(seed); s.wx = NT[:s.ny, :s.nx] if s.ny <= 1024 else None; s.ok = np.ones((s.ny, s.nx), bool)
    def add(s, x, y, a, b, ang, col, kind="", p=2.5, lead=0.):
        R = max(a, b) * 1.6 + .12; i0, i1, j0, j1 = [max(0, int(v * s.px)) for v in (y - R, y + R, x - R, x + R)]; sl = np.s_[i0:i1, j0:j1]; dx, dy = s.X[sl] - x, s.Y[sl] - y; c, q = math.cos(ang), math.sin(ang); u, v = (dx * c + dy * q) / a, (-dx * q + dy * c) / b; d = ((np.abs(u) ** p + np.abs(v) ** p) ** (1 / p) - 1) * math.sqrt(a * b); k = len(s.st); d += np.roll(NT, (k * 97, k * 53), (0, 1))[:s.ny, :s.nx][sl] * min(a, b) * .30 - lead
        f1, f2, L = s.F1[sl], s.F2[sl], s.lab[sl]; n = d < f1; f2[:] = np.where(n, f1, np.minimum(f2, d)); L[n] = k; f1[:] = np.where(n, d, f1); s.st.append(dict(x=x, y=y, a=a, b=b, ang=ang, col=col, kind=kind))
    def fill(s, lo, hi, steps=22, tight=1.22, aspect=(1.05, 2.3), pal=PAL, lum=(.90, 1.42), lvl_=None):
        w = np.array([q for _, q in pal], float); w /= w.sum(); Lo, Hi = lo(s.X, s.Y), hi(s.X, s.Y)
        for t in np.linspace(1, 0, steps):
            R = Lo + (Hi - Lo) * t
            for _ in range(4000):
                asp = s.r.uniform(*aspect); c = np.flatnonzero((s.ok & (s.F1 > R / math.sqrt(asp) * tight))[::3, ::3])
                if not len(c): break
                i, j = np.unravel_index(s.r.choice(c), s.ok[::3, ::3].shape); i *= 3; j *= 3; r = R[i, j]; h = hexc(pal[s.r.choice(len(pal), p=w)][0]); s.add(s.X[i, j], s.Y[i, j], r * math.sqrt(asp), r / math.sqrt(asp), s.r.normal(0, .35) + (math.pi / 2 if s.r.random() < .16 else 0), np.clip(h * s.r.uniform(*lum) * (1 - (.22 * lvl_(s.Y[i, j]) if lvl_ else 0)) + s.r.normal(0, .008, 3), 0, 1))
        return s
    def gap(s): return np.minimum(s.F2 - s.F1, 2 * (s.grow - s.F1))
    def paint(s, mortar=("54483e", "382f29"), dust=.16, edge=.52):
        g = s.gap(); n = len(s.st); L = np.maximum(s.lab, 0); C = np.array([q["col"] for q in s.st])[L]; o = s.r.integers(0, 1024, (n, 2)); I, J = np.indices(L.shape); fr = s.r.uniform(.5, 1.6, n)[L]; iy, ix_ = ((I * fr).astype(int) + o[L, 0]) % 1024, ((J * fr).astype(int) + o[L, 1]) % 1024; a, f = NT[iy, ix_], NF[iy, ix_]
        band = s.r.uniform(.03, .08, n) * (s.r.random(n) < .25); th = np.array([q["ang"] for q in s.st]) + math.pi / 2 + s.r.normal(0, .3, n); k = s.r.uniform(90, 260, n); pr = s.X * np.cos(th)[L] + s.Y * np.sin(th)[L]; b = np.sin(pr * k[L] + a * 7) * band[L]
        out = C * (1 + .24 * a + .34 * f + b - .22 * sstep(.7, 1.5, -f))[..., None]; out = mixc(out, np.array([.80, .74, .64]) * np.ones_like(C), sstep(1.0, 1.7, f) * .34 * (s.r.random(n) < .4)[L]); out = mixc(out, out * np.array([1.18, .82, .66]), sstep(.4, 1.3, a) * (s.r.random(n) < .5)[L] * .8)
        for q in s.st:   # the pale ringed stones with a coloured heart
            if q["kind"][:4] == "gem:":
                heart = hexc(q["kind"][4:]); c, w = math.cos(q["ang"]), math.sin(q["ang"]); dx, dy = s.X - q["x"], s.Y - q["y"]; u, v = (dx * c + dy * w) / q["a"], (-dx * w + dy * c) / q["b"]; e = np.hypot(u, v) + NT[:s.ny, :s.nx] * .12; k = (s.lab == s.st.index(q)); out = np.where(k[..., None], mixc(out, heart * (1 + .3 * NF[:s.ny, :s.nx])[..., None], 1 - sstep(.44, .56, e)), out)
        out *= (edge + (1 - edge) * sstep(0, .028, g))[..., None]; M = mixc(hexc(mortar[0]) * np.ones_like(out), hexc(mortar[1]) * np.ones_like(out), .5 + .6 * NT[:s.ny, :s.nx]) * (1 + .22 * NF[:s.ny, :s.nx])[..., None]; out = mixc(out, M * 1.05, dust * sstep(.012, .002, g) + dust * .5 * sstep(.6, 1.6, np.roll(NT, (200, 100), (0, 1))[:s.ny, :s.nx])); return np.clip(mixc(M, out, sstep(s.m * .35, s.m * .8, g)), 0, 1)
    def tone(s, im): return np.clip(mixc(im, hexc("94816f") * np.ones_like(im), np.full(im.shape[:2], .06)), 0, 1) ** .96
    def domes(s, h=lambda q: min(q["a"], q["b"]) * .5, tilt=.10, keep=lambda q: True, nmin=8, flat=.0, sink=0.):
        g = s.gap(); V, F, U = [], [], []; at = 0
        for k, q in enumerate(s.st):
            if not keep(q): continue
            r0 = math.sqrt(q["a"] * q["b"]); n = int(np.clip(r0 * 140, nmin, 16)); th = np.arange(n) * 2 * math.pi / n + s.r.random(); T = np.arange(1, 90) * max(q["a"], q["b"]) * 1.5 / 90; px = q["x"] + np.cos(th)[:, None] * T; py = q["y"] + np.sin(th)[:, None] * T; i, j = np.clip((py * s.px).astype(int), 0, s.ny - 1), np.clip((px * s.px).astype(int), 0, s.nx - 1); bad = (s.lab[i, j] != k) | (g[i, j] < s.m) | (px < 0) | (py < 0) | (px > s.W) | (py > s.H); R = T[np.where(bad.any(1), bad.argmax(1), 88)]
            if R.max() < .012: continue
            R = np.minimum(R, np.median(R) * 2.2); R = np.minimum(R, (R + np.roll(R, 1) + np.roll(R, -1)) / 3 * 1.10); hh = h(q) * s.r.uniform(.75, 1.25); tx, ty = s.r.normal(0, tilt, 2)
            for f, z, jit in ((1.03, -.15, 0), (.94, .58, .09), (.62, 1. - flat * .1, .14)):
                x, y = np.cos(th) * R * f, np.sin(th) * R * f; d = hh * (z + s.r.normal(0, 1, n) * jit) + (x * tx + y * ty) * (z > 0) - (sink if z < 0 else 0); V += list(zip(q["x"] + x, q["y"] + y, d))
            V.append((q["x"], q["y"], hh * (1.0 + s.r.normal(0, .04)))); 
            for a in range(2): F += [(at + a * n + i, at + a * n + (i + 1) % n, at + (a + 1) * n + (i + 1) % n, at + (a + 1) * n + i) for i in range(n)]
            F += [(at + 2 * n + i, at + 2 * n + (i + 1) % n, at + 3 * n) for i in range(n)]; at += 3 * n + 1
        return np.array(V), F
HY = .27                                                             # height of the hearth
FRONT = np.array([(3.40, -4.53), (3.44, -4.18), (3.62, -3.80), (3.92, -3.47), (4.34, -3.20), (4.85, -3.03), (5.4, -2.95), (6.0, -2.93), (6.53, -2.95)])   # its outer edge on the floor
def inside_poly(x, z, poly):
    c = np.zeros(np.shape(x), bool); n = len(poly)
    for i in range(n):
        (x1, z1), (x2, z2) = poly[i], poly[(i + 1) % n]; t = (z1 > z) != (z2 > z); c ^= t & (x < (x2 - x1) * (z - z1) / ((z2 - z1) or 1e-9) + x1)
    return c
def inset(P2, d):
    t = np.gradient(P2, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.stack([-t[:, 1], t[:, 0]], 1); n *= np.sign(((np.array([5.6, -4.0]) - P2) * n).sum(1))[:, None]; q = P2 + n * d; q[0, 1], q[-1, 0] = -4.53, 6.53; return q
def stone():
    rk = image("rock_n", normal_from((NF * .6 + NT * .8)[:512, :512], 1.1), True); M = .09
    # north wall, x 3.4 .. 6.53, up to 1.78
    W, H = 3.13, 1.78; f = Field(W + 2 * M, H + 2 * M, 1024 / (W + 2 * M), 3); G = lambda x, y, *a: f.add(x + M, y + M, *a, lead=.022)
    G(1.02, 1.60, .155, .095, 1.45, hexc("dccaa8"), "gem:5a4a3e"); G(.24, 1.20, .175, .105, 1.35, hexc("dfcaa8"), "gem:8a4a30")                                         # two pale shells
    G(.97, 1.08, .070, .048, 1.57, hexc("2c2a34")); G(.775, 1.05, .062, .07, 0, hexc("cf8268")); G(1.165, 1.05, .062, .07, 0, hexc("cc8069")); G(.845, .90, .088, .072, 1.2, hexc("ded6c8")); G(1.10, .90, .088, .072, -1.2, hexc("e2dacb")); G(.97, .80, .05, .045, 0, hexc("6d6a62")); G(.97, 1.23, .03, .026, 0, hexc("cc5a30"))   # the butterfly
    G(1.86, 1.02, .095, .055, 1.6, hexc("ddd0b4")); G(1.86, 1.17, .032, .028, 0, hexc("6f7c80")); G(1.14, .52, .13, .10, 1.4, hexc("bda88e"), "gem:6e382a"); G(.62, .34, .19, .11, .05, hexc("a08a70"))
    f.ok = (f.X > M + .015) & (f.X < W + M) & (f.Y > .03) & (f.Y < H + M * .9); lvl = lambda y: np.clip((y - M - .75) / .75, 0, 1); f.fill(lambda x, y: .024 - .007 * lvl(y), lambda x, y: .120 - .074 * lvl(y), lvl_=lvl); img = f.tone(f.paint()); a = np.zeros((1024, 1024, 3)); a[:f.ny, :f.nx] = img[:1024, :1024]; a[f.ny:] = img[-1:, :].mean(1, keepdims=True)
    mN = pbr("stoneN", image("stoneN", a), rk, 9, 1.5, .9); V, F = f.domes(h=lambda q: np.clip(min(q["a"], q["b"]) * .6, .014, .046), tilt=.14, sink=.02); X0, Z0 = 3.40 - M, -4.53; D = .06; DM = D - .017
    raw("wallN", np.stack([X0 + V[:, 0], V[:, 1] - M, Z0 + D + V[:, 2]], 1), F, mN, V[:, :2] * f.px / 1024)
    def slab(pts, to, m, px, off=(0, 0)):   # mortar behind the stones: front, top and side
        for poly in pts: P3 = np.array(poly, float); raw("mortar", [to(*p) for p in P3], [range(len(P3))], m, (P3[:, :2] * px + off) / 1024, smooth=False)
    e = .012; slab([[(M + e, M, DM), (M + W, M, DM), (M + W, M + H - e, DM), (M + e, M + H - e, DM)], [(M + e, M + H - e, DM), (M + W, M + H - e, DM), (M + W, M + H - e, 0), (M + e, M + H - e, 0)], [(M + e, M, 0), (M + e, M, DM), (M + e, M + H - e, DM), (M + e, M + H - e, 0)]], lambda x, y, d: (X0 + x, y - M, Z0 + d), mN, f.px)
    log("north wall", len(f.st), "stones", len(F), "faces")
    # east wall: tall beside the corner, then a step down to a lower shoulder. u runs south from the corner
    W, H, C, h2 = 1.58, 1.78, .72, 1.20; q = 280; g = Field(W + 2 * M + .10, H + 2 * M, q, 8); g.ok = (g.X > M) & (g.X < W + M - .02) & (g.Y > .03) & (g.Y < np.where(g.X < C + M, H + M * .9, h2 + M * .9)); g.fill(lambda x, y: .026 - .008 * lvl(y), lambda x, y: .130 - .082 * np.clip((y - M - .85) / .55, 0, 1), aspect=(1., 1.9), lvl_=lvl)
    # hearth top: flat flagstones in grey mortar. v runs north
    hx, hz = 3.36, -2.90; T = Field(3.20, 1.66, q, 21, .013, .016); wx, wz = hx + T.X, hz - T.Y; inner = inset(FRONT, .19); under = inset(FRONT, .275); T.ok = inside_poly(wx, wz, [*inner, (6.53, -4.53)]); T.fill(lambda x, y: x * 0 + .035, lambda x, y: x * 0 + .16, tight=1.26, aspect=(1., 1.8), lum=(.85, 1.15), pal=[("6f6a62", 4), ("7d7468", 3), ("86675a", 3), ("8d7a68", 2), ("5d5853", 2.4), ("8f6152", 2.4), ("625c5e", 1.6), ("7a6d54", 1)])
    A = np.zeros((1024, 1024, 3)); eI = g.tone(g.paint()); A[1024 - g.ny:, :g.nx] = eI; tI = T.tone(T.paint(("7c7468", "5f584f"), .42, .74)); A[:T.ny, :T.nx] = tI
    bx0, by0 = g.nx + 4, 1024 - g.ny; bw, bh = 1024 - bx0, g.ny; TW, TH = bw // 4, bh // 2; b = np.zeros((bh, bw, 3))   # eight skins for the boulders: rust and brown in front, worn grey on top
    for k, (c1, c2, c3) in enumerate((("7a4a34", "583426", "8a8178"), ("6a4a3b", "4c3a31", "7f7a72"), ("875a3c", "633f2b", "8f8779"), ("5b4a42", "433a35", "77736d"), ("77503f", "5d372c", "837b74"), ("6c6052", "4d443a", "88827a"), ("8a5b43", "6b4231", "94897d"), ("61483c", "4a332a", "7c766f"))):
        y0, x0 = k // 4 * TH, k % 4 * TW; h_ = TH if k < 4 else bh - TH; sl = np.s_[y0:y0 + h_, x0:x0 + TW]; n = np.roll(NT, (k * 131, k * 77), (0, 1))[:h_, :TW]; n2 = np.roll(NF, (k * 57, k * 211), (0, 1))[:h_, :TW]; st_ = np.roll(NF, k * 91, 1)[:1, :TW] * .5 + np.roll(NT, k * 37, 1)[4:5, :TW]; v = np.linspace(0, 1, h_)[:, None]
        t = mixc(hexc(c1) * np.ones((h_, TW, 3)), hexc(c2) * np.ones((h_, TW, 3)), .45 + .55 * n + .22 * st_ * (v < .45)); t = mixc(t, hexc(c3) * np.ones_like(t), sstep(.36, .60, v + .10 * n) * .80); t *= (1 + .16 * n + .32 * n2 - .28 * sstep(.6, 1.5, -n2) - .25 * sstep(.16, .0, v + .03 * n))[..., None]; b[sl] = t
    b = g.tone(b); A[by0:, bx0:] = b
    mE = pbr("stoneE", image("stoneE", np.clip(A, 0, 1)), rk, 10, 1.5, .9); V, F = g.domes(h=lambda q: np.clip(min(q["a"], q["b"]) * .6, .014, .05), tilt=.14, sink=.02); toE = lambda x, y, d: (6.53 - d, y - M, -4.53 - M + x); raw("wallE", np.array([toE(x, y, D + d) for x, y, d in V]), F, mE, (V[:, :2] * q + (0, 1024 - g.ny)) / 1024)
    c = C + M; k = h2 + M - e; t = H + M - e; w = W + M - e; slab([[(M, M, DM), (w, M, DM), (w, k, DM), (c, k, DM), (c, t, DM), (M, t, DM)], [(c, k, DM), (w, k, DM), (w, k, 0), (c, k, 0)], [(M, t, DM), (c, t, DM), (c, t, 0), (M, t, 0)], [(c, k, DM), (c, k, 0), (c, t, 0), (c, t, DM)], [(w, M, DM), (w, M, 0), (w, k, 0), (w, k, DM)]], toE, mE, q, (0, 1024 - g.ny))
    T.lab[~inside_poly(wx, wz, [*inset(FRONT, .265), (6.53, -4.53)])] = -1; V, F = T.domes(h=lambda q: .012, tilt=.02, nmin=10, flat=1.); raw("flags", np.stack([hx + V[:, 0], HY + V[:, 2], hz - V[:, 1]], 1), F, mE, V[:, :2] * q / 1024)
    poly = [*under, (6.53, -4.53)]; raw("hearth", [(x, HY, z) for x, z in poly], [range(len(poly))], mE, [((x - hx) * q / 1024, (hz - z) * q / 1024) for x, z in poly], smooth=False)
    # the row of big round boulders along the edge, no two alike, and the mortar they sit in
    from mathutils import noise
    P2 = FRONT; seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P2, axis=0), axis=1))]; s, L = 0., seg[-1]; r = np.random.default_rng(12); k = 0; sg = lambda v, p: np.sign(v) * np.abs(v) ** p; nu, nv = 20, 12; U, Vv = np.meshgrid(np.linspace(0, 2 * math.pi, nu, endpoint=False), np.linspace(-math.pi / 2, math.pi / 2, nv + 1)); last = -1
    while s < L - .06:
        w = min(r.choice([r.uniform(.14, .22), r.uniform(.22, .32), r.uniform(.32, .43)], p=[.34, .40, .26]), L - s)
        if L - s - w < .14: w = L - s
        c = s + w / 2; x, z = np.interp(c, seg, P2[:, 0]), np.interp(c, seg, P2[:, 1]); a, b_ = [np.array([np.interp(c + d, seg, P2[:, i]) for i in (0, 1)]) for d in (-.05, .05)]; t = (b_ - a) / np.linalg.norm(b_ - a); nrm = np.array([-t[1], t[0]]); nrm = nrm if nrm @ (np.array([5.6, -3.9]) - (x, z)) < 0 else -nrm
        hh, dd = HY + r.uniform(-.050, .042), r.uniform(.27, .38); pw = r.uniform(.66, .86); pv = r.uniform(.60, .80); yw, tl, ld = r.normal(0, .16), r.normal(0, .10), r.uniform(-.10, .16); out = r.uniform(-.030, .030); X_ = sg(np.cos(Vv), pv) * sg(np.cos(U), pw); Z_ = sg(np.cos(Vv), pv) * sg(np.sin(U), pw); Y_ = sg(np.sin(Vv), pv); tile = int(r.choice([q for q in range(8) if q != last])); last = tile; ox = r.uniform(-.08, .08); pt, uvs = [], []; mid = np.array([x, z]) - nrm * (dd * .44 - out)
        for i in range(nv + 1):
            for j in range(nu):
                u_, v_, y_ = X_[i, j] * w * .555, Z_[i, j] * dd * .5, Y_[i, j] * hh * .62; q = Vector((u_ * 6 + k * 9, v_ * 6, y_ * 6)); nn = noise.noise(q) * .30 + noise.noise(q * 2.4) * .13 + noise.noise(q * 5.5) * .05; u_ *= 1 + nn; v_ *= 1 + nn; y_ *= 1 + nn * .45
                u2 = u_ * math.cos(yw) + v_ * math.sin(yw); v2 = -u_ * math.sin(yw) + v_ * math.cos(yw); y2 = hh * .38 + y_ + u2 * tl + v2 * ld; p2 = mid + t * u2 + nrm * v2; pt.append((p2[0], y2, p2[1])); uvs.append(((bx0 + (tile % 4 + np.clip(.5 + ox + u_ / .62, .03, .97)) * TW) / 1024, (by0 + (tile // 4 + np.clip((y2 + max(0., .10 - v_) * .9) / .60, .02, .98)) * TH) / 1024))
        fs = [(i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j) for i in range(1, nv) for j in range(nu)]; o = raw("boulder", pt, fs, mE, np.clip(uvs, 0, 1)); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); s += w * .97; k += 1
    ns = 72; rim = []; pr = ((.275, HY), (.215, HY - .018), (.155, HY - .040), (.115, HY - .085), (.085, HY - .15), (.075, -.01)); sq = np.linspace(0, L, ns); fine = np.stack([np.interp(sq, seg, P2[:, i]) for i in (0, 1)], 1)
    for m_, (d, y) in enumerate(pr): q2 = np.stack([np.interp(sq, seg, inset(FRONT, d)[:, i]) for i in (0, 1)], 1); rim += [(p[0] , y + (.010 * noise.noise(Vector((i * .7, m_ * .9, 0))) if 0 < m_ < 5 else 0), p[1]) for i, p in enumerate(q2)]
    o = raw("rim", rim, [(m_ * ns + i, m_ * ns + i + 1, (m_ + 1) * ns + i + 1, (m_ + 1) * ns + i) for m_ in range(len(pr) - 1) for i in range(ns - 1)], mE, [((6 + (i * 9 % 50)) / 1024, (8 + m_ * 22 + 6 * math.sin(i)) / 1024) for m_ in range(len(pr)) for i in range(ns)]); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update(); (sum(f.normal.z for f in bm.faces) < 0) and bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    log("east wall", len(g.st), "hearth", len(T.st), "boulders", k)

# ================================================================ one sheet for everything printed or painted (px of 1024, y down)
R_ = dict(synth=(0, 0, 512, 290), fx=(512, 0, 1024, 290), feel=(0, 290, 440, 594), pink=(440, 290, 800, 410), yellow=(440, 410, 640, 594), tape=(640, 410, 840, 530), booklet=(840, 290, 1024, 530), calc=(640, 530, 730, 594), foil=(740, 530, 1024, 594), harp=(0, 594, 300, 1024), uke=(300, 594, 480, 1024), painting=(480, 594, 760, 940), floral=(760, 594, 1024, 860), stool=(760, 860, 1024, 1024), bookA=(480, 940, 620, 1024), bookB=(620, 940, 760, 1024))
def feel_art(w, h):
    """FEEL in hot letters with a rainbow glow over marbled black, white and violet"""
    X, Y = np.meshgrid(np.linspace(0, 1.36, w), np.linspace(0, 1, h)); n = zoom(NT[:512, :512], (h / 512, w / 512), order=1)[:h, :w]; n2 = zoom(NT[400:912, 300:812], (h / 512, w / 512), order=1)[:h, :w]; q = np.sin(9 * X + 5 * n2 + 7 * np.sin(5 * Y + 2.2 * n)) + .55 * n
    bg = np.where((q > .35)[..., None], hexc("f0edf2"), np.where((q > -.25)[..., None], hexc("8d82a8"), hexc("17141c"))); bg = np.where(((n2 > .75) & (q < .4))[..., None], hexc("5b4d86"), bg)
    D = np.full((h, w), 9.); wx, wy = X + .012 * n, Y + .014 * n2
    def line(ax, ay, bx, by): L2 = (bx - ax) ** 2 + (by - ay) ** 2; t = np.clip(((wx - ax) * (bx - ax) + (wy - ay) * (by - ay)) / L2, 0, 1); D[:] = np.minimum(D, np.hypot(wx - ax - t * (bx - ax), wy - ay - t * (by - ay)))
    line(.20, .27, .17, .72); line(.20, .27, .39, .25); line(.19, .48, .35, .46)
    for x in (.50, .77): line(x + .01, .26, x - .01, .70); line(x + .01, .26, x + .17, .24); line(x, .47, x + .14, .46); line(x - .01, .70, x + .17, .69)
    line(1.06, .23, 1.05, .69); line(1.05, .69, 1.21, .67); D *= 1 + .15 * n
    stops = [(0, "d8321a"), (.018, "e8481c"), (.034, "f47a1e"), (.050, "f8a92a"), (.064, "f3df4a"), (.080, "8fd06a"), (.098, "55b8b0"), (.116, "a58fd0")]; c = np.stack([np.interp(D, [a for a, _ in stops], [hexc(k)[i] for _, k in stops]) for i in range(3)], -1); c *= (1 + .07 * n)[..., None]; return np.clip(mixc(c, bg, sstep(.112, .124, D)), 0, 1)
def atlas_img():
    K = 2; im = PI.new("RGB", (1024 * K, 1024 * K), (120, 110, 100)); d = ImageDraw.Draw(im); r = np.random.default_rng(3); U = lambda *v: [int(q * K) for q in v]
    def noise_fill(rc, base, amp=.05, f=1.):
        x0, y0, x1, y1 = U(*rc); h, w = y1 - y0, x1 - x0; n = NT[:h, :w] if h <= 1024 and w <= 1024 else zoom(NT, 2, order=1)[:h, :w]; a = np.clip(hexc(base) * (1 + amp * n)[..., None], 0, 1); im.paste(PI.fromarray((a * 255).astype(np.uint8)), (x0, y0))
    box_ = lambda x, y, w, h, c, **k: d.rectangle(U(x, y, x + w, y + h), fill="#" + c, **k); dot = lambda x, y, q, c: d.ellipse(U(x - q, y - q, x + q, y + q), fill="#" + c); ln = lambda p, c, w=1.: d.line(U(*p), fill="#" + c, width=max(1, int(w * K)))
    # synth panel: 512 x 290 for .60 x .34 m. Marks only, no words
    noise_fill(R_["synth"], "1d1d1f", .10); 
    for x in (150, 262, 372, 452): ln((x, 128, x, 196), "55565a", .7)
    ln((20, 126, 492, 126), "6a6b70", .8); ln((20, 198, 492, 198), "6a6b70", .8)
    for i in range(46): x, y = 24 + (i % 23) * 20.4, 136 + (i // 23) * 32; ln((x, y, x + r.uniform(5, 11), y), "9a9ba0", 1)
    for i in range(12): box_(160 + i * 16, 180, 9, 5, ["c9c9cc", "c9c9cc", "d2703a", "c9c9cc"][i % 4])
    box_(330, 20, 64, 26, "0c1a22"); box_(334, 24, 56, 18, "3e7f93"); [dot(420 + i * 14, 32, 2, "e6482c") for i in range(5)]
    # effects board: brushed pewter with mountains of light on it, six switches
    x0, y0, x1, y1 = R_["fx"]; noise_fill(R_["fx"], "4a4d50", .20)
    for k in range(9): x = x0 + 30 + k * 54; ln((x, 290, x + 90, 170 - 40 * (k % 3), x + 190, 290), ["8d9296", "2a2c2e", "6e7376"][k % 3], 1.4)
    box_(x0 + 330, 22, 150, 78, "0a0c0e"); box_(x0 + 338, 30, 134, 62, "1f4a57"); [ln((x0 + 344 + i * 13, 84, x0 + 344 + i * 13, 84 - r.uniform(8, 44)), "7fd8d0", 4) for i in range(10)]; [dot(x0 + 40 + i * 62, 250, 4, c) for i, c in enumerate(["e34b32", "49c05c", "49c05c", "e8a93a", "e34b32", "4a8fe0", "49c05c"])]
    im.paste(PI.fromarray((feel_art(880, 608) * 255).astype(np.uint8)), tuple(U(0, 290)))
    noise_fill(R_["pink"], "dc9cc4", .04); [box_(462 + i * 33, 372, 16, 5, "3b2b36") for i in range(10)]; ln((456, 352, 784, 352), "f6d8ea", 2); [ln((470 + i * 42, 306, 486 + i * 42, 306), "6b3f5a", 1.4) for i in range(8)]
    noise_fill(R_["yellow"], "eab308", .06); [dot(470 + (i % 6) * 28 + r.uniform(-5, 5), 432 + (i // 6) * 26, r.uniform(3, 7), c) for i, c in enumerate(r.choice(["d98c06", "fbe27a", "2f9f6a", "c9a20a", "f6cf3a", "3c3a1c"], 30))]; box_(486, 470, 108, 12, "4b4312"); [ln((490, 500 + i * 13, 490 + r.uniform(60, 104), 500 + i * 13), "7a6510", 2) for i in range(5)]; dot(476, 480, 11, "2f9f6a")
    noise_fill(R_["tape"], "2b83ad", .05); box_(664, 432, 152, 54, "17262e"); dot(704, 459, 17, "2b83ad"); dot(776, 459, 17, "2b83ad"); dot(704, 459, 9, "e7e4d8"); dot(776, 459, 9, "e7e4d8"); box_(690, 500, 100, 20, "1f6385")
    noise_fill(R_["booklet"], "eceae2", .03); box_(840, 290, 184, 46, "2f9a68"); [box_(856 + (i % 4) * 40, 350 + (i // 4) * 42, 27, 20, c) for i, c in enumerate(["dfdcd2", "c9d8c8", "dfdcd2", "e0a598", "dfdcd2", "e0a598", "c9d8c8", "dfdcd2", "dfdcd2", "dfdcd2", "c9d8c8", "e0a598"])]
    box_(*[640, 530, 90, 64], "20262a"); [box_(645 + (i % 9) * 9, 534 + (i // 9) * 11, 6.5, 7.5, "d5e6d4" if i % 5 else "6fae84") for i in range(45)]
    x0, y0, x1, y1 = R_["foil"]; noise_fill(R_["foil"], "c4252b", .10); [d.polygon(U(*np.ravel([(x0 + 142 + math.cos(t) * q * 2.2 + sx, y0 + 32 + math.sin(t) * q) for t in np.linspace(0, 6.3, 9) for q in [r.uniform(9, 17)]])), fill="#" + c) for sx, c in ((-75, "e9e5e6"), (0, "f3f0ee"), (70, "9fb7cf"))]; [ln((x0 + r.uniform(0, 284), y0, x0 + r.uniform(0, 284), y1), "e26a6e", 1.2) for _ in range(9)]
    # autoharp: sunburst maple, dark edge, sound hole, strings
    x0, y0, x1, y1 = U(*R_["harp"]); h, w = y1 - y0, x1 - x0; X, Y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(0, 1, h)); half = .52 + .42 * Y; e = np.abs(X) / half; g = np.sin(X * 60 + zoom(NT[:512, :512], (h / 512, w / 512), order=1)[:h, :w] * 2.2) * .04; q = np.maximum(sstep(.35, 1.02, e), np.maximum(sstep(.22, .02, Y), sstep(.84, 1, Y))); a = mixc(hexc("e8a24c") * np.ones((h, w, 3)), hexc("8a3a12") * np.ones((h, w, 3)), q); a = mixc(a, hexc("1c0f0a") * np.ones((h, w, 3)), sstep(.80, 1.05, np.maximum(e, 1.06 - Y * 8))) * (1 + g)[..., None]; im.paste(PI.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), (x0, y0)); d.ellipse(U(128, 890, 172, 934), fill="#1a0d08", outline="#e9c08a", width=5)
    for i in range(30): x = -1 + 2 * (i + .5) / 30; ln((150 + x * 62, 606, 150 + x * 118, 1010), "d8d5cc", .55)
    # ukulele front: figured koa, rosette, bridge
    x0, y0, x1, y1 = U(*R_["uke"]); h, w = y1 - y0, x1 - x0; X, Y = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)); n = zoom(NT[100:612, 100:612], (h / 512, w / 512), order=1)[:h, :w]; a = mixc(hexc("a8552a") * np.ones((h, w, 3)), hexc("7c3517") * np.ones((h, w, 3)), .5 + .5 * np.sin(X * 46 + n * 3)); im.paste(PI.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), (x0, y0)); d.ellipse(U(348, 714, 432, 798), outline="#efd9a8", width=6); d.ellipse(U(355, 721, 425, 791), fill="#140a06"); box_(345, 906, 90, 15, "2a130a")
    # painting for the shelf: two white animals in a green and turquoise meadow, very loose
    x0, y0, x1, y1 = R_["painting"]; W, H = x1 - x0, y1 - y0
    gy = np.linspace(0, 1, (y1 - y0) * K)[:, None] + .05 * np.sin(np.linspace(0, 7, (x1 - x0) * K))[None]; im.paste(PI.fromarray((np.clip(mixc(hexc("74b4ba") * np.ones((*gy.shape, 3)), hexc("8d8a4e") * np.ones((*gy.shape, 3)), sstep(.38, .5, gy)), 0, 1) * 255).astype(np.uint8)), tuple(U(x0, y0)))
    for _ in range(3200): y = r.uniform(0, 1); x = r.uniform(0, 1); c = [hexc("6fb7bd"), hexc("8cc6c4"), hexc("4f94a4")] if y < .42 + .06 * math.sin(x * 7) else [hexc("7d8a4a"), hexc("a99a55"), hexc("5d7a4b"), hexc("c0a660")]; c = np.clip(c[r.integers(len(c))] * r.uniform(.85, 1.12), 0, 1); l = r.uniform(5, 16); an = r.normal(0, .5); px, py = x0 + x * W, y0 + y * H; d.line(U(*np.clip([px, px + math.cos(an) * l], x0 + 2, x1 - 3)[[0]], py, min(px + math.cos(an) * l, x1 - 3), np.clip(py + math.sin(an) * l, y0 + 2, y1 - 3)), fill=tuple(int(v * 255) for v in c), width=int(r.uniform(4, 9)))
    for cx, cy, sc in ((.60, .60, 1.), (.42, .70, .72)):
        for _ in range(420): t, q = r.uniform(0, 6.28), math.sqrt(r.random()); px, py = x0 + (cx + math.cos(t) * q * .17 * sc) * W, y0 + (cy + math.sin(t) * q * .12 * sc) * H; v = int(np.clip(238 - 50 * (math.sin(t) * q) - r.uniform(0, 22), 0, 255)); d.line(U(px, py, px + r.uniform(-7, 7), py + r.uniform(2, 8)), fill=(v, v, int(v * .95)), width=7)
        hx_, hy_ = x0 + (cx + .15 * sc) * W, y0 + (cy - .13 * sc) * H; dot(hx_, hy_, 15 * sc, "f1eee4"); dot(hx_ + 11 * sc, hy_ + 5 * sc, 8 * sc, "e6dccb"); dot(hx_ + 3, hy_ - 2, 1.6, "2a2320"); [ln((x0 + (cx + o * sc) * W, y0 + (cy + .10 * sc) * H, x0 + (cx + o * sc) * W, y0 + (cy + .21 * sc) * H), "dcd5c4", 5 * sc) for o in (-.11, -.04, .06, .12)]
    # paper bag: kraft with loose rose-red flowers
    noise_fill(R_["floral"], "cbb196", .08); x0, y0, x1, y1 = R_["floral"]
    for _ in range(26):
        cx, cy, q = r.uniform(x0 + 26, x1 - 26), r.uniform(y0 + 26, y1 - 26), r.uniform(10, 24); c = r.choice(["b8433f", "a63a3c", "c65a50"])
        for t in np.linspace(0, 6.28, 6)[:-1] + r.random(): px, py = cx + math.cos(t) * q * .6, cy + math.sin(t) * q * .6; d.ellipse(U(px - q * .45, py - q * .45, px + q * .45, py + q * .45), outline="#" + c, width=5)
        dot(cx, cy, q * .22, c); ln((cx, cy + q, cx + r.uniform(-18, 18), min(cy + q * 2, y1 - 3)), c, 1.6)
    # stool top: white border, red field, gold and pink flower
    x0, y0, x1, y1 = R_["stool"]; noise_fill(R_["stool"], "efe7dc", .04); [dot(x0 + 7 + i * 13.2, y, 2.6, "b3262d") for i in range(20) for y in (y0 + 9, y1 - 9)]; [dot(x, y0 + 9 + i * 13.2, 2.6, "b3262d") for i in range(12) for x in (x0 + 9, x1 - 9)]; box_(x0 + 26, y0 + 24, 212, 116, "ad1f2b"); d.rectangle(U(x0 + 31, y0 + 29, x0 + 233, y0 + 135), outline="#e3b04b", width=3)
    cx, cy = x0 + 132, y0 + 82
    for q, m_, c in ((46, 16, "e3a13d"), (35, 12, "d95a62"), (23, 10, "f0d9b8"), (12, 8, "e3a13d")):
        for t in np.linspace(0, 2 * math.pi, m_, endpoint=False): d.polygon(U(cx + math.cos(t) * q * 1.6, cy + math.sin(t) * q, cx + math.cos(t + .2) * q * .9, cy + math.sin(t + .2) * q * .6, cx, cy, cx + math.cos(t - .2) * q * .9, cy + math.sin(t - .2) * q * .6), fill="#" + c)
    dot(cx, cy, 6, "ad1f2b"); [dot(cx + sx * 88, cy + sy * 42, 9, "e3a13d") for sx in (-1, 1) for sy in (-1, 1)]
    for key, bg, cs in (("bookA", "e9dfd0", ["c75a4a", "7a9fb0", "e6c06a", "3d4a58", "d7b9a0"]), ("bookB", "c8262b", ["f2ece2", "f2ece2", "e9b04a", "8d1418"])):
        x0, y0, x1, y1 = R_[key]; noise_fill(R_[key], bg, .05)
        for _ in range(9): c = r.choice(cs); a, b = r.uniform(x0 + 8, x1 - 50), r.uniform(y0 + 8, y1 - 34); (d.ellipse if r.random() < .5 else d.rectangle)(U(a, b, a + r.uniform(12, 42), b + r.uniform(8, 26)), fill="#" + c)
    im = im.resize((1024, 1024), PI.LANCZOS); return np.asarray(im)[::-1] / 255.
ATLAS = image("ln_atlas", atlas_img()); prints = pbr("prints", ATLAS, rough=.62); printsg = pbr("prints_gloss", ATLAS, rough=.34); paper = pbr("paper", ATLAS, rough=.95, two=True)
def wood_img():
    """four boards of 128 px, from below: pale split pine, reddish crate slats, grey-brown bark side, honey varnish"""
    a = np.zeros((512, 1024, 3)); X = np.arange(1024)[None] / 1024 * 6.283; 
    for k, (c1, c2, f, amp) in enumerate((("ecd8ae", "d0ac78", 26, .7), ("8a5733", "5c341d", 34, .9), ("6d5b4a", "3c2f26", 18, 1.3), ("b8742f", "8a4a1c", 40, .8))):
        n = zoom(np.roll(NT, k * 211, 0)[:128, ::4], (1, 4), order=1); y = np.arange(128)[:, None] / 128; q = np.sin((y + .10 * n * amp + .02 * np.sin(X * 2 + k)) * 6.283 * f / 3) * .5 + .5; fine = np.roll(NF, k * 97, 0)[:128:1, ::8].repeat(8, 1); t = np.clip(q * .6 + .3 * n + .25 * fine + .15, 0, 1); a[k * 128:(k + 1) * 128] = mixc(hexc(c1) * np.ones((128, 1024, 3)), hexc(c2) * np.ones((128, 1024, 3)), t)
    return np.clip(a, 0, 1)
wood = pbr("wood", image("ln_wood", wood_img()), rough=.72)
def timber(o, band, long=None, s=1.3, r=rnd):
    """UVs that run the grain along the longest side, inside one board of the wood sheet"""
    me = o.data; n = len(me.loops); li = np.empty(n, int); me.loops.foreach_get("vertex_index", li); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); sz = np.ptp(co, 0); L = int(np.argmax(sz)) if long is None else long; me.uv_layers or me.uv_layers.new(name="UVMap"); uv = np.empty((n, 2), np.float32); u0, v0 = r.random(2); nr = np.array([p.normal[:] for p in me.polygons]); ls = np.array([p.loop_start for p in me.polygons]); lt = np.array([p.loop_total for p in me.polygons]); pn = np.repeat(np.arange(len(ls)), lt); oth = [a for a in range(3) if a != L]
    c = co[li]; ax = np.abs(nr)[pn]; flip = ax[:, oth[0]] > ax[:, oth[1]]; v = np.where(flip, c[:, oth[1]], c[:, oth[0]]); end = ax[:, L] > .8; uv[:, 0] = np.where(end, c[:, oth[0]] * .3, c[:, L] * s * .5) + u0; v = v * s * 1.5 + v0; v = np.abs((v / 2) % 1 * 2 - 1); uv[:, 1] = (band + .04 + .92 * v) / 4; me.uv_layers.active.data.foreach_set("uv", uv.ravel()); return o

# ================================================================ stove, pipe, FEEL sign (all modelled facing +z around 0,0,0 and then turned to the room)
STOVE = (5.54, HY + .012, -3.74); SRY = -42; SK = 1.10       # where it stands, how it is turned, its scale
def stove():
    ng = image("cast_n", normal_from(NF[:256, :256] + .3 * NT[:256, :256], .55), True); sm = pbr("castiron", None, ng, 10, .5, .64, .25); sm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.080, .091, .103, 1); dark = mat("soot", (.012, .011, .010), .95); W, D, BOW = .56, .40, .05; L = []
    def ring(w, d, bow, y, inset=0., nf=17):   # outline seen from above: front (u from -1 to 1), then right side, back, left
        w, d = w / 2 - inset, d / 2 - inset; u = np.linspace(-1, 1, nf); f = [(a * w, y, d + bow * (1 - a * a)) for a in u]; return f + [(w * 1.0, y, d * .33), (w * .97, y, -d * .5), (w * .82, y, -d), (-w * .82, y, -d), (-w * .97, y, -d * .5), (-w, y, d * .33)]
    def loft(name, rings, m, skip=lambda r, i: False, caps=(1, 1)):
        n = len(rings[0]); V = [p for r in rings for p in r]; F = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(len(rings) - 1) for i in range(n) if not skip(r, i)]
        if caps[0]: F.append(tuple(range(n))[::-1])
        if caps[1]: F.append(tuple((len(rings) - 1) * n + i for i in range(n)))
        o = raw(name, V, F, m, [(p[0] * 1. + p[2] * .3, p[1]) for p in V]); sharp(o, 32); L.append(o); return o
    ys = [.21, .235, .30, .42, .555, .565, .70, .775, .785]; ws = [.545, .56, .56, .555, .55, .55, .54, .53, .525]
    loft("body", [ring(w, D, BOW, y) for y, w in zip(ys, ws)], sm, skip=lambda r, i: 2 <= r <= 3 and 2 <= i <= 13)
    loft("panel", [ring(w, D + .022, BOW + .004, y, q)[:17] + [(x, y_, z - .03) for x, y_, z in ring(w, D + .022, BOW + .004, y, q)[:17]][::-1] for y, w, q in ((.562, .535, .006), (.570, .54, 0), (.755, .525, 0), (.764, .52, .006))], sm)                            # plain upper front plate
    loft("top", [ring(.60, .47, .055, y, q) for y, q in ((.782, .02), (.790, .004), (.806, 0), (.815, .006), (.818, .02))], sm); loft("top2", [ring(.52, .39, .05, y, q) for y, q in ((.816, 0), (.826, .004), (.829, .015))], sm)
    loft("lip", [ring(.60, .54, .085, y, q) for y, q in ((.196, .03), (.205, .006), (.222, 0), (.236, .006), (.240, .02))], sm); [loft("rib", [ring(.55 - k * .03, .52 - k * .05, .08, y, q)[:17] + [(x, y_, z - .012) for x, y_, z in ring(.55 - k * .03, .52 - k * .05, .08, y, q)[:17]][::-1] for y, q in ((.236, 0), (.247 + k * .009, .002), (.250 + k * .009, .005))], sm) for k in range(4)]
    for s in (-1, 1): [L.append(tube("frame", [(s * .205, y, D / 2 + BOW * .47 + .008) for y in (.30, .42, .55)], .009, sm, 6))]
    L.append(tube("handle", [(.252, .50, D / 2 + .02), (.262, .47, D / 2 + .05), (.262, .40, D / 2 + .05)], .007, iron, 6))
    V, F = [], []                                                     # firebox: open towards the glass
    for a, b, c, e in (((-.24, .245, .20), (.24, .245, .20), (.21, .245, -.16), (-.21, .245, -.16)), ((-.21, .245, -.16), (.21, .245, -.16), (.21, .56, -.14), (-.21, .56, -.14)), ((-.24, .245, .20), (-.21, .245, -.16), (-.21, .56, -.14), (-.24, .56, .20)), ((.21, .245, -.16), (.24, .245, .20), (.24, .56, .20), (.21, .56, -.14)), ((-.21, .56, -.14), (.21, .56, -.14), (.24, .56, .20), (-.24, .56, .20))): V += [a, b, c, e]; F.append(tuple(range(len(V) - 4, len(V))))
    L.append(raw("firebox", V, F, dark, smooth=False))
    [L.append(tube("grate", [(x, .262, -.12), (x, .262, .16)], .008, dark, 6)) for x in np.linspace(-.17, .17, 6)]
    for sx in (-1, 1):                                                 # slim splayed legs with a brace
        L += [tube("leg", [(sx * .22, .205, .17), (sx * .245, .10, .20), (sx * .262, .006, .235)], .013, sm, 8), tube("leg", [(sx * .22, .205, -.15), (sx * .24, .10, -.17), (sx * .25, .006, -.19)], .013, sm, 8), tube("brace", [(sx * .235, .13, .19), (sx * .19, .05, .02), (sx * .235, .13, -.165)], .007, sm, 6), cyl("foot", .02, .008, (sx * .262, 0, .235), sm, n=12, bevel=.002), cyl("foot", .02, .008, (sx * .25, 0, -.19), sm, n=12, bevel=.002)]
    group(L, STOVE, SRY, k=SK)
    g = ring(W - .10, D + .004, BOW, 0)[:17]; gl = raw("glass", [(x, y, z) for y in (.295, .558) for x, _, z in g], [(i, i + 1, 18 + i, 17 + i) for i in range(16)], mat("stove_glass", (.03, .026, .022), .06, alpha=.28)); group([gl], STOVE, SRY, k=SK); ix("stove_glass_noshadow", gl)
    logs = []; r = np.random.default_rng(5)
    for k, (x, y, z, ry, rz, ln_, q) in enumerate(((0, .295, -.03, 4, 0, .36, .036), (-.02, .297, .065, -7, 2, .33, .032), (.03, .352, .02, 24, -5, .32, .034), (-.05, .36, -.05, -30, 6, .26, .026))): o = cyl("log", q, ln_, (0, 0, 0), wood, n=9, bevel=.004, base=False); rough_up(o, .012, .05, k); timber(o, 2, 2, r=r); put(o, (x, y, z), ry, 0, 90 + rz); logs.append(o)
    group(logs, STOVE, SRY, k=SK); ix("stove_logs", *logs)
    # pipe: a narrow collar, then the wide black sleeve up to the ceiling
    bl = mat("pipe_black", (.016, .016, .018), .42, .3); px, pz = STOVE[0] + math.sin(math.radians(SRY)) * -.07, STOVE[2] - math.cos(math.radians(SRY)) * .07
    lathe("collar", [(.088, 0), (.092, .012), (.084, .03), (.080, .035), (.080, .36), (.086, .365), (.086, .39), (.080, .395)], (px, HY + .915, pz), bl, 28); lathe("sleeve", [(.082, 0), (.112, .004), (.114, .016), (.114, .42), (.117, .424), (.117, .436), (.114, .44), (.114, 1.10), (.16, 1.12), (.165, 1.135), (.165, 1.15)], (px, HY + 1.08 + .125, pz), bl, 32)
    # the painted canvas leaning on the pipe
    M = box("canvas", .345, .238, .018, (0, 0, 0), gloss, bevel=.003); tint(M, LH("e9e5ec")); fc = picture("canvas_art", .339, .232, prints, (0, .119, .0096)); rect(fc, R_["feel"]); group([M, fc], (STOVE[0] + math.sin(math.radians(SRY)) * .09, HY + .012 + .829 * SK + .003, STOVE[2] + math.cos(math.radians(SRY)) * .09), SRY, -7); ix("feel_sign", M, fc)
def split_log(l, q, seed, band=0, ry=0):
    """a quarter of split firewood lying along x: two flat pale faces, bark behind"""
    r = np.random.default_rng(seed); n = 9; prof = [(0, 0)] + [(math.cos(t) * q * r.uniform(.92, 1.08), math.sin(t) * q * r.uniform(.92, 1.08)) for t in np.linspace(-.1, 1.75, n)]; k = len(prof); V, F = [], []; w = r.normal(0, .004, (6, 2))
    for j, x in enumerate(np.linspace(-l / 2, l / 2, 6)): V += [(x, y + w[j, 0], -z + w[j, 1]) for z, y in prof]
    for j in range(5): F += [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for i in range(k)]
    F += [tuple(range(k))[::-1], tuple(5 * k + i for i in range(k))]; o = raw("split", V, F, wood); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); sharp(o, 40); timber(o, band, 0, r=r)
    u = o.data.uv_layers.active.data                                   # bark on the round side
    for p in o.data.polygons:
        c = sum((o.data.vertices[i].co for i in p.vertices), Vector()) / len(p.vertices); 
        if abs(p.normal.x) < .6 and math.hypot(c.y, c.z) > q * .8:
            for i in p.loop_indices: u[i].uv.y = (u[i].uv.y * 4 % 1 + 2) / 4
    return o
def hearth_things():
    # slatted crate with firewood
    cx, cz, ry = 4.70, -4.14, 7; L = []; CW, CD, CH = .62, .36, .31
    for s in (-1, 1):
        for k in range(3): L += [timber(box("slat", CW, .068, .012, (0, .012 + k * .098, s * (CD / 2)), wood, bevel=.002, seg=1), 1), timber(box("slat", .012, .068, CD, (s * (CW / 2 - .02), .012 + k * .098, 0), wood, bevel=.002, seg=1), 1)]
        for q in (-1, 1): L.append(timber(box("post", .03, CH, .03, (s * (CW / 2 - .043), 0, q * (CD / 2 - .022)), wood, bevel=.002, seg=1), 1))
    L.append(timber(box("base", CW - .03, .012, CD - .02, (0, .006, 0), wood, bevel=0), 1)); r = np.random.default_rng(9)
    for k, (x, y, z, a, b, l, q) in enumerate(((-.02, .06, .07, 2, 0, .44, .085), (.03, .05, -.09, -4, 0, .42, .08), (-.03, .15, -.02, 8, 2, .46, .09), (.05, .205, .07, -12, 3, .40, .08), (.12, .25, -.05, 20, -8, .30, .085), (-.17, .19, .03, 80, 62, .34, .075))): o = split_log(l, q, 30 + k, 0 if k != 2 else 2); L.append(put(o, (x, y, z), a, r.uniform(0, 300), b))
    group(L, (cx, HY + .004, cz), ry)
    o = split_log(.46, .085, 77); put(o, (3.86, HY + .240, -4.24), -68, 0, 103); rough_up(o, .004, .08)      # the pale log standing up on its own
    o2 = ball("tennis", .033, (4.50, HY + .036, -3.90), cloth, 2); tint(o2, LH("c8d63a"))
    # black tools on their stand and two old pails
    tx, tz = 4.21, -4.32; cyl("stand", .085, .014, (tx, HY + .002, tz), iron, n=24); tube("stand", [(tx, HY + .01, tz), (tx, HY + .62, tz)], .008, iron, 8); tube("ring", [(tx + math.cos(a) * .055, HY + .60, tz + math.sin(a) * .055) for a in np.linspace(0, 6.28, 9)[:-1]], .005, iron, 6, closed=True); ball("knob", .017, (tx, HY + .635, tz), iron, 2)
    for a, kind in ((.5, "poker"), (2.4, "shovel"), (4.2, "brush")):
        x, z = tx + math.cos(a) * .062, tz + math.sin(a) * .062; tube(kind, [(x, HY + .16, z), (x, HY + .40, z), (x, HY + .60, z), (x + .012, HY + .645, z), (x, HY + .67, z), (x - .012, HY + .645, z), (x - .002, HY + .615, z)], .0055, iron, 6, res=4)
        if kind == "poker": tube("hook", [(x, HY + .17, z), (x, HY + .06, z), (x + .02, HY + .045, z), (x + .035, HY + .07, z)], .006, iron, 6, res=4)
        elif kind == "shovel": grid("blade", .095, .13, 4, 4, iron, (0, 0, 0), fn=lambda u, v: (0, .010 * (abs(u) / .047) ** 2, 0), thick=.003).matrix_world = Matrix.Translation(P(x, HY + .10, z)) @ Matrix.Rotation(math.radians(80), 4, "X")
        else: tint(cyl("bristle", .022, .10, (x, HY + .06, z), matte, r2=.014, n=10), LH("2a2320"))
    for x, z, s in ((4.36, -4.10, 1.), (4.27, -4.00, .8)): lathe("pail", [(0, 0), (.062 * s, 0), (.066 * s, .004), (.080 * s, .145 * s), (.084 * s, .150 * s), (.081 * s, .154 * s), (.076 * s, .146 * s), (.060 * s, .03 * s), (0, .028 * s)], (x, HY + .002, z), iron, 22); tube("bail", [(x - .08 * s, HY + .145 * s, z), (x - .055 * s, HY + .10 * s, z + .075 * s), (x + .04 * s, HY + .09 * s, z + .09 * s), (x + .08 * s, HY + .145 * s, z)], .003, iron, 5)
    # books, an open magazine and felt pens on the warm corner of the hearth
    bx, bz = 5.80, -3.17; y = HY + .016; r = np.random.default_rng(12)
    for w, h, d, col, cov, a in ((.215, .030, .28, "ece9e2", None, 14), (.20, .026, .27, "e4dccb", None, 9), (.19, .034, .25, "c4222a", "bookB", 17), (.175, .020, .235, "d9a441", None, 11), (.165, .022, .23, "e8dfd2", "bookA", 20)):
        pg = tint(box("pages", w - .006, h - .006, d - .008, (.002, .003, 0), matte, bevel=0), LH("ece4d2")); c1 = tint(box("cover", w, .003, d, (0, h - .003, 0), gloss, bevel=.001, seg=1), LH(col)); c0 = tint(box("cover", w, .003, d, (0, 0, 0), gloss, bevel=.001, seg=1), LH(col)); sp = tint(box("spine", .004, h, d, (-w / 2, 0, 0), gloss, bevel=.0015, seg=1), LH(col)); G = [pg, c0, c1, sp]
        if cov: f = grid("art", w * .98, d * .98, 1, 1, printsg, (0, h + .0008, 0)); rect(f, R_[cov]); G.append(f)
        group(G, (bx + r.uniform(-.006, .006), y, bz + r.uniform(-.006, .006)), a); y += h + .001
    pc = ["f0c419", "ee7f22", "f4e23c", "2f9fd0", "1c5fa8", "d63a8a", "e8443c", "7e3fa0", "36a568", "f2f0e8", "8a4a2a", "e86aa8", "c42a30", "22356f"]
    for k in range(14): o = cyl("pen", .0052, .135, (0, 0, 0), gloss, n=7, bevel=0, base=False); tint(o, LH(pc[k])); put(o, (bx + .165 + (k // 7) * .012 + r.uniform(-.004, .004), HY + .021 + (k // 7) * .009, bz + .09 - (k % 7) * .0125 - k // 7 * .004), 14 + r.uniform(-4, 4), 0, 90)
    o = tint(box("salt", .10, .075, .085, (6.10, HY + .008, -3.92), matte, ry=22, bevel=.012, seg=2), LH("cfa79a")); rough_up(o, .012, .05, 4)
    q = tube("cord", [(6.36, HY + .012, -3.64), (6.25, HY + .014, -3.70), (6.17, HY + .014, -3.62), (6.21, HY + .013, -3.52), (6.31, HY + .013, -3.55), (6.40, HY + .012, -3.48)], .004, matte, 6); tint(q, LH("ddd6c6"))
def aircon():
    """the old through-the-wall cooler above the low shoulder of stone"""
    x, y, z = 6.53, 1.40, -3.30; a = "e4dfd3"; L = [tint(box("ac", .10, .43, .62, (x - .05, y, z), gloss, bevel=.012, seg=3), LH(a)), tint(box("ac_in", .012, .27, .50, (x - .1015, y + .12, z), matte, bevel=.004), LH("8b8779"))]
    L += [tint(box("fin", .008, .006, .50, (x - .110, y + .13 + k * .0176, z), matte, bevel=0), LH("a9a596")) for k in range(15)]; L += [tint(cyl("dial", .016, .014, (x - .102, y + .058, z + .16 + k * .055), gloss, n=16, rz=90), LH("5d5a53")) for k in range(2)]; L.append(tint(box("vent", .006, .05, .34, (x - .102, y + .035, z - .08), matte, bevel=.002), LH("b8b3a4")))

# ================================================================ the Christmas tree
TREE = (2.62, -3.93)
def blunt(f):
    def g(*a, **k): o = f(*a, **k); at = o.data.attributes.get("sharp_edge"); at and o.data.attributes.remove(at); return o
    return g
def sprig_img():
    """two feathery fir sprigs side by side, stem up, with alpha"""
    K = 3; w, h = 256 * K, 512 * K; out = []; al = []
    for v in range(2):
        r = np.random.default_rng(40 + v); im = PI.new("RGB", (w, h), (54, 66, 32)); a = PI.new("L", (w, h), 0); d, da = ImageDraw.Draw(im), ImageDraw.Draw(a)
        def needles(p0, p1, ln_, n):
            v_ = np.subtract(p1, p0); an = math.atan2(v_[1], v_[0]); d.line([*p0, *p1], fill=(98, 74, 44), width=int(2.4 * K)); da.line([*p0, *p1], fill=255, width=int(2.4 * K))
            for t in np.sort(r.random(n)):
                b = np.add(p0, v_ * t); s_ = r.choice([-1, 1]); q = an + s_ * r.uniform(.35, .95); l = ln_ * r.uniform(.7, 1.15) * (1 - .35 * t); e = b + np.array([math.cos(q), math.sin(q)]) * l; k = r.uniform(.72, 1.28) * (.85 + .4 * t); c = np.array([80, 97, 47]) * k + r.normal(0, 5, 3) + (np.array([26, 20, 4]) if r.random() < .25 else 0); d.line([*b, *e], fill=tuple(int(np.clip(x, 8, 250)) for x in c), width=int(3.0 * K)); da.line([*b, *e], fill=255, width=int(3.0 * K))
        cx = w / 2; needles((cx, h - 4), (cx + r.uniform(-8, 8) * K, 34 * K), 30 * K, 330)
        for k in range(11): y = h * (.90 - k * .072); s_ = (-1) ** k; L = (92 - abs(k - 3) * 6) * K * r.uniform(.85, 1.1); q = -math.pi / 2 + s_ * r.uniform(.62, .95); p1 = (cx + math.cos(q) * L, y + math.sin(q) * L); needles((cx, y), p1, 24 * K, 105)
        out.append(im.resize((256, 512), PI.LANCZOS)); al.append(a.resize((256, 512), PI.LANCZOS))
    c = np.concatenate([np.asarray(q) for q in out], 1) / 255.; a = np.concatenate([np.asarray(q) for q in al], 1) / 255.; return c[::-1], a[::-1]
def foliage_mat():
    c, a = sprig_img(); h, w = a.shape; im = bpy.data.images.new("sprig", w, h, alpha=True); px = np.concatenate([c, a[..., None]], -1).astype(np.float32); im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); m = mat("fir", rough=.8, two=True); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; q = nt.nodes.new("ShaderNodeMath"); q.operation = "GREATER_THAN"; q.inputs[1].default_value = .42; nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], q.inputs[0]); nt.links.new(q.outputs[0], b.inputs["Alpha"]); return m
def tree():
    r = np.random.default_rng(17); x0, z0 = TREE; m = foliage_mat(); V, F, U, N = [], [], [], []; up = np.array([0, 1., 0]); tips = []; bark = LH("4a3626")
    prof = lambda y: np.interp(y, [.34, .50, .80, 1.15, 1.5, 1.8, 1.98, 2.06], [.40, .60, .62, .50, .37, .25, .15, .08])
    def card(p, d, side, l, w, v, bend):
        """a sprig that starts at p and runs along d, folded once so that it curls"""
        n0 = np.cross(side, d); k = len(V); u0 = v * .5
        for t, dy in ((0, 0), (.5, bend * .3), (1, bend)):
            for s_ in (-.5, .5): q = p + d * l * t + side * w * s_ * (1 - .1 * t) + up * dy * l + n0 * (abs(s_) * -.12 * w); V.append(q); U.append((u0 + (s_ + .5) * .5, t)); o = q - np.array([x0, q[1] - .10, z0]); o /= np.linalg.norm(o) + 1e-6; nn = o * .75 + up * .35 + n0 * .25 * np.sign(n0 @ (o + up * .3)); N.append(nn / np.linalg.norm(nn))
        F.extend([(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4)])
    nb = 176; tr = []
    for i in range(nb):
        t = (i + .5) / nb; y = .36 + 1.64 * t ** 1.06; a = i * 2.39996 + r.normal(0, .18); R = prof(y) * r.uniform(.84, 1.10); el = np.interp(y, [.36, .7, 1.4, 2.0], [.04, .22, .50, .95]) + r.normal(0, .07); d = np.array([math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)]); L = R / math.cos(el) * .92; b0 = np.array([x0, y - .10 - math.sin(el) * L * .45, z0]); sd = np.cross(d, up); sd /= np.linalg.norm(sd); curl = .10 * L
        pt = lambda s_: b0 + d * L * s_ + up * (curl * (s_ * s_ - .3 * s_)); tr.append([pt(s_) for s_ in (0, .5, .97)]); n = max(3, int(L / .061))
        for k in range(n):
            s_ = .20 + .80 * (k + r.random() * .6) / n; p = pt(s_)
            for q in (-1, 1): an = r.uniform(.45, .95); dd = d * math.cos(an) + sd * q * math.sin(an) + up * r.uniform(.05, .34); dd /= np.linalg.norm(dd); ss = np.cross(dd, up); ss /= np.linalg.norm(ss); ro = r.normal(0, .55); ss = ss * math.cos(ro) + np.cross(dd, ss) * math.sin(ro); card(p, dd, ss, r.uniform(.15, .22) * (1.1 - .3 * s_), r.uniform(.115, .150), int(r.integers(2)), r.uniform(-.05, .22))
        for ro in (.2, 1.5): ss = sd * math.cos(ro) + np.cross(d, sd) * math.sin(ro); card(pt(.86), (d + up * .25) / np.linalg.norm(d + up * .25), ss, r.uniform(.16, .22), .13, int(r.integers(2)), .12)
        tips.append(pt(.98))
    for i in range(210):                                               # sprigs lying round the inner part, so the tree is dense to look into
        y = .42 + 1.5 * (i + .5) / 210; a = i * 2.39996 * 1.31; R = prof(y) * r.uniform(.42, .70); o = np.array([math.cos(a), 0, math.sin(a)]); tg = np.cross(up, o); q = r.uniform(-1.5, 1.5); d = up * math.cos(q) + tg * math.sin(q) + o * .35; d /= np.linalg.norm(d); ss = np.cross(d, o); ss /= np.linalg.norm(ss); l = r.uniform(.22, .30); card(np.array([x0, y, z0]) + o * R - d * l * .45, d, ss, l, r.uniform(.17, .22), int(r.integers(2)), .05)
    V, N = np.array(V), np.array(N); V[:, 2] = np.maximum(V[:, 2], -4.46); o = raw("fir", V, F, m, U); o.data.normals_split_custom_set_from_vertices(np.stack([N[:, 0], -N[:, 2], N[:, 1]], 1).tolist()); ix("tree_fir", o)
    for q in tr: tint(wire("twig", q, .0045, matte, 3, 1), bark)
    ys = np.linspace(.40, 1.98, 15); K = [(x0 + math.cos(a) * prof(y) * .36 * r.uniform(.55, 1.25), y + r.uniform(-.05, .05), z0 + math.sin(a) * prof(y) * .36 * r.uniform(.55, 1.25)) for y in ys for a in np.arange(14) * 2 * math.pi / 14]   # a ragged dark heart, so the wall does not shine through
    tint(raw("heart", K, [(j * 14 + (i + 1) % 14, j * 14 + i, (j + 1) * 14 + i, (j + 1) * 14 + (i + 1) % 14) for j in range(14) for i in range(14)], cloth), LH("232c17"))
    tint(cyl("trunk", .036, 1.95, (x0, .12, z0), matte, r2=.010, n=10), bark)
    for a, h, l in ((0, .34, 0), (2.2, .20, .05), (.4, .26, .06), (3.6, .15, .07), (5.0, .12, .05)): p = np.array([x0, 2.02, z0]); e = p + (math.cos(a) * l, h, math.sin(a) * l); tint(tube("leader", [p, p + (math.cos(a) * l * .7, h * .5, math.sin(a) * l * .7), e], .0042, matte, 5, res=3), LH("5d4632")); [tint(tube("bud", [e - (0, .02 + .05 * k, 0), e + (math.cos(a + k * 2) * .014, .006 - .05 * k, math.sin(a + k * 2) * .014)], .0036, matte, 4, res=1), LH("7a6340")) for k in range(3)]
    # the stand: green plastic, wide foot and water bowl
    G = LH("1d7466"); tint(lathe("stand", [(.235, 0), (.24, .012), (.225, .03), (.16, .055), (.125, .075), (.128, .12), (.150, .155), (.156, .160), (.150, .163), (.120, .12), (.05, .09)], (x0, .003, z0), gloss, 30), G); [tint(tube("screw", [(x0 + math.cos(a) * .165, .135, z0 + math.sin(a) * .165), (x0 + math.cos(a) * .03, .135, z0 + math.sin(a) * .03)], .006, gloss, 6), LH("c9c9c4")) for a in (.4, 1.97, 3.54, 5.11)]
    # topper: a small round snow face under a ruffled orange hat
    ty = 2.075; c = np.array([x0 + .005, ty, z0 + .150]); L = [tint(ball("face", .068, (c[0], c[1], c[2]), cloth, 3, (1.25, .92, .62)), LH("e9eef0")), tint(ball("hat", .072, (c[0], c[1] + .048, c[2] - .004), cloth, 3, (1.22, .66, .68)), LH("e2631c")), tint(ball("nose", .009, (c[0], c[1] - .002, c[2] + .041), gloss, 2), LH("3b2a24"))]
    L += [tint(ball("eye", .0065, (c[0] + s * .026, c[1] + .012, c[2] + .034), gloss, 2), LH("1d1a1c")) for s in (-1, 1)] + [tint(tube("smile", [(c[0] - .018, c[1] - .018, c[2] + .036), (c[0], c[1] - .027, c[2] + .036), (c[0] + .018, c[1] - .018, c[2] + .036)], .0022, matte, 4), LH("5a3a34"))]
    L += [tint(ball("ruffle", .019, (c[0] + math.cos(a) * .078, c[1] + .030 + .012 * math.sin(a * 5), c[2] + math.sin(a) * .045), cloth, 2), LH("ee7a24")) for a in np.linspace(0, 6.28, 17)[:-1]]; ix("tree_topper", *L)
    # fairy lights: small bulbs on a wire that winds round the tree; most are violet
    pts, cols = [], []; n = 132; C = [("8a1cff", 82), ("2a34ff", 7), ("20e070", 8), ("ff8a1e", 7), ("ff3b2a", 7)]; w = np.array([q for _, q in C], float); w /= w.sum(); Q = []
    for i in range(n * 3):
        t = i / (n * 3); y = .42 + 1.50 * t; a = t * 6.283 * 9.5; R = prof(y) * (1.0 + .05 * math.sin(i * 1.7)); p = (x0 + math.cos(a) * R * .92, y + .02 * math.sin(i * .9), max(z0 + math.sin(a) * R * .92, -4.44)); Q.append(p)
        if i % 3 == 1: pts.append((p[0] + math.cos(a) * .012, p[1] + .008, p[2] + math.sin(a) * .012)); cols.append(C[r.choice(5, p=w)][0])
    tint(wire("wire", Q, .0016, matte, 3, 1), LH("16301f")); B = []
    for p, c_ in zip(pts, cols): B.append(tint(blunt(lathe)("bulb", [(0, -.007), (.0042, -.003), (.0036, .006), (0, .010)], p, gloss, 5), LH(c_)))
    o = ix("tree_lights", *B); o["pts"] = [round(float(q), 3) for p in pts for q in p]; o["cols"] = [int(c_, 16) for c_ in cols]
    o = bpy.data.objects["tree_fir"]; o["tips"] = [round(float(q), 3) for p in tips[8:150] for q in p]

# ================================================================ the music corner on the carpet ledge (its top is y .16), everything facing east
LY = .163
def knobs(L, xs, zs, y, r=.008, h=.012, col="1a1a1c", cap="d8d8da"):
    for x in xs:
        for z in zs: L += [tint(cyl("knob", r, h, (x, y, z), gloss, n=10, bevel=0, r2=r * .86), LH(col)), tint(box("mark", .0018, .0008, r * 1.4, (x, y + h, z - r * .2), matte, bevel=0), LH(cap))]
def keyboard(L, w, d, y, z0, n, first=0, keep=None):
    """n white keys along x, fronts at +z; returns the keys apart so that they can move"""
    kw = w / n; W_, B_ = [], []; blk = {0, 1, 3, 4, 5}
    for i in range(n):
        W_.append(tint(box(f"w{i}", kw * .93, .012, d, ((i + .5) * kw - w / 2, y, z0), gloss, bevel=.0012, seg=1), LH("f0eee6")))
        if (i + first) % 7 in blk and i < n - 1: B_.append(tint(box(f"b{i}", kw * .52, .012, d * .62, ((i + 1) * kw - w / 2, y + .009, z0 - d * .19), gloss, bevel=0), LH("141315")))
    return W_, B_
def music():
    r = np.random.default_rng(8)
    # two-tier synthesiser, keys to the east. Modelled facing +z, then turned by 90 degrees
    w, d = .62, .355; L = [tint(box("syn", w, .040, d, (0, .006, 0), gloss, bevel=.006), LH("18181a")), tint(box("cheek", .014, .052, d + .006, (-w / 2 - .005, .003, 0), gloss, bevel=.004), LH("101012")), tint(box("cheek", .014, .052, d + .006, (w / 2 + .005, .003, 0), gloss, bevel=.004), LH("101012")), tint(box("up", w - .01, .026, .15, (0, .044, -.098), gloss, bevel=.005), LH("1c1c1e"))]
    pn = grid("panel", w - .02, .205, 1, 1, printsg, (0, .0465, .008)); rect(pn, (0, 110, 512, 290)); pn2 = grid("panel2", w - .03, .135, 1, 1, printsg, (0, .0707, -.099)); rect(pn2, (0, 0, 512, 112)); L += [pn, pn2]
    for row in range(2): knobs(L, np.linspace(-.27, .27, 13), [.002 + row * .034], .0465, .0078)
    knobs(L, np.linspace(.08, .28, 6), [-.128], .0707, .006); [L.append(tint(box("fader", .006, .008, .012, (-.12 + k * .016, .0465, .066 + r.uniform(-.008, .008)), matte, bevel=.001, seg=1), LH("e2e2e2"))) for k in range(9)]
    W1, B1 = keyboard(L, w - .05, .108, .042, .122, 22); W2, B2 = keyboard(L, .40, .062, .0705, -.066, 19, 2); at = (.455, LY, -2.98); group([*L, *W2, *B2], at, 86); group([*W1, *B1], at, 86); ix("synth", *L, *W2, *B2); o = ix("synth_keys", *W1, *B1)
    # white studio monitor with the yellow cone, facing east
    M = Matrix.Translation(P(.38, LY, -2.35)) @ Matrix.Rotation(math.radians(80), 4, "Z"); S = [tint(cyl("well", .071, .03, (0, .125, .1351 - .030), matte, rx=90, n=30, bevel=0, base=False), LH("101012")), TH.monitor(.245, .375, .27, gloss, LH("eceef2")), tint(put(lathe("guide", [(.047, 0), (.0455, .0022), (.043, .0014), (.030, -.0060), (.0165, -.0095), (.0165, -.002)], (0, 0, 0), gloss, 36), (0, .285, .1352), rx=90), LH("161618")), tint(box("name", .040, .0045, .0012, (.052, .058, .1350), gloss, bevel=0), LH("8d8f94")), tint(put(lathe("ring", [(.085, 0), (.082, .009), (.074, .011), (.070, .008), (.070, 0)], (0, 0, 0), gloss, 40), (0, .125, .1345), rx=90), LH("1b1b1d")), tint(ball("dome", .0150, (0, .285, .1280), gloss, 2, (1, 1, .55)), LH("3a3a3e")), tint(box("port", .115, .017, .010, (0, .030, .131), matte, bevel=.004), LH("0a0a0b")), tint(box("led", .012, .006, .006, (.0, .222, .1345), gloss, bevel=.001, seg=1), LH("dfe3ea"))]
    cone = lathe("cone", [(.0715, .006), (.067, .0085), (.060, .006), (.026, .0015), (.022, .0045), (0, .004)], (0, 0, 0), gloss, 36); me = cone.data; tint(cone, LH("e6cf1e")); a = me.color_attributes["Col"].data
    for p in me.polygons:
        q = math.hypot(p.center.x, p.center.y); c = "171719" if q < .024 or q > .060 else "e4cd1a"
        for i in p.loop_indices: a[i].color_srgb = (*hexc(c), 1)
    cone.matrix_world = Matrix.Translation(P(0, .125, .1356)) @ Matrix.Rotation(math.radians(90), 4, "X")
    for o in S + [cone]: o.matrix_world = M @ o.matrix_world
    ix("speaker", *S); ix("speaker_cone", cone)
    # pocket calculator-synth, black practice amp behind, pedals in a row, booklet
    def slab(name, w, h, d, at, ry, col, art=None, rx=0, mt=None, face="top"):
        b = tint(box(name, w, h, d, (0, 0, 0), gloss, bevel=min(.006, h * .3)), LH(col)); G = [b]
        if art: f = grid(name + "_art", w - .010, d - .010, 1, 1, mt or prints, (0, h + .0007, 0)); rect(f, art); G.append(f)
        return group(G, at, ry, rx)
    slab("calc", .085, .014, .155, (.655, LY, -2.555), 74, "14181a", R_["calc"]); slab("booklet", .20, .006, .27, (.40, LY, -3.46), 82, "e8e6de", R_["booklet"]); slab("booklet2", .19, .004, .20, (.36, LY, -3.90), 100, "f0eee8")
    A = [tint(box("amp", .235, .20, .15, (0, 0, 0), matte, bevel=.012, seg=3), LH("141416")), tint(box("amp_g", .20, .115, .006, (0, .014, .074), matte, bevel=.002), LH("26262a")), tint(tube("amp_h", [(-.07, .198, 0), (-.06, .226, 0), (.06, .226, 0), (.07, .198, 0)], .006, matte, 6), LH("1c1c1e"))]; [A.append(tint(cyl("amp_k", .011, .012, (-.08 + k * .04, .165, .080), gloss, rx=90, n=12, bevel=0, base=False), LH("c9c9cc"))) for k in range(5)]; [A.append(tint(cyl("amp_c", .034, .004, (s * .05, .07, .0785), matte, rx=90, n=20, bevel=0, base=False), LH("0c0c0e"))) for s in (-1, 1)]; group(A, (.155, LY, -2.80), 88)
    B = slab("wpedal", .072, .036, .118, (0, 0, 0), 0, "e9ecef"); f = grid("wart", .058, .05, 1, 1, prints, (0, .037, -.022)); rect(f, (664, 440, 700, 486)); B.append(f); knobs(B, (-.018, .018), (.014,), .036, .006, .010, "222226"); B.append(tint(cyl("sw", .007, .012, (0, .036, .042), gloss, n=12), LH("c9ccd0"))); group(B, (.20, LY + .022, -3.10), 88, 38)
    B = slab("pink", .315, .042, .112, (0, 0, 0), 0, "dc9cc4", R_["pink"]); knobs(B, np.linspace(-.125, .125, 6), (-.022,), .042, .0085, .014, "2b2229", "f4e8f0"); [B.append(tint(cyl("sw", .0075, .013, (x, .042, .034), gloss, n=12), LH("cfd2d6"))) for x in (-.11, 0, .11)]; group(B, (.165, LY + .030, -3.40), 88, 44)
    B = slab("tape", .195, .028, .118, (.45, LY, -3.71), 78, "2a7ea6", R_["tape"], mt=printsg)
    # the yellow folding box, a little tent
    Vt = [(-.095, 0, .075), (.095, 0, .075), (.095, 0, -.075), (-.095, 0, -.075), (-.085, .205, .020), (.085, .205, .020), (.085, .205, -.020), (-.085, .205, -.020)]; O = [raw("yel", [Vt[i] for i in q], [(0, 1, 2, 3)], prints, [((R_["yellow"][0] + 3 + u * 194) / 1024, (1024 - 594 + 3 + v * 178) / 1024) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))], smooth=False) for q in ((0, 1, 5, 4), (2, 3, 7, 6))]; O.append(tint(raw("yels", Vt, [(1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7)], matte, smooth=False), LH("dfa609"))); knobs(O, (-.05, 0, .05), (-.0,), .205, .008, .012, "3a3414"); group(O, (.17, LY, -3.735), 76)
    # effects board with switches and an expression treadle, two tiny grey gadgets
    B = slab("fx", .40, .044, .225, (0, 0, 0), 0, "2c2e30", R_["fx"], mt=printsg); [B.append(tint(cyl("sw", .0095, .017, (x, .0445, z), gloss, n=14), LH("c4c8cc"))) for x in np.linspace(-.165, .10, 5) for z in (.075, .012)]; knobs(B, np.linspace(-.17, -.02, 5), (-.075,), .0445, .008, .013); B.append(tint(box("treadle", .072, .018, .19, (.155, .050, 0), matte, rx=4, bevel=.005), LH("1a1b1c"))); group(B, (.505, LY, -4.00), 82)
    for x, z, ry in ((.60, -3.36, 70), (.625, -3.475, 84)): B = slab("gad", .056, .016, .078, (0, 0, 0), 0, "8f9194"); [B.append(tint(box("gk", .009, .003, .009, (-.017 + i * .0115, .016, -.022 + j * .0125), matte, bevel=0), LH("e8e8e8" if (i + j) % 3 else "3a3c40"))) for i in range(4) for j in range(4)]; group(B, (x, LY, z), ry)
    for pts, c in (([(.36, LY + .05, -2.80), (.30, LY + .006, -2.62), (.24, LY + .005, -2.60), (.22, LY + .03, -2.46)], "161618"), ([(.24, LY + .03, -3.2), (.33, LY + .006, -3.23), (.30, LY + .006, -3.12), (.29, LY + .03, -3.06)], "1a1a1c"), ([(.28, LY + .02, -3.55), (.36, LY + .006, -3.62), (.34, LY + .006, -3.82), (.42, LY + .02, -3.88)], "b8322e"), ([(.10, LY + .01, -2.86), (.07, LY + .005, -3.3), (.06, LY + .005, -3.9), (.10, LY + .006, -4.38)], "161618")): tint(tube("cable", pts, .0032, matte, 6), LH(c))
    # autoharp and ukulele leaning on the short wall at the north end of the opening
    hw = [(-.62, 0), (.62, 0), (1., .10), (.98, .14), (.36, .97), (.28, 1.), (-.28, 1.), (-.36, .97), (-.98, .14), (-1., .10)]; hw = [(x * .16, y * .50) for x, y in hw]; n = len(hw); V = [(x, y, z) for z in (0, .038) for x, y in hw]; H = [tint(raw("harp", V, [tuple(range(n))[::-1], *[(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]], gloss, smooth=False), LH("2a1710"))]
    HX = lambda x, y: ((x / .32 + .5) * 296 + 2) / 1024; H.append(raw("harpf", [(x, y, .0385) for x, y in hw], [tuple(range(n))], printsg, [(HX(x, y), (2 + y / .50 * 426) / 1024) for x, y in hw], smooth=False))
    for k in range(5): H.append(tint(box("bar", .235 - k * .012, .014, .016, (0, .20 + k * .030, .046), gloss, bevel=.003), LH("16161a")))
    for s in (-1, 1): H.append(tint(box("barend", .016, .16, .022, (s * (.125 - .018), .19, .040), gloss, bevel=.003, rz=0), LH("1a1a1e")))
    for k in range(18): t = k / 17; H.append(tint(cyl("pin", .0026, .016, (-.050 + t * .100, .478 - .012 * (k % 2), .044), gloss, rx=90, n=6, bevel=0, base=False), LH("cfd2d6")))
    group(H, (.215, LY, -4.13), 68, -14); ix("autoharp", *H)
    out = []; body = [(.0, 0), (.040, .003), (.068, .022), (.078, .058), (.072, .092), (.056, .118), (.052, .135), (.058, .160), (.060, .182), (.050, .206), (.026, .222), (.018, .226)]; pr = [*body, *[(-x, y) for x, y in body[::-1][:-1]]]; n = len(pr); V = [(x * k_, y, z) for z, k_ in ((-.052, .97), (-.048, 1.), (0, 1.)) for x, y in pr]
    K = [tint(raw("ukb", V, [tuple(range(n))[::-1], *[(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(2) for i in range(n)]], gloss), LH("7a3a1c")), raw("ukf", [(x, y, .0004) for x, y in pr], [tuple(range(n))], printsg, [((302 + (x / .16 + .5) * 176) / 1024, (2 + y / .23 * 396) / 1024) for x, y in pr], smooth=False)]; sharp(K[0], 40)
    K += [tint(box("neck", .036, .245, .020, (0, .218, -.010), gloss, bevel=.006), LH("8a4826")), tint(box("board", .037, .250, .006, (0, .200, .003), matte, bevel=.001, seg=1), LH("2a1710")), tint(box("head", .052, .085, .013, (0, .462, -.014), gloss, bevel=.004, rx=6), LH("6e3418")), tint(box("nut", .036, .004, .008, (0, .452, .004), gloss, bevel=0), LH("efe9d8"))]; K += [tint(box("fret", .036, .0014, .0016, (0, .235 + k * .0205, .0062), gloss, bevel=0), LH("d6cfae")) for k in range(11)]
    K += [tint(cyl("peg", .006, .020, (s * .034, .480 + q * .036, -.012), gloss, rz=90, n=10, base=False), LH("efe9dc")) for s in (-1, 1) for q in (0, 1)]; UK = (.30, LY, -4.40); group(K, UK, 26, -14); ix("uke", *K)
    st = [tint(wire("string", [(x * 1.35, .050, .009), (x, .455, .0085)], .0008, gloss, 3, 1), LH("f0ece0")) for x in (-.0115, -.0038, .0038, .0115)]; group(st, UK, 26, -14); ix("uke_strings", *st)
    # felt bin, two frosted crystal bowls with a wooden mallet, clip lamp and its flex in the corner
    def bin_(x, z, w, h, col, ry): V, F = [], []; r2 = np.random.default_rng(int(x * 100)); prof = [(.80, 0), (.90, .03), (.97, .5), (1., .97), (1.0, 1.), (.955, .985), (.93, .5), (.84, .06), (0, .05)]; n = 24; th = np.linspace(0, 2 * math.pi, n, endpoint=False); sq = (np.abs(np.cos(th)) ** 5 + np.abs(np.sin(th)) ** 5) ** (-1 / 5); wob = r2.normal(0, .035, n); wob = (wob + np.roll(wob, 1) + np.roll(wob, -1)) / 2; [V.extend([(math.cos(a) * q * f * w / 2 * (1 + wb * y), y * h * (1 + wb * .5 * y), math.sin(a) * q * f * w / 2 * (1 + wb * y)) for a, q, wb in zip(th, sq, wob)]) for f, y in prof]; F = [(j * n + (i + 1) % n, j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n) for j in range(len(prof) - 1) for i in range(n)]; o = tint(raw("bin", V, F, cloth), LH(col)); return group([o], (x, LY, z), ry)
    bin_(.61, -4.27, .22, .19, "c3b3a2", 20); [tint(tube("roll", [(.57 + k * .035, LY + .03, -4.29 + .03 * (k % 2)), (.55 + k * .045, LY + .20 + .02 * k, -4.31 + .05 * (k % 2))], .013, matte, 8, res=2), LH(c)) for k, c in enumerate(("e8dccb", "b98a6a", "ddd6cc"))]
    frost = mat("crystal", (.86, .87, .88), .42); 
    for nm, x, z, s in (("bowl_a", .92, -4.33, 1.), ("bowl_b", 1.17, -4.36, .82)): y0 = 0; b = lathe("crystal", [(0, 0), (.055 * s, .001), (.092 * s, .014 * s), (.112 * s, .05 * s), (.118 * s, .175 * s), (.1175 * s, .180 * s), (.112 * s, .178 * s), (.106 * s, .055 * s), (.085 * s, .022 * s), (0, .014 * s)], (x, y0 + .012, z), frost, 36); ring_ = tint(lathe("oring", [(.045, 0), (.052, .003), (.052, .012), (.045, .014)], (x, y0 + .001, z), matte, 20), LH("2a2a2e")); ix(nm, b); 
    tint(tube("mallet", [(.83, .195, -4.28), (1.02, .185, -4.37)], .008, gloss, 8, res=2), LH("d9a45c")); tint(ball("mhead", .018, (1.025, .186, -4.373), cloth, 2, (1.2, 1, 1)), LH("ece6da"))
    tint(cyl("lampbase", .055, .018, (1.38, 0, -4.40), matte, n=24), LH("17171a")); tint(tube("goose", [(1.38, .015, -4.40), (1.385, .22, -4.42), (1.36, .40, -4.44), (1.42, .50, -4.42), (1.50, .50, -4.38)], .006, matte, 6), LH("1b1b1e")); tint(cyl("shade", .022, .05, (1.50, .478, -4.38), gloss, r2=.012, n=16), LH("1b1b1e")); tint(tube("flex", [(1.38, .012, -4.36), (1.31, .006, -4.25), (1.40, .006, -4.20), (1.46, .006, -4.30), (1.42, .10, -4.49), (1.40, .30, -4.515)], .003, matte, 5), LH("1b1b1e")); tint(box("plate", .07, .115, .008, (1.40, .28, -4.522), gloss, bevel=.002), LH("e8e4da")); o = tint(box("card", .16, .26, .004, (1.215, .20, -4.42), matte, bevel=0, rx=-16, ry=8), LH("eef0f2"))

# ================================================================ the straw mat with the half-finished garland, and two soft animals who supervise
MAT = (1.31, -2.70); MRY = 5
def weave_img():
    h = w = 512; Y, X = np.mgrid[0:h, 0:w]; a = np.zeros((h, w, 3)); s = 6; row = (Y // s); tw = np.sin((X + row * 3) * 2 * math.pi / 12) * .5 + .5; v = np.sin(((Y % s) + .5) / s * math.pi) ** .6; base = mixc(hexc("c6a26a") * np.ones((h, w, 3)), hexc("dcc190") * np.ones((h, w, 3)), .35 + .4 * tw + .2 * NT[:h, :w]); a = base * (.80 + .20 * v)[..., None] * (1 + .05 * NF[:h, :w])[..., None]; b = slice(0, 0)
    e = 96; u = (X[:e] / 512 * 24) % 1; q = Y[:e] / e; z = np.abs(u - .5) * 2; k = np.abs(z - (.15 + .7 * np.abs(q * 2 - 1))) < .13; k2 = np.hypot((u - .5) * .9, (q - .5)) < .13; c = np.where(k[..., None], hexc("8f6a48"), hexc("3a211a")); c = np.where(k2[..., None], hexc("8d3a2a"), c); a[:e] = c * (1 + .12 * NF[:e, :w])[..., None]; return np.clip(a, 0, 1)
def pompom(x, y, z, q, col, n=170, seed=0): b = tint(ball("pom", q * .78, (x, y, z), cloth, 2), LH(col)); f = tint(fur("pomf", b, int(n * 1.6), q * .36, cloth, seed, .30, q * .14), LH(col)); return [b, f]
def redbell(x, z, a, lean=70): 
    G = [tint(lathe("rb", [(.0, 0), (.0105, .0015), (.0155, .008), (.0165, .015), (.0135, .023), (.006, .0275)], (0, 0, 0), gloss, 10), LH("c4141a")), tint(cyl("cap", .0065, .006, (0, .026, 0), brass, n=8, bevel=0), LH("d9a52c")), wire("hook", [(0, .031, 0), (.005, .039, 0), (0, .046, 0), (-.005, .039, 0), (0, .031, 0)], .0012, brass, 3, 1)]; G[1].data.materials.clear(); G[1].data.materials.append(brass); return group(G, (x, .044, z), a, lean, k=1.28)
def mat_craft():
    ml = image("weave", weave_img()); st = pbr("straw", ml, rough=.85); W, D = .98, .92; r = np.random.default_rng(23); s0 = 96 / 512
    top = grid("mat", W - .05, D - .05, 20, 20, st, (0, .0245, 0), fn=lambda x, z: (0, .0015 * math.sin(x * 9 + 1) * math.sin(z * 8), 0)); uv = top.data.uv_layers.active.data
    for l in uv: l.uv = (l.uv.x, s0 + .004 + l.uv.y * (1 - s0 - .008))
    L = [top]; box_uv = lambda o, long: [setattr(u, "uv", (o.data.vertices[lp.vertex_index].co[long] * 1.0 + .5, .006 + (s0 - .012) * min(1, max(0, (o.data.vertices[lp.vertex_index].co[1 - long] * (1 if long == 0 else 1) + o.data.vertices[lp.vertex_index].co.z + .04) / .08)))) for u, lp in zip(o.data.uv_layers.active.data, o.data.loops)]
    for s in (-1, 1): a = box("hem", W, .026, .030, (0, 0, s * (D / 2 - .014)), st, bevel=.009, seg=3); box_uv(a, 0); b = box("hem", .030, .0258, D - .02, (s * (W / 2 - .014), 0, 0), st, bevel=.009, seg=3); box_uv(b, 1); L += [a, b]
    group(L, (MAT[0], .002, MAT[1]), MRY)
    X = lambda x, z: (MAT[0] + x * math.cos(math.radians(MRY)) + z * math.sin(math.radians(MRY)), MAT[1] - x * math.sin(math.radians(MRY)) + z * math.cos(math.radians(MRY)))
    # red bells spilled between the animals and the garland
    for k in range(40):
        t = r.normal(0, 1, 2); x, z = (.10 + t[0] * .115, .02 + t[1] * .095) if k < 35 else [(-.17, .13), (-.21, .10), (-.13, .15), (-.02, .385), (-.545, .30)][k - 35]; x, z = (x - .12, z) if x > .20 and k < 35 else (x, z); x, z = X(x, z); redbell(x if k != 39 else .80, z, r.uniform(0, 360), r.uniform(62, 92)) if k != 39 else group(redbell(.93, -2.13, 40, 80), (0, -.024, 0))
    # tassels, white string, tiny silver fittings
    for k in range(20): x, z = X(.20 + r.normal(0, .02), .135 + r.normal(0, .012)); a = r.uniform(-.8, .8); tint(wire("tassel", [(x, .036, z), (x + math.sin(a) * .03, .038, z + math.cos(a) * .03), (x + math.sin(a) * .058, .031, z + math.cos(a) * .058)], .0046, cloth, 4, 1), LH("b8161c"))
    S = lambda pts, q=.0024, c="ece2c8": tint(wire("string", [(*X(a, b)[:1], y, X(a, b)[1]) for a, y, b in pts], q, matte, 4, 4), LH(c))
    S([(-.30, .034, .10), (-.25, .040, .03), (-.14, .042, .0), (-.03, .036, .05), (-.06, .034, .13), (-.12, .036, .19)], .0032); S([(-.33, .031, .13), (-.29, .034, .11), (-.26, .031, .14)]); S([(.02, .033, .19), (.07, .036, .22), (.05, .033, .25), (.01, .035, .23), (.06, .033, .20)]); S([(-.36, .031, -.17), (-.32, .033, -.20), (-.28, .031, -.18)]); S([(-.32, .033, -.20), (-.31, .031, -.24)]); S([(-.02, .033, -.03), (.03, .038, -.01), (.09, .034, .04), (.14, .037, .02)]); S([(.05, .034, .09), (.12, .037, .12), (.17, .033, .08)])
    for k in range(16): x, z = X(.0 + r.normal(0, .05), -.02 + r.normal(0, .035)); tint(ball("bead", .0042, (x, .031, z), gloss, 1), LH(r.choice(["d8d8dc", "c8ccd2", "e8d9b0"])))
    x, z = X(-.295, .07); tint(ball("clay", .022, (x, .042, z), matte, 2, (1.3, .6, 1)), LH("8f8378"))
    for a, b, q, c in ((-.115, .20, .030, "5fd3bd"), (-.075, .27, .038, "11a5bd"), (-.05, -.33, .026, "eab81c"), (-.09, -.36, .020, "f0c52a"), (-.02, -.26, .034, "e8196f"), (.015, -.21, .030, "4b2f9a"), (-.055, -.21, .026, "d21d80"), (.035, -.28, .022, "7a1f6a"), (.02, -.35, .020, "27348f")): x, z = X(a, b); pompom(x, .027 + q * .85, z, q, c, 110, int(b * 100) + 60)
    # small kraft sack of clay buttons, and the red foil bag
    x, z = X(.085, -.36); o = lathe("sack", [(.0, .0), (.05, .002), (.060, .03), (.056, .07), (.046, .092), (.052, .112), (.049, .110), (.040, .09), (.0, .075)], (x, .028, z), matte, 16); rough_up(o, .018, .035, 3); tint(o, LH("b99a72")); [tint(ball("btn", .015, (x + .022 * math.cos(k * 2.1), .115 + .004 * k, z + .022 * math.sin(k * 2.1)), matte, 1), LH("6b4a35")) for k in range(4)]
    b = box("foil", .235, .075, .155, (0, 0, 0), printsg, bevel=.02, seg=2); bm = bmesh.new(); bm.from_mesh(b.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True); 
    for v in bm.verts: e = min(1, (.1175 - abs(v.co.x)) / .06); v.co.z = .0375 + (v.co.z - .0375) * (.16 + .95 * e ** .5); v.co.y *= .94 + .10 * (1 - e)
    bm.to_mesh(b.data); bm.free(); rough_up(b, .022, .045, 5); b.data.shade_smooth(); rect(b, R_["foil"], axes=(1, 2)); x, z = X(.29, -.36); group([b], (x, .028, z), -24)
    # the sloth: grey fur, pale mask, dark eye bands, two pale paws stretched out in front
    G = []; coat = lambda b, n, l, seed, c: tint(fur("fur", b, int(n * 1.55), l * .9, cloth, seed, .5, .0066), LH(c)); X0 = X(.30, .02)
    def part(nm, q, at, sq, c, n, l=.016, c2=None, sub=2): b = tint(ball(nm, q, at, cloth, sub, sq), LH(c)); G.append(b); G.append(coat(b, n, l, len(G), c2 or c)) if n else None; return b
    part("bodyb", .078, (0, .066, -.10), (1., .84, 1.25), "857a72", 620); part("bodyf", .070, (0, .066, .005), (1., .88, 1.1), "7f7770", 420); part("hood", .062, (0, .118, .052), (1.04, .92, .95), "8d857d", 420)
    m_ = part("mask", .050, (0, .116, .074), (1.02, .84, .82), "eee9e1", 150, .006, sub=3); [part("band", .017, (s * .024, .119, .108), (1.35, .50, .42), "4a3d38", 0, sub=2).rotation_euler.rotate(Euler((0, 0, 0))) for s in (-1, 1)]; [part("eye", .0052, (s * .019, .122, .1165), (1, 1, 1), "0c0a0a", 0, sub=2) for s in (-1, 1)]; part("snout", .017, (0, .104, .112), (1.1, .75, .7), "d9d2c9", 0, sub=2); part("nose", .0065, (0, .110, .123), (1.3, .8, .7), "1f1816", 0, sub=2)
    for s in (-1, 1): part("arm", .028, (s * .040, .046, .100), (.95, .85, 2.1), "79716b", 170); part("paw", .017, (s * .036, .040, .165), (1.1, .75, 1.5), "f0ebe2", 60, .008, sub=2); part("leg", .030, (s * .075, .045, -.13), (.9, .8, 1.7), "79716b", 120)
    group(G, (X0[0], .003, X0[1]), 22); ix("sloth", *G)
    # the white one, face down in the wool
    G = []; X1 = X(.115, -.145); part("wb", .092, (0, .092, 0), (1.12, .86, .95), "f1eee6", 900, .015); part("wh", .064, (.115, .098, .010), (1.05, .92, .95), "f4f1ea", 460, .013); [part("we", .020, (.135 + s * .004, .150, .010 + s * .036), (.7, 1.2, .6), "e9e2d8", 60, .008, sub=2) for s in (-1, 1)]; part("wn", .007, (.180, .104, .012), (1, 1, 1), "3a2f2c", 0, sub=2); [part("wey", .005, (.166, .120, .012 + s * .024), (1, 1, 1), "141012", 0, sub=2) for s in (-1, 1)]; group(G, (X1[0], .024, X1[1]), 8); ix("lamb", *G)

# ================================================================ on the carpet and on the short wall
def floor_things():
    # tall crumpled paper bag with kindling for the stove
    bx, bz = 2.90, -2.72; r = np.random.default_rng(31); w, d, h = .29, .19, .37; nx, nz, ny = 9, 6, 11; per = [(-w / 2 + w * i / nx, d / 2) for i in range(nx)] + [(w / 2, d / 2 - d * i / nz) for i in range(nz)] + [(w / 2 - w * i / nx, -d / 2) for i in range(nx)] + [(-w / 2, -d / 2 + d * i / nz) for i in range(nz)]; n = len(per); ln_ = np.r_[0, np.cumsum([math.dist(per[i], per[(i + 1) % n]) for i in range(n)])]; from mathutils import noise
    V, U = [], []; x0, y0, x1, y1 = R_["floral"]
    for j in range(ny + 1):
        t = j / ny
        for i in range(n + 1):
            x, z = per[i % n]; nn = noise.noise(Vector((x * 11 + 3, t * 5.5, z * 11 + (0 if i % n < nx else 5)))); m2 = noise.noise(Vector((x * 30, t * 14, z * 30))); f = 1 + (.10 * t + .02) * nn * 1.6 + .035 * m2; rim = .020 * math.sin(i * 1.3) + .03 * nn if j == ny else 0; V.append((x * f + .012 * t * nn, h * t + rim, z * f * (1 + .10 * t) + .018 * nn * t)); s_ = ln_[i] / ln_[-1] * 1.98; s_ = s_ if s_ <= 1 else 2 - s_; U.append(((x0 + 3 + max(0, s_) * (x1 - x0 - 6)) / 1024, (1024 - y1 + 3 + t * (y1 - y0 - 6)) / 1024))
    F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(ny) for i in range(n)]; o = raw("bag", V, F, paper, U); sharp(o, 28); L = [o, tint(box("bagfloor", w * .96, .004, d * .96, (0, .003, 0), matte, bevel=0), LH("8a6a4c"))]
    for k in range(11): q = split_log(r.uniform(.26, .34), r.uniform(.016, .034), 60 + k, [0, 1, 2][k % 3]); L.append(put(q, (r.uniform(-.09, .09), .19 + r.uniform(0, .06), r.uniform(-.05, .05)), r.uniform(0, 180), r.uniform(-12, 12), r.uniform(66, 88)))
    for s in (-1, 1): L.append(tint(tube("bagh", [(-.05, h - .01, s * (d / 2 + .006)), (-.045, h + .08, s * (d / 2 + .012)), (0, h + .105, s * (d / 2 + .005)), (.045, h + .075, s * (d / 2 + .012)), (.05, h - .01, s * (d / 2 + .006))], .0035, matte, 6), LH("b8966f")))
    group(L, (bx, .002, bz), 24)
    # little painted stool: turned red legs, white and red top with a gold flower
    sx, sz = 2.93, -1.88; L = [tint(box("stl", .36, .022, .235, (0, .178, 0), gloss, bevel=.007, seg=3), LH("efe6da")), rect(grid("stlt", .346, .221, 1, 1, printsg, (0, .2006, 0)), R_["stool"]), tint(box("apron", .30, .036, .175, (0, .144, 0), gloss, bevel=.004), LH("a81a28"))]
    for a in (-1, 1):
        for b in (-1, 1): q = tint(lathe("leg", [(.010, 0), (.014, .004), (.011, .020), (.016, .040), (.018, .055), (.012, .070), (.015, .078), (.012, .090), (.019, .115), (.017, .135), (.020, .150), (.020, .178)], (0, 0, 0), gloss, 14), LH("b51f2e")); L.append(put(q, (a * .145, 0, b * .085), 0, b * -4, a * 4))
    group(L, (sx, .002, sz), -14); ix("stool", *L)
def pier():
    # the framed meadow painting leaning on the ledge of the short wall
    w, h, f = .205, .265, .028; L = [rect(picture("pic", w, h, prints, (0, h / 2 + f, .004)), R_["painting"]), tint(box("back", w, h, .008, (0, f, -.008), matte, bevel=0), LH("4a3a2c"))]
    for s in (-1, 1): L += [timber(box("fr", w + 2 * f, f, .022, (0, f / 2 + h / 2 + s * (h + f) / 2, 0), wood, bevel=.003), 1), timber(box("fr", f, h, .0216, (s * (w + f) / 2, f, 0), wood, bevel=.003), 1)]
    group(L, (.150, 1.164, -4.383), 90, -9); ix("painting", *L)

# ================================================================ build
import re
def leafy():
    """for Cycles only (previews and the light bake): real leaves let light through, and shaded normals would turn opaque cards black"""
    o = bpy.data.objects.get("tree_fir")
    if not o: return
    a = o.data.attributes.get("custom_normal"); a and o.data.attributes.remove(a); nt = o.data.materials[0].node_tree; b = nt.nodes["Principled BSDF"]; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); al = b.inputs["Alpha"].links[0].from_socket; col = b.inputs["Base Color"].links[0].from_socket; nt.links.remove(b.inputs["Alpha"].links[0]); b.inputs["Alpha"].default_value = 1
    t, m1, m2, tr = [nt.nodes.new(k) for k in ("ShaderNodeBsdfTranslucent", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent")]; g = nt.nodes.new("ShaderNodeGamma"); g.inputs[1].default_value = .7; nt.links.new(col, g.inputs[0]); nt.links.new(g.outputs[0], t.inputs[0]); m1.inputs[0].default_value = .5
    for x, y in ((b.outputs[0], m1.inputs[1]), (t.outputs[0], m1.inputs[2]), (al, m2.inputs[0]), (tr.outputs[0], m2.inputs[1]), (m1.outputs[0], m2.inputs[2]), (m2.outputs[0], out.inputs[0])): nt.links.new(x, y)
def pack(path):
    """rewrites the glb with small vertex formats (8-bit normals and colours, 16-bit UVs where they fit) and without the attributes a material never reads"""
    import struct
    b = path.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); d = b[28 + n:]; A, BV = j["accessors"], j["bufferViews"]; T = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32}; K = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    def rd(a): v = BV[a["bufferView"]]; k = K[a["type"]]; x = np.frombuffer(d, T[a["componentType"]], a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k); return x.astype(np.float32) / {5121: 255., 5123: 65535.}.get(a["componentType"], 1.) if a.get("normalized") else x
    out, nv, na = bytearray(), [], []
    def view(raw_, target=None, stride=None): out.extend(b"\0" * (-len(out) % 4)); nv.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(raw_), **({"target": target} if target else {}), **({"byteStride": stride} if stride else {})}); out.extend(raw_); return len(nv) - 1
    def acc(x, ct, ty, norm=False, target=34962, **k): na.append({"bufferView": view(x.tobytes(), target, x.shape[1] * x.itemsize if target == 34962 else None), "componentType": ct, "count": len(x), "type": ty, **({"normalized": True} if norm else {}), **k}); return len(na) - 1
    for m in j["meshes"]:
        for p in m["primitives"]:
            a, mt = p["attributes"], j["materials"][p["material"]]; tex = "Texture" in json.dumps(mt); painted = mt["name"] in ("vcol", "gloss", "fuzz"); q = {}
            pos = rd(A[a["POSITION"]]).astype(np.float32); nr = np.zeros((len(pos), 4), np.int8); nr[:, :3] = np.round(np.clip(rd(A[a["NORMAL"]]), -1, 1) * 127); cols = [pos.view(np.uint8).reshape(len(pos), -1), nr.view(np.uint8)]; u = c4 = None
            if tex: u = rd(A[a["TEXCOORD_0"]]).astype(np.float32); u = np.round(u * 65535).astype(np.uint16) if u.min() >= 0 and u.max() <= 1 else u; cols.append(np.ascontiguousarray(u).view(np.uint8).reshape(len(pos), -1))
            if painted and "COLOR_0" in a: c = rd(A[a["COLOR_0"]]); c4 = np.full((len(c), 4), 255, np.uint8); c4[:, :3] = np.clip(np.round(c[:, :3] * 255), 0, 255); cols.append(c4)
            _, first, inv = np.unique(np.concatenate(cols, 1), axis=0, return_index=True, return_inverse=True); order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); first = first[order]; i = rank[inv.ravel()][rd(A[p["indices"]]).ravel()]   # equal corners become one
            pos, nr = pos[first], nr[first]; q["POSITION"] = acc(pos, 5126, "VEC3", min=pos.min(0).tolist(), max=pos.max(0).tolist()); na.append({"bufferView": view(nr.tobytes(), 34962, 4), "componentType": 5120, "count": len(pos), "type": "VEC3", "normalized": True}); q["NORMAL"] = len(na) - 1
            if u is not None: q["TEXCOORD_0"] = acc(u[first], 5123, "VEC2", True) if u.dtype == np.uint16 else acc(u[first], 5126, "VEC2")
            if c4 is not None: q["COLOR_0"] = acc(c4[first], 5121, "VEC4", True)
            i = i.astype(np.uint16 if len(pos) < 65536 else np.uint32); p["indices"] = acc(i[:, None], 5123 if i.itemsize == 2 else 5125, "SCALAR", target=34963); p["attributes"] = q
    for im in j["images"]: v = BV[im["bufferView"]]; im["bufferView"] = view(d[v["byteOffset"]:v["byteOffset"] + v["byteLength"]])
    j["accessors"], j["bufferViews"], j["buffers"] = na, nv, [{"byteLength": len(out)}]; j["extensionsUsed"] = sorted({*j.get("extensionsUsed", []), "KHR_mesh_quantization"}); j["extensionsRequired"] = sorted({*j.get("extensionsRequired", []), "KHR_mesh_quantization"}); t = json.dumps(j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4); out.extend(b"\0" * (-len(out) % 4))
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(out)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(out), b"BIN\0") + bytes(out)); log("packed", round(path.stat().st_size / 1e6, 2), "MB,", sum(a["count"] for a in na if a["type"] == "SCALAR") // 3, "triangles")
CAMS = {"wide": ((1.9, 1.55, .9), (2.35, .72, -4.2), 72), "fire": ((3.35, 1.55, -1.15), (5.35, .78, -4.2), 62), "corner": ((1.95, 1.5, -1.5), (.55, .22, -3.75), 66), "tree": ((2.0, 1.5, -1.6), (2.75, 1.15, -4.2), 66), "wall": ((3.6, 1.45, -1.6), (4.45, .95, -4.5), 55), "sign": ((4.3, 1.35, -2.4), (5.6, .85, -3.75), 46), "mat": ((1.9, 1.15, -1.75), (1.25, 0, -2.75), 48), "synth": ((1.25, 1.0, -2.7), (.35, .2, -3.2), 56), "harp": ((1.1, .85, -3.55), (.3, .35, -4.3), 50), "pier": ((.95, 1.45, -3.6), (.13, 1.32, -4.31), 40), "floor": ((2.0, 1.2, -1.2), (2.45, .15, -2.4), 50), "stovein": ((5.05, .85, -3.1), (5.6, .6, -3.75), 40)}
GROUPS = {k: globals()[k] for k in ("stone", "stove", "hearth_things", "aircon", "tree", "music", "mat_craft", "floor_things", "pier") if k in globals()}
for g in GROUPS if WANT is None else [g for g in GROUPS if g in WANT]: GROUPS[g](); log("built", g)
if DRAFT:
    out = pathlib.Path(os.environ.get("LN_OUT", str(BUILD))); leafy(); context("shell"); size = tuple(map(int, ARG.get("size", "450x600").split("x")))
    tr = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH" and not o.get("context")); log("triangles", tr)
    for c in ARG.get("cams", "wide").split(","): e, t, f = CAMS[c]; preview(out / f"p_{c}.png", e, t, f, size, int(ARG.get("samples", 16)), float(ARG.get("exp", 1)))
else:
    if "count" in sys.argv:
        from collections import Counter
        C = Counter()
        for o in bpy.context.scene.objects:
            if o.type == "MESH": C[(o.data.materials[0].name, re.sub(r"[.\d]+$", "", o.name))] += len(o.data.vertices)
        print("##", C.most_common(45)); sys.exit()
    finish(quality=56, small=False); pack(PLAY / "living_n.glb"); leafy(); bpy.ops.wm.save_as_mainfile(filepath=str(BUILD / "living_n.blend"), compress=True)
