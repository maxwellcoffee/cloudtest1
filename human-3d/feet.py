"""Shoes and socks of both: a sole that lies on the ground from heel to ball, a clean collar, his socks knitted round the leg"""
import numpy as np
from scipy.ndimage import gaussian_filter1d as G1
from scipy.spatial import cKDTree
from common import smooth
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True).clip(1e-9)

def frame(c):   # along the foot, across it: from the points of one shoe
    q = c[:, :2] - c[:, :2].mean(0); w, U = np.linalg.eigh(q.T @ q); d = U[:, 1] * (1 if U[1, 1] < 0 else -1); return d, np.array([-d[1], d[0]])      # the toes look to -y

def sole(c, part):
    """c: vertices (m), part: which of them belong to the shoes (not to a sock). Fills the hollow before the heel, so that heel and ball stand on one plane. Returns the new points, how high each stands over that plane, how far along (0 heel, 1 toe) and across the foot (m)"""
    c = c.astype(float).copy(); H, A, X = np.full(len(c), .2), np.zeros(len(c)), np.zeros(len(c))
    for sg in (1, -1):
        k = np.nonzero(part & (c[:, 0] * sg > 0))[0]; d, e = frame(c[k]); a = c[k, :2] @ d; a0, a1 = a.min(), a.max(); a = (a - a0) / (a1 - a0); L = a1 - a0; z = c[k, 2]; n = 40; b = np.clip((a * n).astype(int), 0, n - 1); lo = np.array([z[b == i].min() if (b == i).any() else np.nan for i in range(n)]); t = (np.arange(n) + .5) / n; ok = ~np.isnan(lo); lo = np.interp(t, t[ok], lo[ok])
        best = None
        for i in range(n):
            for j in range(i + 1, n):      # the line it rests on: one point under the heel, one under the ball
                if t[i] > .42 or t[j] < .5: continue
                s = (lo[j] - lo[i]) / (t[j] - t[i])
                if (lo >= lo[i] + s * (t - t[i]) - 1e-6).all(): best = (i, j, s)
        i, j, s = best; line = lambda q: lo[i] + s * (q - t[i]); gap = G1(np.minimum(np.maximum(lo - line(t), 0), .020), .6) * np.interp(t, [0, .06, .75, 1], [.55, 1, 1, .45]); h = z - line(a); g = np.interp(a, t, gap); own = np.interp(a, t, np.maximum(lo - line(t), 0)); f = smooth(.036, .010, h - own); c[k, 2] = z - g * f; H[k] = h - g * f; A[k] = a; X[k] = (c[k, :2] @ e) - np.median(c[k, :2] @ e); print("## sole", sg, "hollow filled", (gap.max() * 1000).round(1), "tilt", round(np.degrees(np.arctan(s / L)), 1), flush=True)
    return c, H, A, X

def loops(edges):   # closed chains from boundary edges
    nb = {}
    for a, b in edges: nb.setdefault(int(a), []).append(int(b)); nb.setdefault(int(b), []).append(int(a))
    out, seen = [], set()
    for s in nb:
        if s in seen: continue
        L, p, q = [s], None, s; seen.add(s)
        while True:
            m = [x for x in nb[q] if x != p and x not in seen]
            if not m: break
            p, q = q, m[0]; seen.add(q); L.append(q)
        out.append(L)
    return out

def collar(c, faces, leg):
    """hers: the opening of each shoe gets a clean line; leg(sg, z): middle of the leg. Returns the moved points and a soft rolled rim with a lining that closes the gap to the foot: points, faces, colours, nearest shoe vertex"""
    c = c.astype(float).copy(); E = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]): k = (min(a, b), max(a, b)); E[k] = E.get(k, 0) + 1
    vs, fs, cs, near, n0 = [], [], [], [], 0
    top = [L for L in loops([k for k, v in E.items() if v == 1]) if c[L][:, 2].mean() > .055 and len(L) > 12]; print("## collars", [(len(L), c[L].mean(0).round(3).tolist()) for L in top], flush=True)
    for sg in (1, -1):
        L = max([l for l in top if c[l][:, 0].mean() * sg > 0], key=len); P = c[L]; m = P.mean(0); th = np.arctan2(P[:, 1] - m[1], P[:, 0] - m[0]); B = lambda t: np.stack([np.ones_like(t)] + [f(k * t) for k in range(1, 5) for f in (np.cos, np.sin)], 1); K = np.linalg.lstsq(B(th), np.c_[np.hypot(P[:, 0] - m[0], P[:, 1] - m[1]), P[:, 2]], rcond=None)[0]
        at = lambda t: np.c_[m[0] + (B(t) @ K[:, 0]) * np.cos(t), m[1] + (B(t) @ K[:, 0]) * np.sin(t), B(t) @ K[:, 1] + .0010]; D = at(th) - P; k = np.nonzero((c[:, 0] * sg > 0) & (c[:, 2] > m[2] - .06))[0]; d, i = cKDTree(P).query(c[k]); c[k] += D[i] * np.exp(-(d / .012) ** 2)[:, None] * [1, 1, 1]; c[L] = at(th)
        n, t = 56, np.linspace(-np.pi, np.pi, 56, endpoint=False); R = at(t); o = unit((R - m) * [1, 1, 0]); up = np.array([0, 0, 1.]); w = np.linspace(0, 2 * np.pi, 8, endpoint=False); r = .0026; tube = R[:, None] + r * (np.cos(w)[None, :, None] * o[:, None] + np.sin(w)[None, :, None] * up); lc = leg(sg, m[2]); inn = np.stack([R - o * r * .6, R * .5 + .5 * (R + (np.r_[lc, 0][None] - R) * [1, 1, 0] * .45) - up * .0035, R + (np.r_[lc, 0][None] - R) * [1, 1, 0] * .80 - up * .0060], 1)
        V = np.concatenate([tube.reshape(-1, 3), inn.reshape(-1, 3)]); i = np.arange(n * 8).reshape(n, 8); a = np.roll(i, -1, 0); F = np.stack([i, a, np.roll(a, -1, 1), np.roll(i, -1, 1)], -1).reshape(-1, 4).tolist(); i = n * 8 + np.arange(n * 3).reshape(n, 3); a = np.roll(i, -1, 0); F += np.stack([i[:, :-1], a[:, :-1], a[:, 1:], i[:, 1:]], -1).reshape(-1, 4).tolist(); vs.append(V); fs += [[q + n0 for q in f] for f in F]; n0 += len(V); g = 1 + .05 * np.sin(t * 23)[:, None]; cs.append(np.r_[np.repeat(np.array([[.40, .262, .155]]) * g, 8, 0) * np.tile(np.interp(np.sin(w), [-1, .3, 1], [.62, 1, 1.05]), n)[:, None], np.tile(np.array([[.30, .20, .125], [.17, .11, .07], [.09, .055, .036]]), (n, 1))])
    V = np.concatenate(vs); return c, V, fs, np.concatenate(cs), cKDTree(c).query(V)[1]

