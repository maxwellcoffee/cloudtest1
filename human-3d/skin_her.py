"""Her skin as maps: a photographic base (MakeHuman's CC0 skins, sampled through MakeHuman's own texture coordinates), shifted to her tone,
with her painted lids, brows, lips and freckles (her.py) on top, and a second texture for hands and forearms with creases, knuckles, veins and nails.
layout() and bake() run inside the build; paint() and finish() need only the saved arrays, so the look can be tuned without rebuilding."""
from common import *
import json, struct, io, pickle
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
PHOTO = MH / "skins/textures"; unit = lambda a: a / np.linalg.norm(a, axis=-1, keepdims=True).clip(1e-12)

# ---------------------------------------------------------------- the hand as coordinates
#        base of the plate, free edge (along the last bone), middle, half width: millimetres
NAIL = {1: (10.6, 24.3, .6, 5.3), 2: (9.8, 22.0, .6, 4.45), 3: (9.6, 20.7, 1.1, 4.3), 4: (10.9, 21.6, .5, 4.4), 5: (9.7, 16.0, .25, 3.6)}
class Hand:
    """left hand in the rest pose; the right one is looked up mirrored. u runs from the middle finger toward the thumb, v from the wrist (0) to the finger bases (1)."""
    def __init__(s, B0, Bt):
        b = lambda k: np.array(B0[k + ".L"], float); s.w = b("wrist"); s.x = b("finger3-1") - s.w; s.L = np.linalg.norm(s.x); s.x /= s.L
        s.n = unit(np.cross(s.x, b("finger5-1") - b("finger2-1"))); s.n *= np.sign(s.n[2]); s.y = np.cross(s.x, s.n); s.y *= np.sign(s.y @ (b("finger2-1") - b("finger5-1"))); s.f = {}
        for k in range(1, 6):
            J = np.array([b(f"finger{k}-1"), b(f"finger{k}-2"), b(f"finger{k}-3"), np.array(Bt[f"finger{k}-3.L"], float)]); s.f[k] = (J, s.n if k > 1 else unit(s.n * .5 + s.y * .85))
        s.elbow = b("lowerarm01")
    def uv(s, P): q = (P - s.w) / s.L; return q @ s.y, q @ s.x, q @ s.n        # u, v, height above the palm plane
    def fingers(s, P):
        """nearest finger, arc length from its first joint (m), sideways offset, height toward the nail side, distance from the bone"""
        best = np.full(len(P), 9.); K = np.zeros(len(P), int); S = np.zeros(len(P)); A = np.zeros(len(P)); H = np.zeros(len(P))
        for k, (J, hint) in s.f.items():
            l0 = 0
            for i in range(3):
                a, b = J[i], J[i + 1]; fx = b - a; L = np.linalg.norm(fx); fx /= L; r = P - a; t = r @ fx; tc = np.clip(t, -.030 if i == 0 else 0, L + (.02 if i == 2 else 0)); d = np.linalg.norm(r - tc[:, None] * fx, axis=1); m = d < best
                nb = unit(hint - (hint @ fx) * fx); lt = np.cross(fx, nb); best[m] = d[m]; K[m] = k; S[m] = l0 + tc[m]; A[m] = r[m] @ lt; H[m] = r[m] @ nb; l0 += L
        return K, S, A, H, best
    def joints(s, k): J = s.f[k][0]; return np.r_[0, np.cumsum(np.linalg.norm(np.diff(J, axis=0), axis=1))]
    def nail(s, P, k):
        """(across -1..1, along 0..1) on the nail plate of finger k, and height"""
        J, hint = s.f[k]; fx = unit(J[3] - J[2]); nb = unit(hint - (hint @ fx) * fx); lt = np.cross(fx, nb); b0, b1, c, hw = NAIL[k]; r = (P - J[2]) * 1000; return (r @ lt - c) / hw, (r @ fx - b0) / (b1 - b0), r @ nb
def armweight(o):
    nm = {g.index: g.name.startswith(("lowerarm", "wrist", "finger", "metacarpal")) for g in o.vertex_groups}; return np.array([sum(g.weight for g in v.groups if nm.get(g.group)) for v in o.data.vertices])

def shape_hand(V, w, H):
    """joints a little wider than the bones between them, soft pads under the tips; the palm and the back stay as they are"""
    V = V.copy()
    for sg in (1, -1):
        i = np.nonzero((w > .5) & (V[:, 0] * sg > 0))[0]; P = V[i] * [sg, 1, 1]; u, v, h = H.uv(P); K, S, A, Hh, d = H.fingers(P); off = np.zeros_like(P)
        for k in range(1, 6):
            m = K == k; j = H.joints(k); J, hint = H.f[k]; z = smooth(.004, .012, S[m]); g = lambda c, r: np.exp(-((S[m] - c) / r) ** 2); fx = unit(J[2] - J[1]); nb = unit(hint - (hint @ fx) * fx); lt = np.cross(fx, nb); a = (A[m] / .0065).clip(-1, 1); up = (Hh[m] / .0065).clip(-1, 1)
            side = .00026 * g(j[1] - .001, .0050) + .00016 * g(j[2] - .0005, .0040) - .00012 * g((j[1] + j[2]) / 2 - .0005, .0045) - .00020 * g(j[1] * .45, .006) - .00022 * g(j[3] - .004, .006)
            back = .00040 * g(j[1], .0042) * (up > 0) + .00025 * g(j[2], .003) * (up > 0) - .00025 * g((j[1] + j[2]) / 2, .005) * (up > 0) + .00045 * g(j[3] - .010, .0052) * (up < 0) + .00035 * (g((j[1] + j[2]) / 2, .0045) + g(j[1] * .5, .005)) * (up < 0)
            off[m] += (a * side * z)[:, None] * lt + (up * back * z)[:, None] * nb
        V[i] += off * [sg, 1, 1]
    return V

