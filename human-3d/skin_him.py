"""Max's skin: a photographic base (MakeHuman's own CC0 skins, sampled through MakeHuman's UVs and moved to his tone band by band),
his painted face kept on top, sculpted and drawn hands with their own texture, and colour, normal, occlusion / roughness / thinness maps.
Everything is worked out per texel in numpy from the finished mesh; lengths are millimetres."""
from common import *
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as GF, map_coordinates as MC, distance_transform_edt as EDT, zoom
from scipy.spatial import cKDTree
unit = lambda a: a / np.linalg.norm(a, axis=-1, keepdims=True).clip(1e-9)
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, None) ** (1 / 2.4) - .055)
gs = lambda x, s: np.exp(-(x / s) ** 2)

# ---------------------------------------------------------------- the frame of a hand
class Hand:
    """s: 'L' or 'R'. Per finger a smooth centre line with a sideways (toward the little finger) and a dorsal direction."""
    def __init__(h, s, V, nail, B0, Bt):
        h.s = s; h.sg = 1 if s == "L" else -1; g = lambda n: B0[f"{n}.{s}"] * 1000; h.W = g("wrist"); h.J = {}; h.C = {}
        m0 = V[:, 0] * h.sg > 400; h.k1 = g("finger2-1"), g("finger5-1"), g("finger3-1")
        y = unit(h.k1[2] - h.W); x = h.k1[1] - h.k1[0]; x = unit(x - y * (x @ y)); h.y, h.x = y, x; h.wid = abs((h.k1[1] - h.k1[0]) @ x); h.len = (h.k1[2] - h.W) @ y; h.ox = (h.k1[0] - h.W) @ x
        for f in range(1, 6):
            J = np.array([g(f"finger{f}-1"), g(f"finger{f}-2"), g(f"finger{f}-3"), Bt[f"finger{f}-3.{s}"] * 1000]); a = unit(J[3] - J[2]); N = V[m0 & nail]; t = (N - J[2]) @ a; r = N - J[2] - a * t[:, None]; q = N[(t > 5) & (np.linalg.norm(r, axis=1) < 13)]; q = q.mean(0) - J[2]; d = unit(q - a * (q @ a))
            pre = J[0] - unit(J[1] - J[0]) * 40; K = np.array([pre, *J, J[3] + a * 12]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; u = np.arange(0, L[-1], .25)
            from scipy.interpolate import PchipInterpolator as PI
            c = np.stack([PI(L, K[:, i])(u) for i in range(3)], 1); c = GF(c, (10, 0), mode="nearest"); T_ = unit(np.gradient(c, axis=0)); D = np.zeros_like(c); D[-1] = d; 
            for i in range(len(c) - 2, -1, -1): v = D[i + 1] - T_[i] * (D[i + 1] @ T_[i]); D[i] = v / np.linalg.norm(v)
            h.C[f] = dict(c=c, t=T_, d=D, s=u - L[1], tree=cKDTree(c), j=L[1:5] - L[1]); h.J[f] = J
            l = np.cross(T_, D); ref = h.x if f > 1 else -np.cross(D[-1], a) * 0 + unit(np.cross(a, d)) * (1 if h.sg > 0 else -1); h.C[f]["l"] = l * np.sign((l[-1] @ ref))
        h.n = unit(np.cross(h.x, h.y)); h.n = h.n * np.sign(h.C[3]["d"][160] @ h.n)      # out of the back of the hand
    def finger(h, f, P):
        """arc length from the first joint, sideways and dorsal offsets"""
        C = h.C[f]; i = C["tree"].query(P, workers=2)[1]; q = P - C["c"][i]; return C["s"][i] + (q * C["t"][i]).sum(1), (q * C["l"][i]).sum(1), (q * C["d"][i]).sum(1), i
    def owner(h, P):
        """nearest finger, or 0 on the palm"""
        best = np.full(len(P), 1e9); o = np.zeros(len(P), int)
        for f in range(1, 6): s, l, d, _ = h.finger(f, P); r = np.hypot(l, d) + 1e3 * (s < -6 if f > 1 else s < 2); k = r < np.minimum(best, 22); o[k] = f; best = np.minimum(best, np.where(k, r, best))
        return o
    def palm(h, P): q = P - h.W; return ((q @ h.x) - h.ox) / h.wid, (q @ h.y) / h.len, q @ h.n

class Sec:
    def __init__(q, S, R): q.S, q.R = S, R
    def __call__(q, x): return [np.interp(x, q.S, q.R[:, i]) for i in range(4)]
def sections(H, f, s, l, d, sel):
    """centre and half size of a finger along its length, read off the mesh (smooth curves over s)"""
    S = np.arange(-4, s[sel].max() + .1, 2.); R = []
    for t in S:
        k = sel & (abs(s - t) < 2.2)
        R.append([np.quantile(l[k], .02), np.quantile(l[k], .98), np.quantile(d[k], .02), np.quantile(d[k], .98)] if k.sum() > 10 else [np.nan] * 4)
    R = np.array(R); ok = ~np.isnan(R[:, 0]); R = np.stack([np.interp(S, S[ok], R[ok, i]) for i in range(4)], 1); R = GF(R, (1.2, 0), mode="nearest"); return Sec(S, R)
NAIL = {1: (15.5, .80), 2: (12.8, .76), 3: (13.4, .76), 4: (12.6, .76), 5: (10.2, .76)}      # length, share of the finger's width
def nailco(H, f, s, l):      # -1..1 across, 0 at the cuticle .. 1 at the free edge
    e = H.end[f]; ln, w = NAIL[f]; a, b, _, _ = H.sec[f](e - ln * .55); return (l - (a + b) / 2) / ((b - a) / 2 * w), (s - (e - ln - .2)) / ln
BASE = {1: 38., 2: 9.5, 3: 9., 4: 9.5, 5: 9.}      # where the crease at the root of each finger lies
def sculpt(V, nail, B0, Bt):
    """joints, pads, flat nails, knuckles, tendons; a little broader. V in mm."""
    V = V.copy(); hands = {}
    for s_, sg in (("L", 1), ("R", -1)):
        H = Hand(s_, V, nail, B0, Bt); hands[s_] = H; m = np.nonzero(V[:, 0] * sg > 400)[0]; P = V[m]; o = H.owner(P); x, y, z = H.palm(P); D = np.zeros_like(P); H.sec, H.end = {}, {}
        for f in range(1, 6):
            s, l, d, i = H.finger(f, P); C = H.C[f]; own = o == f; j = C["j"]; s0 = j[1] + 4 if f == 1 else BASE[f]; H.end[f] = e = s[own].max(); H.sec[f] = q = sections(H, f, s, l, d, own & (s > (s0 - 6 if f > 1 else j[1] - 6))); a, b, lo, hi = q(s); hw = (b - a) / 2; hd = (hi - lo) / 2; u = ((l - (a + b) / 2) / hw).clip(-1.3, 1.3); v = ((d - (lo + hi) / 2) / hd).clip(-1.3, 1.3); w = own * smooth(s0 - 5, s0 + 5, s)
            p, q_ = (j[1], j[2]) if f > 1 else (j[2], j[2]); mid = (p + q_) / 2; dor = smooth(.05, .75, v); pal = smooth(-.05, -.7, v)
            wide = 1.02 + .055 * gs(s - p, 6) + .035 * gs(s - q_, 5) - .05 * gs(s - (s0 + p) / 2 - 1, 7) - (.05 * gs(s - mid, 6) if f > 1 else 0) + .03 * gs(s - e + 8, 7); dl = u * hw * (wide - 1)
            dd = dor * (1.0 * gs(s - p, 5) + .5 * gs(s - q_, 4) - .55 * gs(s - (s0 + p) / 2, 7) - (.45 * gs(s - mid, 5) if f > 1 else 0)) - pal * (.9 * gs(s - (s0 + p) / 2 - 1, 7) + (.8 * gs(s - mid, 5.5) if f > 1 else 0) + 1.0 * gs(s - (q_ + e) / 2 - 2, 6.5) - .8 * gs(s - p + .5, 2.6) - .7 * gs(s - q_ + .5, 2.4) - .9 * gs(s - s0, 2.6) * (f > 1))
            # nail plate: flat along, softly arched across, ending a touch beyond the pulp
            nx, ny = nailco(H, f, s, l); top, top1 = q(e - NAIL[f][0] - 1)[3], q(e - 3.)[3]; t = (s - (e - NAIL[f][0])).clip(0, 30); plate = top - .15 + (top1 - .1 - top) * t / (NAIL[f][0] - 3) - .0035 * t ** 2 - (1.7 if f > 1 else 2.55) * abs(nx) ** 2.3 - (.12 if f > 1 else .40) * smooth(.55, 1.05, ny); kn = smooth(1.22, .92, abs(nx)) * smooth(-.14, .06, ny) * (v > -.1) * (1 - smooth(.55, 1.05, abs(nx)) * smooth(.45, .95, ny)); dd = dd * (1 - kn) + (plate - d) * kn
            D += (C["l"][i] * dl[:, None] + C["d"][i] * dd[:, None]) * w[:, None]
            # knuckle and the tendon that runs to it
            if f > 1: r = P - (H.J[f][0] - H.y * 5); r -= H.n * (r @ H.n)[:, None]; r = np.linalg.norm(r, axis=1); g = H.J[f][0] - H.W; gx, gy = (g @ H.x - H.ox) / H.wid, (g @ H.y) / H.len; ln_ = np.interp(y, [.05, gy], [.45 + .25 * (gx - .45), gx]); D += H.n * ((1.5 * gs(r, 8.5) + .55 * gs((x - ln_) * H.wid, 3.) * smooth(.2, .55, y) * smooth(gy + .02, gy - .10, y)) * (z > 0) * (1 - w))[:, None]
        pm = (z < 0) * (o == 0) + 0. ; pad = 1.6 * gs(np.hypot((x + .12) * H.wid, (y - .42) * H.len), 22) + 1.4 * gs(np.hypot((x - .95) * H.wid, (y - .42) * H.len * .7), 18) - 1.3 * gs(np.hypot((x - .45) * H.wid, (y - .55) * H.len), 20); D -= H.n * (pad * pm)[:, None]
        D += H.x * ((x - .5) * H.wid * .035 * smooth(.05, .45, y) * (o != 1))[:, None]; V[m] = P + D
    return V, hands
def layout(body, uv0, V, N, hands, hand, ears):
    """a new cut for the texture: hands open like a glove (back and palm), the face one large piece, ears, neck and nape apart. Returns nothing; fills the UV map 'bake'."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as CC
    me = body.data; F = np.array([p.vertices[:] for p in me.polygons]); nf = len(F); C = V[F].mean(1); Nf = unit(N[F].mean(1)); u0 = np.empty(nf * 8, np.float32); me.uv_layers[uv0].data.foreach_get("uv", u0); u0 = u0.reshape(nf, 4, 2)
    lab = np.zeros(nf, int); E = {}; adj = []
    for f in range(nf):
        for k in range(4):
            a, b = F[f, k], F[f, (k + 1) % 4]; key = (min(a, b), max(a, b))
            if key in E: g, j = E[key]; same = abs(u0[f, k] - u0[g, (j + 1) % 4 if F[g, j] != a else j]).max() < 4e-4; adj.append((f, g, a, b, same))
            else: E[key] = (f, k)
    adj = np.array(adj)
    for s_, H in hands.items():
        m = np.nonzero(hand & (C[:, 0] * H.sg > 0))[0]; P = C[m]; o = H.owner(P); up = np.tile(H.n, (len(m), 1)); tip = np.zeros(len(m), bool)
        for f in range(1, 6): s, l, d, i = H.finger(f, P); w = (o == f) * smooth(H.C[f]["j"][1 if f == 1 else 0] - 12, H.C[f]["j"][1 if f == 1 else 0] + 12, s); up = up * (1 - w)[:, None] + H.C[f]["d"][i] * w[:, None]; tip |= (o == f) & (s > H.end[f] - .5)
        lab[m] = np.where(((Nf[m] * unit(up)).sum(1) > .0) & ~tip, 10, 11) + (2 if s_ == "R" else 0)
    hd = C[:, 2] > 1480; a = np.degrees(np.arctan2(C[:, 0], -(C[:, 1] + 45))); low = 1606 + 22 * smooth(25, 78, abs(a)); inner = ~hand & hd
    lab[inner] = np.where((abs(a) < 80) & (C[:, 2] > low), 20, np.where((abs(a) < 95) & (C[:, 2] <= 1628), 21, np.where(a > 0, 22, 23)))[inner]; er = ears[F].mean(1) > .5; lab[inner & er] = np.where(C[:, 0] > 0, 24, 25)[inner & er]
    e = adj[:, :2].astype(int); G = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (nf, nf)).tocsr(); G = G + G.T
    for _ in range(12):      # even out the borders, then hand small crumbs to their neighbours
        L = np.unique(lab); S = np.stack([G @ (lab == k) + .6 * (lab == k) for k in L], 1); lab = L[S.argmax(1)]
    for _ in range(3):
        k = lab[e[:, 0]] == lab[e[:, 1]]; n, c = CC(coo_matrix((np.ones(k.sum()), (e[k, 0], e[k, 1])), (nf, nf)), directed=False); sz = np.bincount(c)
        for i in np.nonzero(sz < 60)[0]: j = np.nonzero(c == i)[0]; q = e[np.isin(e[:, 0], j) ^ np.isin(e[:, 1], j)]; q = np.where(np.isin(q[:, 0], j), q[:, 1], q[:, 0]); lab[j] = np.bincount(lab[q]).argmax() if len(q) else lab[j]
    ok = (lab[e[:, 0]] == lab[e[:, 1]]) & ((adj[:, 4] > 0) | (lab[e[:, 0]] >= 10) & (lab[e[:, 0]] < 20)); n, c = CC(coo_matrix((np.ones(ok.sum()), (e[ok, 0], e[ok, 1])), (nf, nf)), directed=False)
    ed = {tuple(sorted(q.vertices)): q for q in me.edges}
    for q in ed.values(): q.use_seam = False
    for a_, b_ in adj[~ok][:, 2:4]: ed[(min(a_, b_), max(a_, b_))].use_seam = True
    for q in bpy.context.selected_objects: q.select_set(False)
    body.select_set(True); bpy.context.view_layer.objects.active = body; me.uv_layers.active = me.uv_layers["bake"]; me.uv_layers["bake"].active_render = True; ts = bpy.context.tool_settings; me.update()
    def faces(sel):
        for q in (me.vertices, me.edges): q.foreach_set("select", np.zeros(len(q), bool))
        me.polygons.foreach_set("select", sel); me.update(); bpy.ops.object.mode_set(mode="EDIT"); ts.mesh_select_mode = (False, False, True); ts.use_uv_select_sync = False; bpy.ops.uv.select_all(action="SELECT")
    faces(np.ones(nf, bool)); bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=.001); bpy.ops.uv.minimize_stretch(iterations=60); bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(nf * 8, np.float32); me.uv_layers["bake"].data.foreach_get("uv", uv); uv = uv.reshape(nf, 4, 2).astype(float); cr = lambda p, q: p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]; ar = abs(cr(uv[:, 2] - uv[:, 0], uv[:, 3] - uv[:, 1])) / 2; a3 = abs(np.linalg.norm(np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]), axis=1)) / 2
    K = {20: 1., 21: .55, 22: .38, 23: .38, 24: .8, 25: .8}
    for i in range(n): m = c == i; k = K.get(lab[m][0], 1. if lab[m][0] >= 10 else .17) * (.35 if C[m][:, 2].mean() > 1480 and m.sum() < 1700 and lab[m][0] == 20 else 1); f = k * (a3[m].sum() / max(ar[m].sum(), 1e-12)) ** .5 / 400; cc = uv[m].mean((0, 1)); uv[m] = (uv[m] - cc) * f + cc
    me.uv_layers["bake"].data.foreach_set("uv", uv.astype(np.float32).ravel())
    for sel in (hand, ~hand): faces(sel); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.005, shape_method="CONCAVE"); bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers["bake"].data.foreach_get("uv", u0r := np.empty(nf * 8, np.float32)); uv = u0r.reshape(nf, 4, 2).astype(float); ar = abs(cr(uv[:, 2] - uv[:, 0], uv[:, 3] - uv[:, 1])) / 2
    print("## uv fill hands %.2f rest %.2f, texels/mm at 2048:" % (ar[hand].sum(), ar[~hand].sum()), {int(k): (int((lab == k).sum()), round(2048 * (ar[lab == k].sum() / a3[lab == k].sum()) ** .5, 1)) for k in np.unique(lab)}, "islands", n, flush=True)
def prepare(body, uv0, B0, Bt, ears):
    """hands resculpted, second material, new layout; the MakeHuman layout uv0 stays for sampling"""
    me = body.data; V = coords(me).astype(float) * 1000; gi = body.vertex_groups["fingernails"].index; nail = np.array([any(g.group == gi and g.weight > .5 for g in v.groups) for v in me.vertices]); V2, hands = sculpt(V, nail, B0, Bt); me.vertices.foreach_set("co", (V2 / 1000).astype(np.float32).ravel()); me.update()
    F = np.array([p.vertices[:] for p in me.polygons]); hand = (abs(V[F][:, :, 0]) > 400).all(1) & (V[F][:, :, 2] < 1250).all(1); N = np.empty(len(V) * 3, np.float32); me.vertices.foreach_get("normal", N); layout(body, uv0, V2, N.reshape(-1, 3), hands, hand, ears); return hand, hands

# ---------------------------------------------------------------- texels
def raster(uv, tri, n):
    """which triangle covers each texel and where in it"""
    T = np.full((n, n), -1, np.int32); B = np.zeros((n, n, 3), np.float32); p = uv * n - .5
    for i, q in enumerate(p):
        x0, y0 = np.floor(q.min(0)).astype(int).clip(0); x1, y1 = (np.ceil(q.max(0)).astype(int) + 1).clip(max=n); w = x1 - x0; h = y1 - y0
        if w <= 0 or h <= 0: continue
        (ax, ay), (bx, by), (cx, cy) = q; d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-9: continue
        x = np.arange(x0, x1)[None] - cx; y = np.arange(y0, y1)[:, None] - cy; a = ((by - cy) * x + (cx - bx) * y) / d; b = ((cy - ay) * x + (ax - cx) * y) / d; c = 1 - a - b; m = (a >= -1e-3) & (b >= -1e-3) & (c >= -1e-3)
        t = T[y0:y1, x0:x1]; t[m] = i; k = B[y0:y1, x0:x1]; k[m] = np.stack(np.broadcast_arrays(a, b, c), -1)[m]
    return T, B
class Noise:
    def __init__(q, seed): q.g = np.random.default_rng(seed)
    def __call__(q, P, cell, oct=1):      # smooth random field about 0, deviation about 1
        out = 0; tot = 0
        for o in range(oct):
            g = zoom(q.g.normal(size=(40, 40, 40)).astype(np.float32), 3, order=3, mode="grid-wrap", grid_mode=True); a = .5 ** o; out = out + a * MC(g, ((P / cell * 2 ** o + q.g.uniform(0, 40, 3)) * 3).T.astype(np.float32) % 120, order=1, mode="grid-wrap", output=np.float32); tot += a * a
        return out / tot ** .5 * 1.45
def spread(P, W, area, dens, gap, seed):      # points scattered over the texels, not closer than gap (mm)
    r = np.random.default_rng(seed); w = W * area; n = int((w * dens).sum()); i = r.choice(len(P), n, p=w / w.sum()); Q = P[i] + r.normal(0, .08, (n, 3)); t = cKDTree(Q); pr = t.query_pairs(gap, output_type="ndarray"); keep = np.ones(n, bool); keep[pr[:, 1]] = False; return Q[keep]
def seg(p, L):      # distance of 2D points to a polyline, and how far along (0..1)
    L = np.asarray(L, float); d = np.full(len(p), 1e9); t = np.zeros(len(p)); ln = np.linalg.norm(np.diff(L, axis=0), axis=1); a0 = 0
    for a, b, l in zip(L, L[1:], ln): k = (((p - a) @ (b - a)) / l ** 2).clip(0, 1); q = np.linalg.norm(p - a - k[:, None] * (b - a), axis=1); m = q < d; d[m] = q[m]; t[m] = (a0 + k[m] * l) / ln.sum(); a0 += l
    return d, t
def curve(L, n=40):
    from scipy.interpolate import PchipInterpolator as PI
    L = np.asarray(L, float); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; return np.stack([PI(u, L[:, i])(np.linspace(0, u[-1], n)) for i in range(2)], 1)

SK = MH / "skins/textures"
def photo(mask):
    """MakeHuman's photographic skins split into bands: slow tone (log), detail (log), brightness detail for relief. mask: where that layout holds skin."""
    m = GF(mask.astype(np.float32), 1) > .4; blur = lambda x, s: np.stack([GF(np.where(m, x[..., i], 0), s) for i in range(3)], -1) / np.maximum(GF(m.astype(np.float32), s), 1e-3)[..., None]; lo, hi = 0, 0
    for n, a, b in (("middleage_lightskinned_male_diffuse2", .5, .70), ("young_lightskinned_male_diffuse3", .5, .32), ("old_lightskinned_male_diffuse", .0, .07)):
        x = np.log(np.maximum(lin(np.asarray(Image.open(SK / (n + ".png")).convert("RGB"))[::-1].astype(np.float32) / 255), .004)); l = blur(x, 22); lo = lo + a * l; hi = hi + b * (x - l)
    return lo, hi

def body_rays(V, N, F, extra):
    """per vertex: open sky (0..1) and how much flesh lies behind the skin (mm)"""
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    b = BVHTree.FromPolygons((V / 1000).tolist(), F.tolist()); bs = [b] + [BVHTree.FromPolygons(v.tolist(), f) for v, f in extra]; r = np.random.default_rng(3); n = len(V); ao = np.zeros(n); th = np.zeros(n); t = unit(np.cross(N, np.where(abs(N[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]))); u = np.cross(N, t); K, M = 20, 7
    for k in range(K):
        a = 2 * np.pi * ((k * .618 + r.random(n)) % 1); q = (k + r.random(n)) / K; c = np.sqrt(1 - q); s = np.sqrt(q); D = N * c[:, None] + s[:, None] * (t * np.cos(a)[:, None] + u * np.sin(a)[:, None]); O = V / 1000 + N * .0004
        ao += [min([1.] + [h[3] / .045 for h in (x.ray_cast(Vector(o), Vector(d), .045) for x in bs) if h[0]]) for o, d in zip(O.tolist(), D.tolist())]
    for k in range(M):
        a = 2 * np.pi * k / M; s = .55 * (k > 0); D = -N * (1 - s * s) ** .5 + s * (t * np.cos(a) + u * np.sin(a)); O = V / 1000 - N * .0003; th += 1 / np.maximum([(b.ray_cast(Vector(o), Vector(d), .05)[3] or .05) * 1000 for o, d in zip(O.tolist(), D.tolist())], 1.)
    return ao / K, M / th

TONE = dict(face=(.420, .217, .155), neck=(.412, .213, .151), back=(.406, .208, .146), palm=(.450, .228, .168), leg=(.406, .214, .152))      # fair and warm, a touch of pink: stays skin when a bright room or the tone curve takes the colour down; linear
def of(k, m): return tuple(np.array(TONE[k]) * m)      # a colour given relative to the skin around it: stays right whatever the tone is
class Paint:
    """the layers of one square: colour (log), height (mm), roughness"""
    def __init__(q, n): q.C = np.zeros((n, 3), np.float32); q.H = np.zeros(n, np.float32); q.R = np.full(n, .5, np.float32)
    def tint(q, k, col): k = np.clip(k, 0, 1)[:, None]; q.C = np.log(np.exp(q.C) * (1 - k) + np.asarray(col, np.float32) * k).astype(np.float32)
    def mul(q, k, m): q.C += (np.asarray(k)[:, None] * np.log(np.asarray(m))).astype(np.float32)
def grain(P, area, W, cell, seed, stretch=None):
    """fine net of skin lines: distance to the border between random cells (mm)"""
    Q = P if stretch is None else P + stretch[0] * (P @ stretch[0])[:, None] * (stretch[1] - 1); p = spread(Q, W, area, 1.25 / cell ** 2, .55 * cell, seed); d, i = cKDTree(p).query(Q, k=2, workers=2); return (d[:, 1] - d[:, 0]).astype(np.float32), i[:, 0], len(p)

def hand_paint(q, P, N, A, H, area, seed):
    r = np.random.default_rng(seed); ns = Noise(seed); x, y, z = H.palm(P); X, Y = x * H.wid, y * H.len; o = H.owner(P); up = np.tile(H.n, (len(P), 1)); nz1, nz2, nz3, nz6, nz15 = ns(P, .9), ns(P, 1.9, 2), ns(P, 3.2, 2), ns(P, 7., 2), ns(P, 17., 2); fin = {}
    for f in range(1, 6): s, l, d, i = H.finger(f, P); j = H.C[f]["j"]; j0 = j[1] if f == 1 else j[0]; w = (o == f) * smooth(j0 - 12, j0 + 12, s); up = up * (1 - w)[:, None] + H.C[f]["d"][i] * w[:, None]; a, b, lo, hi = H.sec[f](s); fin[f] = (s, l - (a + b) / 2, d - (lo + hi) / 2, (b - a) / 2, o == f)
    cd = (N * unit(up)).sum(1); pm = smooth(.42, -.52, cd + .13 * nz6 + .10 * nz15); dm = 1 - pm; h = q.H
    # tone: brown back, paler and pinker palm, both mottled
    q.C += np.log(np.array(TONE["back"]))[None] * dm[:, None].astype(np.float32) + np.log(np.array(TONE["palm"]))[None] * pm[:, None].astype(np.float32)
    q.mul(pm * .10 * nz3, (1.25, .80, .78)); q.mul(pm * .09 * nz6, (1.15, .85, .84)); q.mul(pm * .05 * nz2, (.85, .85, .9)); q.mul(dm * .055 * nz6, (.92, .84, .80)); q.mul(dm * .045 * nz3, (1.1, .85, .82)); q.mul(dm * .05 * nz15, (.90, .82, .78))
    # palm: rosy pads and edge, sallow hollow
    ro = .55 * gs(np.hypot(X + .14 * H.wid, Y - .40 * H.len), 24) + .60 * gs(np.hypot(X - 1.02 * H.wid, (Y - .45 * H.len) * .6), 15) + .50 * gs(y - .93, .12) * (x > -.1); q.tint(pm * ro * (.42 + .10 * nz6), of('palm', (1.12, .80, .82))); q.tint(pm * .30 * gs(np.hypot(X - .48 * H.wid, Y - .52 * H.len), 20), of('palm', (1.06, 1.14, 1.04)))
    sp = spread(P, dm * (.35 + (y < .9)), area, .006, 2., seed + 5); dd, i = cKDTree(sp).query(P, workers=2); sz = r.uniform(.35, 1.0, len(sp))[i]; q.tint(dm * smooth(1.25, .6, dd / sz) * .40 * r.uniform(.3, 1, len(sp))[i], of('back', (.66, .55, .47)))      # sun freckles
    groove = lambda d, w: np.exp(-(d / w) ** 2); crease = np.zeros(len(P), np.float32); W2 = np.stack([X, Y], 1) + .30 * np.stack([nz6, ns(P, 6.5)], 1) + .03 * np.stack([nz2, ns(P, 1.6)], 1); wr = r.normal
    # the great lines of the palm
    jt = lambda L, e=.006: curve(np.array(L) + r.normal(0, e, (len(L), 2))) * [H.wid, H.len]
    PL = [(jt([(-.30, .80), (-.10, .82), (.12, .75), (.30, .60), (.38, .42), (.36, .22), (.28, .05)]), .30, .80), (jt([(-.30, .815), (-.08, .84), (.18, .79), (.45, .70), (.72, .58), (.92, .46)]), .27, .74), (jt([(1.24, .74), (1.0, .765), (.75, .81), (.50, .90), (.30, 1.00), (.18, 1.08)]), .29, .80), (jt([(.42, .10), (.45, .35), (.50, .62), (.52, .86)]), .06, .55), (jt([(.62, .16), (.74, .38), (.86, .60)]), .05, .5), (jt([(.68, .86), (.76, 1.0), (.80, 1.06)]), .08, .5), (jt([(.36, .98), (.62, .955), (.84, 1.0)]), .08, .5)]
    for k in range(52):      # small wandering lines
        a = np.array([r.uniform(-.25, 1.1), r.uniform(.08, 1.0)]); t = r.choice([r.uniform(-.5, .5), r.uniform(1.1, 2.0)]); v = np.array([np.cos(t), np.sin(t)]) * r.uniform(.06, .22); PL.append((curve([a, a + v * .5 + wr(0, .012, 2), a + v], 12) * [H.wid, H.len], r.uniform(.012, .05), r.uniform(.28, .42)))
    pk = pm * ((o == 0) | (o == 1) & (fin[1][0] < H.C[1]["j"][1] + 6))
    sub = np.nonzero(pk > .02)[0]; Ws = W2[sub].astype(np.float32)
    for L, dp, w in PL:
        lo_, hi_ = L.min(0) - 7, L.max(0) + 7; m = sub[(Ws[:, 0] > lo_[0]) & (Ws[:, 0] < hi_[0]) & (Ws[:, 1] > lo_[1]) & (Ws[:, 1] < hi_[1])]; d, t = seg(W2[m], L); e = smooth(0, .22, t) * smooth(1, .70, t) * pk[m] * (.80 + .16 * nz6[m] + .10 * nz3[m]).clip(.2, 1.15); w = w * (1 + .22 * nz15[m]).clip(.6, 1.5); h[m] -= e * dp * (groove(d, w) + .7 * groove(d, w * 3.) * (dp > .2)); crease[m] = np.maximum(crease[m], e * min(.8, .10 + dp * 2.0) * (groove(d, w * 1.0) + .35 * groove(d, w * 2.8)))
    for y0, dp in ((.075, .22), (.035, .34), (-.025, .20)): d = Y - (y0 + .02 * np.sin(x * 5 + y0 * 40)) * H.len + .5 * nz3; e = pm * dp * (o == 0); h -= e * (groove(d, .5) + .5 * groove(d, 1.6)); crease = np.maximum(crease, e * 2 * groove(d, .6))
    # fingers
    red = np.zeros(len(P), np.float32); dry = np.zeros(len(P), np.float32); naily = np.zeros(len(P), np.float32); skinny = np.ones(len(P), np.float32); warm = np.zeros(len(P), np.float32)
    for f in range(1, 6):
        s, l, d, hw, own = fin[f]; m = np.nonzero(own)[0]; s, l, d, hw = s[m], l[m], d[m], hw[m]; j = H.C[f]["j"]; e = H.end[f]; n1, n2, n3 = nz1[m], nz2[m], nz3[m]; dw, pw = dm[m], pm[m]; u = l / hw; p, t_ = (j[1], j[2]) if f > 1 else (j[1], j[2]); side = smooth(1.35, .95, abs(u)); hh = np.zeros(len(m)); cc = np.zeros(len(m))
        lines = [(p - 1.6, .19, .62), (p + .9, .15, .50), (p + 2.6, .08, .40), (p - 3.4, .05, .35), (t_ - .3, .18, .55), (t_ + 1.5, .08, .40), (BASE[f], .20, .65), (BASE[f] + 1.9, .09, .45)] if f > 1 else [(t_ - .6, .20, .6), (t_ + 1.3, .11, .45), (t_ - 2.6, .07, .4), (p + 4, .14, .6), (p + 6.6, .08, .5)]
        for k in range(16): lines.append((r.uniform(BASE[f] + 4, e - 9), r.uniform(.02, .06), r.uniform(.22, .32)))
        for s0, dp, w in lines: g = s - s0 - wr(0, .8) * u - .55 * u * u * np.sign(s0 - p + .1) + .09 * n2 + .26 * n3; c_ = wr(0, .16); v = pw * dp * (1.25 * smooth(1.02, .42, abs(u - c_)) * (.72 + .30 * nz6[m] + .25 * n3).clip(.12, 1.2) if dp > .06 else smooth(.0, .8, n3 + .5)); hh -= v * (groove(g, w) + .5 * groove(g, w * 2.8) * (dp > .12)); cc = np.maximum(cc, v * 3.2 * groove(g, w * 1.2))
        # knuckles: bowed folds in the loose skin over the joints
        for c0, sp_, sg_, dp in (((p, 1.75, 4.6, .31), (t_, 1.35, 2.7, .17)) if f > 1 else ((t_, 1.7, 4.4, .26), (p, 2.2, 4., .06))):
            for k in range(-5, 6):
                s0 = k * sp_ + wr(0, .22); g = s - c0 - s0 * (1 + .30 * u * u) - np.sign(s0) * .8 * u * u + .18 * n2 + .34 * n3; v = dw * dp * np.exp(-(s0 / sg_) ** 2) * r.uniform(.7, 1.1) * smooth(1.25, .45, abs(u)) * (.8 + .25 * n3).clip(.2, 1.3); hh -= v * (groove(g, .42) + .4 * groove(g, 1.)); cc = np.maximum(cc, v * 2.4 * groove(g, .5))
            red[m] = np.maximum(red[m], dw * (.95 if c0 == p and f > 1 else .7) * np.exp(-((s - c0) / (sg_ * 1.15)) ** 2) * smooth(1.3, .3, abs(u))); dry[m] = np.maximum(dry[m], dw * np.exp(-((s - c0) / sg_) ** 2))
        for k in range(26):      # hairline wrinkles on the backs of the phalanges
            s0 = r.uniform(BASE[f] + 2, e - NAIL[f][0] - 2); g = s - s0 - wr(0, 1.2) * u + .3 * n2 + .5 * n3; hh -= dw * r.uniform(.015, .05) * groove(g, .26) * smooth(.2, .9, n3 + .4)
        tipr = smooth(e - 17, e - 5, s); warm[m] = np.maximum(warm[m], tipr * (.75 * pw + .45 * dw) * (.85 + .2 * n3)); warm[m] = np.maximum(warm[m], pw * .30 * (np.exp(-((s - (p + t_) / 2) / 5) ** 2) + np.exp(-((s - (BASE[f] + p) / 2) / 7) ** 2)))
        # nail
        nx, ny = nailco(H, f, s, l + (H.sec[f](s)[0] + H.sec[f](s)[1]) / 2); ln = NAIL[f][0]; wn = np.interp(e - NAIL[f][0] * .55, s[np.argsort(s)], hw[np.argsort(s)]) * NAIL[f][1]; ln = NAIL[f][0]; yc = .02 + .15 * nx ** 2 - .10 * (abs(nx) > .8) * (abs(nx) - .8); ex = (1 - abs(nx)) * wn; ey = (ny - yc) * ln; ed = np.minimum(ex, ey); rnd = np.hypot(np.minimum(ex - 2.2, 0), np.minimum(ey - 2.2, 0)); ed = np.where((ex < 2.2) & (ey < 2.2), 2.2 - rnd, ed) - .10 * n2; ef = (1.0 - .07 * nx ** 2 - ny) * ln; hi_n = H.sec[f](np.full(1, e - ln * .6)); hi_n = (hi_n[3] - hi_n[2])[0] / 2; on = smooth(hi_n - 4.6, hi_n - 3.2, d) * smooth(.08, .36, cd[m])
        pl = smooth(-.12, .16, ed) * smooth(-.15, .1, ef) * on; q_ = np.zeros((len(m), 3), np.float32) + np.log([.500, .285, .232]); lun = smooth(1.1, .75, np.hypot(nx / (.62 if f > 1 else .7), (ny - .02) / (.26 if f > 1 else .30))) * (.75 if f < 4 else .4 if f == 4 else .15); mix = lambda a, k, c: np.log(np.exp(a) * (1 - k[:, None]) + np.array(c) * k[:, None]); q_ = mix(q_, .45 * smooth(.35, .8, ny) * (1 - abs(nx) ** 3), (.540, .275, .225)); q_ = mix(q_, lun * .42, (.60, .42, .36)); fe = smooth(1.2, .75, ef + .25 * nx ** 2 + .08 * n2); q_ = mix(q_, .66 * fe * smooth(.25, .55, cd[m]), (.62, .52, .43)); q_ = mix(q_, .30 * np.exp(-((ef - 1.75) / .35) ** 2), (.54, .26, .21)); q_ += (.035 * np.sin(nx * 31 + 2 * np.sin(nx * 9)) + .03 * n2)[:, None]
        q.C[m] = q.C[m] * (1 - pl)[:, None] + (q_ + .35 * A["hi"][m]) * pl[:, None]; naily[m] = pl; near = on * smooth(2.4, .4, -ed) * (ed < .1) * (ef > -.3); skinny[m] = 1 - np.maximum(pl, .5 * near); hh *= 1 - pl
        rim = on * np.exp(-((ed + .02) / .30) ** 2) * (ef > -.1); hh -= .30 * rim; hh += .16 * on * np.exp(-((ed + 1.05) / .62) ** 2) * (ef > -.5) + .010 * pl * np.sin(nx * wn * 5.5 + n2); hh -= .16 * on * (abs(nx) < 1.05) * np.exp(-((ef + .12) / .28) ** 2); q.C[m] += (rim * smooth(3, 0, abs(ey - ex) * 0 + 1))[:, None] * np.log([.74, .58, .55]) * .8
        cu = on * np.exp(-((ed + .55) / .40) ** 2) * (ey < ex + .3); q.C[m] += cu[:, None] * np.log([1.12, 1.10, 1.08]); dry[m] = np.maximum(dry[m], cu); red[m] = np.maximum(red[m], .55 * near); h[m] += hh; crease[m] = np.maximum(crease[m], cc * (1 - pl))
    # hand knuckles, veins
    for f in range(2, 6): g = P - (H.J[f][0] - H.y * 5); g = g - H.n * (g @ H.n)[:, None]; red = np.maximum(red, dm * .72 * gs(np.linalg.norm(g, axis=1), 7.5) * (z > 0)); 
    for k in range(18): a = np.array([r.uniform(0, 1), r.uniform(.80, .99)]); g = seg(W2, np.array([a - [.05, wr(0, .008)], a + [.05, wr(0, .008)]]) * [H.wid, H.len])[0]; h -= dm * (o == 0) * r.uniform(.03, .08) * groove(g, .4)
    jv = lambda L: curve(np.array(L) + r.normal(0, .028, (len(L), 2)), 60) * [H.wid, H.len]; vn = np.zeros(len(P), np.float32); wob = np.stack([X, Y], 1) + 1.7 * np.stack([nz15, ns(P, 14.)], 1)
    for L, k in ((jv([(.16, .93), (.24, .74), (.34, .52), (.36, .25), (.28, -.02), (.25, -.2)]), 1.), (jv([(.50, .95), (.53, .80), (.45, .62), (.36, .45)]), .7), (jv([(.84, .92), (.76, .74), (.67, .52), (.64, .28), (.72, .02), (.78, -.2)]), .95), (jv([(.24, .74), (.38, .81), (.52, .78), (.66, .82), (.76, .74)]), .55), (jv([(.36, .36), (.50, .30), (.65, .38)]), .5), (jv([(-.12, .50), (.04, .34), (.20, .18), (.28, .0)]), .6)):
        m = np.nonzero((dm > .05) & (z > 0) & ((o == 0) | (y < .5)) & (wob > L.min(0) - 9).all(1) & (wob < L.max(0) + 9).all(1))[0]; d, t = seg(wob[m], L); e = k * dm[m] * smooth(0, .12, t) * smooth(1, .9, t) * (.8 + .25 * nz15[m]).clip(.2, 1.2); h[m] += .42 * e * np.exp(-(d / 1.7) ** 2); vn[m] = np.maximum(vn[m], e * np.exp(-(d / 2.7) ** 2))
    for L, k in ((jv([(.26, -.25), (.28, .0), (.22, .14)]), .5), (jv([(.60, -.25), (.62, .0), (.56, .12), (.66, .22)]), .6), (jv([(.78, -.25), (.74, .0), (.80, .12)]), .45)): m = np.nonzero((pm > .05) & (z < 0) & (y < .32))[0]; d, t = seg(wob[m], L); e = k * pm[m] * smooth(1, .8, t); vn[m] = np.maximum(vn[m], e * np.exp(-(d / 1.6) ** 2))
    q.mul(vn * (dm + .5 * pm), (.79, .915, .985))
    for x0 in (.40, .54): h += pm * .5 * gs((x - x0) * H.wid, 2.2) * smooth(.10, -.06, y) * (o == 0)      # wrist tendons
    q.tint(red * (.40 + .09 * nz3), of('back', (1.12, .74, .76))); q.tint(warm * .42 * skinny, of('palm', (1.10, .80, .84))); q.mul(np.clip(crease, 0, 1) * skinny, (.885, .755, .715)); 
    e, _, _ = grain(P, area, .05 + pm, 2.6, seed + 3, (H.x, 1.25)); h -= pm * skinny * .030 * np.exp(-((e + .10 * nz1) / .24) ** 2) * (.7 + .4 * nz6).clip(0, 1.5); q.mul(pm * skinny * .15 * np.exp(-((e + .10 * nz1) / .26) ** 2) * (.7 + .4 * nz6).clip(0, 1.5), (.82, .66, .60))
    # surface: diamond net on the back, finer on the palm, pores, a little grain
    e, _, _ = grain(P, area, np.ones(len(P)), 1.15, seed + 1, (H.y, 1.5)); h -= dm * skinny * .050 * np.exp(-(e / .16) ** 2) * (.8 + .3 * nz3).clip(.2, 1.5); q.mul(dm * skinny * .10 * np.exp(-(e / .2) ** 2), (.6, .5, .5)); e, _, _ = grain(P, area, np.ones(len(P)), .62, seed + 2, (H.x, 1.5)); h -= skinny * (.018 + .012 * pm) * np.exp(-(e / .12) ** 2); h += skinny * (.012 * nz1 + .02 * nz2 * pm + .045 * nz3); h += .10 * nz6 * skinny * pm
    h += skinny * np.clip(A["hi"] @ np.array([.3, .5, .2]) * 1.0, -.12, .12) * .7
    q.R[:] = .585 + .045 * nz3 + .04 * nz6 - .05 * dry * (nz2 > -.5) + .07 * np.clip(crease, 0, 1) - .055 * pm - .03 * warm; q.R = np.where(naily > .01, q.R * (1 - naily) + naily * (.24 + .03 * nz2), q.R).astype(np.float32)
    # dark fine hairs: wrist, outer edge, first joints
    hw_ = dm * (z > -4) * (.95 * smooth(.38, -.05, y) * smooth(-.35, -.02, y) + .30 * smooth(.45, .95, x) * smooth(.95, .6, y) * smooth(.1, .35, y)) * (o == 0)
    for f in range(2, 6): s, l, d, w, own = fin[f]; hw_ = hw_ + .55 * own * dm * gs(s - (BASE[f] + H.C[f]["j"][1]) / 2, 5) * smooth(.9, .5, abs(l / w))
    return dict(hair=hw_ * (naily < .01), dir=unit(H.x * .55 + H.y * .75), thin=np.maximum((1 - abs(cd)) ** 2 * .45 * (o > 0), .5 * naily * 0), nail=naily)

def beard_zone(P):
    """where a beard would grow: jaw, lip, chin, front of the neck. He is clean-shaven: here the photographs lose their stubble"""
    X, Y, Z = P.T; ax = abs(X); yq = np.clip((-88 - Y) / 64, 0, 1); ln = 1703 * (1 - yq) + 1664 * yq - 13 * np.sin(np.pi * yq); ch = smooth(ln + 14, ln - 14, Z) * smooth(-62, -96, Y); mo = smooth(1688, 1674, Z) * smooth(22, -2, ax - 21 - .62 * (1680 - Z).clip(0, 20)) * smooth(1630, 1662, Z) * smooth(-112, -136, Y); return np.maximum(np.maximum(ch, mo), smooth(1666, 1636, Z) * smooth(-62, -92, Y)) * smooth(1545, 1575, Z)
def head_paint(q, P, N, A, FM, ez, area, face, seed=7):
    """his painted face (stubble, brows, lips, moles, lines) over the photographic base; face: 1 on the head, 0 on shins and hidden bits"""
    import him as ME; ns = Noise(seed); nz1, nz2, nz3, nz6, nz15 = ns(P, .8), ns(P, 1.8, 2), ns(P, 3.6, 2), ns(P, 8., 2), ns(P, 22., 2); X, Y, Z = ME.F5.unwarp(P).astype(np.float32).T; ax = abs(X); e = ez * 1000; fr = Y < -60; h = q.H
    g = lambda c, s: sum(np.exp(-((X - c[0] * k) / s[0]) ** 2 - ((Y - c[1]) / s[1]) ** 2 - ((Z - ME.UPZ(c[2])) / s[2]) ** 2) for k in ((1, -1) if c[0] else (1,)))
    nk = smooth(1612, 1585, Z)[:, None]; q.C += np.where(Z[:, None] < 900, np.log(TONE["leg"]), np.log(TONE["face"]) * (1 - nk) + np.log(TONE["neck"]) * nk).astype(np.float32)
    q.mul((.055 - .030 * face) * nz6, (1.12, .90, .86)); q.mul((.07 - .035 * nk[:, 0]) * (1 - .4 * face) * nz3, (1.18, .86, .84)); q.mul((.05 - .030 * face) * nz15, (.90, .84, .80)); q.mul(face * .035 * nz2, (.8, .85, .95))
    nose = g((0, -178, 1690), (17, 26, 20)); chk = g((40, -140, 1692), (20, 28, 17)); q.mul(face * (.55 * g((0, -181, 1687), (15, 24, 13)) + .12 * chk + .26 * g((0, -160, 1622), (18, 16, 11)) + .3 * g((0, -158, e + 40), (30, 22, 14))) * (1.0 + .07 * nz6 + .08 * nz3).clip(.1, 2.2), (1.16, .87, .85))
    # tiny broken vessels beside the nose, sun spots and freckles on forehead, temples and cheeks
    c, _, _ = grain(P, area, face * (g((15, -165, 1688), (9, 14, 14)) + .25 * chk + .01), 3.2, 41); q.mul(face * (g((15, -165, 1688), (8, 14, 13)) + .12 * chk) * np.exp(-((c + .10 * nz1) / .16) ** 2) * smooth(.2, 1.1, nz3), (1.12, .66, .62))
    r = np.random.default_rng(5); sp = spread(P, face * fr * (.25 + smooth(e + 8, e + 40, Z) + chk + .8 * smooth(48, 62, ax)), area, .0065, 1.8, 43); d, i = cKDTree(sp).query(P, workers=2); sz = r.gamma(3., .22, len(sp)).clip(.25, 1.9)[i]; q.mul(face * smooth(1.2, .5, d / sz + .25 * nz1) * r.uniform(.12, .62, len(sp))[i], (.72, .55, .45))
    # the painted map; the photograph's fine detail stays on top of it
    C, Ac, Hc = FM; u, v = ME.map_uv(P / 1000); xy = np.stack([v * ME.MH - .5, (u * ME.MW - .5)]); ins = face * (v > .002) * (v < .998); s = lambda a, o=1: MC(a, xy, order=o, mode="nearest", output=np.float32); a = s(Ac) * ins; tot = np.stack([s(C[..., i]) for i in range(3)], 1)
    soft = np.clip(a * 1.0, 0, 1); q.C[:] = np.log(np.exp(q.C) * (1 - soft[:, None]) + np.maximum(tot, 1e-4) * soft[:, None])
    q.C += (A["hi"] * (.62 * a)[:, None] - A["hi"] * .75 * nk * (face > .5)[:, None]).astype(np.float32); rel = s(Hc, 1) * ins; h += rel * .85
    q.tint(A["redness"] * (.60 + .10 * nz3), of('face', (1.12, .72, .74))); q.tint(A["mouthin"] * .94, (.016, .0042, .0034)); ho_, he_ = ME.F5.nostril(P); q.tint(.50 * he_ * face, (.150, .062, .048)); q.tint(.88 * face * g((4.5, -157.5, 1672.5), (5.5, 7, 3.6)) * (1 - he_), (.385, .195, .145)); q.tint(.96 * ho_ * face, (.030, .0125, .0098)); q.tint(A["hairshade"] * (.965 + .035 * nz1) * (1 - .85 * ME.burn(P / 1000)), (.0270, .0185, .0130))
    # relief: folds the photograph shows, pores (coarse on nose and cheeks), the net of fine lines, soft unevenness
    L = A["hi"] @ np.array([.3, .5, .2], np.float32); shaved = beard_zone(P) * face; lip = A["lip"]; h += np.clip(L * .42, -.06, .06) * (1 - .5 * lip) * (1 - .55 * shaved) * (1 - .7 * nk[:, 0])
    dens = face * (.35 + 1.0 * nose + .8 * g((24, -152, 1690), (14, 18, 16)) + .35 * chk + .25 * smooth(e + 14, e + 40, Z)) + .10; p = spread(P, dens * (.45 + 1.1 * smooth(-1.1, 1.1, ns(P, 4.5, 2))), area, 1.25, .34, 44); d, i = cKDTree(p).query(P, workers=2); rad = r.uniform(.15, .30, len(p))[i]; big = (nose + .8 * g((24, -152, 1690), (14, 18, 16)) + .3 * chk).clip(0, 1); po = np.exp(-(d / (rad * (1 + .35 * big))) ** 2) * r.uniform(.4, 1, len(p))[i] * (1 - lip) * face; po = po * (.55 + .55 * smooth(-.6, .9, nz6)) * (.6 + .4 * smooth(-.8, .8, nz3)); h -= po * (.050 + .080 * big); q.mul(po * (.10 + .16 * big), (.62, .46, .40))
    n_, _, _ = grain(P, area, np.ones(len(P)), .78, 45, (np.array([0, 0, 1.]), 1.25)); eye = g((32, -150, e), (22, 22, 14)); h -= (.030 + .022 * eye - .008 * smooth(1600, 1580, Z)) * np.exp(-(n_ / .13) ** 2) * (1 - .7 * lip); nk_ = nk[:, 0] * (face > .5); h += (.009 * nz1 + .008 * nz2 + .011 * nz3 * (1 - .5 * lip)) * (1 - .70 * nk_)
    for z0, k, sl in ((1588, .035, .10), (1571, .035, .16), (1555, .02, .2)): d = Z - z0 - sl * ax * .4 + 2.2 * nz15 + .5 * nz3; v_ = face * k * smooth(52, 18, ax) * fr * (.6 + .5 * nz6).clip(0, 1.2); h -= v_ * (np.exp(-(d / 1.3) ** 2) + np.exp(-(d / 3.2) ** 2)); q.mul(v_ * 1.6 * np.exp(-(d / 2.) ** 2), (.88, .74, .70))      # rings of the neck
    q.tint(lip * .16, (.310, .142, .122)); lc = np.sin(X * 3.4 + 1.6 * np.sin(X * .9) + 1.1 * nz3) * np.sin(X * 1.7 + nz6); h += lip * .055 * lc
    # shine: forehead, nose and lips moist, cheeks and beard matt
    tz = face * (.9 * g((0, -160, e + 38), (30, 24, 20)) + 1.0 * nose + .5 * g((0, -160, 1622), (14, 14, 9)) + .16 * g((42, -134, 1705), (15, 22, 8))); tz = tz + .45 * face * g((0, -166, 1672), (15, 10, 6)); q.R[:] = .745 - .290 * tz.clip(0, 1.1) + .045 * nz3 + .050 * nz6 + .055 * nz1 + .24 * po + .04 * face + .02 * shaved - .02 * eye - .03 * A["redness"]; q.R = (q.R * (1 - lip) + lip * (.50 + .06 * nz2)).astype(np.float32); q.R = np.where(A["mouthin"] > .3, .8, q.R).astype(np.float32)
    leg = Z < 900; hw = leg * .5; lipz = face * smooth(1687, 1679, Z) * smooth(-90, -120, Y); q.keep = 1 - .8 * lipz; return dict(hair=hw, dir=np.tile(np.array([0, 0, -1.]), (len(P), 1)), thin=np.zeros(len(P)), nail=np.zeros(len(P)))

LIDS = {}
def ME_brow(P, ez): import him as ME; return ME.brow_field(P / 1000, ez)[0]
def lid_skin(P):   # 1 on the part of the upper lid that is folded away while the eye is open
    q = LIDS["up"]; q = q[np.argsort(q[:, 0])]; ax = abs(P[:, 0]); d = np.sqrt((ax - LIDS["eye"][0]) ** 2 + (P[:, 1] - LIDS["eye"][1]) ** 2 + (P[:, 2] - LIDS["eye"][2]) ** 2) - LIDS["R"]; z = P[:, 2] - np.interp(ax, q[:, 0], q[:, 2])
    return (smooth(4.0, 2.6, d) * smooth(-1.5, -.5, d) * smooth(.7, 1.5, z) * smooth(14, 10, z) * (P[:, 1] < -118) * smooth(q[0, 0] - 4, q[0, 0] - 1, ax) * smooth(q[-1, 0] + 5, q[-1, 0] + 2, ax)).astype(np.float32)
def lid_lines(P):   # the lash line on the rim of the upper lid, the fold above it, a faint lower rim: 0..1 for points of the finished skin (mm)
    ax = abs(P[:, 0]); d = np.sqrt((ax - LIDS["eye"][0]) ** 2 + (P[:, 1] - LIDS["eye"][1]) ** 2 + (P[:, 2] - LIDS["eye"][2]) ** 2) - LIDS["R"]; out = []
    for k in ("up", "low"): q = LIDS[k]; q = q[np.argsort(q[:, 0])]; u = (ax - q[0, 0]) / (q[-1, 0] - q[0, 0]); out += [P[:, 2] - np.interp(ax, q[:, 0], q[:, 2]), u]
    z, u, zl, ul = out; fr = P[:, 1] < -114; w = 1.05 * (.45 + .55 * smooth(0, .45, u)) * (1 - .50 * smooth(.50, .85, u)) * smooth(1.00, .86, u)
    lash = smooth(-1.2, -.45, z) * smooth(w + .30, w - .25, z) * smooth(-.03, .10, u) * smooth(1.01, .93, u) * smooth(3.4, 2.4, d) * smooth(-.9, -.2, d) * fr
    fold = np.exp(-((z - 2.2 - 1.2 * np.sin(np.pi * np.clip(u, 0, 1)) ** .7) / .60) ** 2) * smooth(0, .18, u) * smooth(1.08, .84, u) * smooth(12., 8., d) * fr
    low = np.exp(-((zl + .95) / .50) ** 2) * smooth(.25, .6, ul) * smooth(1.06, .96, ul) * smooth(3., 2., d) * fr
    LIDS['wet'] = (smooth(-.75, -.25, zl) * smooth(1.6, .9, zl) * smooth(-.02, .08, ul) * smooth(1.04, .96, ul) * smooth(2.4, 1.6, d) * fr).astype(np.float32)      # the rim itself: pink and moist
    return lash.astype(np.float32), fold.astype(np.float32), low.astype(np.float32)
def facemap(P3, ez, lids, eye, R):
    """what is drawn on his face by hand: blush, sockets, moles, lines, lips, the ground under the brows, lid rims, roots along the hairline. P3: coarse map of skin points (m).
    Colours are final linear values, given relative to TONE where they are skin; no beard anywhere."""
    import him as ME; big, cloud, scatter, strokes, polyd, LIPZ, MW, MH, HL, unit_ = ME.big, ME.cloud, ME.scatter, ME.strokes, ME.polyd, ME.LIPZ, ME.MW, ME.MH, ME.hairline, ME.unit
    LIDS.update(up=np.array(lids[0]) * 1000, low=np.array(lids[1]) * 1000, eye=np.array(eye) * 1000, R=R * 1000)
    r = np.random.default_rng(21); P3 = P3 * 1000; e = ez * 1000; Pb = big(P3); X, Y, Z = np.moveaxis(big(ME.F5.unwarp(P3)), -1, 0); A = np.zeros((MH, MW)); C = np.zeros((MH, MW, 3)); H = np.zeros((MH, MW)); ax = abs(X); c1, c2, c3 = cloud(1, 60), cloud(2, 22), cloud(3, 7); sk = lambda *m: of("face", m)
    def over(k, col):
        nonlocal A, C
        k = np.clip(k, 0, 1); C = C * (1 - k)[..., None] + np.array(col) * k[..., None]; A = k + A * (1 - k)
    g = lambda c, s: sum(np.exp(-((X - c[0] * q) / s[0]) ** 2 - ((Y - c[1]) / s[1]) ** 2 - ((Z - ME.UPZ(c[2])) / s[2]) ** 2) for q in ((1, -1) if c[0] else (1,)))
    def line(L, w, up=True):
        L = np.array(L, float); L = np.c_[L[:, :2], ME.UPZ(L[:, 2])] if up else L; lo, hi = L.min(0) - 8, L.max(0) + 8; m = (ax > lo[0]) & (ax < hi[0]) & (Z > lo[2]) & (Z < hi[2]) & (Y < hi[1] + 12); d = np.full(X.shape, 99.); t = np.zeros(X.shape); q, k = polyd(np.c_[ax[m], Y[m], Z[m]], L); d[m] = q; t[m] = k; return np.exp(-(d / w) ** 2) * smooth(0, .2, t) * smooth(1, .65, t), d, t
    # ruddy nose, cheeks and chin; quieter temples; a little violet round the eyes
    over(.16 * smooth(48, 66, ax) * smooth(e - 22, e + 4, Z) * smooth(e + 62, e + 30, Z) * (Y < -60), sk(.86, .80, .80))
    over((.50 * g((0, -178, 1688), (17, 26, 16)) + .24 * g((0, -168, 1706), (8, 14, 14)) + .30 * g((39, -140, 1690), (27, 32, 23)) * (.35 + 1.1 * c2) + .30 * g((0, -162, 1622), (18, 16, 13)) + .45 * smooth(66, 74, ax) * smooth(1660, 1690, Z) + .14 * g((0, -160, e + 28), (22, 20, 10))) * (.66 + .42 * c2) * (1 - .6 * g((0, -162, 1622), (17, 16, 12))), sk(1.04, .80, .745))
    over(.16 * g((18.4, -153, 1683), (2.4, 8, 7)), sk(.78, .60, .57))
    over(.26 * (.52 * g((13, -150, e + 3), (7, 14, 9)) + .30 * g((29, -148, e + 7.5), (18, 14, 5.5)) + .26 * g((33, -148, e - 11), (15, 14, 6)) + .36 * g((17, -152, e - 10), (7, 12, 7))), sk(.90, .78, .74))
    over(.14 * smooth(.50, .90, c3), sk(1.0, .80, .76)); over(.12 * smooth(.5, .15, c3), sk(1.06, 1.13, 1.13)); over(.16 * smooth(.48, .85, c1), sk(.95, .85, .80)); over(.03 * g((49, -118, 1676), (18, 28, 20)), sk(.90, .85, .82))
    n = 300; q = scatter(r, np.where(P3[..., 1] < -60, 1. + 1.2 * np.exp(-((abs(P3[..., 0]) - 34) / 22) ** 2 - ((P3[..., 2] - 1694) / 20) ** 2), .15), P3, n); fr = strokes(q, np.tile([[.1, 0, .1]], (n, 1)), r.uniform(.3, .9, n), r.uniform(.5, 1.0, n), r.uniform(90, 200, n)); over(fr * .42, sk(.62, .45, .36))
    for x, y, z, s in ((22.5, -152, 1681, 1.0), (45, -133, 1706, .55), (-52, -126, 1690, .6), (-34, -146, 1672, .6), (-20, -152, 1760, .75), (39, -140, 1768, .9)): d = np.sqrt((X - x) ** 2 + (Z - ME.UPZ(z)) ** 2) * np.where(Y < y + 25, 1, 9); over(.42 * smooth(s * 1.6, s * .4, d), sk(.52, .35, .28)); H += .10 * smooth(s * 1.5, 0, d)
    # lines: smile folds, fine fanned lines beside the eyes, forehead, between the brows
    f, d, t = line(ME.FOLD, 2.2, False); over(f * .30, sk(.78, .61, .56)); H -= .62 * f; H += .34 * np.exp(-((d - 5) / 3.) ** 2) * (d < 12) * smooth(0, .2, t) * smooth(1, .7, t)
    for (a, b, c), k, w in (([(51, -138, 1723), (57, -131, 1728.5), (61.5, -125, 1733.5)], .7, .42), ([(51.5, -137.5, 1720.8), (59, -129, 1724), (65.5, -119, 1726.5)], 1., .48), ([(52, -137, 1718.6), (59, -129, 1718.6), (66, -118, 1718.8)], .8, .42), ([(51, -137, 1716.6), (58, -130, 1713.4), (64.5, -121, 1709.6)], 1., .48), ([(49, -138.5, 1714.2), (54.5, -132.5, 1709.2), (60, -126, 1703)], .6, .42)): f, _, _ = line([a, b, c], w); over(f * k * .26, sk(.70, .53, .50)); H -= .20 * k * f
    f, _, _ = line([(14, -152, 1717), (20, -150, 1709.5), (28, -147, 1705.5), (37, -143, 1706)], 1.4); over(f * .30, sk(.74, .57, .55)); H -= .40 * f
    for z, k, w in ((e + 33, .7, .8), (e + 43, 1., .95), (e + 54, .8, .9)):
        zz = z + 1.8 * np.sin(X * .075 + z) + 1.2 * np.sin(X * .17 + 2 * z) - (X / 30) ** 2; f = np.exp(-((Z - zz) / w / 1.5) ** 2) * smooth(44, 26, ax) * (Y < -100) * (.35 + .65 * c1) * k; over(f * .12, sk(.86, .74, .70)); H -= .10 * f
    f, _, _ = line([(6.5, -160, e + 6), (7.5, -161, e + 13), (7, -163, e + 20)], .8); over(f * .08, sk(.72, .56, .52)); H -= .09 * f
    # lips: thin, muted rose, with fine creases and a closed line that lifts at the corners
    zl = LIPZ(X); up = 6.6 * (1 - (ax / 30) ** 2).clip(0) ** .75 - 1.3 * np.exp(-(X / 2.8) ** 2) + .8 * np.exp(-((ax - 5.5) / 3.5) ** 2); lo = 8.5 * (1 - (ax / 28) ** 2).clip(0) ** .7; fr = Y < -136; dl = Z - zl
    LP = np.where(dl > 0, smooth(up + 1.3, up - 1.5, dl) * (up > .4), smooth(lo + 1.7, lo - 1.9, -dl) * (lo > .4)) * fr * (.80 + .20 * c3); cr = .5 + .5 * np.sin(X * 4.2 + 2.2 * np.sin(X * 1.1) + 3 * c2)
    over(LP * .92, (.282, .078, .068)); over(LP * smooth(.35, 1., cr) * .20, (.175, .040, .036)); over(LP * .26 * np.exp(-((dl + 4.2) / 2.4) ** 2) * smooth(15, 5, ax), (.40, .165, .145)); H -= .07 * LP * cr; f = np.exp(-(dl / .55) ** 2) * smooth(30, 26.5, ax) * fr; over(f * .60, (.120, .036, .030)); over(.05 * np.exp(-((ax - 28.8) / 2.2) ** 2 - ((Z - LIPZ(28.8) - .1) / 1.8) ** 2) * fr, sk(.56, .40, .38)); over(.42 * g((0, -161, 1641.0), (13, 11, 3.4)), sk(.80, .66, .63))
    # brows: only a light ground and soft short strokes, the hairs themselves are geometry (brow_hairs)
    bf, bv, bu = ME.brow_field(Pb.reshape(-1, 3) / 1000, ez); bf = bf.reshape(X.shape); over(smooth(.10, 1.1, GF(bf, 4.0)) * smooth(.02, .30, bu.reshape(X.shape)) * smooth(1.02, .70, bu.reshape(X.shape)) * (.20 + .06 * c3), (.150, .098, .073)); n = 1500; q = scatter(r, (lambda b_: b_[0] ** 1.6 * smooth(.92, .74, b_[2]) * smooth(.10, .30, b_[0]))(ME.brow_field(P3.reshape(-1, 3) / 1000, ez)).reshape(P3.shape[:2]), P3, n); dv = unit_(ME.brow_dir(ez)(q / 1000, 0) + r.normal(0, .17, (n, 3))); br = strokes(q, dv, r.uniform(3., 6.5, n), r.uniform(.09, .15, n), r.uniform(90, 210, n)); over(br * .30, (.105, .068, .050))
    # lid rims and lash line
    dq = np.sqrt((ax - eye[0] * 1000) ** 2 + (Y - eye[1] * 1000) ** 2 + (Z - eye[2] * 1000) ** 2) - R * 1000; rim = np.zeros(X.shape); m = (ax < 54) & (ax > 8) & (abs(Z - e) < 14) & (Y < -125)
    for q_, w_, k_ in zip(lids, (.80, .6), (.78, .08)): q_ = q_ * 1000; zz = np.interp(ax[m], q_[:, 0], q_[:, 2]); u_ = (ax[m] - q_[0, 0]) / (q_[-1, 0] - q_[0, 0]); f = np.zeros(X.shape); rim[m] = np.maximum(rim[m], np.exp(-((Z[m] - zz) / 1.5) ** 2)); f[m] = np.exp(-((Z[m] - zz - (.25 if k_ > .6 else -.2)) / (w_ * (.6 + .5 * np.clip(u_, 0, 1)))) ** 2) * smooth(-.02, .12, u_) * smooth(1.04, .98, u_); over(f * k_, (.050, .028, .020))
    over(.30 * rim * smooth(2.4, 1.0, dq) * (Y < -125), sk(.86, .66, .68))
    # roots down the sideburns and along the hairline: baby hairs first, denser and longer behind them
    n = 3400; q = scatter(r, ME.burn(P3.reshape(-1, 3) / 1000).reshape(P3.shape[:2]) * smooth(e - 60, e - 40, P3[..., 2]) * (P3[..., 1] < -60), P3, n); rt = strokes(q, unit_(np.c_[0 * q[:, 0], .22 + r.normal(0, .16, n), -1 + 0 * q[:, 0]]), r.uniform(2.5, 6.0, n), r.uniform(.16, .30, n), r.uniform(130, 250, n)); over(rt * .45 * smooth(e - 34, e - 12, Z), (.034, .025, .020))
    hl, ha, _ = HL(P3.reshape(-1, 3) / 1000); hl = hl.reshape(P3.shape[:2])
    for n, m_, s_, l_, w_, k_ in ((2600, -2.6, 2.0, (3.5, 8), (.07, .13), .36), (4200, .4, 1.5, (3.5, 7), (.09, .17), .55), (16000, 3.6, 1.7, (3, 6), (.16, .30), .92)):
        q = scatter(r, np.exp(-((hl - m_) / s_) ** 2) * (P3[..., 1] < -40), P3, n); w0 = unit_(q / 1000 - np.array([.012, -.004, 1.83])); t_ = np.c_[.55 * np.tanh((q[:, 0] - 16) / 30), -.35 + 0 * w0[:, 1], -.75 + 0 * w0[:, 2]]; lw = smooth(e + 52, e + 28, q[:, 2])[:, None]; t_ = unit_(t_ * (1 - lw) + np.array([0, .22, -.95]) * lw + r.normal(0, .32, (n, 3))); rt = strokes(q, t_, r.uniform(*l_, n), r.uniform(*w_, n), r.uniform(110, 240, n)); over(rt * k_, (.0140, .0118, .0104) if k_ > .6 else (.034, .027, .0235))
    return C / np.maximum(A, 1e-4)[..., None], A, H
def brow_hairs(P3, ez, n=740, seed=12):
    """single tapered hairs lying along each brow, thinner towards the tail and the lower edge: vertices (m), faces, colour per vertex"""
    import him as ME; r = np.random.default_rng(seed); P = P3 * 1000; dz, dx = np.gradient(P, axis=0), np.gradient(P, axis=1); f, v, u = (a.reshape(P.shape[:2]) for a in ME.brow_field(P3.reshape(-1, 3), ez)); W = f ** 1.35 * smooth(1.10, .45, v) * smooth(-1.20, -.55, v) * (1.15 - .50 * smooth(.50, 1., u)) * smooth(1.02, .62, u) ** 1.4 * smooth(.10, .30, f) * (.05 + .95 * smooth(.03, .46, u)) * (.55 + .45 * smooth(-.35, .30, v))
    q = ME.scatter(r, W, P, n * 2); f0, _, u0 = ME.brow_field(q / 1000, ez); q = q[(f0 > .42) | (u0 > .22) | (u0 < .16) & (f0 > .10)]; t = cKDTree(P.reshape(-1, 3)); nn = unit(np.cross(dx, dz)).reshape(-1, 3); nn = nn * np.sign((nn * (P.reshape(-1, 3) - [0, -70, 1712])).sum(1, keepdims=True)); N = unit(GF(nn.reshape(*P.shape), (1.5, 1.5, 0)).reshape(-1, 3))[t.query(q)[1]]; m = len(q); d = unit(ME.brow_dir(ez)(q / 1000, 0) + r.normal(0, .17, (m, 3)) * (1 - .55 * smooth(.4, .9, ME.brow_field(q / 1000, ez)[2]))[:, None]); d = unit(d - N * (d * N).sum(1, keepdims=True)); u_ = ME.brow_field(q / 1000, ez)[2]; L = r.uniform(3.6, 7.6, m) * (1 - .45 * smooth(.5, 1., u_)) * (.70 + .30 * smooth(0, .20, u_)); wd = r.uniform(.050, .090, m); s = np.array([0, .3, .65, 1.]); Q = [q - N * .15]
    for a, b in zip(s, s[1:]):      # follow the skin, a hair's breadth above it
        p = Q[-1] + d * ((b - a) * L)[:, None]; d2 = ME.brow_dir(ez)(p / 1000, 0); i = t.query(p)[1]; nk = unit(nn[i]); p = p - nk * ((p - P.reshape(-1, 3)[i]) * nk).sum(1, keepdims=True) + nk * (.14 + .10 * np.sin(np.pi * min(b, .8)) + .10 * r.random(m))[:, None]; d = unit(.84 * d + .16 * unit(d2)); d = unit(d - nk * (d * nk).sum(1, keepdims=True)); Q.append(p)
    Q = np.stack(Q, 1); T_ = unit(np.gradient(Q, axis=1)); S = unit(np.cross(T_, N[:, None])); w = (wd[:, None] * np.array([.8, 1., .75, .18]))[..., None] / 2; V = np.stack([Q - S * w, Q + S * w], 2).reshape(-1, 3) / 1000; k = np.arange(m * 8).reshape(m, 4, 2); F = np.stack([k[:, :-1, 0], k[:, :-1, 1], k[:, 1:, 1], k[:, 1:, 0]], -1).reshape(-1, 4)
    c = np.array([.0740, .0480, .0350]) * np.exp(r.normal(0, .30, (m, 1))) * (1 + np.array([.35, .25, .18]) * r.random((m, 1)) ** 3); return V, F.tolist(), np.repeat(c, 8, 0), np.repeat(unit(N * .9 + 0), 8, 0)

def strands(img, idx, n, P, N, J, out, count, seed, ln=(3.5, 8.5), ss=2):
    """hairs drawn straight into the square: directions carried over by the triangle's own mapping"""
    r = np.random.default_rng(seed); w = out["hair"].clip(0) ** 1.; w = w / w.sum(); k = r.choice(len(P), count, p=w); im = Image.new("L", (n * ss, n * ss), 0); dr = ImageDraw.Draw(im)
    d = out["dir"] if out["dir"].ndim == 2 else np.tile(out["dir"], (len(P), 1)); d = d[k] + r.normal(0, .28, (count, 3)); d -= N[k] * (d * N[k]).sum(1)[:, None]; d = unit(d); Jk = J[k]; G = np.einsum("nij,nik->njk", Jk, Jk); px = np.einsum("nij,nj->ni", np.linalg.inv(G + 1e-9 * np.eye(2)), np.einsum("nij,ni->nj", Jk, d)); L = r.uniform(*ln, count); x0 = np.stack([idx[1][k], idx[0][k]], 1) + r.random((count, 2)); bend = r.normal(0, .22, count); pp = np.stack([-px[:, 1], px[:, 0]], 1)
    for a, v, b, l, c, t in zip(x0, px, pp, L, bend, r.uniform(110, 255, count)):
        q = [tuple(((a + v * l * s + b * l * c * s * s) * ss).tolist()) for s in (0, .33, .66, 1)]
        for i in range(3): dr.line(q[i:i + 2], fill=int(t * (1, .85, .55)[i]), width=1)
    return np.asarray(im.resize((n, n), Image.BOX), np.float32)[idx] / 255

def maps(body, hand, hands, uv0, ez, FM, out, extra=(), n=2048, only=None):
    """both squares: <out>/skin_col.png .. skin_hands_orm.png"""
    me = body.data; me.update(); nv = len(me.vertices); V = coords(me).astype(np.float32) * 1000; N = np.empty(nv * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); F = np.array([p.vertices[:] for p in me.polygons]); nf = len(F)
    def uvs(k): a = np.empty(nf * 8, np.float32); me.uv_layers[k].data.foreach_get("uv", a); return a.reshape(nf, 4, 2)
    U, U0 = uvs("bake"), uvs(uv0); t0 = __import__("time").time(); say = lambda *a: print("## skin", round(__import__("time").time() - t0), *a, flush=True)
    rc = out / "rays.npz"; old = np.load(rc) if rc.exists() else None      # rays are slow: kept as long as the shape stays
    if old is not None and old["V"].shape == V.shape and abs(old["V"] - V).max() < .02: ao, th = old["ao"], old["th"]
    else: ao, th = body_rays(V, N, F, extra); np.savez(rc, V=V, ao=ao, th=th)
    say("rays", ao.min().round(2), np.quantile(th, [.05, .5, .95]).round(1)); at = {k: np.array([d.value for d in me.attributes[k].data], np.float32) for k in ("redness", "mouthin", "hairshade", "liptint", "nostril", "lidskin")}
    q0 = np.r_[U0[:, [0, 1, 2]], U0[:, [0, 2, 3]]]; m0 = raster(q0, None, 1024)[0] >= 0; lo, hi = photo(m0.repeat(2, 0).repeat(2, 1)); say("photo", hi.std((0, 1)).round(3)); del m0, q0
    for name, sel in (("skin", ~hand), ("skin_hands", hand)):
        if only and name != only: continue
        f = np.nonzero(sel)[0]; tv = np.r_[F[f][:, [0, 1, 2]], F[f][:, [0, 2, 3]]]; tu = np.r_[U[f][:, [0, 1, 2]], U[f][:, [0, 2, 3]]]; t0_ = np.r_[U0[f][:, [0, 1, 2]], U0[f][:, [0, 2, 3]]]; T, B = raster(tu, None, n); idx = np.nonzero(T >= 0); t = T[idx]; b = B[idx]; say(name, "texels", len(t)); del B
        ip = lambda a: np.einsum("nk,nk...->n...", b, a[tv[t]]).astype(np.float32); P = ip(V); Nn = unit(ip(N)); E = np.stack([V[tv[:, 1]] - V[tv[:, 0]], V[tv[:, 2]] - V[tv[:, 0]]], 2); D = np.stack([tu[:, 1] - tu[:, 0], tu[:, 2] - tu[:, 0]], 2) * n; J = np.einsum("nij,njk->nik", E, np.linalg.inv(D + 1e-12 * np.eye(2))).astype(np.float32)      # mm per texel, u and v
        area = np.linalg.norm(np.cross(J[..., 0], J[..., 1]), axis=1).astype(np.float32)[t]; uv = np.einsum("nk,nkj->nj", b, t0_[t]); xy = np.stack([uv[:, 1] * 2048 - .5, uv[:, 0] * 2048 - .5]); S = lambda a, o: np.stack([MC(a[..., i], xy, order=o, mode="nearest", output=np.float32) for i in range(3)], 1)
        A = {k: ip(v) for k, v in at.items()}; A["lip"] = smooth(.15, .75, A["liptint"]); L = S(lo, 1); A["hi"] = S(hi, 3); q = Paint(len(t)); O = [np.zeros(len(t), np.float32) for _ in range(3)]; Hh = np.zeros(len(t), np.float32)
        if name == "skin":
            ref = (P[:, 2] > 1600) & (P[:, 1] < -80); L0 = L - np.median(L[ref], 0); face = (P[:, 2] > 1450).astype(np.float32); bz = (beard_zone(P) * face)[:, None]; L0 = np.clip(L0, -.22, .22); L0 = L0 * (1 - .88 * smooth(1716, 1690, P[:, 2]) * smooth(-40, -75, P[:, 1]))[:, None];      # no edge where the shaved skin begins
            hi_ = A["hi"]; bw = np.maximum(bz, (smooth(1712, 1676, P[:, 2]) * smooth(-30, -80, P[:, 1]) * face)[:, None]); hm = hi_.mean(1, keepdims=True); hm = hm - np.median(hm[bw[:, 0] > .9]); hi_ = hi_ * (1 - bw) + .034 * np.tanh((hm + .4 * (hi_ - hi_.mean(1, keepdims=True))) / .055) * bw;      # quiet and even over the whole lower face
            side_ = (smooth(44, 62, abs(P[:, 0])) * (P[:, 2] > 1600) * (1 - bz[:, 0]))[:, None]; hi_ = hi_ * (1 - .80 * side_); L0 = L0 * (1 - .55 * side_); A["hi"] = hi_; q.C += L0 * .55 * face[:, None] + 1.25 * hi_ * (1 - .5 * A["lip"])[:, None]; o = head_paint(q, P, Nn, A, FM, ez, area, face); hair = strands(None, idx, n, P, Nn, J[t], o, 900, 9); O[0][:] = o["thin"]; O[1][:] = o["nail"]
        else:
            q.C += 1.25 * np.clip(A["hi"], -.16, .16) + .26 * (lambda q_: (.6 * q_.mean(1, keepdims=True) + .4 * q_) * .16 / .16)(np.tanh((L - np.median(L, 0)) / .22) * .22); hair = 0
            for k, H in hands.items():
                m = np.nonzero(P[:, 0] * H.sg > 0)[0]; q2 = Paint(len(m)); q2.C[:] = q.C[m]; o = hand_paint(q2, P[m], Nn[m], {k_: v_[m] for k_, v_ in A.items()}, H, area[m], 100 + H.sg); q.C[m], q.H[m], q.R[m] = q2.C, q2.H, q2.R; O[0][m] = o["thin"]; O[1][m] = o["nail"]; O[2][m] = o["hair"]
                ha = strands(None, (idx[0][m], idx[1][m]), n, P[m], Nn[m], J[t[m]], o, 130, 60 + H.sg); Hh[m] = ha
            hair = Hh
        say(name, "painted"); q.tint(hair * (.80 if name == 'skin' else .42), (.10, .060, .040)); q.H += .03 * hair
        # to pictures: spread past the borders first so nothing bleeds
        ii = EDT(T < 0, return_distances=True, return_indices=True); far = ii[0] > 20; iy, ix = ii[1]; del ii
        def full(a): z = np.zeros((n, n), np.float32); z[idx] = a; return z[iy, ix]
        hh = full(q.H); hs = GF(hh, 3.); cav = np.clip((hs - hh)[idx], 0, .4); gu = ((np.roll(hh, -1, 1) - np.roll(hh, 1, 1)) / 2)[idx]; gv = ((np.roll(hh, -1, 0) - np.roll(hh, 1, 0)) / 2)[idx]; Jt = J[t]; G = np.einsum("nij,nik->njk", Jt, Jt); g2 = np.einsum("nij,nj->ni", np.linalg.inv(G + 1e-9 * np.eye(2)), np.stack([gu, gv], 1)); g3 = np.einsum("nij,nj->ni", Jt, g2); nx = -(g3 * unit(Jt[..., 0])).sum(1); ny = -(g3 * unit(Jt[..., 1])).sum(1); k = 1 / np.sqrt(1 + nx ** 2 + ny ** 2); del Jt, G, g2, g3
        a = ip(ao.astype(np.float32))
        if name == "skin" and LIDS:      # what a blink brings out has the colour of the cheek, a little pinker, and is not shaded as if it were still folded
            lash_, fold_, low_ = lid_lines(P)
            lk = np.maximum(lid_skin(P), smooth(.05, .8, A["lidskin"])) * (1 - smooth(.25, .6, ME_brow(P, ez))); near_ = (abs(abs(P[:, 0]) - 34) < 6) & (abs(P[:, 2] - 1700) < 5) & (P[:, 1] < -120); say("lid", int((lk > .5).sum()), np.exp(np.median(q.C[lk > .5], 0)).round(3), "cheek", np.exp(np.median(q.C[near_], 0)).round(3)); a0 = a; a = np.maximum(a, .80 * lk); q.C += (np.median(q.C[near_], 0) + np.log(np.array([.98, .95, .935], np.float32)) + .5 * (q.C - np.median(q.C[lk > .5], 0)).clip(-.12, .12) - q.C) * (.66 * lk)[:, None]; a_ = np.maximum(a0, .30 * lk); q.tint(.46 * fold_, (.165, .072, .056)); q.tint(.42 * low_, (.090, .042, .034)); q.tint(.62 * LIDS['wet'], (.40, .185, .155)); q.R = (q.R * (1 - .75 * LIDS['wet']) + .20 * .75 * LIDS['wet']).astype(np.float32); q.tint(.94 * lash_, (.0150, .0095, .0075)); a_ = np.maximum(a_, lash_); q.R = np.maximum(q.R, .62 * lash_).astype(np.float32)      # shade in the open fold; skin.js takes it away as the lid closes
        else: a_ = a
        if name == "skin":      # shade made by the shape of the face: sockets, below the cheekbone, under nose, lip and jaw; and what comes forward
            import him as ME; nzu = Noise(77)(P, 6., 2); s6 = (ME.F5.shade(P) * face).astype(np.float32); l6 = (ME.F5.light(P) * face).astype(np.float32); g7 = lambda c, r: np.exp(-((abs(P[:, 0]) - c[0]) / r[0]) ** 2 - ((P[:, 1] - c[1]) / r[1]) ** 2 - ((P[:, 2] - c[2]) / r[2]) ** 2); q.C += (face * (.95 * g7((42, -138, 1692), (17, 26, 13)) + .15 * g7((0, -180, 1686), (12, 16, 9)) + 1.1 * g7((74, -48, 1700), (13, 22, 28))).clip(0, 1))[:, None] * np.log(np.array([1.085, .975, .985], np.float32)); q.C += -s6[:, None] * np.array([.58, .63, .63], np.float32) + l6[:, None] * np.array([.07, .08, .08], np.float32); u8 = (ME.F5.under(P) * face).astype(np.float32) * (1 + .12 * nzu).clip(.6, 1.4); q.C += -u8[:, None] * np.array([.25, .13, .07], np.float32); bq = ME.BANG.get('Q'); sb = np.zeros(len(P), np.float32); fh_ = (P[:, 2] > 1738) & (P[:, 1] < -95)
            if bq is not None and fh_.any(): db = cKDTree(bq.reshape(-1, 3)).query(P[fh_] + [0, 0, 1.3], workers=2)[0]; sb[fh_] = np.exp(-(np.maximum(db - .8, 0) / 2.6) ** 2)      # every lock lays a very soft shade on the forehead
            q.C += -sb[:, None] * np.array([.13, .17, .18], np.float32); nh_ = (ME.F5.nostril(P)[0] * face).astype(np.float32); a_ = a_ * np.exp(-.55 * s6 - .10 * u8 - .10 * sb) * (1 - .8 * nh_); q.R = np.maximum(q.R, .92 * nh_).astype(np.float32)
        occ = np.clip(.22 + .95 * a_, 0, 1) * np.exp(-cav * 1.6); q.C += (-cav * 1.1)[:, None] * np.array([.75, 1., 1.05], np.float32) + (.30 * np.log(np.clip(.35 + .75 * a, .3, 1)))[:, None] * np.array([.8, 1., 1.05], np.float32)
        thin = np.clip(np.maximum(smooth(15., 3., ip(th.astype(np.float32))), O[0]) * (1 - O[1]) * getattr(q, 'keep', 1.), 0, 1); c = srgb(np.exp(q.C).clip(0, 1)); mean = c.mean(0)
        def save(chs, tag, m_, res=n):
            z = np.stack([np.where(far, w, full(v)) for v, w in zip(chs, m_)], -1)[::-1]; im = Image.fromarray((z.clip(0, 1) * 255).round().astype(np.uint8)); (im if res == n else im.resize((res, res), Image.BOX)).save(out / f"{name}_{tag}.png")
        save(c.T, "col", mean); save((nx * k * .5 + .5, ny * k * .5 + .5, k * .5 + .5), "nrm", (.5, .5, 1)); save((occ, q.R.clip(.12, .95), thin), "orm", (1, .5, 0), n // 2); say(name, "saved", "tone", mean.round(3), "slope", np.quantile(abs(nx), [.5, .9, .99]).round(2)); del T, P, Nn, J, q, A

# what skin.js should do differently for him than for her (read from material.userData.tune)
TUNE = dict(shade=1.0, room=1.2)      # fair skin: more of the light from all around under the open sky
# ---------------------------------------------------------------- the finished file: WebP pictures, packed map, metalness 0
def finish(src, dst, tex, quality=None):
    import json, struct, io
    Q = dict(skin_col=95, skin_hands_col=92, skin_nrm=90, skin_hands_nrm=84, skin_orm=88, skin_hands_orm=88); Q.update(quality or {})
    b = pathlib.Path(src).read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); bin_ = b[28 + n:]; vs = [bin_[v.get("byteOffset", 0):][:v["byteLength"]] for v in j["bufferViews"]]; tag = lambda i: j["images"][i]["name"].split(".")[0]; sizes = {}
    for m in j["materials"]:
        k = m["name"].replace("rt_", "").split(".")[0]
        if k not in ("skin", "skin_hands"): continue
        j["images"].append(dict(name=k + "_orm", mimeType="image/png", bufferView=len(vs))); vs.append((pathlib.Path(tex) / f"{k}_orm.png").read_bytes()); j["bufferViews"].append(dict(buffer=0)); j["textures"].append(dict(sampler=0, source=len(j["images"]) - 1)); t = dict(index=len(j["textures"]) - 1); p = m["pbrMetallicRoughness"]; p.update(metallicRoughnessTexture=t, metallicFactor=0, roughnessFactor=1); m["extras"] = dict(tune=TUNE); m["occlusionTexture"] = dict(t)
    for i, im in enumerate(j["images"]):
        k = tag(i); f = pathlib.Path(tex) / f"{k}.png"; pic = Image.open(f if k in Q and f.exists() else io.BytesIO(vs[im["bufferView"]])); o = io.BytesIO(); pic = pic.convert("RGBA" if k == "lock" else "RGB"); pic.save(o, "WEBP", quality=Q.get(k, 88), method=6, use_sharp_yuv=True); vs[im["bufferView"]] = o.getvalue(); im["mimeType"] = "image/webp"; sizes[k] = (pic.size[0], len(o.getvalue()) // 1000)
    for t in j["textures"]: t["extensions"] = dict(EXT_texture_webp=dict(source=t.pop("source")))
    for k in ("extensionsUsed", "extensionsRequired"): j[k] = sorted(set(j.get(k, []) + ["EXT_texture_webp"]))
    lighter(j, vs); keep = [i for i, d in enumerate(vs) if len(d)]; new = {o: i for i, o in enumerate(keep)}; vs = [vs[i] for i in keep]; j["bufferViews"] = [j["bufferViews"][i] for i in keep]
    for a in [*j["accessors"], *j["images"], *(a["sparse"][k] for a in j["accessors"] if "sparse" in a for k in ("indices", "values"))]:
        if "bufferView" in a: a["bufferView"] = new[a["bufferView"]]
    out = bytearray()
    for v, d in zip(j["bufferViews"], vs): out += b"\0" * (-len(out) % 4); v["byteOffset"] = len(out); v["byteLength"] = len(d); out += d
    out += b"\0" * (-len(out) % 4); j["buffers"] = [dict(byteLength=len(out))]; h = json.dumps(j, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4); r = b"glTF" + struct.pack("<II", 2, 28 + len(h) + len(out)) + struct.pack("<I", len(h)) + b"JSON" + h + struct.pack("<I", len(out)) + b"BIN\0" + bytes(out); pathlib.Path(dst).write_bytes(r); print("## glb", round(len(r) / 1e6, 2), "MB", sizes, flush=True)
def lighter(j, vs):
    """hair needs no float weights and colours: bytes and shorts save about two megabytes. Weights of a vertex still add up to exactly one"""
    acc, view = j["accessors"], j["bufferViews"]; done = {}
    for m in j["meshes"]:
        for p in m["primitives"]:
            if "hair" not in j["materials"][p["material"]]["name"]: continue
            for t in p.get("targets", []): t.pop("NORMAL", 0)      # single hairs keep their normals in the smile and the blink
            for k, w in (("WEIGHTS_0", 4), ("COLOR_0", None), ("TEXCOORD_0", 2), ("NORMAL", 3)):
                i = p["attributes"].get(k)
                if i is None or i in done or acc[i]["componentType"] != 5126: continue
                a = acc[i]; c = dict(VEC2=2, VEC3=3, VEC4=4)[a["type"]]; v = np.frombuffer(vs[a["bufferView"]], np.float32, a["count"] * c, a.get("byteOffset", 0)).reshape(-1, c); done[i] = 1
                if k == "NORMAL":
                    if "longhair" not in j["materials"][p["material"]]["name"]: continue
                    d = np.c_[(v * 127).round().clip(-127, 127), 0 * v[:, 0]].astype(np.int8).tobytes(); a.update(componentType=5120, normalized=True); a.pop("byteOffset", 0); a.pop("min", 0); a.pop("max", 0); a["bufferView"] = len(vs); vs.append(d); view.append(dict(buffer=0, byteLength=len(d), byteStride=4, target=34962)); [j.__setitem__(e_, sorted(set(j.get(e_, [])) | {"KHR_mesh_quantization"})) for e_ in ("extensionsUsed", "extensionsRequired")]; continue
                if k == "WEIGHTS_0": q = np.round(v * 255).astype(int); q[np.arange(len(q)), v.argmax(1)] += 255 - q.sum(1); d = q.astype(np.uint8).tobytes(); a.update(componentType=5121)
                elif c == 2:
                    if v.min() < 0 or v.max() > 1: continue
                    d = np.round(v * 65535).astype(np.uint16).tobytes(); a.update(componentType=5123)
                else: w8 = "longhair" in j["materials"][p["material"]]["name"]; d = np.round(np.c_[v[:, :3].clip(0, 1), np.ones(len(v))] * (255 if w8 else 65535)).astype(np.uint8 if w8 else np.uint16).tobytes(); a.update(componentType=5121 if w8 else 5123, type="VEC4")      # the locks carry a grey shade only: bytes are enough
                a["normalized"] = True; a.pop("byteOffset", 0); a.pop("min", 0); a.pop("max", 0); a["bufferView"] = len(vs); vs.append(d); view.append(dict(buffer=0, byteLength=len(d), target=34962))
    H_ = [p["attributes"] for m in j["meshes"] for p in m["primitives"] if "hair" in j["materials"][p["material"]]["name"] and "WEIGHTS_0" in p["attributes"]]; raw = lambda i: np.frombuffer(vs[acc[i]["bufferView"]], np.uint8, acc[i]["count"] * 4, acc[i].get("byteOffset", 0)).reshape(-1, 4) if acc[i]["componentType"] == 5121 and "byteStride" not in view[acc[i]["bufferView"]] else None
    if H_:      # nearly all hair hangs on the one bone of the head: the same list of bones, and where they hang on nothing else the same list of weights, serve every mesh
        n = max(acc[a["JOINTS_0"]]["count"] for a in H_); rows = np.concatenate([raw(a["JOINTS_0"]) for a in H_ if raw(a["JOINTS_0"]) is not None]); u, c = np.unique(rows, axis=0, return_counts=True); two = u[(u != 0).sum(1) > 1]; base = (two if len(two) else u)[0 if len(two) else c.argmax()]
        for k, row in (("JOINTS_0", base), ("WEIGHTS_0", np.array([255, 0, 0, 0]))):
            iv = len(vs); hit = 0
            for a in H_:
                v = raw(a[k]); w = raw(a["WEIGHTS_0"]); ok = v is not None and w is not None and (((v == row) | (w == 0)).all() if k == "JOINTS_0" else (v == row).all())
                if ok: acc[a[k]]["bufferView"] = iv; acc[a[k]].pop("byteOffset", 0); hit += 1
            if hit: d = np.tile(row.astype(np.uint8), (n, 1)).tobytes(); vs.append(d); view.append(dict(buffer=0, byteLength=len(d), target=34962))
            print("## shared", k, hit, len(H_), flush=True)
    if not j.get("animations"):      # what nothing uses any more goes
        P = [p for m in j["meshes"] for p in m["primitives"]]; live = sorted({i for p in P for i in [p["indices"], *p["attributes"].values(), *(x for t in p.get("targets", []) for x in t.values())]} | {q["inverseBindMatrices"] for q in j.get("skins", []) if "inverseBindMatrices" in q}); new = {o: i for i, o in enumerate(live)}; acc[:] = [acc[i] for i in live]
        for p in P:
            p["indices"] = new[p["indices"]]; p["attributes"] = {k: new[i] for k, i in p["attributes"].items()}
            if "targets" in p: p["targets"] = [{k: new[i] for k, i in t.items()} for t in p["targets"]]
        for q in j.get("skins", []):
            if "inverseBindMatrices" in q: q["inverseBindMatrices"] = new[q["inverseBindMatrices"]]
    used = {a["bufferView"] for a in acc if "bufferView" in a} | {a["sparse"][k]["bufferView"] for a in acc if "sparse" in a for k in ("indices", "values")} | {i["bufferView"] for i in j["images"]}
    for i in range(len(vs)):
        if i not in used: vs[i] = b""      # replaced: nothing points here any more
def material(body, hand, rt, tex):
    me = body.data; me.materials.clear()
    for k in ("skin", "skin_hands"): me.materials.append(rt(k, tex / f"{k}_col.png", tex / f"{k}_nrm.png", .5, spec=.36))
    me.polygons.foreach_set("material_index", hand.astype(np.int32)); me.update()