def socks(V, faces, leg, z0, z1, n=114, rows=30):
    """his: knitted round the leg, ribs up and down, a thin rolled rim that sits in the skin, three soft folds above the shoe. V, faces: the skin; leg(sg, z): its middle; z0..z1: from inside the shoe to the rim. Points, faces, colours, nearest skin vertex"""
    from mathutils import Vector; from mathutils.bvhtree import BVHTree
    b = BVHTree.FromPolygons(V.tolist(), faces); vs, fs, cs, n0 = [], [], [], 0; r = np.random.default_rng(8); t = np.linspace(0, 2 * np.pi, n, endpoint=False); H = z1 - z0
    for sg in (1, -1):
        u = np.linspace(0, 1, rows); u = np.r_[u[:-1], 1]; z = z0 + H * u; C = np.array([leg(sg, q) for q in z]); R = np.zeros((rows, n))
        for i in range(rows):
            o = Vector((C[i, 0], C[i, 1], z[i]))
            for j in range(n): h = b.ray_cast(o, Vector((np.cos(t[j]), np.sin(t[j]), 0)), .16); R[i, j] = h[3] if h[0] is not None else np.nan
        for i in range(rows): ok = ~np.isnan(R[i]); R[i] = np.interp(t, t[ok], R[i][ok], period=2 * np.pi) if ok.any() else R[max(i - 1, 0)]
        R = np.apply_along_axis(lambda q: G1(q, 2., mode="wrap"), 1, R); R = G1(R, 1.0, axis=0); mm = (z - z0)[:, None] * 1000; T = t[None]; fold = np.zeros((rows, n))
        for z_, a, w, p in ((.046, .0030, 5.0, .4), (.060, .0036, 5.6, 2.2), (.077, .0021, 6.2, 4.1)): y = mm - z_ * 1000 - 3.2 * np.sin(T + p + sg) - 1.4 * np.sin(2 * T + 2 * p); fold += a * (np.exp(-(y / w) ** 2) - .45 * np.exp(-((y + w * 1.15) / (w * .55)) ** 2)) * (.72 + .28 * np.sin(T * 2 + p))
        fold = np.maximum(fold * 1.15, -.0011) * smooth(8, 22, mm); rib = np.where(np.arange(n) % 3 == 0, -1., .5)[None]; top = smooth(H * 1000 - 9, H * 1000 - 6, mm); off = .0020 * smooth(0, 14, mm) + fold + .00042 * rib * (1 - .55 * top) + .0004 * top; Q = np.stack([C[:, None, 0] + (R + off) * np.cos(T), C[:, None, 1] + (R + off) * np.sin(T), np.broadcast_to(z[:, None], R.shape)], -1)
        k = [Q]; ro = R[-1]; dz = .0009 * np.sin(T[0] * 3 + sg)      # the rim: rolled over, its lower half in the skin
        for a, h in ((.0022, .0012), (.0020, .0026), (.0008, .0033), (-.0012, .0026)): k.append(np.stack([C[-1, 0] + (ro + a) * np.cos(t), C[-1, 1] + (ro + a) * np.sin(t), z1 + h + dz], -1)[None])
        Q = np.concatenate(k); m = len(Q); i = np.arange(m * n).reshape(m, n); j = np.roll(i, -1, 1); fs += (np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4) + n0).tolist(); n0 += m * n
        g = np.ones((m, n)); g[:rows] = (1 + .16 * rib) * (1 - .30 * smooth(0, -.0010, fold)) * (.72 + .28 * smooth(6, 20, mm)); g[rows:] = 1.04; g *= 1 + .05 * r.normal(0, 1, (m, n)); vs.append(Q.reshape(-1, 3)); cs.append(np.array([.040, .040, .044]) * g.reshape(-1, 1))
    V_ = np.concatenate(vs); return V_, fs, np.concatenate(cs), cKDTree(V).query(V_)[1]
