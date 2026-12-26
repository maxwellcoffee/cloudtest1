"""What lies on the bed, really dropped: four pillows in loose cases, a down duvet in a cotton cover thrown back over itself, the crimson blanket sliding off it.
   House axes, metres. pillows(...), heap(...) give fine grids; creased(...) lays the small sharp wrinkles of a cover that is a little too big for its filling."""
import numpy as np, math
import drape as D
from kit import log
pi = math.pi
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def turned(p, at, ry=0., rx=0., rz=0.):   # like put() in bedroom.py: rx tips it, then rz, then ry about the upright
    c, s = math.cos(rx), math.sin(rx); p = np.stack([p[..., 0], p[..., 1] * c - p[..., 2] * s, p[..., 1] * s + p[..., 2] * c], -1); c, s = math.cos(rz), math.sin(rz); p = np.stack([p[..., 0] * c - p[..., 1] * s, p[..., 0] * s + p[..., 1] * c, p[..., 2]], -1)
    c, s = math.cos(ry), math.sin(ry); return np.stack([p[..., 0] * c + p[..., 2] * s, p[..., 1], -p[..., 0] * s + p[..., 2] * c], -1) + np.array(at)
def bed_solids(W, F, BX, BZ, L, D_, TOP, soft=0.):
    return [D.box_s((BX, TOP - .24, BZ), (L / 2, .25 + soft, D_ / 2), .055, 0, 1.), D.box_s((W + .02, F + .55, BZ), (.085, .6, D_ / 2 + .06), .03, 0, .8), D.plane_s((0, 1, 0), F + .004, 1.)]
def pillows(spec, solids, cache, ver=0):
    """spec: (width, depth, at, ry, rx, rz, press) with the open end of the case at +width. Gives [(outside, inside)] per pillow"""
    k = D.Cloth(); R, C = 47, 67; ids = []
    for q, (w, d, at, ry, rx, rz, pr) in enumerate(spec):
        U, V = np.meshgrid(np.linspace(-.5, .5, C), np.linspace(.5, -.5, R)); n = D.slow(R, C, 6, 40 + q) * .010
        a, b, S = D.pouch(k, turned(np.stack([U * w * .93, n, V * d * .93], -1), at, ry, rx, rz), (w, d), None, .05, press=pr, gap=.012, bend=.03, shear=.25, squash=.25, mass=1.)
        for t in (-1, -2): m = k.tri[t][:, 0] - k.tri[t][:, 0].min(); col = m % C; k.pr[t] = k.pr[t] * np.where(col > C - 11, 0., 1.) * (1 + .5 * np.sin(col / C * 5 + q))   # the case goes on past the pillow
        k.link(k.ids(a), k.ids(b), .165, .5, 0); ids.append((a, b))
    V = k.run(solids, 1.9, cache, "pillows", thick=.0105, dist=.004, dt=1 / 800, mu=.7, damp=3., ver=ver); return [(V[a], V[b]) for a, b in ids]
# where hands take hold of the covers and how far they shove them, one stroke after the other: (cloths, (x, z), radius, move). 0 1 the two sides of the duvet, 2 the blanket
DV, BK = (0, 1), (2,); STROKES = [[(DV, (-8.80, -5.02), .10, (.12, .26, .16)), (DV, (-8.80, -4.62), .09, (.24, .20, -.14)), (DV, (-8.80, -4.16), .10, (.52, .24, -.20)), (DV, (-8.72, -3.74), .09, (.46, .14, -.12))],
  [(DV, (-8.28, -5.08), .05, (-.18, .12, .05)), (DV, (-8.03, -4.72), .05, (-.18, .10, -.06)), (DV, (-7.88, -4.25), .05, (-.16, .10, -.10)), (DV, (-8.00, -3.80), .05, (-.08, .08, -.20)), (DV, (-8.84, -4.90), .035, (.02, .02, .07)), (DV, (-8.70, -4.46), .035, (.02, .03, -.10))], None,
  [(BK, (-8.16, -5.08), .05, (-.16, .13, .03)), (BK, (-8.02, -4.76), .06, (-.24, .17, -.06)), (BK, (-7.92, -4.25), .05, (-.22, .13, -.10)), (BK, (-7.90, -3.84), .05, (-.08, .10, -.18))],
  [(BK, (-7.72, -5.04), .05, (-.16, .12, .18)), (BK, (-7.62, -4.55), .05, (-.26, .11, -.04)), (BK, (-7.62, -4.02), .05, (-.20, .12, -.18)), (BK, (-7.40, -4.80), .05, (-.18, .06, .10)), (BK, (-7.40, -4.25), .05, (-.20, .06, .05))],
  [(BK, (-7.85, -4.50), .04, (.02, .10, -.16)), (BK, (-7.55, -4.72), .04, (-.12, .08, .08)), (BK, (-7.98, -5.02), .045, (-.13, .13, .05)), (BK, (-7.85, -3.95), .04, (.10, .08, -.10)), (BK, (-7.45, -4.10), .04, (-.10, .07, .12))]]   # None: now the blanket is thrown over it