def layout(body, HL, B0, Bt, mouthC, noseT, MK, log=print):
    """texture coordinates: keeps MakeHuman's as 'mh', packs head and body in one square, hands and forearms (found again by u > 1) in another"""
    global HAND
    H = HAND = Hand(B0, Bt); me = body.data; w = armweight(body); vc = shape_hand(coords(me).astype(float), w, H); me.vertices.foreach_set("co", vc.astype(np.float32).ravel()); me.update()
    [me.uv_layers.remove(l) for l in list(me.uv_layers)[1:]]; nl = len(me.loops); uv = np.empty(nl * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); mh = me.uv_layers.new(name="mh"); mh.data.foreach_set("uv", uv); me.uv_layers.active_index = 0
    uv = uv.reshape(-1, 2).astype(float); li = np.empty(nl, int); me.loops.foreach_get("vertex_index", li); npol = len(me.polygons); pl = np.repeat(np.arange(npol), [p.loop_total for p in me.polygons]); fw = np.bincount(pl, w[li]) / np.bincount(pl); hand = fw > .5
    fc = np.stack([np.bincount(pl, vc[li][:, k]) for k in range(3)], 1) / np.bincount(pl)[:, None]; N = np.array([p.normal[:] for p in me.polygons])
    # hands: palm side and back side, parted along the sides of the fingers; the forearm is a piece of its own
    sg = np.sign(fc[:, 0]); P = fc * np.c_[sg, sg * 0 + 1, sg * 0 + 1]; n = N * np.c_[sg, sg * 0 + 1, sg * 0 + 1]; u, v, h = H.uv(P); K, S, A, Hh, d = H.fingers(P); t = ((K == 1) * smooth(-.012, .012, S) * smooth(.022, .014, d))[:, None]; up = unit(H.n * (1 - t) + H.f[1][1] * t); val = (n * up).sum(1); piece = np.zeros(npol, int)
    ed = {e.key: [] for e in me.edges}
    for p in me.polygons:
        for q in p.edge_keys: ed[q].append(p.index)
    pairs = np.array([q for q in ed.values() if len(q) == 2]); dg = np.bincount(pairs.ravel(), minlength=npol).clip(1)
    for _ in range(3): a = np.zeros(npol); np.add.at(a, pairs[:, 0], val[pairs[:, 1]]); np.add.at(a, pairs[:, 1], val[pairs[:, 0]]); val = .5 * val + .5 * a / dg
    piece[hand] = (1 + (val[hand] > 0) + 2 * (v[hand] < -.10))        # 1 palm, 2 back, 3 inner forearm, 4 outer forearm
    piece[hand & (piece > 2)] = 3 + (val[hand & (piece > 2)] > 0); piece[hand & (sg < 0)] += 4
    par = list(range(npol))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for _ in range(3):   # stray faces join the piece around them
        par = list(range(npol))
        for a, b in pairs:
            if piece[a] == piece[b]: par[find(a)] = find(b)
        r = np.array([find(i) for i in range(npol)]); cnt = np.bincount(r, minlength=npol)
        for a, b in pairs:
            for a_, b_ in ((a, b), (b, a)):
                if hand[a_] and hand[b_] and piece[a_] != piece[b_] and cnt[r[a_]] < 40 and cnt[r[b_]] >= 40: piece[a_] = piece[b_]
    log("hand pieces", np.bincount(piece), "faces", hand.sum())
    # head: the part that is seen (face, ears, throat) is unfolded afresh, the scalp under the hair takes little room; the rest keeps MakeHuman's islands
    isl = HL.uv_islands(me, uv, li); fi = isl[np.r_[0, np.cumsum(np.bincount(pl))][:-1]]; big = max(np.unique(isl), key=lambda k: ((isl == k) & (vc[li][:, 2] > mouthC[2] - .05) & (vc[li][:, 1] < noseT[1] + .03)).sum()); hd = MK.hairline(fc); seen = (fi == big) & (hd < .012) & (fc[:, 1] < MK.ear[:, 1].max() + .012)
    piece[fi == big] = 10; piece[seen] = 9
    for _ in range(4):
        par = list(range(npol))
        for a, b in pairs:
            if piece[a] == piece[b]: par[find(a)] = find(b)
        r = np.array([find(i) for i in range(npol)]); cnt = np.bincount(r, minlength=npol)
        for a, b in pairs:
            for a_, b_ in ((a, b), (b, a)):
                if piece[a_] >= 9 and piece[b_] >= 9 and piece[a_] != piece[b_] and cnt[r[a_]] < 60 and cnt[r[b_]] >= 60: piece[a_] = piece[b_]
    se = {k: len(q) == 2 and piece[q[0]] != piece[q[1]] for k, q in ed.items()}
    for e in me.edges: e.use_seam = bool(se[e.key])
    [q.select_set(False) for q in bpy.context.selected_objects]; body.select_set(True); bpy.context.view_layer.objects.active = body; bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    def on(sel):
        import bmesh
        if body.mode == "EDIT": bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.reveal(select=False); bpy.ops.mesh.select_all(action="DESELECT"); bm = bmesh.from_edit_mesh(body.data); bm.faces.ensure_lookup_table()
        for f, s_ in zip(bm.faces, sel): f.hide_set(not s_)
        for f, s_ in zip(bm.faces, sel):
            if s_: f.select_set(True)
        bmesh.update_edit_mesh(body.data); bpy.ops.uv.select_all(action="SELECT")
    def done(): bpy.ops.mesh.reveal(select=False); bpy.ops.object.mode_set(mode="OBJECT")
    fa = np.array([p.area for p in me.polygons]); nxt = np.arange(nl) + 1; st = np.r_[0, np.cumsum(np.bincount(pl))]; nxt[st[1:] - 1] = st[:-1]
    def scaled(groups):      # every group of faces at its own share of the true size, then packed
        q = np.empty(nl * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", q); uv = q.reshape(-1, 2).astype(float); ua = abs(np.bincount(pl, uv[:, 0] * uv[nxt, 1] - uv[nxt, 0] * uv[:, 1])) / 2
        for f, k in groups: uv[f[pl]] *= (fa[f].sum() / max(ua[f].sum(), 1e-12)) ** .5 * k
        me.uv_layers[0].data.foreach_set("uv", uv.astype(np.float32).ravel())
    un = lambda f: (on(f), bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", margin=.004, iterations=40), done()); pk = lambda f, m: (on(f), bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=m, shape_method="CONCAVE"), done())
    un(piece >= 9); scaled([(piece == 9, 1.), (piece == 10, .28)] + [(fi == k, .20 if fc[fi == k][:, 2].max() < 1. or fc[fi == k][:, 2].min() > mouthC[2] - .1 else .40) for k in np.unique(fi[~hand & (piece < 9)])]); pk(~hand, .003)
    un(hand); scaled([(piece == k, .42 if k in (3, 4, 7, 8) else 1.) for k in np.unique(piece[hand])]); pk(hand, .004)
    q = np.empty(nl * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", q); uv = q.reshape(-1, 2); uv[hand[pl], 0] += 1; me.uv_layers[0].data.foreach_set("uv", uv.ravel()); log("skin uv packed")

# ---------------------------------------------------------------- arrays for painting
def bake(body, others, TMP, eye=None):
    """saves the mesh, with how open (sky) and how thin each point is"""
    global HANDF; from mathutils.bvhtree import BVHTree; from mathutils import Vector; import bmesh
    me = body.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()      # so the file has the same triangles the maps are painted on
    me = body.data; nl = len(me.loops); q = np.empty(nl * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", q); uv = q.reshape(-1, 2).copy(); mh = np.empty(nl * 2, np.float32); me.uv_layers["mh"].data.foreach_get("uv", mh); mh = mh.reshape(-1, 2); tot = np.array([p.loop_total for p in me.polygons]); st = np.r_[0, np.cumsum(tot)]
    hand = np.add.reduceat(uv[:, 0], st[:-1]) / tot > 1; uv[np.repeat(hand, tot), 0] -= 1; me.uv_layers[0].data.foreach_set("uv", uv.ravel()); me.uv_layers.remove(me.uv_layers["mh"]); me.calc_loop_triangles(); T = np.array([t.loops[:] for t in me.loop_triangles]); tp = np.array([t.polygon_index for t in me.loop_triangles]); li = np.empty(nl, int); me.loops.foreach_get("vertex_index", li)
    V = coords(me).astype(float); N = np.empty(len(V) * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3).astype(float); g = np.random.default_rng(2); own = BVHTree.FromPolygons([tuple(c) for c in V], [p.vertices[:] for p in me.polygons]); all_ = [own] + [BVHTree.FromPolygons([tuple(c) for c in coords(o.data)], [p.vertices[:] for p in o.data.polygons]) for o in others]
    k = 28; i = np.arange(k) + .5; z = np.sqrt(1 - i / k); r = np.sqrt(i / k); a = np.pi * (1 + 5 ** .5) * i; D = np.c_[r * np.cos(a), r * np.sin(a), z]; t1 = unit(np.cross(N, [.3, .9, .2])); t2 = np.cross(N, t1); ao = np.zeros(len(V)); th = np.zeros(len(V))
    for v in range(len(V)):
        p, n = V[v], N[v]; R = D @ np.array([t1[v], t2[v], n]); o = Vector(p + n * .0006); c = 0.
        for d in R:
            hit = min((h[3] for h in (b.ray_cast(o, Vector(d), .12) for b in all_) if h[0] is not None), default=9.); c += 1 - math.exp(-hit / .030) if hit < 9 else 1
        ao[v] = c / k; o = Vector(p - n * .0004); w = 0.
        for d in R[:9]: h = own.ray_cast(o, Vector(d - 2 * (d @ n) * n), .04)[3]; w += .04 if h is None else h
        th[v] = w / 9
    e = np.array([q.vertices[:] for q in me.edges]); dg = np.bincount(e.ravel(), minlength=len(V)).clip(1)
    for x, it in ((ao, 1), (th, 4)):
        for _ in range(it): s = np.zeros(len(V)); np.add.at(s, e[:, 0], x[e[:, 1]]); np.add.at(s, e[:, 1], x[e[:, 0]]); x[:] = .5 * x + .5 * s / dg
    np.savez(TMP / "skin_mesh.npz", V=V, N=N, T=T, tv=li[T], th=hand[tp], uv=uv, mh=mh, ao=ao, thin=th); HANDF = hand; return hand

def materials(body, TMP):
    """two materials with small stand-in pictures; finish() puts the real maps in"""
    for nm in ("rt_skin", "rt_skin_hands"):
        p = TMP / f"{nm}.png"; Image.new("RGB", (8, 8), (180, 140, 118)).save(p); n = NT(nm); sp = n("ShaderNodeSeparateColor", {0: n.img(p, False)}); body.data.materials.append(n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": n.img(p), "Roughness": sp.outputs[1]})))
def assign(body): body.data.polygons.foreach_set("material_index", HANDF.astype(int)); body.data.shade_smooth(); body.data.update()

# ---------------------------------------------------------------- from mesh to texels
def raster(P2, F, res):
    T = np.full((res, res), -1); B = np.zeros((res, res, 3), np.float32); p = P2[F]; lo = np.floor(p.min(1) - 1).astype(int).clip(0); hi = np.ceil(p.max(1) + 1).astype(int).clip(max=res - 1); a, b, c = p[:, 0], p[:, 1], p[:, 2]; d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    for i in np.nonzero(abs(d) > 1e-9)[0]:
        x0, y0 = lo[i]; x1, y1 = hi[i]; X = np.arange(x0, x1 + 1) + .5; Y = (np.arange(y0, y1 + 1) + .5)[:, None]; w1 = ((X - a[i, 0]) * (c[i, 1] - a[i, 1]) - (Y - a[i, 1]) * (c[i, 0] - a[i, 0])) / d[i]; w2 = ((Y - a[i, 1]) * (b[i, 0] - a[i, 0]) - (X - a[i, 0]) * (b[i, 1] - a[i, 1])) / d[i]; w0 = 1 - w1 - w2; m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if m.any(): T[y0:y1 + 1, x0:x1 + 1][m] = i; B[y0:y1 + 1, x0:x1 + 1][m] = np.stack([w0, w1, w2], -1)[m]
    return T, B
def texels(TMP, part, res):
    f = TMP / f"texels_{part}_{res}{os.environ.get('ROI', '')}.npz"; src = TMP / "skin_mesh.npz"
    if f.exists() and f.stat().st_mtime > src.stat().st_mtime: return dict(np.load(f))
    d = np.load(src); k = np.nonzero(d["th"] == (part == "hands"))[0]; F = d["T"][k]; W = d["tv"][k]; T, B = raster(d["uv"].astype(float) * res, F, res); val = T >= 0
    if "ROI" in os.environ: val &= d["V"][W[T, 0]][..., 0] > 0      # only her left side, for quick looks
    t, b = T[val], B[val].astype(float); at = lambda x, i: (x[i[t]].astype(float) * b.reshape(-1, 3, *[1] * (x.ndim - 1))).sum(1)
    V = d["V"]; ar = np.linalg.norm(np.cross(V[W[:, 1]] - V[W[:, 0]], V[W[:, 2]] - V[W[:, 0]]), axis=1); u = d["uv"].astype(float) * res; q = u[F]; ap = abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0]))
    o = dict(val=val, P=at(V, W), N=unit(at(d["N"], W)), mh=at(d["mh"], F), ao=at(d["ao"], W), thin=at(d["thin"], W), px=np.sqrt(ar / ap.clip(1e-9))[t]); np.savez(f, **o); return o

# ---------------------------------------------------------------- MakeHuman's skin photographs
def bilin(img, uv): S = img.shape[0]; c = [((1 - uv[:, 1]) % 1) * S - .5, (uv[:, 0] % 1) * S - .5]; return np.stack([map_coordinates(img[..., k], c, order=1, mode="nearest") for k in range(img.shape[2])], 1)
lin = lambda s: np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * c.clip(1e-9) ** (1 / 2.4) - .055)
PH = {}
def photo(name):
    if name not in PH: PH[name] = np.log(lin(np.asarray(Image.open(PHOTO / f"{name}.png").convert("RGB")) / 255.).clip(.003)).astype(np.float32)
    return PH[name]
def bands(names, weights, mh, bad, s1, s2, rim=0):
    """the photographs' local colour as differences of logarithms: coarse (between s2 and s1 pixels) and fine (below s1), left out where bad"""
    L = sum(w * photo(n) for n, w in zip(names, weights)) / sum(weights); S = L.shape[0]; ok = np.zeros((S, S), np.float32); i, j = (((1 - mh[:, 1]) % 1) * S).astype(int).clip(0, S - 1), ((mh[:, 0] % 1) * S).astype(int).clip(0, S - 1); np.maximum.at(ok, (i, j), (1 - bad).astype(np.float32)); cov = np.zeros((S, S), np.float32); cov[i, j] = 1; cov = np.minimum(1, 3 * gaussian_filter(cov, 1.2)); ok = gaussian_filter(ok, 1.2); box = slice(max(i.min() - 90, 0), i.max() + 90), slice(max(j.min() - 90, 0), j.max() + 90); l, o = L[box], ok[box] + 1e-5
    bl = lambda s: np.stack([gaussian_filter(l[..., k] * o, s) for k in range(3)], -1) / gaussian_filter(o, s)[..., None]; b1, b2 = bl(s1), bl(s2); full = np.zeros((S, S, 9), np.float32); full[box] = np.dstack([l - b1, b1 - b2, b2]); q = bilin(full, mh); e1, e2 = [1. if not a else smooth(.78, .97, bilin(gaussian_filter(cov, a)[..., None], mh)[:, 0])[:, None] for a in np.broadcast_to(rim, 2)]      # the borders of the photographs show their seams
    return q[:, :3] * e1, q[:, 3:6] * e2, q[:, 6:]

# ---------------------------------------------------------------- relief, in metres
def cells(P, size, seed, k=3, pick=None):
    """distances to the nearest points of an even scatter over the surface, spacing about size"""
    g = np.random.default_rng(seed); i = g.permutation(len(P))[:min(len(P), 900000)]; q = np.floor(P[i] / size + g.random(3)).astype(np.int64); key = q[:, 0] * 1000003 + q[:, 1] * 10007 + q[:, 2]; _, f = np.unique(key, return_index=True); c = P[i[f]] + g.normal(0, size * .16, (len(f), 3)); return cKDTree(c).query(P, k=k, workers=2)[0]
def to_normal(H, pos, val, soft=1.4):
    """slopes of a height map over the real distance between texels; steep ones are eased, not cut"""
    dx = lambda a: (np.roll(a, -1, 1) - np.roll(a, 1, 1)) / 2; dy = lambda a: (np.roll(a, -1, 0) - np.roll(a, 1, 0)) / 2; lu, lv = np.linalg.norm(dx(pos), axis=-1), np.linalg.norm(dy(pos), axis=-1); ok = val & (lu < .004) & (lv < .004) & (lu > 1e-6) & (lv > 1e-6)
    for a, s in ((1, 1), (1, -1), (0, 1), (0, -1)): ok &= np.roll(val, s, a)
    n = np.zeros((*H.shape, 3)); n[..., 2] = 1; e = lambda x: soft * np.tanh(x / soft); n[ok, 0] = -e(dx(H)[ok] / lu[ok]); n[ok, 1] = -e(dy(H)[ok] / lv[ok]); return unit(n) * .5 + .5
def spread(im, val):
    """every texel outside takes the value of the nearest one inside, so the borders of the pieces leave no line, near or far"""
    d, (i, j) = distance_transform_edt(~val, return_indices=True); w = smooth(24, 60, d)[..., None]; return im[i, j] * (1 - w) + im[val].mean(0) * w

ARM = (.398, .159, .099); LIPS = ((.262, .0225, .0290), (.228, .0155, .0215)); FACE = (.372, .140, .0865); PALM = (.505, .213, .137); BACK = (.416, .171, .108)       # her tone, linear
def store(TMP, nm, t, C, h, rough, occ, thin, res):
    val = t["val"]; g = lambda x: (lambda o: (o.__setitem__(val, x), o)[1])(np.zeros((*val.shape, *np.shape(x)[1:]))); nn = to_normal(g(h), g(t["P"]), val); inner = val.copy(); [inner.__iand__(np.roll(val, *q)) for q in ((1, 0), (-1, 0), (1, 1), (-1, 1))]; im = dict(col=spread(srgb(g(C).clip(0, 1)), val), nrm=spread(nn, inner), orm=spread(g(np.stack([occ, rough, thin], 1)), val))
    for k, v in im.items(): i = Image.fromarray((v[::-1].clip(0, 1) * 255).round().astype(np.uint8)); (i if k != "orm" else i.resize((res // 2,) * 2, Image.BOX)).save(TMP / f"{nm}_{k}.png", compress_level=1)

def paint(TMP, res=2048, only=None):
    import her as HL
    m = pickle.load(open(TMP / "skin_marks.pkl", "rb")); MK = HL.Marks.__new__(HL.Marks); MK.__dict__.update(m["MK"]); MK.part = lambda y: np.interp(y, *m["part"])
    if only in (None, "skin"): paint_face(TMP, HL, MK, m, res)
    if only in (None, "hands"): paint_hands(TMP, HL, m, res)

def armtone(HL, P):
    """the forearm lies in both pictures: here both have the same colour"""
    return np.array(ARM) * (.94 + .12 * HL.fbm(HL.Noise3(31), P, 60))[:, None]

def paint_face(TMP, HL, MK, m, res):
    t = texels(TMP, "skin", res); P, val = t["P"], t["val"]; x, y, z = P.T; ax = abs(x); ez, p = MK.ez, MK.p; no = p["nose"]; n1, n2 = HL.Noise3(21), HL.Noise3(22); fbm = HL.fbm; g3 = HL.g3
    head = smooth(p["lowbot"][2] - .075, p["lowbot"][2] - .045, z) * (z > p["lowbot"][2] - .09); front = head * smooth(no[1] + .110, no[1] + .085, y)
    # where MakeHuman's photographs show features that are not hers: eyes, brows, lips, nostrils, stubble of the scalp
    bad = np.zeros(len(P))
    for s in "LR": i = np.nonzero(np.linalg.norm(P - MK.eyeC[s], axis=1) < .045)[0]; d, dz = HL.seg_dist(P[i], MK.ring[s]); bad[i] = np.maximum(bad[i], smooth(.013, .0065, d + .0035 * (dz < 0))); bad[i] = np.maximum(bad[i], smooth(.25, .55, g3(P[i], p["outer"] * [1 if s == "L" else -1, 1, 1] + [.004 if s == "L" else -.004, .003, 0], [.012, .014, .007])))
    bad = np.maximum(bad, smooth(.05, .25, HL.brow_field(P, MK))); bad = np.maximum(bad, smooth(.12, .42, g3(P, p["stom"], [.036, .025, .0135]))); bad = np.maximum(bad, g3(P, [0, (no[1] + p["subn"][1]) / 2, p["subn"][2]], [.012, .012, .006]).clip(0, .5) * 2); bad = np.maximum(bad, head * smooth(-.012, -.002, MK.hairline(P))); bad = np.clip(bad, 0, 1).astype(float)
    hi, md, lo = bands(("young_lightskinned_female_diffuse", "young_lightskinned_female_diffuse3", "middleage_lightskinned_female_diffuse2"), (.55, .15, .30), t["mh"], bad, 5, 42, 7); k = (1 - bad)[:, None]; lum = lambda a: a @ [.35, .5, .15]
    ref = np.median(lo[front > .9], 0) if (front > .9).any() else lo.mean(0); hi = hi * (.05 / np.maximum(-lum(hi), .05))[:, None]      # no moles that are not hers
    strong = np.clip(sum(g3(P, [sg * .038, no[1] + .030, no[2] + .008], [.026, .035, .024]) for sg in (1, -1)) + g3(P, no, [.018, .03, .024]) + g3(P, p["lowbot"] + [0, 0, -.022], [.022, .03, .014]), 0, 1)[:, None]
    base = np.array(FACE) * np.exp((1.40 + .55 * strong) * hi * k + (1.05 + .10 * strong) * (.30 * np.tanh(md / .30)) * k + .22 * (lo - ref).clip(-.5, .5) * front[:, None])
    # slow changes of tone the photographs are too even for: warmer cheeks, nose and ears, sallower forehead and jaw, a little unevenness everywhere
    def lay(w, c): nonlocal base; w = np.clip(w, 0, 1)[:, None]; base = base * (1 - w + w * np.asarray(c))
    big, mid = fbm(n1, P, 42), fbm(n2, P, 210); lay(smooth(.40, .68, big) * .6, (1.03, 1.02, 1.0)); lay(smooth(.42, .70, fbm(n2, P + 3, 85)) * .30, (.97, .94, .94)); lay(smooth(.52, .74, mid) * .30, (.985, .95, .95)); lay(smooth(p["lowbot"][2] - .030, p["lowbot"][2] - .060, z), (.97, 1.045, 1.06)); lay(smooth(.50, .30, mid) * .6, (1.02, 1.03, 1.03))
    for sg in (1, -1): lay(.95 * g3(P, [sg * .042, no[1] + .030, no[2] + .011], [.022, .03, .018]) * (.74 + .42 * mid), (1.035, .81, .785)); lay(.6 * g3(P, [sg * .050, no[1] + .040, ez - .020], [.018, .03, .010]), (1.05, 1.03, 1.)); lay(.6 * g3(P, [sg * .0115, no[1] + .010, no[2] - .002], [.006, .010, .007]), (1.0, .80, .76))
    lay(.9 * g3(P, no, [.014, .019, .011]) * (.72 + .5 * mid), (1.02, .76, .73)); [lay(.62 * np.exp(-(np.maximum(np.linalg.norm((P - MK.eyeC[s_] - [0, 0, .003]) * [.8, 1, 1.25], axis=1) - .012, 0) / .0055) ** 2) * front * (.6 + .8 * mid), (1.0, .80, .80)) for s_ in 'LR']; lay(.16 * smooth(.066, .078, ax) * smooth(ez - .065, ez - .050, z) * smooth(ez + .035, ez + .020, z), (1.03, .82, .77)); lay(.4 * g3(P, p["lowbot"] + [0, 0, -.022], [.014, .02, .010]), (1., .86, .83)); lay(.5 * smooth(ez + .016, ez + .040, z) * front, (1.02, 1.00, .98)); lay(.5 * smooth(p["lowbot"][2] - .02, p["lowbot"][2] - .045, z), (1.02, 1.05, 1.07))
    out, H0, _, Q0 = HL.paint_skin(np.where(val[..., None], (lambda o: (o.__setitem__(val, P), o)[1])(np.zeros((*val.shape, 3))), 0), MK, lambda q: np.ones(len(q)), base=base); C, h, rough = out[val], H0[val], Q0[val]
    def lay(w, c): nonlocal C; w = np.clip(w, 0, 1)[:, None]; C = C * (1 - w + w * np.asarray(c))
    # freckles: warm brown on the skin that is there, soft, each of its own size and strength
    q = np.random.default_rng(11); fk = np.zeros(len(P)); ix = np.nonzero(front > .5)[0]; tr = cKDTree(P[ix][:, [0, 2]])
    for k_ in range(470):
        c0 = np.array([q.choice([-1, 1]) * abs(q.normal(.036, .013)), ez - .0205 + q.normal(0, .0078)]) if k_ < 300 else np.array([q.normal(0, .009), no[2] + abs(q.normal(.006, .009))]) if k_ < 360 else np.array([q.normal(0, .036), ez + q.normal(-.015, .032)]); rr = .00021 + .00095 * q.random() ** 3.0; i = ix[tr.query_ball_point(c0, 3 * rr)]
        if len(i) and bad[i].max() < .5: e_, th_ = q.uniform(.7, 1.4), q.uniform(0, 3.14); a_, b_ = (x[i] - c0[0]) * np.cos(th_) + (z[i] - c0[1]) * np.sin(th_), (z[i] - c0[1]) * np.cos(th_) - (x[i] - c0[0]) * np.sin(th_); fk[i] = np.maximum(fk[i], q.uniform(.18, 1.) ** (1.5 - .5 * (rr > .0006)) * (.35 + .65 * smooth(.30, .60, big[i].mean() + .16 * q.random())) * np.exp(-((a_ ** 2 * e_ + b_ ** 2 / e_) / rr ** 2 * (.7 + .8 * mid[i])) ** .85))
    fk *= smooth(.063, .055, ax) * (.45 + .55 * smooth(.056, .036, ax)) * smooth(-.084, -.096, y); lay(.95 * fk, (.50, .30, .20))
    # under the eyes: a little cooler and thinner, fading over more than a centimetre on every side
    for s, sg in (("L", 1), ("R", -1)):
        i = np.nonzero(np.linalg.norm(P - MK.eyeC[s], axis=1) < .045)[0]; d = HL.seg_dist(P[i], MK.ring[s])[0]; mz = MK.ring[s][:, 2].mean(); ic, oc = p["inner"][0], p["outer"][0]; uu = (sg * x[i] - ic) / (oc - ic); w = np.zeros(len(P)); w[i] = np.exp(-((d - .0055) / .0062) ** 2) * smooth(mz + .004, mz - .010, z[i]) * smooth(-.55, .25, uu) * smooth(1.35, .55, uu) * (1 - bad[i] * 0); lay(.34 * w, (.92, .82, .82))
    hw, zu, zl, zm = HL.lipcurves(MK); lipm = np.where((front > .5) & (y < p["mouth"][1] + .012), smooth(-.0008, .0008, np.minimum(zu(x) - z, z - zl(x))) * smooth(0, .002, hw - ax), 0)
    # relief: a net of fine lines, pores by region, the photographs' own small wrinkles
    sk = (1 - lipm); wp = P + .0006 * np.stack([n1(P + 5 * q, 700) - .5 for q in range(3)], 1); d = cells(wp, .00115, 1); net = smooth(.00020, 0, (d[:, 1] - d[:, 0]) / 2); d2 = cells(wp * [1, 1, 1.35], .0021, 2); net2 = smooth(.00026, 0, (d2[:, 1] - d2[:, 0]) / 2); d3 = cells(P, .00135, 3, 1); pore = smooth(.00036, .00010, d3)
    pr = np.clip(1.0 * g3(P, no + [0, .012, .006], [.018, .03, .017]) + .75 * sum(g3(P, [sg * .026, no[1] + .025, no[2] + .012], [.016, .03, .018]) for sg in (1, -1)) + .10 * g3(P, [0, no[1] + .03, ez + .030], [.030, .05, .018]) + .16 * g3(P, p["lowbot"] + [0, 0, -.018], [.018, .03, .012]), .02, 1); vary = .55 + .9 * fbm(n2, P + 9, 120, 2)
    h = h + sk * (-(.000004 + .000030 * pr) * net * vary - (.000004 + .000030 * pr) * net2 * vary - .000210 * pore * pr * vary + (.000022 + .00004 * pr) * (fbm(n1, P + 2, 330, 3) - .5) + (.00010 + .00016 * pr) * lum(hi) * (1 - bad) + .00016 * lum(md) * (1 - bad)); lq = P + .0009 * np.stack([n1(P + 3 * q, 420) - .5 for q in range(3)], 1); ll = cells(lq * [1, .30, .30], .00105, 5, 2); ln = smooth(.00026, 0, (ll[:, 1] - ll[:, 0]) / 2) * lipm * smooth(.36, .66, fbm(n2, P + 4, 330, 2)) * smooth(.0002, .0022, np.minimum(zu(x) - z, z - zl(x))); h = h - .000075 * ln + .00005 * lipm * (fbm(n1, P + 7, 420, 2) - .5)
    # lips: a natural soft red, the lower one lighter and fuller of light
    upl = smooth(-.0004, .0004, z - zm(x)); ml = (.86 + .28 * mid)[:, None]; lc = (np.array(LIPS[0]) * upl[:, None] + np.array(LIPS[1]) * (1 - upl)[:, None]) * ml; full = g3(np.c_[x, 0 * x, z], np.array([0, 0, (zl(np.zeros(1))[0] + zm(np.zeros(1))[0]) / 2]), [.013, 1, .0034]) * (1 - upl); lc = lc * (1 + .06 * full * [1., 1.25, 1.25][0])[:, None]; lc = lc * (1 - .30 * smooth(.6, 1.0, ax / hw))[:, None] ** [.5, .2, .2]
    lw = smooth(-.0018, .0021, np.minimum(zu(x) - z, z - zl(x)) + .0011 * (fbm(n2, P + 1, 600, 2) - .5)) * smooth(-.0003, .0042, hw - ax) * (front > .5) * (y < p["mouth"][1] + .012); slit = np.exp(-((z - zm(x)) / .00055) ** 2) * lw; lw = (.96 * lw)[:, None]; C = C * (1 - lw) + lc * lw; C = C * (1 - (.78 * slit)[:, None] * [.72, .88, .88]); [lay(.75 * g3(P, p["mouth"] * [q_, 1, 1] + [q_ * .0006, 0, 0], .0030) * (front > .5), (.58, .48, .47)) for q_ in (1, -1)]; i = np.nonzero((front > .5) & (ax < hw + .006) & (abs(z - zm(x)) < .008))[0]; a_ = P[i] * 1.; a_[:, 0] = abs(a_[:, 0]); d = np.zeros(len(P)); d[i] = np.exp(-(HL.seg_dist(a_, np.r_[MK.seam, MK.seam[-2:0:-1]])[0] / .0009) ** 2); lay(.8 * d, (.34, .20, .20))
    C = C * (1 - (.10 * pore * pr * sk + .03 * net2 * sk + (.10 + .12 * mid) * ln)[:, None] * [.75, 1., 1.05])
    tz = np.clip(g3(P, no + [0, .010, .008], [.013, .03, .024]) + .82 * g3(P, [0, no[1] + .03, ez + .038], [.032, .05, .019]) + .34 * g3(P, p["lowbot"] + [0, 0, -.018], [.014, .03, .010]) + .42 * sum(g3(P, [sg * .038, no[1] + .036, ez - .017], [.014, .03, .008]) for sg in (1, -1)) + .60 * g3(P, p["uptop"] + [0, 0, .0022], [.012, .02, .0036]), 0, 1)
    rough = .660 - .305 * tz + .05 * smooth(.044, .062, ax) + .075 * (fbm(n1, P + 4, 230, 3) - .5) * 2 + .06 * (fbm(n2, P + 6, 600, 2) - .5) * 2 + .05 * net * (1 - tz) + .06 * pore * pr; rough = rough * (1 - lipm) + (.500 - .02 * upl - .09 * full + .16 * ln + .20 * (mid - .5) + .16 * (fbm(n1, P + 8, 420, 2) - .5)) * lipm
    lash = np.zeros(len(P))
    for s, sg in (("L", 1), ("R", -1)): i = np.nonzero(np.linalg.norm(P - MK.eyeC[s], axis=1) < .03)[0]; lash[i] = smooth(.12, .05, C[i].mean(1)); dd = HL.seg_dist(P[i], MK.ring[s])[0]; lo_ = z[i] < MK.ring[s][:, 2].mean() + .001; rough[i] = np.minimum(rough[i], .42 - .16 * lo_ + .30 * smooth(.0004, .0022, dd)); C[i] *= 1 - (smooth(.0024, .0004, dd) * lo_ * (abs(x[i]) > p['inner'][0] - .001))[:, None] * np.array([.24, .40, .42])      # the wet rim of the lower lid is darker and redder than the skin
    rough = np.where(MK.hairline(P) * head > .004, .75, rough); ao = t["ao"].clip(0, 1); cc = np.array([0, p["stom"][1] + .030, p["stom"][2]]); cav = (ax < hw + .012) * smooth(.030, .024, abs(z - p["stom"][2])) * smooth(.0010, .0030, y - p["stom"][1]) * smooth(.0010, .0040, ((cc - P) * t["N"]).sum(1)); lid_ = sum(smooth(.021, .014, np.linalg.norm((P - MK.eyeC[s]) * [1, .6, 1], axis=1)) for s in "LR") * (front > .2); ao = np.maximum(ao, .86 * lid_); C = C * (1 - cav[:, None]) + np.array([.085, .013, .012]) * cav[:, None]; C = C * np.stack([np.maximum(ao, .20) ** e_ for e_ in (.30, .44, .48)], 1)
    cam = smooth(.003, -.003, z - (m["clav"] - .085)) * (ax < .16) * (z > m["waist"]); C = C * (1 - cam[:, None]) + np.array([.74, .69, .60]) * cam[:, None]; rough = rough * (1 - cam) + .9 * cam; h = h * (1 - cam)
    w = smooth(.21, .24, ax) * (z < m["clav"]) * (z > m["waist"] - .40); C = C * (1 - w[:, None]) + armtone(HL, P) * w[:, None]; h = h * (1 - w); rough = rough * (1 - w) + .56 * w
    thin = smooth(.017, .0035, t["thin"]) * (1 - cam) * (1 - w); print("## face texel mm", (np.median(t["px"][front > .9]) * 1000).round(3), "mean colour", C[(front > .9) & (bad < .05)].mean(0).round(3), flush=True); store(TMP, "skin", t, C, h, rough, ((.35 + .65 * ao) * (1 - w) + w) * (1 - .6 * cav) * (1 - .34 * lipm * (1 - upl)) * (1 - .10 * lipm * upl) * (1 - .55 * lash), thin * (1 - cav), res)

# ---------------------------------------------------------------- hands
PALM_LINES = [  # (depth, points as u toward the thumb, v from the wrist)
    (1.0, [(-.44, .70), (-.33, .725), (-.20, .755), (-.08, .80), (.02, .87), (.09, .955)]),             # heart
    (.95, [(.36, .745), (.26, .715), (.14, .655), (.02, .60), (-.11, .53), (-.23, .43), (-.29, .37)]),  # head
    (1.1, [(.36, .735), (.27, .69), (.185, .60), (.125, .49), (.095, .37), (.10, .25), (.135, .13)]),   # life
    (.26, [(-.02, .20), (-.035, .36), (-.03, .52), (-.045, .68), (-.05, .80)]),                         # fate, faint
    (.35, [(-.30, .80), (-.24, .85), (-.15, .865), (-.05, .85)]), (.35, [(.20, .82), (.24, .73), (.27, .62)]), (.40, [(.30, .60), (.24, .52), (.20, .42)]), (.30, [(-.20, .62), (-.24, .50), (-.22, .38)]),
    (.75, [(-.26, .035), (-.12, .005), (.02, .0), (.14, .02), (.23, .07)]), (.5, [(-.25, -.03), (-.10, -.055), (.05, -.055), (.20, -.02)]), (.3, [(-.22, -.16), (-.05, -.185), (.16, -.16)])]     # wrist
BACK_VEINS = [(1., [(-.17, .84), (-.165, .66), (-.10, .48), (-.03, .30), (.0, .10), (.03, -.2), (.08, -.7), (.05, -1.3)]), (.8, [(.10, .84), (.13, .66), (.09, .52), (-.035, .33)]), (.8, [(-.33, .60), (-.25, .42), (-.13, .22), (-.10, -.05), (-.16, -.5), (-.10, -1.2)]), (.6, [(-.165, .66), (-.24, .56), (-.33, .60)]), (.7, [(.27, .58), (.19, .36), (.13, .14), (.15, -.2), (.08, -.7)])]
PALM_VEINS = [(1., [(-.02, .16), (.0, .0), (-.02, -.25), (.05, -.6), (.02, -1.2)]), (.8, [(.13, .06), (.12, -.2), (.05, -.6)]), (.7, [(-.13, .0), (-.12, -.3), (-.02, -.75)])]
def curve(pts, L, step=.00025):
    """smooth curve through the points, in metres, with its length parameter"""
    q = np.array(pts, float) * L; q = np.r_[[2 * q[0] - q[1]], q, [2 * q[-1] - q[-2]]]; o = []
    for a, b, c, d in zip(q[:-3], q[1:-2], q[2:-1], q[3:]): t = np.linspace(0, 1, max(int(np.linalg.norm(c - b) / step), 2), endpoint=False)[:, None]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    o = np.concatenate(o); return o, np.linspace(0, 1, len(o))
def near(lines, uv, L):
    """for every point: distance to the lines one by one -> list of (weight, distance, place along)"""
    out = []
    for w, pts in lines: c, t = curve(pts, L); d, i = cKDTree(c).query(uv, distance_upper_bound=.006, workers=2); i = np.minimum(i, len(t) - 1); out.append((w, np.where(np.isfinite(d), d, 1.), t[i]))
    return out

def paint_hands(TMP, HL, m, res):
    t = texels(TMP, "hands", res); val, Pw = t["val"], t["P"]; sg = np.sign(Pw[:, 0]); mir = np.c_[sg, sg * 0 + 1, sg * 0 + 1]; P, N = Pw * mir, t["N"] * mir; H = Hand(m["B0"], m["Bt"]); n1, n2 = HL.Noise3(31), HL.Noise3(32); fbm = lambda n, f, o=4, k=0: HL.fbm(n, Pw + k, f, o); L = H.L
    u, v, ht = H.uv(P); K, S, A, Hh, dist = H.fingers(P); fin = smooth(.001, .010, S) * (dist < .0125); th1 = (K == 1); fin = np.where(th1, smooth(-.004, .012, S) * (dist < .014), fin)
    # which way a point faces: 1 palm side, 0 back; around fingers and thumb by the angle about the bone
    end = np.array([H.joints(f)[3] if f else 9. for f in range(6)])[K]; loc = Hh / np.sqrt(A ** 2 + Hh ** 2).clip(1e-6) - 1.5 * smooth(-.0050, .0005, S - end) * (dist < .014); el = (H.elbow - H.w) / L; k_ = np.clip(v / (el @ H.x), 0, 1) * (v < 0); uf = u - k_ * (el @ H.y); face = (N @ H.n) * (1 - fin) + loc * fin; face = face + .35 * (fbm(n1, 110, 3) - .5); pal = smooth(.42, -.52, face) * smooth(-.55, .10, v); pal_geo = smooth(.12, -.12, face); bk = 1 - pal_geo
    # nails first, everything else keeps off them
    nail = np.zeros(len(P)); fold = np.zeros(len(P)); na, nb, nmm = np.zeros(len(P)), np.zeros(len(P)), np.zeros(len(P)); lun = np.zeros(len(P)); free = np.zeros(len(P)); under = np.zeros(len(P))
    for f in range(1, 6):
        i = np.nonzero((K == f) & (dist < .014))[0]; a, b, h_ = H.nail(P[i], f); b0_, b1_, c_, hw = NAIL[f]; ln = b1_ - b0_; s2 = np.sqrt(1 - np.clip(a, -1, 1) ** 2 * .96); a = a / 1.03; bb = .50 * (1 - np.sqrt(1 - np.clip(abs(a), 0, 1) ** 2 * .98)); bt = 1.0 - .13 * (1 - s2)
        e = np.minimum((1 - abs(a)) * hw, np.minimum((b - bb) * ln, (bt - b) * ln + .3)); e = np.where((h_ > 0) & (abs(a) < 1.6) & (b > -.6) & (b < 1.4), e, -9); nail[i] = smooth(-.10, .14, e); fold[i] = np.where(b < bt, np.exp(-((e + .12) / .17) ** 2), 0) ; under[i] = np.exp(-((e + .8) / .9) ** 2) * (e < 0) * (b < .9); na[i], nb[i] = a, b
        lun[i] = nail[i] * {1: 1., 2: .6, 3: .35, 4: 0, 5: 0}[f] * smooth(.10, -.10, b - bb - {1: .20, 2: .10, 3: .06, 4: -.3, 5: -.3}[f] * np.sqrt((1 - (a / .72) ** 2).clip(0))); free[i] = nail[i] * smooth(-.030, .022, b - ({1: .935, 2: .925, 3: .945, 4: .930, 5: .950}[f] - .060 * a ** 2 + .016 * np.sin(a * 3.1 + f * 2) + .010 * np.sin(a * 9 + f)))
    skin_ = 1 - nail
    bad = np.clip(nail + .7 * fold, 0, 1); hi, md, lo = bands(("young_lightskinned_female_diffuse", "young_lightskinned_female_diffuse3", "middleage_lightskinned_female_diffuse2"), (.70, .10, .20), t["mh"], np.zeros(len(P)), 3, 16, (3.5, 8)); ref = np.array([np.median(lo[(pal > .9) & (v > .1)], 0), np.median(lo[(pal < .1) & (v > .1)], 0)]); lum = lambda a: a @ [.35, .5, .15]; kp = ((1 - bad) * (1 - smooth(-.0075, -.0015, S - end) * (dist < .014)))[:, None]
    lowd = lo - ref[1] - (ref[0] - ref[1]) * pal[:, None]; q = np.zeros((*val.shape, 4)); q[val, :3] = lowd; q[val, 3] = 1; q = np.stack([gaussian_filter(q[..., k], 30 * res / 2048) for k in range(4)], -1)[val]; lowd = q[:, :3] / q[:, 3:]      # two photographs meet across the heel of the hand: their tones run into each other over 15 mm and more
    soft = smooth(.35, .8, pal_geo * (1 - pal_geo) * 4)       # the photographs join badly along the edges of the hand
    C = np.array(BACK) * (1 - pal[:, None]) + np.array(PALM) * pal[:, None]; C = C * np.exp(kp * (1.15 * hi.clip(-.5, .5) + (1.10 - .6 * soft[:, None] - .45 * (bk * fin)[:, None]) * md.clip(-.45, .45) + (.38 - .30 * soft[:, None]) * lowd.clip(-.5, .5) * smooth(-.30, .22, v)[:, None])); h = np.zeros(len(P))
    def lay(w, c): nonlocal C; w = np.clip(w, 0, 1)[:, None]; C = C * (1 - w + w * np.asarray(c))
    big, mid, spk = fbm(n1, 60), fbm(n2, 230), fbm(n1, 620, 3, 7); lay(smooth(.42, .68, big) * .8, (.95, .90, .88)); lay(pal * smooth(.50, .72, mid) * .65, (1.0, .84, .81)); lay(pal * smooth(.50, .30, mid) * .5, (1.01, 1.04, 1.02)); lay((1 - pal) * smooth(.50, .72, mid) * .7, (.96, .87, .85)); lay(pal * smooth(.52, .75, spk) * .30, (1., .83, .83)); lay((1 - pal) * smooth(.60, .80, spk) * .4, (.90, .82, .78))
    # blood near the surface: tips, pads, joints, edges of the palm
    red = np.zeros(len(P)); sideR = np.zeros(len(P))
    for f in range(1, 6):
        q = K == f; j = H.joints(f); g = lambda c, r: np.exp(-((S - c) / r) ** 2) * q * (dist < .014); red += .70 * pal_geo * smooth(j[2] + .003, j[3] - .004, S) * q + .35 * pal_geo * (g((j[1] + j[2]) / 2, .005) + (f > 1) * g(j[1] * .55, .005)); kn = [(j[1], .0058, .42), (j[2], .0045, .28)] if f > 1 else [(j[2], .0060, .5), (j[1], .009, .25)]
        for c, r, w in kn: red += w * bk * g(c, r) * (.55 + .9 * mid)
        red += .40 * bk * smooth(j[2] + .004, j[3] - .008, S) * q
    for uu, vv in ((.235, .87), (.0, .87), (-.19, .81), (-.345, .72)): red += .60 * (1 - pal) * np.exp(-((u - uu) / .055) ** 2 - ((v - vv) / .07) ** 2) * (1 - fin) * (.5 + 1. * mid)
    red += pal * (.55 * np.exp(-((u + .36) / .08) ** 2) * smooth(.05, .25, v) * smooth(.85, .7, v) + .45 * np.exp(-((u - .24) / .11) ** 2 - ((v - .33) / .14) ** 2) + .55 * np.exp(-((v - .90) / .055) ** 2) * (1 - fin)) * (.5 + 1. * big); lay(red * .80 * skin_, (1.02, .775, .735))
    lay(.5 * pal * np.exp(-((u + .04) / .13) ** 2 - ((v - .55) / .15) ** 2), (1., 1.03, .95))
    # veins and tendons
    uvm = np.c_[u, v] * L; uvf = np.c_[uf, v] * L; wob = .0011 * np.stack([fbm(n1, 90, 2, 11) - .5, fbm(n2, 90, 2, 5) - .5], 1) * 2; dors, volar = (1 - pal) * bk * (1 - fin) * smooth(.92, .75, v), pal_geo * smooth(.22, .05, v)
    for w, d, s in near(BACK_VEINS, uvf + wob, L): e = w * np.exp(-(d / .0013) ** 2) * dors * smooth(0, .12, s) * (.45 + .9 * big); h += .00011 * e; lay(.42 * np.exp(-(d / .0016) ** 2) * w * dors * smooth(0, .15, s) * (.35 + 1. * big), (.84, .93, 1.02))
    for w, d, s in near(PALM_VEINS, uvf + wob, L): lay(.70 * w * np.exp(-(d / .0016) ** 2) * volar * smooth(0, .12, s) * (.3 + 1.1 * big), (.80, .93, 1.02)); h += .00008 * w * np.exp(-(d / .0018) ** 2) * volar
    for w, d, s in near([(1., [(.0, .02), (.12, .45), (.235, .86)]), (1., [(-.02, .02), (-.01, .45), (.0, .86)]), (.9, [(-.05, .02), (-.11, .42), (-.19, .80)]), (.7, [(-.09, .04), (-.21, .38), (-.345, .70)])], uvm, L): h += .00018 * w * np.exp(-(d / .0021) ** 2) * dors * smooth(0, .3, s) * smooth(1., .85, s) * (.6 + .6 * big); lay(.25 * w * np.exp(-(d / .0018) ** 2) * dors * smooth(.1, .4, s), (1.05, 1.06, 1.05))
    for w, d, s in near([(1., [(.015, .02), (.005, -.25), (.0, -.6)]), (.7, [(-.055, .02), (-.05, -.25), (-.03, -.6)])], uvf, L): h += .00020 * w * np.exp(-(d / .0020) ** 2) * pal_geo * smooth(1, .5, s) * smooth(0, .15, s)
    # creases: a sharp line in a soft valley
    line = np.zeros(len(P)); wv = smooth(.30, .72, fbm(n1, 95, 2, 21)); wv2 = smooth(.28, .70, fbm(n2, 120, 2, 23))      # how wide and how deep a line is changes every few millimetres
    def crease(d, w, core=.00030, wide=.0012, at=None):
        w = w * (.55 + .75 * big if at is None else 1.); q = np.nonzero((abs(d) < 3 * wide) & (w > .004))[0]; i = q if at is None else at[q]; d, w = d[q], w[q] * skin_[i] * (.45 + .75 * wv2[i]); co = core * (.70 + .85 * wv[i]); a, b = np.exp(-(d / co) ** 2), np.exp(-(d / wide) ** 2); h[i] -= w * (.00030 * a + .00022 * b); line[i] = np.maximum(line[i], w * np.exp(-(d / (co * 1.15)) ** 2)); C[i] *= 1 - (.60 * w * b)[:, None] * [.01, .13, .16]
    wb = .0007 * np.stack([fbm(n1, 110, 2, 3) - .5, fbm(n2, 110, 2, 9) - .5], 1) * 2 + sg[:, None] * [.0006, .0008]; pm = smooth(.35, .75, pal_geo); inpalm = pm * (1 - fin * (th1 | (S > .004)))
    for w, d, s in near(PALM_LINES, uvm + wb, L): crease(d, w * inpalm * np.clip(np.sin(np.pi * np.clip(s, 0, 1)) * 1.9, 0, 1) * (.65 + .7 * mid), .00036 if w > .8 else .00026, .0013 if w > .8 else .0008)
    g = np.random.default_rng(9); BR = []
    for w, pts in PALM_LINES[:3]:
        c, s = curve(pts, 1.)
        for q in g.uniform(.12, .92, 7): k = int(q * (len(c) - 30)); d0 = unit(c[k + 25] - c[k]); a = g.choice([-1, 1]) * g.uniform(.35, .75); d1 = np.array([d0[0] * np.cos(a) - d0[1] * np.sin(a), d0[0] * np.sin(a) + d0[1] * np.cos(a)]); ln = g.uniform(.05, .11); BR.append((g.uniform(.25, .5), [tuple(c[k] + d1 * ln * t_ + d0 * ln * .25 * t_ ** 2) for t_ in (0, .35, .7, 1.)]))
    for w, d, s in near(BR, uvm + wb, L): crease(d, w * inpalm * (1 - s) ** .8, .00024, .0006)
    for side in (1, -1):    # small lines that belong to one hand only
        i = np.nonzero((inpalm > .3) & (sg == side) & (v > .05))[0]; L1 = []
        for _ in range(130):
            c0 = np.array([g.uniform(-.36, .33), g.uniform(.10, .98)]); a = g.choice([g.normal(1.35, .35), g.normal(2.5, .4), g.normal(.3, .4)]); ln = g.uniform(.03, .13); dr = np.array([np.cos(a), np.sin(a)]); nr = np.array([-dr[1], dr[0]]); L1.append((g.uniform(.10, .34), [tuple(c0 + dr * ln * q + nr * ln * .12 * (1 - q * q) * g.normal()) for q in (-1, -.4, .3, 1)]))
        for w, pts in L1:
            c, s = curve(pts, L); lo_, hi_ = c.min(0) - .002, c.max(0) + .002; j = i[((uvm[i] > lo_) & (uvm[i] < hi_)).all(1)]
            if len(j) == 0: continue
            d, q = cKDTree(c).query(uvm[j] + wb[j]); e = w * inpalm[j] * np.sin(np.pi * s[q]) ** .5; h[j] -= e * .00016 * np.exp(-(d / .00026) ** 2); line[j] = np.maximum(line[j], .6 * e * np.exp(-(d / .00027) ** 2))
    jt = (fbm(n1, 260, 3, 1) - .5) * 2
    for f in range(1, 6):
        i = np.nonzero((K == f) & (dist < .0145))[0]; S_, jt_, mid_ = S[i], jt[i], mid[i]; j = H.joints(f); a = A[i] / .0075; pf = smooth(.30, .85, pal_geo[i]) * smooth(.98, .52, abs(A[i]) / (.0076 if f > 1 else .0088)); brk = smooth(.42, .60, fbm(n1, 170, 2, 40)[i]); bf = smooth(.55, .95, bk[i]) * np.clip(1.10 - (A[i] / .0080) ** 2, 0, 1); f2 = fbm(n2, 130, 2, 1) if f == 1 else f2; lines = [(j[1] - .0030 + .0006 * (f == 2), .95), (j[1] - .0046 + .0006 * (f == 2), -.42), (j[2] - .0032, .95), ({2: .0068, 3: .0068, 4: .0085, 5: .0078}.get(f, 0), .95), ({2: .0086, 3: .0088, 4: .0104, 5: .0097}.get(f, 0), -.40), (j[1] - .0016, -.30), (j[2] - .0046, -.28)] if f > 1 else [(j[2] - .0010, .95), (j[2] - .0031, -.40), (j[1] + .0010, .6), (j[1] - .0014, -.35)]
        for c, w in lines: crease(S_ - c - .0009 * jt_ * (.45 if w > 0 else .9) - .0006 * a ** 2 * np.sign(c - j[1] + .001), abs(w) * pf * (.6 + .8 * mid_) * (1 if w > 0 else brk), .00030 if w > 0 else .00024, .0010 if w > 0 else .0006, i)
        for c, w in [(g.uniform(.1, .9) * j[3], g.uniform(.1, .28)) for _ in range(16)]: crease(S_ - c - .0010 * jt_ - g.uniform(-.0012, .0012) * a, w * pf * smooth(.45, .62, np.roll(f2, int(c * 9e6))[i]), .00024, .0005, i)
        c0, off, amp = (j[1] - .0002, (-5.6, -4.2, -2.9, -1.7, -.6, .5, 1.6, 2.8, 4.1, 5.4), 1.) if f > 1 else (j[2] + .0004, (-5.2, -3.7, -2.3, -1.0, .3, 1.5, 2.8, 4.2), .9)
        for o in off: o_ = o / 1000; w = amp * np.exp(-(o / 4.6) ** 2) * bf; crease(S_ - c0 - o_ - .0011 * np.sign(o) * a ** 2 * (abs(o) / 4 + .2) - .00115 * jt_ - .0005 * np.sin(a * 5 + o * 9 + f), w * .80 * (.35 + 1.2 * mid_), .00031, .00075, i)
        if f > 1:
            for o in (-2.4, -1.3, -.3, .7, 1.7): crease(S_ - j[2] - o / 1000 - .0007 * np.sign(o) * a ** 2 - .0008 * jt_, .34 * np.exp(-(o / 2.4) ** 2) * bf * (.4 + 1.1 * mid_), .00026, .0006, i)
    lay(line * .42, (.86, .70, .64))
    # fine net of the skin: cells drawn out across the fingers on the back, close ridges on the palm
    stretch = lambda k: Pw + (k - 1) * (P @ H.x)[:, None] * (H.x * mir) + .0004 * np.stack([n1(Pw + 5 * q, 900) - .5 for q in range(3)], 1); groove = lambda d, w: np.exp(-((d[:, 1] - d[:, 0]) / 2 / w) ** 2)
    net = groove(cells(stretch(1.35), .00092, 11), .00011); net2 = groove(cells(stretch(1.55), .00165, 12), .00015); net3 = groove(cells(Pw, .00095, 13), .00012); pore = smooth(.00034, .00010, cells(Pw, .0017, 14, 1)); vary = .5 + 1. * mid
    kn = np.zeros(len(P))
    for uu, vv in ((.235, .90), (.0, .90), (-.19, .84), (-.345, .75)): kn = np.maximum(kn, np.exp(-((u - uu) / .075) ** 2 - ((v - vv) / .10) ** 2) * (1 - fin))
    for f in range(1, 6): j_ = H.joints(f); kn = np.maximum(kn, .85 * np.exp(-((S - j_[1]) / .0065) ** 2) * (K == f) * (dist < .014))
    kn = np.maximum(kn, .8 * np.exp(-((u - .33) / .10) ** 2 - ((v - .55) / .18) ** 2)); patch = np.clip(.10 + .75 * smooth(.46, .66, fbm(n1, 75, 3, 31)) + .75 * kn, 0, 1.15); patch2 = np.clip(.15 + .85 * smooth(.44, .64, fbm(n2, 110, 3, 37)), 0, 1)
    dorsal = (1 - pal) * skin_; h += dorsal * (-(.000024 * net * patch2 + .000040 * net2) * patch * vary - .000030 * pore * patch2) + pal * skin_ * (-.000026 * net3 * vary * patch2) + skin_ * (.00005 * (fbm(n2, 300, 3) - .5) + .00066 * lum(hi).clip(-.4, .4) * (1 - .5 * soft) * kp[:, 0] + .00016 * lum(md).clip(-.4, .4) * (1 - soft) * kp[:, 0]); lay(dorsal * patch * (.14 * net2 + .07 * net) + dorsal * .12 * pore, (.88, .75, .69))
    # nails
    a, b = na, nb; side = abs(a).clip(0, 1) ** 2.2; plate = np.array([.600, .318, .255]) * (1 - side[:, None]) + np.array([.600, .372, .300]) * side[:, None]; plate = plate * (1 - .10 * smooth(.45, .75, b) * (1 - side))[:, None] ** np.array([0., 1., 1.1]); lw = lun[:, None] * .35; pl = plate * (1 - lw) + np.array([.700, .490, .420]) * lw; band = nail * np.exp(-((b - .84) / .05) ** 2); pl = pl * (1 - .30 * band[:, None] * (1 - np.array([1., .80, .78]))); fr = free[:, None] * (.36 + .10 * (n2(np.c_[a * 3, K * 5., b * 0], 1.) - .5))[:, None]; pl = pl * (1 - fr) + np.array([.700, .540, .430]) * fr; pl *= (.96 + .08 * n2(np.c_[a * 9, K * 3., b * .6], 1.))[:, None]; pl *= (.93 + .14 * fbm(n1, 330, 2, 50))[:, None]
    rimf = np.exp(-((under - .72) / .20) ** 2) * (under > 0); C = C * (1 - nail[:, None]) + pl * nail[:, None]; lay(.50 * fold * (1 - .6 * nail), (.84, .64, .58)); lay(.60 * under * (1 - nail), (1.02, .80, .75)); cut = np.where(nb < .30, 1., .55); h += nail * (.00016 + .000004 * np.sin(a * 60) - .00034 * abs(a).clip(0, 1) ** 2.6) - fold * .00022 * cut + rimf * .00020 * cut
    glossy = np.clip(.8 * kn * bk + .55 * fin * bk + .45 * pal * smooth(.50, .72, big), 0, 1); rough = .575 + .10 * (fbm(n1, 190, 3) - .5) * 2 + .07 * (fbm(n2, 520, 2, 9) - .5) * 2 - .10 * glossy + .04 * net * dorsal + .11 * line; rough = rough.clip(.42, .70) * (1 - nail) + (.215 + .11 * free + .03 * mid) * nail; ao = t["ao"].clip(0, 1); occ = (.4 + .6 * ao) * (1 - .45 * line) * (1 - .35 * fold); C = C * np.stack([ao ** .14, ao ** .22, ao ** .24], 1)
    w = smooth(-.80, -1.25, v); C = C * (1 - w[:, None]) + armtone(HL, Pw) * w[:, None]; h = h * (1 - w); rough = rough * (1 - w) + .56 * w; occ = occ * (1 - w) + w
    web = np.exp(-((v - 1.02) / .06) ** 2) * (1 - fin) * smooth(.012, .006, t["thin"]); thin = .6 * np.clip(smooth(.018, .0045, t["thin"]) + .3 * web, 0, 1) * smooth(-.35, -.08, v)      # light comes through fingers, not through the forearm
    print("## hand texel mm", (np.median(t["px"][v > .1]) * 1000).round(3), "palm", C[(pal > .9) & (v > .2)].mean(0).round(3), "back", C[(pal < .1) & (v > .2) & (nail < .1)].mean(0).round(3), flush=True); store(TMP, "skin_hands", t, C, h, rough, occ, thin, res)

# ---------------------------------------------------------------- maps into the file
def finish(src, dst, TMP, q=dict(col=95, nrm=92, orm=90)):
    """puts the painted maps into the glTF, stores every picture as WebP and drops what is no longer used"""
    b = pathlib.Path(src).read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]; view = lambda i: B[j["bufferViews"][i].get("byteOffset", 0):][:j["bufferViews"][i]["byteLength"]]
    def webp(im, **k): o = io.BytesIO(); im.save(o, "WEBP", method=int(os.environ.get('WEBP', 6)), **k); return o.getvalue()
    use = [None] * len(j.get("images", [])); own = {"rt_skin": "skin", "rt_skin_hands": "skin_hands"}; pics, tex, nameof = [], [], {}
    def add(name, data): pics.append((name, data)); tex.append(dict(sampler=0, extensions={"EXT_texture_webp": {"source": len(pics) - 1}})); return len(tex) - 1
    def conv(ti):
        im = j["images"][j["textures"][ti]["source"]]
        if im["name"] not in nameof: p = Image.open(io.BytesIO(view(im["bufferView"]))); nameof[im["name"]] = add(im["name"], webp(p, quality=90, alpha_quality=95) if "nrm" not in im["name"] else webp(p, quality=88, use_sharp_yuv=True))
        return nameof[im["name"]]
    for m in j["materials"]:
        p = m["pbrMetallicRoughness"]; p["metallicFactor"] = 0
        if m["name"] in own:
            k = own[m["name"]]; i = {s: add(f"{k}_{s}", webp(Image.open(TMP / f"{k}_{s}.png"), quality=q[s], use_sharp_yuv=True)) for s in ("col", "nrm", "orm")}; p.clear(); p.update(baseColorTexture={"index": i["col"]}, metallicRoughnessTexture={"index": i["orm"]}, metallicFactor=0, roughnessFactor=1); m["normalTexture"] = {"index": i["nrm"]}; m["occlusionTexture"] = {"index": i["orm"]}; m["doubleSided"] = False; continue
        for o, k in ((p, "baseColorTexture"), (p, "metallicRoughnessTexture"), (m, "normalTexture"), (m, "occlusionTexture"), (m, "emissiveTexture")):
            if k in o: o[k]["index"] = conv(o[k]["index"])
    im_old = {i["bufferView"] for i in j.get("images", [])}; keep = [i for i in range(len(j["bufferViews"])) if i not in im_old]; new = {o: k for k, o in enumerate(keep)}; out = bytearray(); bv = []
    def put(d, v): out.extend(b"\0" * (-len(out) % 4)); v = {**v, "buffer": 0, "byteOffset": len(out), "byteLength": len(d)}; out.extend(d); bv.append(v); return len(bv) - 1
    for i in keep: put(view(i), j["bufferViews"][i])
    for a in j["accessors"]:
        for q in (a, *a.get("sparse", {}).values()):
            if isinstance(q, dict) and "bufferView" in q: q["bufferView"] = new[q["bufferView"]]
    j["images"] = [dict(name=nm, mimeType="image/webp", bufferView=put(d, {})) for nm, d in pics]; j["textures"] = tex; j["samplers"] = [dict(magFilter=9729, minFilter=9987)]; j["bufferViews"] = bv
    for k in ("extensionsUsed", "extensionsRequired"): j[k] = sorted(set(j.get(k, [])) | {"EXT_texture_webp"})
    out.extend(b"\0" * (-len(out) % 4)); j["buffers"][0]["byteLength"] = len(out); J = json.dumps(j, separators=(",", ":")).encode(); J += b" " * (-len(J) % 4); pathlib.Path(dst).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(J) + len(out)) + struct.pack("<II", len(J), 0x4E4F534A) + J + struct.pack("<II", len(out), 0x004E4942) + bytes(out)); print("## pictures KB", {nm: len(d) // 1024 for nm, d in pics}); return round(pathlib.Path(dst).stat().st_size / 1e6, 2)