def heap(W, F, BX, BZ, L, D_, TOP, rest_on, cache, ver=0, strokes=STROKES):
    """a made bed, then somebody gets up: duvet and blanket are taken hold of at the head end, shoved towards the foot in one go, dropped, and lie as they fall"""
    import hashlib, inspect
    f = cache / ("bedheap_" + hashlib.md5((inspect.getsource(heap) + repr((ver, strokes, W, F, BX, BZ, L, D_, TOP, rest_on))).encode()).hexdigest()[:10] + ".npz")
    if f.exists(): q = np.load(f); return q["a"], q["b"], q["c"]
    sol = bed_solids(W, F, BX, BZ, L, D_, TOP); R, C = 131, 124; DW, DL = 2.02, 1.95; grid = lambda R, C: np.meshgrid(np.linspace(1, 0, R), np.linspace(0, 1, C), indexing="ij")
    V, U = grid(R, C); n = [D.slow(R, C, q, 11 + i) for i, q in enumerate((16, 16, 5))]; x = -7.16 - U * DL * .97 + .02 * n[0]; y = TOP + .085 + .10 * smooth(-8.70, -8.90, x) + .012 * n[1] + .006 * n[2]; z = BZ + (V - .5) * DW * .97; k = D.Cloth(); from scipy.spatial import cKDTree; from scipy.ndimage import maximum_filter
    a, b, S = D.pouch(k, np.stack([x, y, z], -1), (DL, DW), None, .06, press=3., gap=.010, bend=.020, shear=.30, squash=.8); k.link(k.ids(a), k.ids(b), .070, .5, 0)
    kw = dict(thick=.0145, dist=.005, dt=1 / 700, mu=.8)
    def step(secs, damp, gap=.0135):   # and the blanket stays outside the duvet, whatever the hands do
        V_ = k.run(sol + rest_on, secs, None, "bed", damp=damp, **kw)
        if len(V_) > 2: V_[2] = outside(V_[2], V_[a], V_[b], gap)
        k.P = [q.reshape(-1, 3) for q in V_]; k.V = V_
    step(.35, 6.); w0 = k.w
    for st, grabs in enumerate(strokes):
        if grabs is None:
            R2, C2 = 139, 107; BL, BW = 1.90, 1.62; V2, U2 = grid(R2, C2); m = [D.slow(R2, C2, q, 31 + i) for i, q in enumerate((14, 6))]; e = np.interp(V2, [0, .10, .22, .33, .60, .80, 1.], [-8.95, -8.91, -8.70, -8.46, -8.22, -8.10, -8.04]); x = e + U2 * (-7.44 + .15 * V2 - e) * (.97 + .03 * np.sin(V2 * 9)); z = BZ - .06 + (V2 - .5) * 1.68
            T = np.concatenate(k.P); near = cKDTree(T[:, [0, 2]]).query_ball_point(np.stack([x, z], -1).reshape(-1, 2), .06); y = np.array([T[i, 1].max() if len(i) else TOP + .02 for i in near]).reshape(x.shape); y = D.blur(maximum_filter(y, 9), 2.) + .035 + (.030 + .045 * smooth(.3, .7, V2)) * smooth(0, .25, U2) * (1 + np.sin(2 * pi * (U2 * 3.1 + V2 * 1.3 + .3 * m[0]))) + .015 * m[1]
            c = k.add(np.stack([x, y, z], -1), (BW, BL), stretch=1., squash=.8, shear=.35, bend=.08, mass=.9); step(.35, 5.); w0 = k.w; continue
        k.w = [q.copy() for q in w0]; held = []; N_ = 20 if st == 0 else 11; end, top = (.72, .58) if st == 0 else (.80, .75)
        for who, (gx, gz), r, mv in grabs:
            for i in who:
                P = k.P[i]; d = np.hypot(P[:, 0] - gx, P[:, 2] - gz); hi = P[:, 1] > P[d < r + .02, 1].max() - .10 if (d < r + .02).any() else True; g = (d < r) & hi
                if g.any(): k.w[i][g] = 0; held.append((i, g, np.array(mv)))
        for s in range(N_):
            for i, g, mv in held:
                h = lambda t: np.array([smooth(.08, 1, t), math.sin(min(t * 1.25, 1) * pi * end), smooth(.08, 1, t)]); k.P[i][g] += (h((s + 1) / N_) - h(s / N_)) * mv
            step(.06, 3.)
        k.w = [q.copy() for q in w0]; step(.18, 4.)
    k.w = w0; step(.45, 2.5); step(.45, 2.5); V_ = k.V; log("bed", *[np.round(q.reshape(-1, 3).min(0), 2) for q in V_], *[np.round(q.reshape(-1, 3).max(0), 2) for q in V_]); np.savez(f, a=V_[a], b=V_[b], c=V_[c]); return V_[a], V_[b], V_[c]
def outside(V, A, B, gap=.0135, reach=.055, times=2):   # a cloth V never dips into the filled cover with the sides A and B
    from scipy.spatial import cKDTree
    Q = np.concatenate([A.reshape(-1, 3), B.reshape(-1, 3)]); N = np.concatenate([D.gnormal(A).reshape(-1, 3), -D.gnormal(B).reshape(-1, 3)]); t = cKDTree(Q); P = V.reshape(-1, 3).copy()
    for _ in range(times): d, j = t.query(P, 4); e = ((P[:, None] - Q[j]) * N[j]).sum(-1).mean(1); q = (N[j].mean(1) * (np.clip(gap - e, 0, .05) * (d[:, 0] < reach))[:, None]).reshape(V.shape); P += D.gsmooth(q, 3).reshape(-1, 3) * 1.15   # softly, or it would leave dents
    return P.reshape(V.shape)
def under(A, V, gap=.008, reach=.10, times=5):   # and what is filled gives way under the cloth V that lies on it, softly round about
    from scipy.spatial import cKDTree
    R, C = V.shape[:2]; N = D.gnormal(V); inner = np.zeros((R, C), bool); inner[2:-2, 2:-2] = 1; t = cKDTree(V.reshape(-1, 3)); N = N.reshape(-1, 3); inn = inner.ravel(); A = A.copy()
    for k in range(times):
        d, j = t.query(A.reshape(-1, 3), 3); q = V.reshape(-1, 3)[j]; n = N[j]; e = ((A.reshape(-1, 1, 3) - q) * n).sum(-1).mean(1); off = np.linalg.norm(A.reshape(-1, 3) - q.mean(1) - n.mean(1) * e[:, None], axis=1)
        push = np.clip(e + gap, 0, reach) * (d[:, 0] < reach) * inn[j].all(1) * (off < .035); push = push.reshape(A.shape[:2]); push = np.maximum(push, D.blur(push, 3.) if k < times - 1 else 0); m = n.mean(1).reshape(A.shape); A -= m * push[..., None]
    return A
def mended(V, A, B, k=60, pit=3):   # where a corner of the filled cover had caught the cloth, or left a pit in it, it is drawn smooth again
    from scipy.spatial import cKDTree; from scipy.ndimage import maximum_filter, grey_closing
    Q = np.concatenate([A.reshape(-1, 3), B.reshape(-1, 3)]); N = np.concatenate([D.gnormal(A).reshape(-1, 3), -D.gnormal(B).reshape(-1, 3)]); R, C = V.shape[:2]; d, j = cKDTree(Q).query(V.reshape(-1, 3), 4); e = ((V.reshape(-1, 1, 3) - Q[j]) * N[j]).sum(-1).mean(1).reshape(R, C); bad = (e < -.004) & (d[:, 0].reshape(R, C) < .10)
    m = D.blur(maximum_filter(bad.astype(float), 9), 2.)[..., None]; V = V.copy()
    for _ in range(k): V = V + (D.gsmooth(V, 1) - V) * m
    S = D.gsmooth(V, 10); n = D.gnormal(S); h = ((V - S) * n).sum(-1); y, x = np.mgrid[-pit:pit + 1, -pit:pit + 1]; full = grey_closing(np.pad(h, 12, mode="reflect"), footprint=x * x + y * y <= pit * pit + 1)[12:-12, 12:-12]   # hollows narrower than a hand are filled up, folds stay
    d = D.blur(np.maximum(full - h, 0), 1.2); V = V + n * d[..., None]; log("mended", bad.mean().round(4), "pits", d.max().round(3)); return V
def rolls(V, amp=.066, seed=7):   # bunched up: two or three soft rolls run slantwise over the near half, broad backs and narrow valleys, dying out towards the foot
    R, C = V.shape[:2]; U, W_ = np.meshgrid(np.linspace(0, 1, C), np.linspace(0, 1, R)); q, q2 = D.slow(R, C, R / 5, seed), D.slow(R, C, R / 8, seed + 1); t = U * 4.6 - W_ * 3.6 + .38 * q; w = 1 - np.abs(np.cos(np.pi * t)) ** 5
    f = amp * (.75 + .45 * q2) * smooth(.02, .16, U) * smooth(.86, .55, U); return V + D.gnormal(D.gsmooth(V, 4)) * D.blur(w * np.maximum(f, 0), 1.2)[..., None]
def closed(A, B):   # the two sides of a cover meet at the seam again
    E = (A + B) / 2; R, C = A.shape[:2]; i, j = np.meshgrid(np.arange(R), np.arange(C), indexing='ij'); d = np.minimum.reduce([i, j, R - 1 - i, C - 1 - j]); w = np.clip(1 - d / 5., 0, 1)[..., None]; return A + (E - A) * w, B + (E - B) * w
def creased(V, rest, n, cache, name, big=1.045, slack=.007, secs=.35, bend=.018, seed=1, ver=0, body=None):
    """the same cloth n times finer and `big` times larger than what it covers: it stays within `slack` of where it lay and buckles into small wrinkles that follow its real pull"""
    R, C = V.shape[:2]; r, c = (R - 1) * n + 1, (C - 1) * n + 1; Q = D.up(V, r, c) if False else D.sample_n(V, *np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, r))); Q = D.gsmooth(Q, 2); N = D.gnormal(Q); h = np.random.default_rng(seed).normal(size=(r, c)); h = D.blur(h, 2.6); h /= h.std(); k = D.Cloth()
    k.add(Q + N * (.0012 * h)[..., None], rest, stretch=1., squash=.55, shear=.35, bend=bend, scale=1 + (big - 1) * np.clip(.75 + 1.1 * D.slow(r, c, r / 9, seed + 50) + .5 * D.slow(r, c, r / 24, seed + 51), 0, 2.2)); I = k.ids(0); m = r * c
    k.P.append(Q.reshape(-1, 3)); k.rest.append(k.rest[0]); k.lay.append(np.ones(m)); k.w.append(np.zeros(m)); k.shape.append((m, r, c)); k.n += m; k.link(I, I + m, slack, .6, 0); return k.run([], secs, cache, name, thick=0, dist=0, dt=1 / 500, iters=2, g=.0, damp=6., ver=ver)[0]

def lying(W, F, BX, BZ, L, D_, TOP, cache):
    """everything soft on the bed as it was left this morning, fine enough for its pictures: (pillow sides [(outside, inside)], duvet outside, duvet inside, blanket)"""
    r = math.radians; T = TOP + .01; sol = bed_solids(W, F, BX, BZ, L, D_, TOP)
    P_ = pillows([(.74, .52, (-9.06, T + .30, -4.86), r(84), r(62), 0, 3.4), (.74, .52, (-8.96, T + .16, -4.50), r(98), r(24), 0, 3.2), (.74, .52, (-9.06, T + .30, -4.02), r(92), r(62), 0, 3.4), (.72, .50, (-8.90, T + .16, -4.06), r(60), r(20), 0, 3.2)], sol, cache)
    a, b, c = heap(W, F, BX, BZ, L, D_, TOP, [D.ball_s((-8.99, T + .08, -4.72), (.24, .12, .45)), D.ball_s((-8.95, T + .08, -4.0), (.25, .12, .32))], cache)
    a, b = closed(creased(a, (1.86, 2.02), 3, cache, "dva", big=1.06, slack=.009), creased(b, (1.86, 2.02), 3, cache, "dvb", big=1.06, slack=.009, seed=2)); c = rolls(mended(c, a, b)); c = creased(D.gsmooth(c, 2), (1.62, 1.90), 2, cache, "bl", big=1.008, slack=.004, bend=.08, seed=3)
    c = mended(c, a, b, 60, 5); c = outside(c, a, b, .004, .02, 2); a, b = closed(under(a, c, times=9), under(b, c, times=9))
    P_ = [closed(creased(p, (.74, .52), 3, cache, f"p{i}", seed=5 + i, big=1.028, slack=.006), D.sample_n(q, *np.meshgrid(np.linspace(0, 1, 199), np.linspace(0, 1, 139)))) for i, (p, q) in enumerate(P_)]
    return P_, a, b, c
def bare(o, others, reach=2.5, rays=40):
    """takes away the faces of o that nobody can ever see: every way out of them is barred by what lies on, under or round them"""
    import bpy, bmesh; from mathutils.bvhtree import BVHTree; from mathutils import Vector
    V, Fc = [], []; bpy.context.view_layer.update()
    for q in (o, *others): n = len(V); M = q.matrix_world; V += [M @ v.co for v in q.data.vertices]; Fc += [tuple(i + n for i in p.vertices) for p in q.data.polygons]
    T = BVHTree.FromPolygons(V, Fc); k = np.arange(rays); z = 1 - (k + .5) / rays; ph = 2 * pi * k * .618034; D3 = [Vector(q) for q in np.stack([np.sqrt(1 - z * z) * np.cos(ph), np.sqrt(1 - z * z) * np.sin(ph), z], 1).tolist()]; M = o.matrix_world; R3 = M.to_3x3(); shut = np.zeros(len(o.data.vertices), bool)
    for i, v in enumerate(o.data.vertices):
        n = (R3 @ v.normal).normalized(); q = n.to_track_quat("Z", "Y"); p = M @ v.co + n * .002; shut[i] = all(T.ray_cast(p, q @ d, reach)[0] is not None for d in D3)
    bm = bmesh.new(); bm.from_mesh(o.data); gone = [f for f in bm.faces if all(shut[v.index] for v in f.verts)]; bmesh.ops.delete(bm, geom=gone, context="FACES"); bm.to_mesh(o.data); bm.free(); log("never seen", o.name, len(gone))
def crisp(V, k=1.3, n=7):   # the small wrinkles stand out a little more than thin cotton over down would let them
    S = D.gsmooth(V, n); N = D.gnormal(S); h = ((V - S) * N).sum(-1); return V + N * np.clip(h * k, -.016, .016)[..., None]
def slopes(o, V, to=(.35, .5, -.75), k=.4):   # every fold of a sheet() made from V a little lighter towards the window, a little darker away from it
    f = D.lie(D.gsmooth(V, 1), to, k); li = np.empty(len(o.data.loops), int); o.data.loops.foreach_get("vertex_index", li); f = np.concatenate([f.ravel(), np.ones(max(0, len(o.data.vertices) - f.size))])[li]
    a = o.data.color_attributes["Col"].data; c = np.empty(len(li) * 4, np.float32); a.foreach_get("color", c); c = c.reshape(-1, 4); c[:, :3] = np.clip(c[:, :3] * f[:, None], 0, 1); a.foreach_set("color", c.ravel())
